# Government Procurement — Query Patterns Reference

All patterns use confirmed field names from `schema.md`. Copy and adapt as needed.

> ⚠️ There is NO dormant company exclusion for this index.
> ⚠️ Do NOT add SIC code filters — this is the `contract_finder_06012025` procurement index.

---

## BASIC CONTRACT SEARCH PATTERNS

### Full-text search by title / description
```json
{
  "query": {
    "multi_match": {
      "query": "software development",
      "fields": ["title^3", "description^2", "buyer_name"],
      "fuzziness": "AUTO"
    }
  },
  "sort": [{ "published_date": { "order": "desc" } }]
}
```

### Filter by buyer name
```json
{
  "query": {
    "bool": {
      "must": [
        { "match": { "buyer_name": "NHS England" } }
      ]
    }
  },
  "sort": [{ "awarded_value": { "order": "desc" } }]
}
```

### Filter by status
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "status.keyword": "active" } }
      ]
    }
  }
}
```
> Status values: `"active"`, `"closed"`, `"cancelled"`

### Filter by notice type
```json
{
  "query": {
    "bool": {
      "filter": [
        { "match": { "notice_type": "Contract Award Notice" } }
      ]
    }
  }
}
```
> Common notice types: `"Contract Award Notice"`, `"Contract Notice"`, `"Prior Information Notice"`

---

## VALUE PATTERNS

### Contracts above a value threshold
```json
{
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "filter": [
        { "range": { "awarded_value": { "gte": 1000000 } } }
      ]
    }
  },
  "sort": [{ "awarded_value": { "order": "desc" } }]
}
```

### Contracts within a value range
```json
{
  "query": {
    "bool": {
      "filter": [
        { "range": { "awarded_value": { "gte": 100000, "lte": 500000 } } }
      ]
    }
  },
  "sort": [{ "awarded_value": { "order": "desc" } }]
}
```

### Total contract spend by buyer (aggregation)
```json
{
  "size": 0,
  "track_total_hits": true,
  "aggs": {
    "by_buyer": {
      "terms": {
        "field": "buyer_name.keyword",
        "size": 20,
        "order": { "total_spend": "desc" }
      },
      "aggs": {
        "total_spend": { "sum": { "field": "awarded_value" } },
        "avg_spend":   { "avg": { "field": "awarded_value" } }
      }
    }
  }
}
```

### Contract value statistics
```json
{
  "size": 0,
  "aggs": {
    "value_stats": { "stats": { "field": "awarded_value" } }
  }
}
```

---

## LOCATION PATTERNS

### Filter by region
```json
{
  "query": {
    "bool": {
      "filter": [
        { "match": { "region": "South East" } }
      ]
    }
  }
}
```

### Filter by county
```json
{
  "query": {
    "bool": {
      "filter": [
        { "match": { "county": "Hampshire" } }
      ]
    }
  }
}
```

### Contracts by region (aggregation)
```json
{
  "size": 0,
  "aggs": {
    "by_region": {
      "terms": {
        "field": "region.keyword",
        "size": 20
      },
      "aggs": {
        "total_spend": { "sum": { "field": "awarded_value" } }
      }
    }
  }
}
```

---

## DATE PATTERNS

> ⚠️ All dates are `dd/MM/yyyy` strings — always specify `"format": "dd/MM/yyyy"` in range queries.

### Contracts published in a date range
```json
{
  "query": {
    "bool": {
      "filter": [
        {
          "range": {
            "published_date": {
              "gte": "01/01/2024",
              "lte": "31/12/2024",
              "format": "dd/MM/yyyy"
            }
          }
        }
      ]
    }
  },
  "sort": [{ "published_date": { "order": "desc" } }]
}
```

### Contracts awarded in the last year
```json
{
  "query": {
    "bool": {
      "filter": [
        {
          "range": {
            "awarded_date": {
              "gte": "01/01/2024",
              "format": "dd/MM/yyyy"
            }
          }
        }
      ]
    }
  },
  "sort": [{ "awarded_date": { "order": "desc" } }]
}
```

### Active contracts still open (sort by closing date)
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "status.keyword": "active" } },
        { "range": { "noOfDaysLeft": { "gt": 0 } } }
      ]
    }
  },
  "sort": [{ "noOfDaysLeft": { "order": "asc" } }]
}
```

