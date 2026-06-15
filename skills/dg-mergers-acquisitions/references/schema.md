# Elasticsearch Index Schema Reference

## Index Details
- **Index name:** `maincompanyindex_28122023`

---

## LOCATION FIELDS
All nested inside `RegAddress_Modified` — always use nested queries.

| Field | Description | Example |
|---|---|---|
| `RegAddress_Modified.region` | Broad region | `"london"`, `"south east"`, `"scotland"` |
| `RegAddress_Modified.county` | County | `"hampshire"`, `"kent"`, `"surrey"` |
| `RegAddress_Modified.district` | District | `"eastleigh"`, `"basingstoke"` |
| `RegAddress_Modified.postalCode` | Postcode | `"SO14 2AZ"` |
| `RegAddress_Modified.constituency` | Parliamentary constituency | |
| `RegAddress_Modified.country` | Country | |

> ⚠️ **Hampshire** is a COUNTY → use `RegAddress_Modified.county`
> ⚠️ **London** is a REGION → use `RegAddress_Modified.region`

---

## COMPANY IDENTITY FIELDS (top-level)

| Field | Description | Example |
|---|---|---|
| `businessName` | Primary company name | `"Acme Ltd"` |
| `company_tradingAs` | Trading name | |
| `companyRegistrationNumber` | Companies House reg number | `"03653120"` |
| `companyStatus` | Status | `"live"`, `"dissolved"` |
| `companyType` | Legal type | `"private limited with share capital"` |
| `companyRegistrationDate` | Date of incorporation (dd/MM/yyyy) | `"01/03/2005"` |
| `industryTag` | Primary industry tag | |
| `industryGroupTag` | Industry group | |
| `industryTagList` | Full list of industry tags | |
| `msmeCategory` | MSME classification | `"micro"`, `"small"`, `"medium"`, `"large"` |

> ⚠️ There is **NO** `companyAge` field. Calculate age from `companyRegistrationDate`.
> ⚠️ `msmeCategory` proxy for headcount: Micro <10, Small <50, Medium 50–249, Large 250+

---

## SIC CODES (nested inside `sicCode07[]`)

| Field | Description |
|---|---|
| `sicCode07.SicNumber_1` | Primary SIC code (string) |
| `sicCode07.SicNumber_2` | Secondary SIC code |
| `sicCode07.SicNumber_3` | Tertiary SIC code |
| `sicCode07.SicNumber_4` | Quaternary SIC code |
| `sicCode07.SicText_1` | SIC description text |

> ⚠️ **Dormant exclusion SIC codes:** `"99999"`, `"74990"`, `"7499"`, `"9999"` — always exclude across all four SicNumber fields in every `execute_query`.

---

## FINANCIALS (nested inside `statutoryAccounts[]`)
Always include `{"term": {"statutoryAccounts.latestYearBoolean": true}}` for current financials.

| Field | Description |
|---|---|
| `statutoryAccounts.turnover` | Annual turnover (£) |
| `statutoryAccounts.grossProfit` | Gross profit (£) |
| `statutoryAccounts.operatingProfit` | Operating profit (£) |
| `statutoryAccounts.profitBeforeTax` | Profit before tax (£) |
| `statutoryAccounts.netAssets` | Net assets (£) |
| `statutoryAccounts.netWorth` | Net worth (£) |
| `statutoryAccounts.totalAssets` | Total assets (£) |
| `statutoryAccounts.numberOfEmployees` | Headcount |
| `statutoryAccounts.cash` | Cash (£) |
| `statutoryAccounts.workingCapital` | Working capital (£) |
| `statutoryAccounts.yearEndDate` | Year end date (dd/MM/yyyy) |
| `statutoryAccounts.latestYearBoolean` | `true` = most recent filing year |

> ⚠️ Always filter `latestYearBoolean: true` for current financials.
> ⚠️ Use **nested sort** for ordering by financial fields.

---

## PRE-COMPUTED GROWTH (top-level — NOT nested)

| Field | Description |
|---|---|
| `1YearGrowth.turnover` | 1-year **percentage (%) change** in turnover |
| `1YearGrowth.number_of_employees` | 1-year % change in employees |
| `1YearGrowth.gross_profit` | 1-year % change in gross profit |
| `3YearsGrowth.turnover` | 3-year % change in turnover |
| `3YearsGrowth.number_of_employees` | 3-year % change in employees |
| `5YearsGrowth.turnover` | 5-year % change in turnover |
| `5YearsGrowth.number_of_employees` | 5-year % change in employees |

> ✅ **Growth fields store percentage (%) change.** `{ "range": { "1YearGrowth.turnover": { "gte": 15 } } }` filters for ≥15% YoY growth.
> **For best growth ranking, prefer `growth_score.future_Growth_Score`** (nested, 0–100 normalised score).

