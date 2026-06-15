# dgIntelligence — KPI Query Templates

Pre-built aggregation queries for UK company data. All field names match `schema.md`.

⚠️ **All queries exclude dissolved companies (`companyStatus.keyword: dissolved`) and dormant SIC codes by default.**
Only omit these exclusions if the user explicitly asks to include dissolved or dormant companies.
Do **NOT** add `{ "term": { "companyStatus": "live" } }` to `must` — companies with other active statuses (removed, in liquidation, etc.) should be included.

---

## COMPANY COUNTS

### Total live companies (excluding dissolved & dormant)
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "term": { "companyStatus": "live" } }
      ],
      "must_not": [
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999", "74990", "7499", "9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999", "74990", "7499", "9999"] } } } }
      ]
    }
  }
}
```
> For per-status counts, add `{ "term": { "companyStatus.keyword": "live" } }` (or other value) to the `must` array.
> Values: `"live"`, `"dissolved"`, `"removed"`, `"in liquidation"`

### Companies by MSME band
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
    "by_msme": {
      "terms": { "field": "msmeCategory.keyword", "size": 10 }
    }
  }
}
```

### Companies by industry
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
    "by_industry": {
      "terms": { "field": "industryTagList.keyword", "size": 20 }
    }
  }
}
```

---

## FINANCIAL KPIs (latest statutory accounts)

### Total turnover across all live companies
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
            "total_turnover":  { "sum": { "field": "statutoryAccounts.turnover" } },
            "avg_turnover":    { "avg": { "field": "statutoryAccounts.turnover" } },
            "max_turnover":    { "max": { "field": "statutoryAccounts.turnover" } },
            "total_employees": { "sum": { "field": "statutoryAccounts.numberOfEmployees" } },
            "avg_employees":   { "avg": { "field": "statutoryAccounts.numberOfEmployees" } }
          }
        }
      }
    }
  }
}
```

### Top 10 companies by turnover
```json
{
  "size": 10,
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
                  { "range": { "statutoryAccounts.turnover": { "gt": 0 } } }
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

### Top 10 employers by headcount
```json
{
  "size": 10,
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
                  { "range": { "statutoryAccounts.numberOfEmployees": { "gt": 0 } } }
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
  },
  "sort": [{
    "statutoryAccounts.numberOfEmployees": {
      "order": "desc",
      "nested": {
        "path": "statutoryAccounts",
        "filter": { "term": { "statutoryAccounts.latestYearBoolean": true } }
      }
    }
  }]
}
```

### Companies with turnover above £10M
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
                  { "range": { "statutoryAccounts.turnover": { "gte": 10000000 } } }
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

### Profit & net assets summary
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
            "total_gross_profit":      { "sum": { "field": "statutoryAccounts.grossProfit" } },
            "total_net_assets":        { "sum": { "field": "statutoryAccounts.netAssets" } },
            "total_profit_before_tax": { "sum": { "field": "statutoryAccounts.profitBeforeTax" } },
            "avg_net_worth":           { "avg": { "field": "statutoryAccounts.netWorth" } }
          }
        }
      }
    }
  }
}
```

---

## GROWTH KPIs

> ⚠️ **Use `growth_score.future_Growth_Score` for all growth ranking.**
> `1YearGrowth.turnover` stores absolute £ change (NOT %), so sorting by it favours large
> companies with tiny % growth. The `growth_score.future_Growth_Score` field (0–100) is the
> correct normalised growth indicator.

### Top 50 fastest growing companies (all sizes)
```json
{
  "size": 50,
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "growth_score",
            "query": { "range": { "growth_score.future_Growth_Score": { "gte": 70 } } }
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
    "growth_score.future_Growth_Score": {
      "order": "desc",
      "nested": { "path": "growth_score" }
    }
  }]
}
```

### Top 50 fastest growing companies with 50+ employees (Medium/Large MSME)
```json
{
  "size": 50,
  "query": {
    "bool": {
      "must": [
        {
          "bool": {
            "should": [
              { "match": { "msmeCategory": "Medium" } },
              { "match": { "msmeCategory": "Large" } }
            ],
            "minimum_should_match": 1
          }
        },
        {
          "nested": {
            "path": "growth_score",
            "query": { "range": { "growth_score.future_Growth_Score": { "gte": 70 } } }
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
    "growth_score.future_Growth_Score": {
      "order": "desc",
      "nested": { "path": "growth_score" }
    }
  }]
}
```

### Growth score distribution (band breakdown)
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
    "growth_bands": {
      "nested": { "path": "growth_score" },
      "aggs": {
        "bands": {
          "range": {
            "field": "growth_score.future_Growth_Score",
            "ranges": [
              { "key": "Low (0-25)",     "from": 0,  "to": 25  },
              { "key": "Medium (25-50)", "from": 25, "to": 50  },
              { "key": "Good (50-75)",   "from": 50, "to": 75  },
              { "key": "High (75-90)",   "from": 75, "to": 90  },
              { "key": "Top (90-100)",   "from": 90, "to": 101 }
            ]
          }
        },
        "stats": { "stats": { "field": "growth_score.future_Growth_Score" } }
      }
    }
  }
}
```

### Get growth score for a specific company
```json
{
  "size": 1,
  "query": {
    "bool": {
      "must": [
        { "term": { "companyRegistrationNumber": "09392705" } }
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
  "aggs": {
    "growth": {
      "nested": { "path": "growth_score" },
      "aggs": {
        "score": { "stats": { "field": "growth_score.future_Growth_Score" } }
      }
    }
  }
}
```

### Top 10 by 3-year employee growth (absolute headcount change)
```json
{
  "size": 10,
  "query": {
    "bool": {
      "must": [
        { "range": { "3YearsGrowth.number_of_employees": { "gt": 0 } } }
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
  "sort": [{ "3YearsGrowth.number_of_employees": { "order": "desc" } }]
}
```

### Companies with declining turnover (1-year absolute decline)
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "range": { "1YearGrowth.turnover": { "lt": 0 } } }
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

## RISK KPIs

### Companies with CCJs
```json
{
  "size": 0,
  "track_total_hits": true,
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
  "aggs": {
    "ccj_stats": { "stats": { "field": "CCJCount" } }
  }
}
```

### High stress score companies (score ≥ 70)
```json
{
  "size": 10,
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

### Companies with registered charges
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "range": { "ChargesCount": { "gt": 0 } } }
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
  "aggs": {
    "charges_stats": { "stats": { "field": "ChargesCount" } }
  }
}
```

---

## LOCATION KPIs

### Company count by region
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
    "by_region": {
      "nested": { "path": "RegAddress_Modified" },
      "aggs": {
        "regions": {
          "terms": { "field": "RegAddress_Modified.region.keyword", "size": 20 }
        }
      }
    }
  }
}
```

### Company count by county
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
    "by_county": {
      "nested": { "path": "RegAddress_Modified" },
      "aggs": {
        "counties": {
          "terms": { "field": "RegAddress_Modified.county.keyword", "size": 30 }
        }
      }
    }
  }
}
```

### Filter to a specific county (e.g. Hampshire)
```json
{
  "size": 0,
  "track_total_hits": true,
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
