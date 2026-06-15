# dgIntelligence — Query Patterns Reference

All patterns use confirmed field names from `schema.md`. Copy and adapt as needed.

---

## DEFAULT COMPANY EXCLUSIONS (always include in every execute_query)

⚠️ **Always add the following `must_not` block to every `execute_query` DSL by default.**
Only omit individual clauses if the user explicitly asks to include those company types.

- **Dissolved** companies are excluded via `companyStatus.keyword`
- **Dormant** companies are excluded via SIC codes: `99999`, `74990`, `7499`, `9999`
- Do **NOT** add `{ "term": { "companyStatus": "live" } }` to `must` — other statuses (removed, in liquidation, etc.) are included by default

```json
"must_not": [
  {
    "terms": { "companyStatus.keyword": ["dissolved"] }
  },
  {
    "nested": {
      "path": "sicCode07",
      "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } }
    }
  },
  {
    "nested": {
      "path": "sicCode07",
      "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } }
    }
  },
  {
    "nested": {
      "path": "sicCode07",
      "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } }
    }
  },
  {
    "nested": {
      "path": "sicCode07",
      "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } }
    }
  }
]
```

Merge into any existing `must_not` array, or add a new one at the top-level `bool`.

> Standard `bool` wrapper for every query:
> ```json
> "bool": {
>   "must": [
>     ... user filters only, no default status filter ...
>   ],
>   "must_not": [
>     { "terms": { "companyStatus.keyword": ["dissolved"] } },
>     { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999","74990","7499","9999"] } } } },
>     { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999","74990","7499","9999"] } } } },
>     { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999","74990","7499","9999"] } } } },
>     { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999","74990","7499","9999"] } } } }
>   ]
> }
> ```

---

## BASIC SEARCH PATTERNS

### Search by company name (full-text)
```json
{
  "query": {
    "bool": {
      "must": [
        { "match": { "businessName": "acme technologies" } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Search by trading name
```json
{
  "query": {
    "bool": {
      "must": [
        { "match": { "company_tradingAs": "acme tech" } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Exact company registration number lookup
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "companyRegistrationNumber.keyword": "03653120" } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Search across name and description
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "multi_match": {
            "query": "software development",
            "fields": ["businessName", "company_contact_info_latest.about_us", "industryTag"]
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

---

## COMPANY STATUS & TYPE

### Filter by status (user-specified)
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "companyStatus.keyword": "live" } }
      ]
    }
  }
}
```
> Use only when the user explicitly requests a specific status.
> Values: `"live"`, `"dissolved"`, `"removed"`, `"in liquidation"`

### Filter by MSME category
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "msmeCategory.keyword": "medium" } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```
> Values: `"micro"`, `"small"`, `"medium"`, `"large"`

---

## LOCATION PATTERNS
⚠️ All RegAddress_Modified fields require nested queries.

### Filter by county
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "RegAddress_Modified",
            "query": { "term": { "RegAddress_Modified.county": "hampshire" } }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Filter by district (e.g. Southampton)
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "RegAddress_Modified",
            "query": { "term": { "RegAddress_Modified.district": "southampton" } }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Filter by region
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "RegAddress_Modified",
            "query": { "term": { "RegAddress_Modified.region": "south east" } }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Combine location + industry
