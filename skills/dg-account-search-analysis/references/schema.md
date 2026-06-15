# Accounts Search Index — Schema Reference

## Index Details
- **Index name:** `accountsdatasearch_14112025`
- **Purpose:** Full-text search across UK company accounts documents with structured financial data

> ⚠️ All field names in this index use **snake_case** (e.g. `company_name`, `reg_address_modified`,
> `statutory_accounts`). Do NOT use camelCase field names from the main company index.

---

## QUICK FIELD LOOKUP

| What you want | Field | Nested? | Notes |
|---|---|---|---|
| Full accounts text content | `attachment.content` | No (object) | PRIMARY text search field |
| Document title | `attachment.title` | No | Text field |
| Document author | `attachment.author` | No | Text + keyword |
| Content type | `attachment.content_type` | No | Keyword (e.g. `"application/pdf"`) |
| Document language | `attachment.language` | No | Keyword (e.g. `"en"`) |
| Document description | `attachment.description` | No | Text + keyword |
| Content length (chars) | `attachment.content_length` | No | Long integer |
| File name | `file_name` | No | Keyword only — exact match |
| Filing date | `accounts_filing_date` | No | Date `dd/MM/yyyy` |
| Accounts date | `accounts_date` | No | Text + keyword |
| File date | `file_date` | No | Date `dd/MM/yyyy` |
| Company name | `company_name` | No | Text + keyword |
| Reg number | `company_registration_number` | No | Text + keyword |
| Company status | `company_status` | No | Text + keyword |
| Registration date | `company_registration_date` | No | Date `dd/MM/yyyy` |
| Industry tag | `industry_tag` | No | Text + keyword |
| International score | `international_score_description` | No | Text + keyword |
| Record created | `created_at` | No | ISO date |
| Record updated | `updated_at` | No | ISO date |
| Turnover (filed) | `statutory_accounts.turnover` | Yes | `latest_year_boolean: true` |
| EBITDA | `statutory_accounts.EBITDA` | Yes | `latest_year_boolean: true` |
| Gross profit | `statutory_accounts.gross_profit` | Yes | `latest_year_boolean: true` |
| Net assets | `statutory_accounts.net_assets` | Yes | `latest_year_boolean: true` |
| Net worth | `statutory_accounts.net_worth` | Yes | `latest_year_boolean: true` |
| Employees | `statutory_accounts.number_of_employees` | Yes | `latest_year_boolean: true` |
| Est. turnover | `statutory_accounts.estimated_turnover` | Yes | `latest_year_boolean: true` |
| Year end date | `statutory_accounts.year_end_date` | Yes | Date `dd/MM/yyyy` |
| Year start date | `statutory_accounts.year_start_date` | Yes | Date `dd/MM/yyyy` |
| ML est. turnover | `estimated_turnover_ml.est_turnover` | Yes | `latest_year_boolean: true` |
| Growth classification | `growth_score.growth_classification` | Yes | Keyword label |
| Financial performance | `growth_score.financial_performance` | Yes | Keyword label |
| SIC industry (primary) | `industries.sic_industry_1` | Yes | |
| SIC text (primary) | `industries.sic_text_1` | Yes | |
| SIC number (07, primary) | `sic_code_07.sic_number_1` | Yes | |
| Region | `reg_address_modified.region` | Yes | |
| County | `reg_address_modified.county` | Yes | |
| Postcode | `reg_address_modified.postal_code` | Yes | |
| District | `reg_address_modified.district` | Yes | |
| Geo location | `pin.company_location` | No | geo_point |

---

## ATTACHMENT FIELDS (document object — NOT nested)

The `attachment` object is populated by the Elasticsearch ingest attachment pipeline.
It holds the extracted content of the accounts document file.

| Field | Type | Description |
|---|---|---|
| `attachment.content` | text | **Full extracted text of the document** — search this for any topic, keyword, or phrase |
| `attachment.title` | text | Document title (extracted from PDF metadata) |
| `attachment.author` | text + keyword | Document author |
| `attachment.description` | text + keyword | Document description |
| `attachment.content_type` | keyword | MIME type e.g. `"application/pdf"`, `"application/xhtml+xml"` |
| `attachment.language` | keyword | Detected language e.g. `"en"` |
| `attachment.content_length` | long | Character count of extracted content |

> ✅ All `attachment.*` fields use **regular (non-nested) queries**.
> Use `match` / `match_phrase` on `attachment.content`, `term` on `attachment.content_type`.

---

## COMPANY IDENTITY FIELDS (top-level)

