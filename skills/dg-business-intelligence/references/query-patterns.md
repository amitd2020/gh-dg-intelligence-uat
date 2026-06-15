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

⚠️ `1YearGrowth`, `3YearsGrowth`, `5YearsGrowth` are top-level — do NOT use nested queries.
✅ These fields store **percentage (%) change** values.
   e.g. `1YearGrowth.turnover: 15` means 15% YoY turnover growth.
   Use a plain `range` filter to query them directly.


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

## MORTGAGE / CHARGE PATTERNS
⚠️ `mortgagesObj` is **nested** — wrap with `path: "mortgagesObj"`.
⚠️ `mortgagesObj.mortgageDetails` is **also nested** (double-nested) —
   wrap the filters on `recordType` / `groupName` with a second `nested` on
   `path: "mortgagesObj.mortgageDetails"`.
⚠️ Lender group lives on the Persons Entitled row — always pair
   `mortgagesObj.mortgageDetails.groupName` with
   `mortgagesObj.mortgageDetails.recordType = "persons entitled"`.

### Charges from a specific lender group within a date / month bucket
Example below: charges where the Persons-Entitled lender group is Metro Bank,
`mortgagesObj.createdDate` ≥ 01/01/2026, and the pre-computed
`mortgagesObj.createdMonth` bucket is `"04"`.

