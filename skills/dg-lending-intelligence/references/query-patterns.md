# Lending Intelligence — Query Patterns Reference

Index: `investor_data_enriched_18112025`

All patterns use confirmed field names from `schema.md`. Copy and adapt as needed.

> ⚠️ Do NOT apply `must_not` dormant/SIC exclusions — those are for the main company index only.
> ⚠️ `reg_address_modified` is an OBJECT inside `shareholder_details` — no extra nested wrapper needed.
> ⚠️ `statutory_accounts` and `industries` ARE double-nested — two wrappers required.

---

## 1. Find a VC firm by name (fuzzy)

```json
{
  "size": 10,
  "track_total_hits": true,
  "query": { "match": { "vc_name": "balderton" } },
  "_source": ["vc_name", "vc_stage", "vc_location", "website"]
}
```

---

## 2. Find all VCs at a specific investment stage

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": { "term": { "vc_stage": "Seed" } },
  "_source": ["vc_name", "vc_stage", "vc_location", "website"]
}
```

---

## 3. Which VCs hold shares in a specific company (by CRN)

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": {
        "term": { "shareholder_details.company_registration_number.keyword": "09446231" }
      },
      "inner_hits": { "size": 1, "_source": ["shareholder_details.share_type", "shareholder_details.share_count"] }
    }
  },
  "_source": ["vc_name", "vc_stage", "website"]
}
```

---

## 4. Which VCs invested in a company by name

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": { "match": { "shareholder_details.company_name": "monzo" } },
      "inner_hits": { "size": 3 }
    }
  },
  "_source": ["vc_name", "vc_stage"]
}
```

---

## 5. VCs holding ORDINARY shares with > 100,000 share count in live companies

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": {
        "bool": {
          "filter": [
            { "term": { "shareholder_details.share_type": "ORDINARY" } },
            { "range": { "shareholder_details.share_count": { "gte": 100000 } } },
            { "term": { "shareholder_details.company_status.keyword": "live" } }
          ]
        }
      }
    }
  },
  "_source": ["vc_name", "vc_stage"]
}
```

---

## 6. Investors with portfolio companies in a county

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": {
        "term": { "shareholder_details.reg_address_modified.county": "hampshire" }
      }
    }
  },
  "_source": ["vc_name", "vc_stage", "vc_location"]
}
```

---

## 7. Geo-distance — VCs with portfolio companies within 25 km of London centre

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": {
        "geo_distance": {
          "distance": "25km",
          "shareholder_details.pin.company_location": { "lat": 51.5074, "lon": -0.1278 }
        }
      }
    }
  },
  "_source": ["vc_name", "vc_stage"]
}
```

---

## 8. Portfolio companies in a SIC industry (double-nested)

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": {
        "nested": {
          "path": "shareholder_details.industries",
          "query": { "match": { "shareholder_details.industries.SicText_1": "software" } }
        }
      }
    }
  },
  "_source": ["vc_name", "vc_stage"]
}
```

---

## 9. Investors with portfolio companies with turnover ≥ £10M (latest year)

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": {
        "nested": {
          "path": "shareholder_details.statutory_accounts",
          "query": {
            "bool": {
              "filter": [
                { "term": { "shareholder_details.statutory_accounts.latest_year_boolean": true } },
                { "range": { "shareholder_details.statutory_accounts.turnover": { "gte": 10000000 } } }
              ]
            }
          }
        }
      }
    }
  },
  "_source": ["vc_name", "vc_stage"]
}
```

---

## 10. Aggregation — top investors by portfolio size

```json
{
  "size": 0,
  "aggs": {
    "by_vc": {
      "terms": { "field": "vc_name.keyword", "size": 50 },
      "aggs": {
        "portfolio_size": {
          "nested": { "path": "shareholder_details" },
          "aggs": {
            "unique_cos": {
              "cardinality": { "field": "shareholder_details.company_registration_number.keyword" }
            }
          }
        }
      }
    }
  }
}
```

---

## 11. Aggregation — most-invested industries across all VCs

```json
{
  "size": 0,
  "aggs": {
    "sh": {
      "nested": { "path": "shareholder_details" },
      "aggs": {
        "by_ind": { "terms": { "field": "shareholder_details.industry_tag.keyword", "size": 30 } }
      }
    }
  }
}
```

---

## 12. Aggregation — investment stages distribution

```json
{
  "size": 0,
  "aggs": {
    "by_stage": { "terms": { "field": "vc_stage", "size": 20 } }
  }
}
```

---

## 13. Find a contact (person) at a VC firm

```json
{
  "size": 10,
  "query": {
    "nested": {
      "path": "contacts",
      "query": { "match": { "contacts.contact_name": "amit kumar" } },
      "inner_hits": {}
    }
  },
  "_source": ["vc_name", "vc_stage", "website"]
}
```

---

## 14. Combined — Seed-stage VCs with fintech portfolio companies in London

```json
{
  "size": 20,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        { "term": { "vc_stage": "Seed" } },
        {
          "nested": {
            "path": "shareholder_details",
            "query": {
              "bool": {
                "must": [
                  { "match": { "shareholder_details.industry_tag": "fintech" } },
                  { "term": { "shareholder_details.reg_address_modified.region": "london" } },
                  { "term": { "shareholder_details.company_status.keyword": "live" } }
                ]
              }
            }
          }
        }
      ]
    }
  },
  "_source": ["vc_name", "vc_stage", "vc_location", "website"]
}
```