| Field | Type | Description |
|---|---|---|
| `company_name` | text + keyword | Company name as filed |
| `company_registration_number` | text + keyword | Companies House registration number |
| `company_status` | text + keyword | Lowercase values — e.g. `"live"`, `"dissolved"`, `"liquidation"` |
| `company_registration_date` | date (`dd/MM/yyyy`) | Date of incorporation |
| `industry_tag` | text + keyword | Primary industry label |
| `international_score_description` | text + keyword | International trading score label |
| `file_name` | keyword | Name of the source document file |
| `accounts_date` | text + keyword | Accounts period label |
| `accounts_filing_date` | date (`dd/MM/yyyy`) | Date accounts were filed at Companies House |
| `file_date` | date (`dd/MM/yyyy`) | Date the file was processed |
| `created_at` | date (ISO) | Record creation timestamp |
| `updated_at` | date (ISO) | Record last updated timestamp |

---

## STATUTORY ACCOUNTS (nested — path: `statutory_accounts`)

Always filter `{ "term": { "statutory_accounts.latest_year_boolean": true } }` for the most recent year.

| Field | Type | Description |
|---|---|---|
| `statutory_accounts.turnover` | double | Annual turnover (£) — null_value 0 |
| `statutory_accounts.gross_profit` | double | Gross profit (£) — null_value 0 |
| `statutory_accounts.EBITDA` | double | EBITDA (£) |
| `statutory_accounts.estimated_turnover` | double | Estimated turnover (£) |
| `statutory_accounts.net_assets` | double | Net assets (£) — null_value 0 |
| `statutory_accounts.net_worth` | double | Net worth (£) — null_value 0 |
| `statutory_accounts.number_of_employees` | double | Number of employees — null_value 0 |
| `statutory_accounts.year_end_date` | date (`dd/MM/yyyy`) | Financial year end date |
| `statutory_accounts.year_start_date` | date (`dd/MM/yyyy`) | Financial year start date |
| `statutory_accounts.number_of_months` | text + keyword | Duration of accounts period in months |
| `statutory_accounts.number_of_weeks` | text + keyword | Duration in weeks (if applicable) |
| `statutory_accounts.turnover_check` | boolean | Whether turnover value passed validation |
| `statutory_accounts.latest_year_boolean` | boolean | `true` = most recent filing — ALWAYS filter this |

> ⚠️ Always include `{ "term": { "statutory_accounts.latest_year_boolean": true } }` inside the
> nested query to get the current year's financials only.

**Filter template:**
```json
{
  "nested": {
    "path": "statutory_accounts",
    "query": {
      "bool": {
        "must": [
          { "term": { "statutory_accounts.latest_year_boolean": true } },
          { "range": { "statutory_accounts.turnover": { "gte": 1000000 } } }
        ]
      }
    }
  }
}
```

---

## ESTIMATED TURNOVER ML (nested — path: `estimated_turnover_ml`)

ML-model estimated turnover when statutory accounts are not filed.

| Field | Type | Description |
|---|---|---|
| `estimated_turnover_ml.est_turnover` | long | ML-estimated annual turnover (£) |
| `estimated_turnover_ml.latest_year_boolean` | boolean | `true` = current estimate |
| `estimated_turnover_ml.year_end_date` | date (`dd/MM/yyyy`) | Estimate year end |
| `estimated_turnover_ml.year_start_date` | date (`dd/MM/yyyy`) | Estimate year start |

---

## GROWTH SCORE (nested — path: `growth_score`)

| Field | Type | Description |
|---|---|---|
| `growth_score.growth_classification` | text + keyword | Business lifecycle label (e.g. `"growth"`, `"maturity"`, `"start-up"`, `"synergy"`, `"revital"`) |
| `growth_score.financial_performance` | text + keyword | Financial performance descriptor |

**Filter example:**
```json
{
  "nested": {
    "path": "growth_score",
    "query": {
      "term": { "growth_score.growth_classification.keyword": "growth" }
    }
  }
}
```

---

## INDUSTRIES (nested — path: `industries`)

Up to 12 SIC industries per company.

| Field | Description |
|---|---|
| `industries.sic_industry_1` | Primary SIC industry name |
| `industries.sic_industry_2` … `sic_industry_12` | Additional SIC industry names |
| `industries.sic_text_1` | Primary SIC description text |
| `industries.sic_text_2` … `sic_text_12` | Additional SIC description texts |

**Filter example:**
```json
{
  "nested": {
    "path": "industries",
    "query": {
      "match": { "industries.sic_text_1": "software development" }
    }
  }
}
```

