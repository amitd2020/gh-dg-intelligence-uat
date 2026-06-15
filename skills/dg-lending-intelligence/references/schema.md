# Lending Intelligence — Schema Reference

## Index Details
- **Index name:** `investor_data_enriched_18112025`

> One document per VC / investor firm. Portfolio companies are stored inside
> `shareholder_details[]` (NESTED). Firm contacts are inside `contacts[]` (NESTED).
>
> Use this index to answer:
> - "Who invested in company X?"
> - "What does VC Y own?"
> - "Investors active in fintech / seed stage"
> - "Portfolios by geography / turnover"
>
> ⚠️ Do NOT apply the dormant-exclusion `must_not` block (SIC codes) — that is
> for the main company index only. This index has no `sicCode07` field.

---

## QUICK FIELD LOOKUP

| What you want | Field | Nested? | Notes |
|---|---|---|---|
| VC / investor firm name | `vc_name` | No | text + `.keyword` |
| VC location (free text) | `vc_location` | No | text + `.keyword` |
| Investment stage | `vc_stage` | No | keyword — e.g. `"Seed"`, `"Series A"` |
| VC website | `website` | No | keyword |
| Raw matched investor string | `db_investors_raw` | No | text |
| Record created date | `created_at` | No | DATE |
| Record updated date | `updated_at` | No | DATE |
| Contact name at VC | `contacts.contact_name` | Yes (`contacts`) | text + `.keyword` |
| Contact LinkedIn | `contacts.linkedin_url` | Yes (`contacts`) | keyword |
| Contact Twitter | `contacts.twitter_url` | Yes (`contacts`) | keyword |
| Portfolio company name | `shareholder_details.company_name` | Yes (`shareholder_details`) | text + `.keyword` |
| Portfolio company CRN | `shareholder_details.company_registration_number` | Yes (`shareholder_details`) | text + `.keyword` |
| Portfolio company status | `shareholder_details.company_status` | Yes (`shareholder_details`) | `"live"` / `"dissolved"` |
| Portfolio company industry | `shareholder_details.industry_tag` | Yes (`shareholder_details`) | text + `.keyword` |
| Portfolio company incorporation date | `shareholder_details.company_registration_date` | Yes (`shareholder_details`) | DATE dd/MM/yyyy |
| Share type | `shareholder_details.share_type` | Yes (`shareholder_details`) | keyword — `"ORDINARY"`, `"PREFERENCE"` etc. |
| Share count (number of shares) | `shareholder_details.share_count` | Yes (`shareholder_details`) | LONG |
| International risk score label | `shareholder_details.international_score_description` | Yes (`shareholder_details`) | text + `.keyword` |
| Matched investor name on share record | `shareholder_details.matched_investor_name` | Yes (`shareholder_details`) | keyword |
| Geo point (portfolio company location) | `shareholder_details.pin.company_location` | Yes (`shareholder_details`) | geo_point |
| Portfolio company county | `shareholder_details.reg_address_modified.county` | Yes (`shareholder_details`) | object inside nested |
| Portfolio company region | `shareholder_details.reg_address_modified.region` | Yes (`shareholder_details`) | object inside nested |
| Portfolio company postcode | `shareholder_details.reg_address_modified.postal_code` | Yes (`shareholder_details`) | object inside nested |
| Portfolio company turnover (latest) | `shareholder_details.statutory_accounts.turnover` | Double-nested (`shareholder_details.statutory_accounts`) | DOUBLE; filter `latest_year_boolean: true` |
| Portfolio company employees (latest) | `shareholder_details.statutory_accounts.number_of_employees` | Double-nested | DOUBLE; filter `latest_year_boolean: true` |
| Portfolio company net assets | `shareholder_details.statutory_accounts.net_assets` | Double-nested | DOUBLE; filter `latest_year_boolean: true` |
| SIC industry text (portfolio co) | `shareholder_details.industries.SicText_1` | Double-nested (`shareholder_details.industries`) | text + `.keyword` |
| SIC code (portfolio co) | `shareholder_details.sic_code_07.SicNumber_1` | Double-nested (`shareholder_details.sic_code_07`) | text |

---

## TOP-LEVEL FIELDS (not nested)

| Field | Type | Description | Example |
|---|---|---|---|
| `vc_name` | text + keyword | VC / investor firm name | `"Balderton Capital"` |
| `vc_location` | text + keyword | Free-text location of the VC | `"London, UK"` |
| `vc_stage` | keyword | Investment stage | `"Seed"`, `"Series A"`, `"Series B"`, `"Growth"` |
| `website` | keyword | VC firm website | `"balderton.com"` |
| `db_investors_raw` | text | Raw investor string from data source | |
| `created_at` | date | Record creation timestamp | |
| `updated_at` | date | Last update timestamp | |

