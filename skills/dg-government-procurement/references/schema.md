# Contract Finder Index Schema Reference

## Index Details
- **Index name:** `contract_finder_06012025`

---

## QUICK FIELD LOOKUP

| What you want | Field | Nested? | Notes |
|---|---|---|---|
| Contract title | `title` | No | Full-text searchable |
| Description | `description` | No | Full-text searchable |
| Status | `status` | No | `"active"`, `"closed"`, `"cancelled"` |
| Notice type | `notice_type` | No | e.g. `"Contract Award Notice"` |
| Notice identifier | `notice_identifier` | No | |
| Buyer name | `buyer_name` | No | Match query recommended |
| Buyer group | `buyerGroupName` | No | |
| Buyer reg number | `organisationReg` | No | |
| Awarded value | `awarded_value` | No | £ double |
| Value range low | `value_low` | No | £ double |
| Value range high | `value_high` | No | £ double |
| Published date | `published_date` | No | `dd/MM/yyyy` string |
| Awarded date | `awarded_date` | No | `dd/MM/yyyy` string |
| Contract start | `contract_start_date` | No | `dd/MM/yyyy` string |
| Contract end | `contract_end_date` | No | `dd/MM/yyyy` string |
| Closing / deadline | `closing_date` | No | `dd/MM/yyyy` string |
| Days until closing | `noOfDaysLeft` | No | Integer |
| Region | `region` | No | e.g. `"South East"` |
| County | `county` | No | e.g. `"Hampshire"` |
| Postcode | `postcode` | No | |
| Postcode area | `postcode_area` | No | |
| Constituency | `constituency` | No | |
| District | `district` | No | |
| SME suitable | `isSuitableforSME` | No | Boolean |
| VCO suitable | `isSuitableforVCO` | No | Boolean |
| Multiple suppliers | `multiple_suppliers` | No | Boolean |
| Sub-contract | `is_sub_contract` | No | `"Yes"` / `"No"` |
| OJEU contract type | `ojeu_contract_type` | No | |
| CPV code | `cpv_codes.code` | **Yes** | path: `cpv_codes` |
| CPV description | `cpv_codes.desc` | **Yes** | path: `cpv_codes` |
| CPV tree division | `cpv_codes_tree.division_code` | **Yes** | path: `cpv_codes_tree` |
| Supplier name | `suppliers.name` | **Yes** | path: `suppliers` |
| Supplier reg number | `suppliers.company_number` | **Yes** | Companies House number |
| Supplier SME status | `suppliers.is_sme` | **Yes** | Text: `"Yes"` / `"No"` |
| Supplier region | `suppliers.region` | **Yes** | |
| Supplier county | `suppliers.county` | **Yes** | |
| Contact name | `contact_name` | No | |
| Contact email | `contact_email` | No | |
| Contact phone | `contact_telephone` | No | |
| Contact website | `contact_website` | No | |

---

## CONTRACT IDENTITY FIELDS (top-level, NOT nested)

| Field | Description | Example |
|---|---|---|
| `title` | Contract/tender title | `"IT Support Services"` |
| `description` | Full contract description | Free text |
| `status` | Current status | `"active"`, `"closed"`, `"cancelled"` |
| `notice_type` | Type of notice | `"Contract Award Notice"`, `"Contract Notice"`, `"Prior Information Notice"` |
| `notice_identifier` | Unique notice identifier | `"ocds-b5fd17-..."` |
| `id` | Internal document ID | |
| `ojeu_contract_type` | OJEU contract classification | e.g. `"Services"`, `"Supplies"`, `"Works"` |
| `is_sub_contract` | Whether this is a sub-contract | `"Yes"` / `"No"` |
| `multiple_suppliers` | Whether multiple suppliers are awarded | Boolean |

---

## BUYER FIELDS (top-level, NOT nested)

| Field | Description | Example |
|---|---|---|
| `buyer_name` | Buying organisation name | `"NHS England"` |
| `buyerGroupName` | Buyer group / central body | `"Crown Commercial Service"` |
| `organisationReg` | Buyer Companies House / reg number | |
| `customOrganisationReg` | Alternative reg identifier | |

---

## VALUE FIELDS (top-level, NOT nested)

| Field | Description | Notes |
|---|---|---|
| `awarded_value` | Contract awarded value (£) | Double — primary value field |
| `value_low` | Estimated minimum contract value (£) | Double |
| `value_high` | Estimated maximum contract value (£) | Double |

> Use `awarded_value` for filtering by value. For open tenders use `value_low`/`value_high`.

---

## DATE FIELDS (top-level, NOT nested)

All dates are stored as **strings** in `dd/MM/yyyy` format.

| Field | Description |
|---|---|
| `published_date` | Date notice was published |
| `awarded_date` | Date contract was awarded |
| `contract_start_date` | Contract period start date |
| `contract_end_date` | Contract period end date |
| `closing_date` | Tender closing / deadline date |
| `noOfDaysLeft` | Integer — days until closing date (pre-computed) |

> ⚠️ To filter dates, use `format: "dd/MM/yyyy"` in range queries:
> ```json
> { "range": { "published_date": { "gte": "01/01/2024", "lte": "31/12/2024", "format": "dd/MM/yyyy" } } }
> ```

---

## LOCATION FIELDS (top-level, NOT nested)

| Field | Description | Example |
|---|---|---|
| `region` | Broad UK region | `"South East"`, `"London"`, `"North West"` |
| `county` | County | `"Hampshire"`, `"Kent"` |
| `postcode` | Full postcode | `"SO14 2AZ"` |
| `postcode_area` | Postcode area | `"SO"` |
| `constituency` | Parliamentary constituency | |
| `district` | District | |
| `ward` | Electoral ward | |