### Contracts closing in the next 30 days
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "status.keyword": "active" } },
        { "range": { "noOfDaysLeft": { "gte": 1, "lte": 30 } } }
      ]
    }
  },
  "sort": [{ "noOfDaysLeft": { "order": "asc" } }]
}
```

---

## SME / ELIGIBILITY PATTERNS

### Contracts suitable for SMEs
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "isSuitableforSME": true } }
      ]
    }
  },
  "sort": [{ "published_date": { "order": "desc" } }]
}
```

### Active contracts suitable for SMEs in a region
```json
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "isSuitableforSME": true } },
        { "term": { "status.keyword": "active" } },
        { "match": { "region": "South East" } }
      ]
    }
  },
  "sort": [{ "closing_date": { "order": "asc" } }]
}
```

---

## CPV CODE PATTERNS

> ⚠️ `cpv_codes` is **nested** — always use `path: "cpv_codes"`.

### Filter by exact CPV code
```json
{
  "query": {
    "bool": {
      "filter": [
        {
          "nested": {
            "path": "cpv_codes",
            "query": { "term": { "cpv_codes.code": "72000000" } }
          }
        }
      ]
    }
  }
}
```

### Filter by CPV code prefix (division)
```json
{
  "query": {
    "bool": {
      "filter": [
        {
          "nested": {
            "path": "cpv_codes",
            "query": { "prefix": { "cpv_codes.code": "72" } }
          }
        }
      ]
    }
  }
}
```
> Replace `"72"` with any 2-digit division prefix (e.g. `"85"` for health, `"45"` for construction).

### Contracts by CPV category (aggregation)
```json
{
  "size": 0,
  "aggs": {
    "cpv_breakdown": {
      "nested": { "path": "cpv_codes" },
      "aggs": {
        "by_code": {
          "terms": {
            "field": "cpv_codes.code",
            "size": 20
          }
        }
      }
    }
  }
}
```