---

## GROWTH SCORE (nested inside `growth_score[]`)

| Field | Description | Scale |
|---|---|---|
| `growth_score.future_Growth_Score` | Normalised future growth score | **0–100** (100 = highest growth) |

**Key facts:**
- **This is the correct field for any growth ranking query**
- Field is **nested** — requires `path: "growth_score"` in both query filter and sort

**Filter (nested):**
```json
{
  "nested": {
    "path": "growth_score",
    "query": { "range": { "growth_score.future_Growth_Score": { "gte": 70 } } }
  }
}
```

**Sort (nested):**
```json
{
  "growth_score.future_Growth_Score": {
    "order": "desc",
    "nested": { "path": "growth_score" }
  }
}
```

**Stats aggregation:**
```json
{
  "aggs": {
    "growth": {
      "nested": { "path": "growth_score" },
      "aggs": {
        "stats": { "stats": { "field": "growth_score.future_Growth_Score" } }
      }
    }
  }
}
```

---

## FINANCIAL HISTORY (nested inside `financials_history[]`)

| Field | Description |
|---|---|
| `financials_history.turnover` | Historical turnover |
| `financials_history.no_of_employees` | Historical employee count |
| `financials_history.start_date` | Period start (dd/MM/yyyy) |
| `financials_history.end_date` | Period end (dd/MM/yyyy) |

---

## FINANCIALS — EXTENDED (nested inside `statutoryAccounts[]`)
These fields supplement the core financials. Always filter `latestYearBoolean: true`.

| Field | Description | M&A Use |
|---|---|---|
| `statutoryAccounts.EBITDA` | Earnings before interest, tax, depreciation, amortisation | Cash flow quality |
| `statutoryAccounts.netCashFlowFromOperations` | Net operating cash flow | Cash flow quality |
| `statutoryAccounts.gearingPercentage` | Debt-to-equity ratio (%) | Debt capacity |
| `statutoryAccounts.totalDebtRatio` | Total liabilities / total assets | Debt capacity |
| `statutoryAccounts.bankBorrowingsCurrent` | Current bank borrowings (£) | Debt capacity |

---

## RISK & SCORES (top-level)

| Field | Description |
|---|---|
| `CCJCount` | County Court Judgements count (integer) |
| `ChargesCount` | Registered charges count (integer) |
| `outstandingCount` | Outstanding charges count (integer) |
| `satifiedCount` | Satisfied charges count (integer). ⚠️ Note the typo — `satified`, not `satisfied`. |
| `partialSatisfiedCount` | Part-satisfied charges count (integer) |
| `financial_stress_score.stress_score` | Financial stress score (integer) |

> For charge-level filters (lender group, charge classification, secured-asset
> details, satisfied-on date, matched-year financial snapshot, …) use the
> nested `mortgagesObj` object. The full field reference is maintained in the
> **dg-business-intelligence** skill (`schema.md` → `LENDING & CHARGES —
> mortgagesObj` section). Key points:
> - Outer wrap: `nested.path = "mortgagesObj"`.
> - Lender lookup (canonical, double-nested): pair
>   `mortgagesObj.mortgageDetails.recordType.keyword = "persons entitled"` with
>   `mortgagesObj.mortgageDetails.groupName.keyword = "<lender>"` inside a
>   second `nested` clause on `mortgagesObj.mortgageDetails`.

---

---

## M&A READINESS — PROPENSITY SCORE (nested inside `propensity_score[]`)

> ✅ **This is the primary field for M&A analysis.** Use `propensity_score.total_readiness`
> to classify companies by their business lifecycle stage and acquisition readiness.

| Field | Description |
|---|---|
| `propensity_score.total_readiness` | Business lifecycle / M&A readiness stage (keyword) |

**`total_readiness` values and M&A meaning:**

| Value | M&A Meaning | Use Case |
|---|---|---|
| `growth` | Actively growing — revenues/headcount expanding | Acquisition target — buy momentum |
| `start-up` | Early stage, still establishing | Venture / early-stage play |
| `not ready` | Potential exists but not deal-ready yet | Watch list — revisit later |
| `maturity` | Stable, established, predictable cash flows | **Prime M&A target** — MBO / PE buyout |
| `synergy` | Strong complementary fit with other businesses | **Top M&A signal** — bolt-on acquisition |
| `revital` | Declining or distressed, needs turnaround | Distressed M&A — lower price, higher risk |
| `the board` | Board/director-controlled, succession scenario | Management buyout or PE candidate |

> ⚠️ `propensity_score` is **nested** — always use `path: "propensity_score"` in queries.
> ✅ When user asks for "M&A analysis", "acquisition targets", or "synergy targets" — filter on this field.