---

## contacts[] (NESTED — path: `"contacts"`)

> Use to find a named person at a VC firm, or enumerate all contacts for a firm.

| Field | Type | Description |
|---|---|---|
| `contacts.contact_name` | text + keyword | Person's full name |
| `contacts.linkedin_url` | keyword | LinkedIn profile URL |
| `contacts.twitter_url` | keyword | Twitter / X profile URL |
| `contacts.vc_name` | text + keyword | VC firm name (denormalised) |

---

## shareholder_details[] (NESTED — path: `"shareholder_details"`)

> One element per portfolio company. All fields inside require a `nested` query wrapper.

### Direct fields inside shareholder_details

| Field | Type | Description | Example |
|---|---|---|---|
| `shareholder_details.company_name` | text + keyword | Portfolio company name | `"Monzo Bank Ltd"` |
| `shareholder_details.company_registration_number` | text + keyword | UK Companies House CRN | `"09446231"` |
| `shareholder_details.company_registration_date` | date (dd/MM/yyyy) | Incorporation date | `"05/01/2015"` |
| `shareholder_details.company_status` | text + keyword | Company status | `"live"`, `"dissolved"` |
| `shareholder_details.industry_tag` | text + keyword | Industry of portfolio company | `"Financial Technology"` |
| `shareholder_details.share_type` | keyword | Share class | `"ORDINARY"`, `"PREFERENCE"`, `"DEFERRED"` |
| `shareholder_details.share_count` | long | Number of shares held by this VC | `10000000` |
| `shareholder_details.matched_investor_name` | keyword | Investor name on the share register | |
| `shareholder_details.international_score_description` | text + keyword | Risk score label | `"Low Risk"`, `"Very Low Risk"` |
| `shareholder_details.pnr` | keyword | Portfolio reference number | |
| `shareholder_details.ssur` | text + keyword | Source reference | |
| `shareholder_details.pin.company_location` | geo_point | Geo location of portfolio company | Use for `geo_distance` queries |

### reg_address_modified (OBJECT inside shareholder_details — NOT an extra nested wrapper)

> Query these fields inside the `shareholder_details` nested block — **no additional `nested` wrapper needed**.

| Field | Description |
|---|---|
| `shareholder_details.reg_address_modified.address_line1` | First address line |
| `shareholder_details.reg_address_modified.postal_code` | Postcode |
| `shareholder_details.reg_address_modified.postcode_area` | Postcode area (e.g. `"SO"`) |
| `shareholder_details.reg_address_modified.postcode_district` | Postcode district |
| `shareholder_details.reg_address_modified.county` | County (e.g. `"hampshire"`) |
| `shareholder_details.reg_address_modified.region` | Broad UK region (e.g. `"london"`, `"south east"`) |
| `shareholder_details.reg_address_modified.district` | District |
| `shareholder_details.reg_address_modified.country` | Country |
| `shareholder_details.reg_address_modified.local_authority_name` | Local authority |

---

## industries[] (DOUBLE-NESTED — path: `"shareholder_details.industries"`)

> Requires two nested wrappers: outer `shareholder_details`, inner `shareholder_details.industries`.

| Field | Description |
|---|---|
| `shareholder_details.industries.SicIndustry_1` .. `SicIndustry_12` | Industry text labels |
| `shareholder_details.industries.SicText_1` .. `SicText_12` | SIC description text |

---

## sic_code_07[] (DOUBLE-NESTED — path: `"shareholder_details.sic_code_07"`)

| Field | Description |
|---|---|
| `shareholder_details.sic_code_07.SicNumber_1` .. `SicNumber_12` | SIC code (text) |
| `shareholder_details.sic_code_07.SicText_1` .. `SicText_12` | SIC description |

---

## statutory_accounts[] (DOUBLE-NESTED — path: `"shareholder_details.statutory_accounts"`)

> Always filter `latest_year_boolean: true` for current-year financials.