> ✅ Location fields are **NOT nested** — use regular `match` or `term` queries.

---

## ELIGIBILITY FLAGS (top-level, NOT nested)

| Field | Description | Values |
|---|---|---|
| `isSuitableforSME` | Suitable for SMEs | Boolean (`true` / `false`) |
| `isSuitableforVCO` | Suitable for voluntary/community organisations | Boolean |
| `multiple_suppliers` | Multiple suppliers awarded | Boolean |
| `is_sub_contract` | Sub-contract opportunity | `"Yes"` / `"No"` text |

---

## CPV CODES (nested inside `cpv_codes[]`)

> ✅ Always use `path: "cpv_codes"` in nested queries.

| Field | Description | Example |
|---|---|---|
| `cpv_codes.code` | CPV code | `"72000000"` |
| `cpv_codes.desc` | CPV description | `"IT services: consulting, software development, Internet and support"` |

**CPV code structure:** 8-digit codes — first 2 digits = division, next 1 = group, next 1 = class, next 1 = category.

Common CPV divisions:
- `72xxxxxx` — IT services
- `85xxxxxx` — Health and social work services
- `45xxxxxx` — Construction works
- `71xxxxxx` — Architectural, construction, and engineering services
- `75xxxxxx` — Administration, defence, and social security services
- `80xxxxxx` — Education and training services
- `55xxxxxx` — Hotel and restaurant services
- `60xxxxxx` — Transport services

**Filter by CPV prefix:**
```json
{
  "nested": {
    "path": "cpv_codes",
    "query": { "prefix": { "cpv_codes.code": "72" } }
  }
}
```

---

## CPV TREE (nested inside `cpv_codes_tree[]`)

> Hierarchical CPV codes for grouped aggregations.

| Field | Description |
|---|---|
| `cpv_codes_tree.division_code` | 2-digit division code |
| `cpv_codes_tree.division_code_desc` | Division description |
| `cpv_codes_tree.group_code` | Group code |
| `cpv_codes_tree.group_code_desc` | Group description |
| `cpv_codes_tree.class_code` | Class code |
| `cpv_codes_tree.class_code_desc` | Class description |
| `cpv_codes_tree.category_code` | Category code |
| `cpv_codes_tree.category_code_desc` | Category description |

---

## SUPPLIERS (nested inside `suppliers[]`)

> ✅ Always use `path: "suppliers"` in nested queries.
> `suppliers[].company_number` is the key cross-reference field to the company index.

| Field | Description | Notes |
|---|---|---|
| `suppliers.name` | Supplier company name | |
| `suppliers.company_number` | Companies House registration number | Use to look up company in `maincompanyindex_28122023` |
| `suppliers.supplierReg` | Alternative supplier registration | |
| `suppliers.region` | Supplier's region | |
| `suppliers.county` | Supplier's county | |
| `suppliers.postcode` | Supplier's postcode | |
| `suppliers.is_sme` | Is this supplier an SME? | Text: `"Yes"` / `"No"` |
| `suppliers.is_vcse` | Is this supplier a VCSE? | Text: `"Yes"` / `"No"` |

**Cross-referencing to company data:**
```
suppliers[].company_number → companyRegistrationNumber (maincompanyindex_28122023)
suppliers[].name → businessName (maincompanyindex_28122023)
```

---

## CONTACT FIELDS (top-level, NOT nested)

| Field | Description |
|---|---|
| `contact_name` | Named contact for the contract |
| `contact_email` | Contact email address |
| `contact_telephone` | Contact telephone number |
| `contact_website` | Contact / procurement portal URL |
| `contact_address_1` | Address line 1 |
| `contact_address_2` | Address line 2 |
| `contact_town` | Contact town |
| `contact_postcode` | Contact postcode |
| `contact_country` | Contact country |

---

## DATE FORMAT
All date fields use: **`dd/MM/yyyy`** (e.g. `"15/03/2024"`)
Always specify `"format": "dd/MM/yyyy"` when using date ranges.

---

## STANDARD QUERY TEMPLATE

```json
{
  "index": "contract_finder_06012025",
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [],
      "filter": []
    }
  },
  "sort": [
    { "published_date": { "order": "desc" } }
  ],
  "_source": [
    "title", "notice_identifier", "status", "notice_type",
    "buyer_name", "awarded_value", "value_low", "value_high",
    "published_date", "awarded_date", "closing_date",
    "region", "county", "isSuitableforSME", "suppliers", "cpv_codes"
  ]
}
```

> ⚠️ There is NO dormant company exclusion for this index.
> ⚠️ Do NOT add SIC code filters — this is a contracts index, not a company index.

---

## Cross-plugin supplier enrichment (not callable from THIS endpoint)

This plugin only ships the contract-finder tools. To pull a supplier's directors, PSCs, financials, CCJs, ownership, or M&A history you need to **switch to another dg-intelligence plugin** with the same `user_key`:

| Need | Tool (all available on this endpoint) |
|---|---|
| Directors | `search_companies` / `execute_query` (filter by `directorsData`) |
| PSC | `search_companies` / `execute_query` |
| Statutory accounts | `search_companies` / `execute_query` (nested `statutoryAccounts`) |
| Financial ratios | `search_companies` / `execute_query` |
| Confirmed CCJs | `search_companies` / `execute_query` (`CCJCount` field) |
| Group structure | `search_group_structure` / `execute_group_structure_query` |
| Global revenue / international firmographics | `search_global_revenue_companies` |

> ℹ️ **dg-intelligence-uat**: All tools are callable on this `/sse` endpoint. Do NOT instruct the user to switch plugins — call the relevant tool directly using the same `session_token`.

The natural join key is `suppliers[].company_number` from this index → `companyRegistrationNumber.keyword` (or `REG.keyword` for directors) on the destination index.