```json
{
  "query": {
    "bool": {
      "must": [
        { "match": { "industryTag": "technology" } },
        {
          "nested": {
            "path": "RegAddress_Modified",
            "query": { "term": { "RegAddress_Modified.county": "kent" } }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

---

## FINANCIAL PATTERNS
⚠️ Always include `latestYearBoolean: true` for current financials.
⚠️ Always use nested queries and nested sort for statutoryAccounts fields.

### Companies with turnover above a threshold
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "statutoryAccounts",
            "query": {
              "bool": {
                "must": [
                  { "term":  { "statutoryAccounts.latestYearBoolean": true } },
                  { "range": { "statutoryAccounts.turnover": { "gte": 5000000 } } }
                ]
              }
            }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Sort by turnover descending
```json
{
  "size": 10,
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "statutoryAccounts",
            "query": { "term": { "statutoryAccounts.latestYearBoolean": true } }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "sort": [{
    "statutoryAccounts.turnover": {
      "order": "desc",
      "nested": {
        "path": "statutoryAccounts",
        "filter": { "term": { "statutoryAccounts.latestYearBoolean": true } }
      }
    }
  }]
}
```

### Filter by employee count
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "statutoryAccounts",
            "query": {
              "bool": {
                "must": [
                  { "term":  { "statutoryAccounts.latestYearBoolean": true } },
                  { "range": { "statutoryAccounts.numberOfEmployees": { "gte": 250 } } }
                ]
              }
            }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Aggregate financial stats
```json
{
  "size": 0,
  "query": {
    "bool": {
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "aggs": {
    "accounts": {
      "nested": { "path": "statutoryAccounts" },
      "aggs": {
        "latest": {
          "filter": { "term": { "statutoryAccounts.latestYearBoolean": true } },
          "aggs": {
            "turnover_stats":   { "stats": { "field": "statutoryAccounts.turnover" } },
            "employees_stats":  { "stats": { "field": "statutoryAccounts.numberOfEmployees" } },
            "net_assets_stats": { "stats": { "field": "statutoryAccounts.netAssets" } }
          }
        }
      }
    }
  }
}
```

---

## GROWTH PATTERNS
⚠️ Growth fields are top-level — do NOT use nested queries.

### Companies with positive 1-year turnover growth
```json
{
  "query": {
    "bool": {
      "must": [
        { "range": { "1YearGrowth.turnover": { "gt": 0 } } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "sort": [{ "1YearGrowth.turnover": { "order": "desc" } }]
}
```

### Companies declining over 3 years
```json
{
  "query": {
    "bool": {
      "must": [
        { "range": { "3YearsGrowth.turnover": { "lt": 0 } } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### Growing headcount over 5 years
```json
{
  "query": {
    "bool": {
      "must": [
        { "range": { "5YearsGrowth.number_of_employees": { "gt": 0 } } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "sort": [{ "5YearsGrowth.number_of_employees": { "order": "desc" } }]
}
```

---

## RISK PATTERNS

### Companies with CCJs
```json
{
  "query": {
    "bool": {
      "must": [
        { "range": { "CCJCount": { "gt": 0 } } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "sort": [{ "CCJCount": { "order": "desc" } }]
}
```

### High stress score (≥ 70)
```json
{
  "query": {
    "bool": {
      "must": [
        { "range": { "financial_stress_score.stress_score": { "gte": 70 } } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "sort": [{ "financial_stress_score.stress_score": { "order": "desc" } }]
}
```

---

## CONTACT INFO PATTERNS
⚠️ company_contact_info_latest is NOT nested — use regular queries.

### Companies with a website
```json
{
  "query": {
    "bool": {
      "must": [
        { "exists": { "field": "company_contact_info_latest.website" } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

---

## DIRECTOR PATTERNS
⚠️ directorsData is nested.

### Search for a director by name
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "directorsData",
            "query": {
              "nested": {
                "path": "directorsData.detailedInformation",
                "query": {
                  "match": { "directorsData.detailedInformation.fullName": "john smith" }
                }
              }
            }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

---

## COMPLEX COMBINED PATTERNS

### Tech companies in London with turnover > £1M
```json
{
  "query": {
    "bool": {
      "must": [
        { "match": { "industryTag": "technology" } },
        {
          "nested": {
            "path": "RegAddress_Modified",
            "query": { "term": { "RegAddress_Modified.region": "london" } }
          }
        },
        {
          "nested": {
            "path": "statutoryAccounts",
            "query": {
              "bool": {
                "must": [
                  { "term":  { "statutoryAccounts.latestYearBoolean": true } },
                  { "range": { "statutoryAccounts.turnover": { "gte": 1000000 } } }
                ]
              }
            }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

### SMEs in Hampshire with positive growth and no CCJs
```json
{
  "query": {
    "bool": {
      "must": [
        { "range": { "1YearGrowth.turnover": { "gt": 0 } } },
        {
          "nested": {
            "path": "RegAddress_Modified",
            "query": { "term": { "RegAddress_Modified.county": "hampshire" } }
          }
        }
      ],
      "must_not": [
        { "range": { "CCJCount": { "gt": 0 } } },
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

---

## PAGINATION PATTERN
```json
{
  "from": 0,
  "size": 10,
  "query": {
    "bool": {
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  },
  "sort": [{ "businessName.keyword": { "order": "asc" } }]
}
```
> Increment `from` by `size` for each subsequent page (e.g. page 2 = `"from": 10`).

---

## Main-index M&A workflows

All screening, assessment, sector mapping, and due-diligence patterns below use **`maincompanyindex_28122023`** only via `search_companies` / `execute_query`.

### Founder-led succession screen (main index)

```json
{
  "size": 100,
  "query": {
    "bool": {
      "must": [
        { "term": { "hasFounder": true } },
        { "range": { "founder_share_percent": { "gte": 50 } } },
        { "nested": { "path": "statutoryAccounts", "query": {
          "bool": { "must": [
            { "term": { "statutoryAccounts.latestYearBoolean": true } },
            { "range": { "statutoryAccounts.numberOfEmployees": { "lte": 50 } } },
            { "range": { "statutoryAccounts.turnover": { "gte": 1000000 } } }
          ] }
        } } },
        { "nested": { "path": "propensity_score", "query": {
          "terms": { "propensity_score.total_readiness": [ "maturity", "the board" ] }
        } } }
      ],
      "must_not": [
        { "range": { "CCJCount": { "gt": 0 } } },
        { "terms": { "companyStatus.keyword": ["dissolved"] } }
      ]
    }
  },
  "_source": [ "businessName", "companyRegistrationNumber", "industryTag", "founder_share_percent" ]
}
```

### Prime targets by propensity + growth (main index)

```json
{
  "size": 20,
  "query": {
    "bool": {
      "must": [
        { "nested": { "path": "propensity_score", "query": {
          "terms": { "propensity_score.total_readiness": [ "maturity", "synergy" ] }
        } } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } }
      ]
    }
  },
  "sort": [
    { "growth_score.future_Growth_Score": {
      "order": "desc",
      "nested": { "path": "growth_score" }
    } }
  ]
}
```

## COUNT PATTERN (always use track_total_hits)
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        ...
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```

---

## GROUP STRUCTURE PATTERNS (`groupstructure_27082025`)

> ⚠️ These target a **separate flat index** — do NOT add dormant/dissolved `must_not` blocks here.
> Use `execute_group_structure_query`, not `execute_query`.
> All fields are top-level — no nested queries needed.

### Find which group a target belongs to (parent + ultimate parent)
```json
{
  "size": 1,
  "query": {
    "term": { "companyRegistrationNumber.keyword": "01234567" }
  }
}
```

### Find all entities under a corporate group (any depth)
```json
{
  "size": 100,
  "query": {
    "term": { "ultimateParentCompanyRegistrationNumber.keyword": "07654321" }
  },
  "sort": [{ "companyLevelGroup": { "order": "asc" } }]
}
```

### Find direct subsidiaries of a parent
```json
{
  "size": 50,
  "query": {
    "term": { "parentCompanyRegistrationNumber.keyword": "07654321" }
  },
  "sort": [{ "companyLevelGroup": { "order": "asc" } }]
}
```

### Jurisdictional spread (integration complexity signal)
```json
{
  "size": 0,
  "query": {
    "term": { "ultimateParentCompanyRegistrationNumber.keyword": "07654321" }
  },
  "aggs": {
    "by_country": { "terms": { "field": "country.keyword", "size": 50 } }
  }
}
```

### Subsidiary count per group (largest conglomerates)
```json
{
  "size": 0,
  "aggs": {
    "top_groups": {
      "terms": {
        "field": "ultimateParentCompanyRegistrationNumber.keyword",
        "size": 20
      }
    }
  }
}
```

### Group-wide due diligence workflow (two-step cross-index)
```
Step 1 — get all reg numbers under a group (groupstructure_27082025):
  execute_group_structure_query:
  {"query": {"term": {"ultimateParentCompanyRegistrationNumber.keyword": "07654321"}}, "size": 200, "_source": ["companyRegistrationNumber"]}

Step 2 — run financials / risk aggregations on those companies (maincompanyindex_28122023):
  execute_query with:
  {"terms": {"companyRegistrationNumber.keyword": ["01234567", "02345678", ...]}}
  + dormant/dissolved must_not block
  + latestYearBoolean: true for financial fields
  → aggregate turnover, CCJs, stress scores, growth at group level
```

---

## Index routing summary

| Query type | Tool | Index |
|---|---|---|
| Target screening / financials / growth / risk / propensity | `search_companies` or `execute_query` | `maincompanyindex_28122023` |
| Corporate ownership / parent / subsidiaries | `search_group_structure` or `execute_group_structure_query` | `groupstructure_27082025` |