**Filter by single value (e.g. synergy):**
\```json
{
  "nested": {
    "path": "propensity_score",
    "query": { "term": { "propensity_score.total_readiness": "synergy" } }
  }
}
\```

**Filter for prime M&A targets (maturity OR synergy):**
\```json
{
  "nested": {
    "path": "propensity_score",
    "query": {
      "bool": {
        "should": [
          { "term": { "propensity_score.total_readiness": "maturity" } },
          { "term": { "propensity_score.total_readiness": "synergy" } }
        ],
        "minimum_should_match": 1
      }
    }
  }
}
\```

## CONTACT INFO (top-level object — NOT nested)
Field: `company_contact_info_latest`

| Sub-field | Description |
|---|---|
| `company_contact_info_latest.telephone` | Phone number |
| `company_contact_info_latest.email` | Array of email strings |
| `company_contact_info_latest.website` | Website URL |
| `company_contact_info_latest.linkedin_url` | LinkedIn URL |
| `company_contact_info_latest.logo_url` | Logo image URL |
| `company_contact_info_latest.about_us` | Company description text |
| `company_contact_info_latest.number_of_employees` | Employee count (contact source) |
| `company_contact_info_latest.total_score` | Completeness/quality score |
| `company_contact_info_latest.updated_date` | Last updated (dd/MM/yyyy) |

> ⚠️ This is **NOT** a nested field — use regular `term`/`match` queries, not `nested`.

---

## SELLER MOTIVATION (top-level)

| Field | Description | M&A Use |
|---|---|---|
| `hasFounder` | Boolean — founder still active in the business | Succession signal |
| `founder_share_percent` | % of shares held by founder | Seller motivation |

> ⚠️ Calculate company age from `companyRegistrationDate` (dd/MM/yyyy format). There is NO `companyAge` field.
> ✅ Founder-led + aged 15+ years + high founder share % = classic motivated-seller scenario.

---

## STRATEGIC VALUE (top-level objects)

| Field | Description | M&A Use |
|---|---|---|
| `patentData` | Patent portfolio data | IP value, moat |
| `exportData` | Export / international revenue data | Geographic reach, diversification |
| `supplyingDetails` | Supply chain / customer relationship data | Revenue quality, concentration risk |

> ✅ Companies with patent data, active exports, or named supply relationships carry strategic value
> beyond pure financials — especially relevant for synergy-type acquisitions.

---

## DIRECTORS (nested inside `directorsData[]`)

> ⚠️ `directorsData` is **nested** — always use nested queries with `path: "directorsData"`.

### Active vs Former Status

Determined by the **`appointment`** field on each director object:

| Value | Meaning |
|---|---|
| `"current appointment"` | ✅ Active director |
| `"previous appointment"` (or any other value) | ❌ Former director |

> ⚠️ Do **NOT** rely on `toDate` being null to infer active status — use `appointment` instead.

### Director Age

> ⚠️ **Do NOT use `directorsData.detailedInformation.directorAge`** — this field is pre-computed
> and may be stale. Always calculate age at runtime from `birthdDate`.

| Field | Path | Notes |
|---|---|---|
| `directorsData.appointment` | top-level on director object | `"current appointment"` = active |
| `directorsData.fromDate` | top-level on director object | Appointment start date (dd/MM/yyyy) |
| `directorsData.toDate` | top-level on director object | Resignation date (dd/MM/yyyy), null if active |
| `directorsData.directorRole` | top-level on director object | e.g. `"director"` |
| `directorsData.personPosition` | top-level on director object | e.g. `"chief executive officer and founder"` |
| `directorsData.directorPnr` | top-level on director object | Unique director ID |
| `directorsData.detailedInformation.fullName` | nested inside `detailedInformation` | Director's full name |
| `directorsData.detailedInformation.forename` | nested inside `detailedInformation` | First name |
| `directorsData.detailedInformation.surname` | nested inside `detailedInformation` | Surname |
| `directorsData.detailedInformation.middlename` | nested inside `detailedInformation` | Middle name |
| `directorsData.detailedInformation.birthdDate` | nested inside `detailedInformation` | DOB in dd/MM/yyyy — **use this to calculate age** (note spelling: `birthdDate`) |
| `directorsData.detailedInformation.nationality` | nested inside `detailedInformation` | e.g. `"british"` |
| `directorsData.detailedInformation.nationalityName` | nested inside `detailedInformation` | e.g. `"u.kingdom"` |
| `directorsData.detailedInformation.country` | nested inside `detailedInformation` | Country of residence |
| `directorsData.detailedInformation.postalCode` | nested inside `detailedInformation` | Director's postcode |
| `directorsData.detailedInformation.directorAge` | nested inside `detailedInformation` | ❌ **DO NOT USE** — stale pre-computed value |
| `directorsData.directorGender` | top-level on director object | `"male"` / `"female"` |
| `directorsData.directorJobRole` | top-level on director object | e.g. `"it professional"` |
| `directorsData.directorOccupation` | top-level on director object | Occupation string |
| `directorsData.directorshipCount` | top-level on director object | Total directorships held |
| `directorsData.directorshipCountUpdated.active_count` | nested object | Active directorships |
| `directorsData.directorshipCountUpdated.non_active_count` | nested object | Non-active directorships |
| `directorsData.email` | top-level on director object | Director's email |
| `directorsData.linkedin_url` | top-level on director object | LinkedIn URL |
| `directorsData.hasPersonalLinkedinUrl` | top-level on director object | Boolean |
| `directorsData.emailStatus` | top-level on director object | e.g. `"verified"` |

### Age Calculation (Python)

```python
from datetime import date