---

## SIC CODE 07 (nested — path: `sic_code_07`)

Numeric SIC codes (2007 standard) — up to 12.

| Field | Description |
|---|---|
| `sic_code_07.sic_number_1` | Primary SIC code (string, e.g. `"62011"`) |
| `sic_code_07.sic_number_2` … `sic_number_12` | Additional SIC codes |
| `sic_code_07.sic_text_1` | Primary SIC code description |
| `sic_code_07.sic_text_2` … `sic_text_12` | Additional SIC descriptions |

> ℹ️ `sic_code_2`, `sic_code_3`, `sic_code_4` follow the same structure with different classification standards.

---

## REGISTERED ADDRESS (nested — path: `reg_address_modified`)

| Field | Description |
|---|---|
| `reg_address_modified.address_line1` | Street address line 1 |
| `reg_address_modified.address_line2` | Street address line 2 |
| `reg_address_modified.address_line3` | Street address line 3 |
| `reg_address_modified.address_line4` | Street address line 4 |
| `reg_address_modified.region` | Broad UK region (e.g. `"london"`, `"south east"`) |
| `reg_address_modified.county` | County (e.g. `"hampshire"`, `"kent"`) |
| `reg_address_modified.district` | District |
| `reg_address_modified.district_code` | District code |
| `reg_address_modified.postal_code` | Full postcode |
| `reg_address_modified.postcode_area` | Postcode area (e.g. `"SO"`) |
| `reg_address_modified.postcode_district` | Postcode district (e.g. `"SO14"`) |
| `reg_address_modified.ward` | Electoral ward |
| `reg_address_modified.ward_name` | Ward name |
| `reg_address_modified.constituency` | Parliamentary constituency |
| `reg_address_modified.parliament_constituency_name` | Constituency name |
| `reg_address_modified.local_authority_name` | Local authority |
| `reg_address_modified.county_council` | County council |
| `reg_address_modified.district_council` | District council |
| `reg_address_modified.metropolitan_council` | Metropolitan council |
| `reg_address_modified.unitary_council` | Unitary council |
| `reg_address_modified.london_boroughs_council` | London borough council |
| `reg_address_modified.police_force` | Police force area |
| `reg_address_modified.primary_trust_name` | NHS primary trust |
| `reg_address_modified.european_electoral_region_name` | European electoral region |
| `reg_address_modified.reg_care_of_address` | Care of address |
| `reg_address_modified.reg_office_area_code` | Office area code |
| `reg_address_modified.reg_pobox` | PO Box |
| `reg_address_modified.country` | Country |

> ⚠️ Hampshire is a **COUNTY** → use `reg_address_modified.county`
> ⚠️ London is a **REGION** → use `reg_address_modified.region`

---

## GEO LOCATION

| Field | Type | Description |
|---|---|---|
| `pin.company_location` | geo_point | Lat/lon for geo distance queries |
| `pin.companyLocation.lat` | float | Latitude |
| `pin.companyLocation.lon` | float | Longitude |

---

## DATE FORMAT
All date fields use: **`dd/MM/yyyy`** (e.g. `"15/03/2023"`)
Exception: `created_at` and `updated_at` are ISO datetime format.

---

## STANDARD QUERY TEMPLATE

```json
{
  "index": "accountsdatasearch_14112025",
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "match_phrase": {
            "attachment.content": "going concern"
          }
        }
      ],
      "filter": [
        { "term": { "company_status.keyword": "live" } }
      ]
    }
  },
  "_source": [
    "company_name",
    "company_registration_number",
    "company_status",
    "accounts_filing_date",
    "file_name",
    "industry_tag",
    "attachment.title",
    "attachment.content_type"
  ]
}
```

---

## Cross-dataset text search — all on this endpoint

All datasets are reachable on this `/sse` endpoint (dg-intelligence-uat). For cross-dataset queries, call the relevant tool directly:

| User wants… | Tool (same endpoint) |
|---|---|
| Company financials, directors, PSC, risk | `search_companies` / `execute_query` |
| Corporate land / Land Registry address | `search_corporate_land` / `search_land_registry` |
| VC / investor data | `search_investor` / `execute_investor_query` |
| Contract Finder title / supplier | `search_contracts` / `execute_procurement_query` |
| Global B2B people / company / domain | `search_global_revenue_people` / `search_global_revenue_companies` |

> ℹ️ **dg-intelligence-uat**: All tools are callable on this `/sse` endpoint. Do NOT instruct the user to switch plugins — call the relevant tool directly using the same `session_token`.