### Search contracts by CPV description keyword
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "cpv_codes",
            "query": { "match": { "cpv_codes.desc": "software development" } }
          }
        }
      ]
    }
  }
}
```

---

## SUPPLIER PATTERNS

> ⚠️ `suppliers` is **nested** — always use `path: "suppliers"`.

### Find contracts awarded to a specific supplier
```json
{
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "suppliers",
            "query": { "match": { "suppliers.name": "Acme Technologies Ltd" } }
          }
        }
      ]
    }
  },
  "sort": [{ "awarded_date": { "order": "desc" } }]
}
```

### Find contracts with SME suppliers
```json
{
  "query": {
    "bool": {
      "filter": [
        {
          "nested": {
            "path": "suppliers",
            "query": { "term": { "suppliers.is_sme": "Yes" } }
          }
        }
      ]
    }
  }
}
```

### Look up a supplier by Companies House number (for cross-referencing)
```json
{
  "query": {
    "bool": {
      "filter": [
        {
          "nested": {
            "path": "suppliers",
            "query": { "term": { "suppliers.company_number": "12345678" } }
          }
        }
      ]
    }
  }
}
```

### Top suppliers by number of contracts won (aggregation)
```json
{
  "size": 0,
  "query": {
    "bool": {
      "filter": [
        { "term": { "status.keyword": "closed" } }
      ]
    }
  },
  "aggs": {
    "suppliers_agg": {
      "nested": { "path": "suppliers" },
      "aggs": {
        "top_suppliers": {
          "terms": {
            "field": "suppliers.name.keyword",
            "size": 20
          }
        }
      }
    }
  }
}
```

### Fetch supplier details including company_number (for cross-referencing)
```json
{
  "size": 5,
  "query": {
    "bool": {
      "filter": [
        { "match": { "buyer_name": "NHS England" } },
        { "term": { "status.keyword": "closed" } }
      ]
    }
  },
  "_source": [
    "title", "notice_identifier", "awarded_value", "awarded_date",
    "suppliers.name", "suppliers.company_number", "suppliers.is_sme"
  ]
}
```

---

## COMPLEX COMBINED PATTERNS

### IT contracts in London, awarded over £500k
```json
{
  "size": 10,
  "query": {
    "bool": {
      "must": [
        { "match": { "title": "IT" } }
      ],
      "filter": [
        { "match": { "region": "London" } },
        { "range": { "awarded_value": { "gte": 500000 } } }
      ]
    }
  },
  "sort": [{ "awarded_value": { "order": "desc" } }]
}
```

### Active SME-suitable contracts in health sector (CPV 85)
```json
{
  "size": 10,
  "query": {
    "bool": {
      "filter": [
        { "term": { "status.keyword": "active" } },
        { "term": { "isSuitableforSME": true } },
        {
          "nested": {
            "path": "cpv_codes",
            "query": { "prefix": { "cpv_codes.code": "85" } }
          }
        }
      ]
    }
  },
  "sort": [{ "noOfDaysLeft": { "order": "asc" } }]
}
```

### Contracts won by a named buyer with total spend
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "filter": [
        { "match": { "buyer_name": "Department for Transport" } },
        { "term": { "status.keyword": "closed" } }
      ]
    }
  },
  "aggs": {
    "total_spend": { "sum": { "field": "awarded_value" } },
    "avg_contract": { "avg": { "field": "awarded_value" } },
    "by_year": {
      "date_histogram": {
        "field": "awarded_date",
        "calendar_interval": "year",
        "format": "dd/MM/yyyy"
      }
    }
  }
}
```

### Multiple CPV codes (OR logic)
```json
{
  "query": {
    "bool": {
      "should": [
        {
          "nested": {
            "path": "cpv_codes",
            "query": { "prefix": { "cpv_codes.code": "72" } }
          }
        },
        {
          "nested": {
            "path": "cpv_codes",
            "query": { "prefix": { "cpv_codes.code": "48" } }
          }
        }
      ],
      "minimum_should_match": 1
    }
  }
}
```

---

## EXTRACT SUPPLIER REG NUMBERS FOR CROSS-PLUGIN ENRICHMENT

### Find a contract and extract supplier reg numbers
```json
{
  "size": 1,
  "query": {
    "bool": {
      "must": [
        { "match": { "title": "Cloud Platform Services" } }
      ]
    }
  },
  "_source": [
    "title", "awarded_value", "awarded_date",
    "suppliers.name", "suppliers.company_number"
  ]
}
```

> ℹ️ The `company_number` extracted above is the join key for cross-dataset enrichment. On dg-intelligence-uat, all tools are available on the same `/sse` endpoint — use `search_companies` / `execute_query` with the supplier's reg number directly.

---

## COUNT PATTERN (always use track_total_hits)
```json
{
  "size": 0,
  "track_total_hits": true,
  "query": {
    "bool": {
      "filter": [
        ...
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
  "query": { ... },
  "sort": [{ "published_date": { "order": "desc" } }]
}
```
> Increment `from` by `size` for each subsequent page (e.g. page 2 = `"from": 10`).

---

## Supplier risk profile — cross-dataset enrichment (all on this endpoint)

On dg-intelligence-uat, all tools are on the same `/sse` endpoint. No plugin switching needed. The reg number flows through:

| Step | What | Tool to use |
|---|---|---|
| 1 | Find the contract & extract `suppliers[].company_number` | `execute_procurement_query` |
| 2 | Company financials, CCJs, stress score | `execute_query` on `maincompanyindex_28122023` with `companyRegistrationNumber` filter |
| 3 | Group rollup of contracts won by every subsidiary | (a) `search_group_structure` to collect subsidiary CRNs; (b) `execute_procurement_query` with `terms` on `suppliers.company_number` |