def calc_director_age(bdate_str):
    """Calculate age from birthdDate field (dd/MM/yyyy). Returns int or 'DOB not filed'."""
    if not bdate_str:
        return "DOB not filed"
    try:
        day, month, year = map(int, bdate_str.split("/"))
        today = date.today()
        age = today.year - year - ((today.month, today.day) < (month, day))
        return age
    except Exception:
        return "DOB not filed"
```

---

## DATE FORMAT
All date fields use: **`dd/MM/yyyy`** (e.g. `"15/03/2023"`)


---

## GROUP STRUCTURE INDEX (`groupstructure_27082025`)

Available on this endpoint via `search_group_structure` and `execute_group_structure_query`.

> ⚠️ **Fully flat — no nested fields.** All fields are top-level.
> ⚠️ Do NOT add dormant/dissolved `must_not` blocks to group-structure queries — those apply only to `execute_query` on the main company index.
> ⚠️ Use `.keyword` suffix for exact `term` filters on all string fields.

**One document = one company node in the corporate hierarchy.** Each record stores three links: the company, its immediate parent, and its ultimate parent.

| Field | Type | Description |
|---|---|---|
| `companyRegistrationNumber` | keyword | The company's own reg number |
| `businessName` | text / keyword | The company's name |
| `parentCompanyRegistrationNumber` | keyword | Immediate parent reg number |
| `parentBusinessName` | text / keyword | Immediate parent name |
| `ultimateParentCompanyRegistrationNumber` | keyword | Root/ultimate parent reg number |
| `ultimateParentBusinessName` | text / keyword | Ultimate parent name |
| `companyLevelGroup` | long | Depth in hierarchy — lower = closer to the top |
| `country` | text / keyword | Jurisdiction of the company |
| `holdingType` | text / keyword | Ownership/holding relationship type |
| `id` | keyword | Record identifier |

**M&A-specific use cases:**

| M&A question | Group-structure approach |
|---|---|
| Who owns the target? | `search_group_structure(company_registration_number=target_reg)` |
| Is the target part of a large conglomerate? | Check `ultimateParentBusinessName` and count subsidiaries via agg |
| How complex is the group? | Agg on `country.keyword` — wide jurisdictional spread = integration risk |
| Group-wide financial due diligence | Step 1: get all reg numbers under ultimate parent → Step 2: `execute_query` on main index for those regs |

---

## Scope — indices available on this endpoint

This plugin connects to `/sse` (dg-intelligence-uat) which exposes all datasets. Primary indices for M&A:

| Index | Tools | Purpose |
|---|---|---|
| `maincompanyindex_28122023` | `search_companies`, `execute_query` | Target screening, financials, growth, propensity scores, risk, directors |
| `groupstructure_27082025` | `search_group_structure`, `execute_group_structure_query` | Corporate hierarchy — parent, subsidiaries, group complexity |

| M&A question | Main-index fields / approach |
|---|---|
| Target screening by size / sector / location | `execute_query` — nested `statutoryAccounts`, `RegAddress_Modified`, `industryTag`, `msmeCategory` |
| Deal readiness / lifecycle stage | nested `propensity_score.total_readiness` |
| Founder-led / succession play | `hasFounder`, `founder_share_percent`, `companyRegistrationDate` |
| Growth ranking | nested `growth_score.future_Growth_Score` (prefer over `1YearGrowth.*` %) |
| Risk flags | `CCJCount`, `ChargesCount`, `financial_stress_score.stress_score`, nested `mortgagesObj` |
| Director overlap / board quality | nested `directorsData` (not the separate director index) |
| Corporate group structure | ✅ Available — `search_group_structure` / `execute_group_structure_query` |
| Full shareholder register / deal history | Not available — dedicated indices not exposed on this endpoint |
