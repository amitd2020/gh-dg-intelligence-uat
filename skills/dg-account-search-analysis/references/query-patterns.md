# Accounts Search Index — Query Patterns Reference

All patterns target index `accountsdatasearch_14112025`.
All field names confirmed against `schema.md`. Copy and adapt as needed.

---

## FULL-TEXT SEARCH PATTERNS

### Simple keyword search in accounts content
Finds documents where the accounts text mentions a keyword.
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match": { "attachment.content": "going concern" } }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number", "company_status",
    "accounts_filing_date", "file_name", "attachment.title"
  ]
}
```

### Exact phrase search in accounts content
Use `match_phrase` when exact wording is required (e.g. "going concern", "material uncertainty").
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "material uncertainty related to going concern" } }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

### Search requiring ALL keywords to be present
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "match": {
            "attachment.content": {
              "query": "pension deficit deficit reduction",
              "operator": "and"
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "attachment.title"
  ]
}
```

### Search across content AND title AND company name
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "multi_match": {
            "query": "artificial intelligence software",
            "fields": [
              "attachment.content",
              "attachment.title",
              "company_name"
            ]
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

### Search with highlights (shows WHERE the term appears in the document)
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "match_phrase": { "attachment.content": "going concern" }
  },
  "highlight": {
    "fields": {
      "attachment.content": {
        "number_of_fragments": 3,
        "fragment_size": 200
      }
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "attachment.title"
  ]
}
```
> ℹ️ The `highlight` block returns the sentences around the matching term.
> Present these as excerpts to the user — they show the context of the mention.

---

## COMBINED TEXT + FILTER PATTERNS

### Full-text search + active companies only
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "going concern" } }
      ],
      "filter": [
        { "term": { "company_status.keyword": "live" } }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "company_status", "accounts_filing_date"
  ]
}
```

### Full-text search + location filter (county)
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "pension liability" } }
      ],
      "filter": [
        {
          "nested": {
            "path": "reg_address_modified",
            "query": {
              "term": { "reg_address_modified.county.keyword": "hampshire" }
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

### Full-text search + region filter
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match": { "attachment.content": "sustainability climate risk" } }
      ],
      "filter": [
        {
          "nested": {
            "path": "reg_address_modified",
            "query": {
              "term": { "reg_address_modified.region.keyword": "london" }
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "industry_tag", "accounts_filing_date"
  ]
}
```

### Full-text search + industry SIC filter
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "research and development" } }
      ],
      "filter": [
        {
          "nested": {
            "path": "industries",
            "query": {
              "match": { "industries.sic_text_1": "software" }
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "industry_tag", "accounts_filing_date"
  ]
}
```

### Full-text search + growth classification filter
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "acquisition strategy" } }
      ],
      "filter": [
        {
          "nested": {
            "path": "growth_score",
            "query": {
              "term": { "growth_score.growth_classification.keyword": "growth" }
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

---

## FINANCIAL FILTER PATTERNS

### Companies with turnover above threshold (latest year)
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "statutory_accounts",
            "query": {
              "bool": {
                "must": [
                  { "term":  { "statutory_accounts.latest_year_boolean": true } },
                  { "range": { "statutory_accounts.turnover": { "gte": 5000000 } } }
                ]
              }
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

### Full-text search + financial threshold combined
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "going concern" } },
        {
          "nested": {
            "path": "statutory_accounts",
            "query": {
              "bool": {
                "must": [
                  { "term":  { "statutory_accounts.latest_year_boolean": true } },
                  { "range": { "statutory_accounts.turnover": { "gte": 1000000, "lte": 10000000 } } }
                ]
              }
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

### Sort by turnover descending (latest year)
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "dividend" } },
        {
          "nested": {
            "path": "statutory_accounts",
            "query": { "term": { "statutory_accounts.latest_year_boolean": true } }
          }
        }
      ]
    }
  },
  "sort": [
    {
      "statutory_accounts.turnover": {
        "order": "desc",
        "nested": {
          "path": "statutory_accounts",
          "filter": { "term": { "statutory_accounts.latest_year_boolean": true } }
        }
      }
    }
  ],
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

---

## DATE FILTER PATTERNS

### Filter by accounts filing date range
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "Brexit" } }
      ],
      "filter": [
        {
          "range": {
            "accounts_filing_date": {
              "gte": "01/01/2020",
              "lte": "31/12/2020",
              "format": "dd/MM/yyyy"
            }
          }
        }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "industry_tag"
  ]
}
```

---

## COMPANY LOOKUP PATTERNS

### Find accounts for a specific company by name
```json
{
  "size": 5,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match": { "company_name": "acme technologies" } }
      ]
    }
  },
  "_source": [
    "company_name", "company_registration_number",
    "company_status", "accounts_filing_date",
    "file_name", "attachment.title"
  ]
}
```

### Exact company registration number lookup
```json
{
  "size": 5,
  "track_total_hits": true,
  "query": {
    "term": { "company_registration_number.keyword": "09392705" }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "attachment.title", "attachment.content_length"
  ]
}
```

### Find accounts by document file name
```json
{
  "size": 5,
  "query": {
    "term": { "file_name": "annual_report_2023.pdf" }
  },
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "attachment.title"
  ]
}
```

---

## AGGREGATION PATTERNS

### Count of accounts mentioning a keyword, broken down by industry
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "going concern" } }
      ]
    }
  },
  "aggs": {
    "by_industry": {
      "terms": {
        "field": "industry_tag.keyword",
        "size": 20
      }
    }
  }
}
```