```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "mortgagesObj",
            "query": {
              "bool": {
                "must": [
                  {
                    "nested": {
                      "path": "mortgagesObj.mortgageDetails",
                      "query": {
                        "bool": {
                          "must": [
                            {
                              "match": {
                                "mortgagesObj.mortgageDetails.recordType.keyword": "persons entitled"
                              }
                            },
                            {
                              "match": {
                                "mortgagesObj.mortgageDetails.groupName.keyword": "metro bank"
                              }
                            }
                          ]
                        }
                      }
                    }
                  },
                  {
                    "range": {
                      "mortgagesObj.createdDate": {
                        "gte": "01/01/2026",
                        "format": "dd/MM/yyyy||yyyy"
                      }
                    }
                  },
                  {
                    "match": {
                      "mortgagesObj.createdMonth.keyword": "04"
                    }
                  }
                ]
              }
            }
          }
        }
      ]
    }
  }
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
### Filter companies with currently active directors
> ✅ Use `appointment: "current appointment"` — the correct and reliable active status signal.
> ❌ Do NOT use absence of `toDate` to infer active status.

```json
{
  "query": {
    "nested": {
      "path": "directorsData",
      "query": {
        "term": { "directorsData.appointment": "current appointment" }
      }
    }
  }
}
```

### Filter companies with former (resigned) directors
```json
{
  "query": {
    "nested": {
      "path": "directorsData",
      "query": {
        "term": { "directorsData.appointment": "previous appointment" }
      }
    }
  }
}
```

### Find companies where a specific named director is currently active
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "directorsData",
            "query": {
              "bool": {
                "must": [
                  { "term": { "directorsData.appointment": "current appointment" } },
                  {
                    "nested": {
                      "path": "directorsData.detailedInformation",
                      "query": {
                        "match": { "directorsData.detailedInformation.fullName": "tarun kumar" }
                      }
                    }
                  }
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

### Fetch full director data for display (including birthdDate for age calculation)
> After fetching, split directors by `appointment` field:
> - `"current appointment"` → Active
> - `"previous appointment"` → Former
>
> Calculate age from `detailedInformation.birthdDate` (format: dd/MM/yyyy, field spelled `birthdDate`).
> Never use the stored `directorAge` field — it may be stale.

```json
{
  "size": 1,
  "query": {
    "term": { "companyRegistrationNumber.keyword": "09392705" }
  },
  "_source": [
    "businessName",
    "directorsData.appointment",
    "directorsData.fromDate",
    "directorsData.toDate",
    "directorsData.directorRole",
    "directorsData.personPosition",
    "directorsData.detailedInformation.fullName",
    "directorsData.detailedInformation.birthdDate",
    "directorsData.detailedInformation.nationality",
    "directorsData.email",
    "directorsData.linkedin_url"
  ]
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

---

## GROUP STRUCTURE PATTERNS (`groupstructure_27082025`)

> ⚠️ These target a **separate flat index** — do NOT add dormant/dissolved `must_not` blocks here.
> Use `execute_group_structure_query`, not `execute_query`.
> All fields are top-level — no nested queries needed.

### Find which group a company belongs to
```json
{
  "size": 1,
  "query": {
    "term": { "companyRegistrationNumber.keyword": "01234567" }
  }
}
```

### Find all direct subsidiaries of a parent
```json
{
  "size": 50,
  "query": {
    "term": { "parentCompanyRegistrationNumber.keyword": "07654321" }
  },
  "sort": [{ "companyLevelGroup": { "order": "asc" } }]
}
```

### Find every entity in a corporate group (any depth)
```json
{
  "size": 100,
  "query": {
    "term": { "ultimateParentCompanyRegistrationNumber.keyword": "07654321" }
  },
  "sort": [{ "companyLevelGroup": { "order": "asc" } }]
}
```

### Find a company by name and resolve its group
```json
{
  "size": 5,
  "query": {
    "match": { "businessName": "Tesco PLC" }
  }
}
```

### Jurisdictional spread of a group (countries)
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

### Depth distribution within a group
```json
{
  "size": 0,
  "query": {
    "term": { "ultimateParentCompanyRegistrationNumber.keyword": "07654321" }
  },
  "aggs": {
    "by_level": { "terms": { "field": "companyLevelGroup", "size": 20 } }
  }
}
```

### Top 20 ultimate parents by subsidiary count (all groups)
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

### Cross-index workflow: group-wide financial view
```
Step 1 — get all reg numbers under one ultimate parent:
  execute_group_structure_query with {"term": {"ultimateParentCompanyRegistrationNumber.keyword": "07654321"}}

Step 2 — aggregate financials for those companies on the main index:
  execute_query with {"terms": {"companyRegistrationNumber.keyword": ["01234567", "02345678", ...]}}
  + dormant/dissolved must_not block + latestYearBoolean: true for financials
```

---

## Index routing summary

| Query type | Tool | Index |
|---|---|---|
| Company search / financials / growth / risk / directors | `search_companies` or `execute_query` | `maincompanyindex_28122023` |
| Corporate hierarchy / parent / subsidiaries | `search_group_structure` or `execute_group_structure_query` | `groupstructure_27082025` |

---

## MORTGAGE / CHARGE PATTERNS — VERIFIED WORKING
> Confirmed against live data May 2026.

### Key rules

| Rule | Detail |
|---|---|
| Outer nested path | `mortgagesObj` |
| Inner nested path | `mortgagesObj.mortgageDetails` (double-nested) |
| Lender name field | `mortgagesObj.mortgageDetails.groupName.keyword` (stored **lowercase**) |
| Lender row selector | `mortgagesObj.mortgageDetails.recordType.keyword = "persons entitled"` |
| Charge created date | `mortgagesObj.createdDate` — format `dd/MM/yyyy`, plain range works |
| Company name in `_source` | `businessName` ✅ — NOT `companyName` ❌ (field doesn't exist) |
| Sort field | `businessName.keyword` ✅ — NOT `companyName.keyword` ❌ (causes 400 error) |
| Bank name variants | Use `terms` (array) not `match` — banks have multiple registered names |
| Status filter | `"filter": [{ "term": { "companyStatus.keyword": "live" } }]` |

### Charges by lender within a date range — full working query

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "mortgagesObj",
            "query": {
              "bool": {
                "must": [
                  {
                    "nested": {
                      "path": "mortgagesObj.mortgageDetails",
                      "query": {
                        "bool": {
                          "must": [
                            {
                              "terms": {
                                "mortgagesObj.mortgageDetails.groupName.keyword": [
                                  "metro bank",
                                  "metro bank plc",
                                  "metro bank (uk) plc"
                                ]
                              }
                            },
                            {
                              "match": {
                                "mortgagesObj.mortgageDetails.recordType.keyword": "persons entitled"
                              }
                            }
                          ]
                        }
                      }
                    }
                  },
                  {
                    "range": {
                      "mortgagesObj.createdDate": {
                        "gte": "01/04/2026",
                        "lte": "30/04/2026"
                      }
                    }
                  }
                ]
              }
            }
          }
        }
      ],
      "filter": [
        { "term": { "companyStatus.keyword": "live" } }
      ]
    }
  },
  "_source": [
    "businessName",
    "companyRegistrationNumber",
    "companyStatus",
    "mortgagesObj"
  ]
}
```

### Adapting for any bank / date range

Replace these values only:

```
groupName variants  →  ["hsbc bank plc", "hsbc uk bank plc", "hsbc"]
date gte            →  "01/MM/YYYY"
date lte            →  "30/MM/YYYY"  (or "31/MM/YYYY" for 31-day months)
```

### Common bank name variants (all lowercase in index)

| Bank | Variants to use in `terms` array |
|---|---|
| Metro Bank | `"metro bank"`, `"metro bank plc"`, `"metro bank (uk) plc"` |
| HSBC | `"hsbc bank plc"`, `"hsbc uk bank plc"`, `"hsbc"` |
| Barclays | `"barclays bank plc"`, `"barclays bank uk plc"`, `"barclays"` |
| Lloyds | `"lloyds bank plc"`, `"lloyds bank commercial finance"` |
| NatWest | `"national westminster bank plc"`, `"natwest"`, `"rbs"` |
| Santander | `"santander uk plc"`, `"santander"` |
| Halifax | `"halifax"`, `"bank of scotland plc"` |

### Charges field reference

| What you want | Field | Nested? |
|---|---|---|
| Total outstanding charges count | `outstandingCount` | No |
| Total satisfied charges count | `satifiedCount` (⚠️ typo in index — not `satisfied`) | No |
| Partial satisfied count | `partialSatisfiedCount` | No |
| All charge details | `mortgagesObj.*` | Yes — path: `mortgagesObj` |
| Charge created date | `mortgagesObj.createdDate` | Yes — `dd/MM/yyyy` |
| Charge satisfied date | `mortgagesObj.satisfiedDate` | Yes — absent = still outstanding |
| Lender name | `mortgagesObj.mortgageDetails.groupName.keyword` | Yes — double-nested |
| Record type | `mortgagesObj.mortgageDetails.recordType.keyword` | Yes — double-nested |

### Common errors and fixes

| Error | Cause | Fix |
|---|---|---|
| 0 results on lender search | Used `mortgagesObj.personsEntitled` | Use `mortgagesObj.mortgageDetails.groupName.keyword` with `recordType = "persons entitled"` |
| 400 Bad Request on sort | Sorted on `companyName.keyword` (doesn't exist) | Sort on `businessName.keyword` or remove sort |
| Company name shows blank | Used `companyName` in `_source` | Use `businessName` in `_source` |
| 0 results on bank name | Single name didn't match registered variant | Use `terms` array with all name variants |