| Field | Type | Description |
|---|---|---|
| `shareholder_details.statutory_accounts.latest_year_boolean` | boolean | `true` = most recent year — **always filter true** |
| `shareholder_details.statutory_accounts.turnover` | double | Annual turnover (£) |
| `shareholder_details.statutory_accounts.gross_profit` | double | Gross profit (£) |
| `shareholder_details.statutory_accounts.net_assets` | double | Net assets (£) |
| `shareholder_details.statutory_accounts.net_worth` | double | Net worth (£) |
| `shareholder_details.statutory_accounts.number_of_employees` | double | Headcount |
| `shareholder_details.statutory_accounts.EBITDA` | double | EBITDA (£) |
| `shareholder_details.statutory_accounts.estimated_turnover` | double | ML-estimated turnover when accounts absent |
| `shareholder_details.statutory_accounts.turnover_check` | boolean | Accounts turnover verification flag |
| `shareholder_details.statutory_accounts.year_start_date` | date (dd/MM/yyyy) | Accounting year start |
| `shareholder_details.statutory_accounts.year_end_date` | date (dd/MM/yyyy) | Accounting year end |
| `shareholder_details.statutory_accounts.number_of_months` | text | Accounting period months |

---

## NESTING RULES — CRITICAL

| Field group | Nesting level | Query approach |
|---|---|---|
| `vc_name`, `vc_stage`, `website`, `vc_location` | Top-level | Direct `term` / `match` — no wrapper |
| `contacts.*` | Nested | `"nested": { "path": "contacts", "query": { ... } }` |
| `shareholder_details.*` (direct fields) | Nested | `"nested": { "path": "shareholder_details", "query": { ... } }` |
| `shareholder_details.reg_address_modified.*` | Object inside nested | Query **inside** `shareholder_details` nested block — **no extra wrapper** |
| `shareholder_details.pin.company_location` | Nested (geo_point) | Inside `shareholder_details` nested block — use `geo_distance` |
| `shareholder_details.industries.*` | Double-nested | Outer: `shareholder_details`, Inner: `shareholder_details.industries` |
| `shareholder_details.sic_code_07.*` | Double-nested | Outer: `shareholder_details`, Inner: `shareholder_details.sic_code_07` |
| `shareholder_details.statutory_accounts.*` | Double-nested | Outer: `shareholder_details`, Inner: `shareholder_details.statutory_accounts` |

---

## QUERY PATTERNS

### Find a VC firm by name

```json
{ "query": { "match": { "vc_name": "balderton" } } }
```

### Investors at a specific stage

```json
{ "query": { "term": { "vc_stage": "Seed" } } }
```

### Which VCs hold shares in a given UK company (by CRN)

```json
{
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": { "term": { "shareholder_details.company_registration_number.keyword": "09446231" } }
    }
  }
}
```

### Which VCs invested in a company by name

```json
{
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": { "match": { "shareholder_details.company_name": "monzo" } }
    }
  }
}
```

### Investors holding ORDINARY shares with > 100,000 share count in a live company

```json
{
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
  }
}
```

### Investors active in a UK county

```json
{
  "query": {
    "nested": {
      "path": "shareholder_details",
      "query": { "match": { "shareholder_details.reg_address_modified.county": "hampshire" } }
    }
  }
}
```

### Geo-distance — VCs with portfolio companies within 25 km of a point

```json
{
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
  }
}
```

### Portfolio companies in a SIC industry (double-nested)

```json
{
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
  }
}
```

### Investors whose portfolio includes a company with turnover ≥ £10M (latest year)

```json
{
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
  }
}
```

### Aggregation — top investors by portfolio size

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

### Aggregation — most-invested industries across all VCs

```json
{
  "size": 0,
  "aggs": {
    "sh": {
      "nested": { "path": "shareholder_details" },
      "aggs": {
        "by_ind": {
          "terms": { "field": "shareholder_details.industry_tag.keyword", "size": 30 }
        }
      }
    }
  }
}
```

### Find a contact at a VC firm

```json
{
  "query": {
    "nested": {
      "path": "contacts",
      "query": { "match": { "contacts.contact_name": "amit kumar" } },
      "inner_hits": {}
    }
  }
}
```

---

## IMPORTANT NOTES

- ⚠️ **No dormant/dissolved exclusion block needed** — this index has no `sicCode07` field. Only exclude dissolved companies via `shareholder_details.company_status.keyword` filter if required.
- ⚠️ **`reg_address_modified` is an OBJECT inside `shareholder_details`** — query it with plain dot notation inside the `shareholder_details` nested block, not with an extra `nested` wrapper.
- ⚠️ **`statutory_accounts` and `industries` ARE double-nested** — they need two `nested` wrappers.
- ✅ Always use `track_total_hits: true` for count queries.
- ✅ Always pass `session_token` to every tool call.