### Count of going concern mentions by region
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "match_phrase": { "attachment.content": "going concern" }
  },
  "aggs": {
    "by_region": {
      "nested": { "path": "reg_address_modified" },
      "aggs": {
        "region_breakdown": {
          "terms": {
            "field": "reg_address_modified.region.keyword",
            "size": 20
          }
        }
      }
    }
  }
}
```

### Filing volume by year
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "match_phrase": { "attachment.content": "pension" }
  },
  "aggs": {
    "by_filing_year": {
      "date_histogram": {
        "field": "accounts_filing_date",
        "calendar_interval": "year",
        "format": "yyyy"
      }
    }
  }
}
```

### Growth classification breakdown for companies mentioning a keyword
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "match_phrase": { "attachment.content": "acquisition" }
  },
  "aggs": {
    "growth_stage": {
      "nested": { "path": "growth_score" },
      "aggs": {
        "classification": {
          "terms": {
            "field": "growth_score.growth_classification.keyword",
            "size": 10
          }
        }
      }
    }
  }
}
```

---

## COUNT PATTERN (always use track_total_hits)
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "YOUR SEARCH TERM" } }
      ],
      "filter": [
        { "term": { "company_status.keyword": "live" } }
      ]
    }
  }
}
```
> Replace `"YOUR SEARCH TERM"` with the user's phrase. Add nested filters as needed.

---

## PAGINATION PATTERN
```json
{
  "from": 0,
  "size": 10,
  "track_total_hits": true,
  "query": {
    "match_phrase": { "attachment.content": "going concern" }
  },
  "sort": [
    { "accounts_filing_date": { "order": "desc" } }
  ],
  "_source": [
    "company_name", "company_registration_number",
    "accounts_filing_date", "attachment.title"
  ]
}
```
> Increment `from` by `size` for subsequent pages (e.g. page 2 = `"from": 10`).

---

## DOCUMENT LENGTH FILTER
Find documents with substantial content (avoid stubs or empty extractions):
```json
{
  "query": {
    "bool": {
      "must": [
        { "match_phrase": { "attachment.content": "directors report" } }
      ],
      "filter": [
        { "range": { "attachment.content_length": { "gte": 5000 } } }
      ]
    }
  }
}
```

---

## USEFUL _source FIELD SETS

**Minimal — for count/listing:**
```json
"_source": ["company_name", "company_registration_number", "accounts_filing_date"]
```

**Standard — for most results:**
```json
"_source": [
  "company_name", "company_registration_number", "company_status",
  "accounts_filing_date", "file_name", "industry_tag",
  "attachment.title", "attachment.content_type", "attachment.content_length"
]
```

**Full — for detailed company view:**
```json
"_source": [
  "company_name", "company_registration_number", "company_status",
  "company_registration_date", "accounts_filing_date", "file_name",
  "industry_tag", "international_score_description",
  "attachment.title", "attachment.author", "attachment.content_type",
  "attachment.content_length", "attachment.language"
]
```

---

## Search beyond this plugin — hand-off guidance

On dg-intelligence-uat, all tools are available on the same `/sse` endpoint. No plugin switching needed. For cross-dataset queries:

| Want… | Tool (same endpoint) |
|---|---|
| Company financials, directors, PSC | `search_companies` / `execute_query` |
| CCJ sweep | `execute_query` (`CCJCount` field on main index) |
| Property by street + locality | `search_land_registry` / `search_corporate_land` |
| Domain / global firmographics | `search_global_revenue_companies` / `execute_global_revenue_query` |
| Contract Finder title / supplier | `search_contracts` / `execute_procurement_query` |
| VC / investor data | `search_investor` / `execute_investor_query` |

> ℹ️ **dg-intelligence-uat**: All tools are callable on this `/sse` endpoint — call them directly with the same `session_token`.
