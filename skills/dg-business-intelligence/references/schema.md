# Elasticsearch Index Schema Reference

## Index Details
- **Index name:** `maincompanyindex_28122023`

---

## QUICK FIELD LOOKUP

| What you want | Field | Nested? | Notes |
|---|---|---|---|
| Company name | `businessName` | No | |
| Registration number | `companyRegistrationNumber` | No | |
| Company status | `companyStatus` | No | `"live"`, `"dissolved"` |
| Region | `RegAddress_Modified.region` | Yes | `"london"`, `"south east"` |
| County | `RegAddress_Modified.county` | Yes | `"hampshire"`, `"kent"` |
| Postcode | `RegAddress_Modified.postalCode` | Yes | |
| Industry | `industryTag` | No | |
| MSME size | `msmeCategory` | No | micro/small/medium/large |
| Turnover | `statutoryAccounts.turnover` | Yes | Always add `latestYearBoolean: true` |
| Employees | `statutoryAccounts.numberOfEmployees` | Yes | Always add `latestYearBoolean: true` |
| 1-yr turnover growth % | `1YearGrowth.turnover` | No | Percentage value |
| Growth score (ranked) | `growth_score.future_Growth_Score` | Yes | 0–100, use for ranking |
| **Charges outstanding** | **`outstandingCount`** | **No** | Total outstanding charges count |
| **Charges satisfied** | **`satifiedCount`** | **No** | ⚠️ Typo in index — `satified` not `satisfied` |
| **Partial satisfied** | **`partialSatisfiedCount`** | **No** | |
| **Charge details** | **`mortgagesObj.*`** | **Yes** | Full nested lending/charges object |
| **Charge created date** | **`mortgagesObj.createdDate`** | **Yes** | dd/MM/yyyy — date charge was created |
| **Charge satisfied date** | **`mortgagesObj.satisfiedDate`** | **Yes** | dd/MM/yyyy — absent → still outstanding |
| **Lender group (Persons Entitled row)** | **`mortgagesObj.mortgageDetails.groupName`** | **Yes (double-nested)** | Pair with `recordType = "persons entitled"` |
| **Lender name** | **`mortgagesObj.mortgageDetails.groupName`** | **Yes (double-nested)** | ✅ Canonical. Pair with `mortgageDetails.recordType.keyword = "persons entitled"`. |
| CCJ count | `CCJCount` | No | |
| Stress score | `financial_stress_score.stress_score` | No (object) | |
| International risk (band / label) | `internationalScoreDescription` | No | Textual risk band, e.g. very low, low, medium, high — use `.keyword` for exact `term` filters |
| M&A readiness | `propensity_score.total_readiness` | Yes | maturity/synergy/growth etc. |
| Phone | `company_contact_info_latest.telephone` | No | |
| Website | `company_contact_info_latest.website` | No | |
| Director name | `directorsData.detailedInformation.fullName` | Yes | |
| Director DOB | `directorsData.detailedInformation.birthdDate` | Yes | ⚠️ Spelling: `birthdDate` |
| Director active? | `directorsData.appointment.keyword` | Yes | `"current appointment"` |
| SIC code | `sicCode07.SicNumber_1` | Yes | Use for dormant exclusion |
| Estimated turnover | `estimated_turnover_ML` | No | ML-estimated value |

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
| `RegAddress_Modified.addressLine1` | Street address line 1 | |
| `RegAddress_Modified.addressLine2` | Street address line 2 | |
| `RegAddress_Modified.postTown` | Post town / city | `"Southampton"` |
| `RegAddress_Modified.careOf` | Care of name | |
| `RegAddress_Modified.poBox` | PO Box number | |
| `RegAddress_Modified.premises` | Premises / building name | |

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
| `previousName` | Previous company name(s) | |
| `jurisdiction` | Jurisdiction | `"england-wales"`, `"scotland"` |
| `estimated_turnover_ML` | ML-estimated annual turnover (£) | Populated when statutory accounts absent |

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
| `statutoryAccounts.totalLiabilities` | Total liabilities (£) |
| `statutoryAccounts.currentLiabilities` | Current liabilities (£) |
| `statutoryAccounts.longTermLiabilities` | Long-term liabilities (£) |
| `statutoryAccounts.fixedAssets` | Fixed assets (£) |
| `statutoryAccounts.currentAssets` | Current assets (£) |
| `statutoryAccounts.tangibleAssets` | Tangible assets (£) |
| `statutoryAccounts.intangibleAssets` | Intangible assets (£) |
| `statutoryAccounts.depreciation` | Depreciation (£) |
| `statutoryAccounts.tradeDebtors` | Trade debtors (£) |
| `statutoryAccounts.tradeCreditors` | Trade creditors (£) |
| `statutoryAccounts.equity` | Shareholders' equity (£) |
| `statutoryAccounts.retainedEarnings` | Retained earnings (£) |
| `statutoryAccounts.dividendsPaid` | Dividends paid (£) |
| `statutoryAccounts.directorRemunerations` | Director remunerations (£) |
| `statutoryAccounts.auditFees` | Audit fees (£) |
| `statutoryAccounts.yearEndDate` | Year end date (dd/MM/yyyy) |
| `statutoryAccounts.filingDate` | Date accounts filed (dd/MM/yyyy) |
| `statutoryAccounts.accountsType` | Type of accounts filed |
| `statutoryAccounts.latestYearBoolean` | `true` = most recent filing year |
| `statutoryAccounts.year` | Accounts year (integer) |

> ⚠️ Always filter `latestYearBoolean: true` for current financials.
> ⚠️ Use **nested sort** for ordering by financial fields.

---

## PRE-COMPUTED GROWTH (top-level — NOT nested)

> ✅ **Growth fields store percentage (%) change** between periods.
> To filter for ≥15% YoY turnover growth: `{ "range": { "1YearGrowth.turnover": { "gte": 15 } } }`.
> **For best growth ranking, prefer `growth_score.future_Growth_Score`** (nested, normalised 0–100) — it bands companies on the full growth signal, not a single year's % change.

### 1-Year Growth (`1YearGrowth`)

| Field | Description |
|---|---|
| `1YearGrowth.turnover` | 1-year **percentage (%) change** in turnover |
| `1YearGrowth.number_of_employees` | 1-year % change in employees |
| `1YearGrowth.gross_profit` | 1-year % change in gross profit |
| `1YearGrowth.operating_profit` | 1-year % change in operating profit |
| `1YearGrowth.profit_before_tax` | 1-year % change in profit before tax |
| `1YearGrowth.net_assets` | 1-year % change in net assets |
| `1YearGrowth.net_worth` | 1-year % change in net worth |
| `1YearGrowth.total_assets` | 1-year % change in total assets |
| `1YearGrowth.current_assets` | 1-year % change in current assets |
| `1YearGrowth.fixed_assets` | 1-year % change in fixed assets |
| `1YearGrowth.cash` | 1-year % change in cash |
| `1YearGrowth.working_capital` | 1-year % change in working capital |
| `1YearGrowth.total_liabilities` | 1-year % change in total liabilities |
| `1YearGrowth.current_liabilities` | 1-year % change in current liabilities |

### 3-Year Growth (`3YearsGrowth`)

| Field | Description |
|---|---|
| `3YearsGrowth.turnover` | 3-year % change in turnover |
| `3YearsGrowth.number_of_employees` | 3-year % change in employees |
| `3YearsGrowth.gross_profit` | 3-year % change in gross profit |
| `3YearsGrowth.net_assets` | 3-year % change in net assets |
| `3YearsGrowth.net_worth` | 3-year % change in net worth |
| `3YearsGrowth.total_assets` | 3-year % change in total assets |
| `3YearsGrowth.cash` | 3-year % change in cash |

### 5-Year Growth (`5YearsGrowth`)

| Field | Description |
|---|---|
| `5YearsGrowth.turnover` | 5-year % change in turnover |
| `5YearsGrowth.number_of_employees` | 5-year % change in employees |
| `5YearsGrowth.gross_profit` | 5-year % change in gross profit |
| `5YearsGrowth.net_assets` | 5-year % change in net assets |

---

## GROWTH SCORE (nested inside `growth_score[]`)

| Field | Description | Scale |
|---|---|---|
| `growth_score.future_Growth_Score` | Normalised future growth score | **0–100** (100 = highest growth) |
| `growth_score.historical_Growth_Score` | Historical growth score | 0–100 |
| `growth_score.overall_Growth_Score` | Combined growth score | 0–100 |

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

---

## FINANCIAL HISTORY (nested inside `financials_history[]`)

| Field | Description |
|---|---|
| `financials_history.turnover` | Historical turnover |
| `financials_history.no_of_employees` | Historical employee count |
| `financials_history.gross_profit` | Historical gross profit |
| `financials_history.net_assets` | Historical net assets |
| `financials_history.start_date` | Period start (dd/MM/yyyy) |
| `financials_history.end_date` | Period end (dd/MM/yyyy) |
| `financials_history.year` | Year integer |

---

## RISK & SCORES (top-level)

| Field | Description |
|---|---|
| `CCJCount` | County Court Judgements count (integer) |
| `ChargesCount` | Registered charges count (integer) — ⚠️ only populated for converted/closed companies |
| `outstandingCount` | Outstanding charges count (integer) — ✅ use for live companies |
| `satifiedCount` | Satisfied charges count (integer) — ⚠️ typo in index: `satified` |
| `partialSatisfiedCount` | Partial satisfied charges count (integer) |
| `financial_stress_score.stress_score` | Financial stress score (integer) |
| `financial_stress_score.stress_band` | Stress band label |
| `internationalScoreDescription` | **International risk score (human-readable band).** Top-level `text` with `.keyword` subfield. Values describe risk level in plain language — e.g. *very low*, *low*, *medium*, *high* (exact strings depend on your data pipeline). Use for filtering/sorting bands; pair with other risk fields for full context. |
| `iScore.iScore` | iScore credit risk score |
| `zScore.zScore` | Altman Z-Score (financial distress predictor) |

---

## LENDING & CHARGES — mortgagesObj (nested inside `mortgagesObj[]`)

> ✅ **This is the primary object for all lending/charges/mortgage queries.**
> Always use `path: "mortgagesObj"` in the outer nested query.
> The rich lender/charge data is split across **three** sub-paths — pick the
> right one for each field:
>
> 1. **`mortgagesObj.*`** — this nested doc itself: dates, codes, counters.
> 2. **`mortgagesObj.mortgageDetails.*`** — NESTED inside; lender group +
>    record-type rows from Companies House. Wrap with a **second** `nested`
>    query on `path: "mortgagesObj.mortgageDetails"`.
> 3. **`mortgagesObj.mortgageDetails.*`** — plain OBJECT inside (NOT nested):
>    matched lender name, satisfied-on date, classifications, plus the full
>    matched-financials snapshot. Query as plain `term`/`match`/`range`
>    inside the outer `mortgagesObj` nested clause — no extra `nested` wrapper.

### Top-level mortgagesObj fields

| Field | Type | Notes |
|---|---|---|
| `mortgagesObj.chargeCode` | text + `.keyword` | Companies House charge code |
| `mortgagesObj.charge_number` | float | Charge sequence number. ⚠️ Underscored — `charge_number`, NOT `chargeNumber`. |
| `mortgagesObj.createdDate` | date `dd/MM/yyyy` | Date charge was created. **KEY DATE for "new lending in month/year"**. |
| `mortgagesObj.createdMonth` | text + `.keyword` | Pre-computed month bucket of `createdDate`, e.g. `"04"`. |
| `mortgagesObj.regDate` | date `dd/MM/yyyy` | Registration date on the charge. |
| `mortgagesObj.regMonth` | text + `.keyword` | Pre-computed month bucket of `regDate`. |
| `mortgagesObj.satisfiedDate` | date `dd/MM/yyyy` | Date charge was satisfied. Absent → still outstanding. |
| `mortgagesObj.satisfiedMonth` | text + `.keyword` | Pre-computed month bucket of `satisfiedDate`. |
| `mortgagesObj.lastChangeDate` | date `dd/MM/yyyy` | Last update on Companies House. |
> ⚠️ There is **no** `chargeNumber`, `status`, `deliveredDate`, `acquiredDate`,
> `coveringDate`, `moreInfoAvailable`, `numberOfPersonsEntitled`,
> `alterationsToOrder`, or `scOtsChargeId` field on this object — those names
> were carried over from an older spec. For status-style filters use the
> top-level summary counters on the parent document: `outstandingCount`,
> `satifiedCount` (note the typo — `satified`, not `satisfied`),
> `partialSatisfiedCount`, `chargesCount`.

### mortgageDetails sub-object — NESTED (path: `mortgagesObj.mortgageDetails`)

> Companies House publishes each charge as several rows
> (Persons Entitled, Short Particulars, Brief Description, …).
> `recordType` tells you which row this is; `groupName` carries the
> lender-group name on the Persons Entitled row. Always wrap filters here
> with a **second** `nested` query on `mortgagesObj.mortgageDetails`.

| Field | Type | Notes |
|---|---|---|
| `mortgagesObj.mortgageDetails.recordType` | text + `.keyword` | e.g. `"persons entitled"`, `"short particulars"`, `"brief description"`. |
| `mortgagesObj.mortgageDetails.groupName` | text + `.keyword` | Lender group, e.g. `"metro bank"`, `"barclays bank plc"`. Pair with `recordType = "persons entitled"`. |
| `mortgagesObj.mortgageDetails.description` | text + `.keyword` | Free-text description for this row. |
| `mortgagesObj.mortgageDetails.chargeCode` | text + `.keyword` | Charge code (duplicate of `mortgagesObj.chargeCode`). |
| `mortgagesObj.mortgageDetails.sector` | text + `.keyword` | Lender sector classification. |
| `mortgagesObj.mortgageDetails.seqNumber` | float | Sequence number within the charge. |
| `mortgagesObj.mortgageDetails.tagName` | text + `.keyword` | Charge tag (array of strings — use `terms` with `.keyword` for exact match). |
| `mortgagesObj.mortgageDetails.tagNameOld` | text + `.keyword` | Previous tag value. |

> The 8 fields above are the **only** ones on `mortgagesObj.mortgageDetails`.
> Canonical lender lookup: pair
> `mortgagesObj.mortgageDetails.recordType.keyword = "persons entitled"` with
> `mortgagesObj.mortgageDetails.groupName.keyword = "<lender>"`.

---

## CCJ DETAILS (nested inside `ccjDetails[]`)

| Field | Description |
|---|---|
| `ccjDetails.ccjDate` | Date of CCJ (dd/MM/yyyy) |
| `ccjDetails.ccjAmount` | CCJ amount (£) |
| `ccjDetails.ccjCourtName` | Name of the court |
| `ccjDetails.ccjCaseNumber` | Court case reference number |
| `ccjDetails.ccjStatus` | Status — `"active"`, `"satisfied"` |
| `ccjDetails.ccjSatisfiedDate` | Date CCJ was satisfied (dd/MM/yyyy) |

---

## FINANCIAL RATIOS (nested inside `financialRatios[]`)

| Field | Description |
|---|---|
| `financialRatios.currentRatio` | Current ratio (current assets / current liabilities) |
| `financialRatios.quickRatio` | Quick ratio (liquid assets / current liabilities) |
| `financialRatios.debtToEquityRatio` | Debt-to-equity ratio |
| `financialRatios.returnOnAssets` | Return on assets (%) |
| `financialRatios.returnOnEquity` | Return on equity (%) |
| `financialRatios.grossProfitMargin` | Gross profit margin (%) |
| `financialRatios.netProfitMargin` | Net profit margin (%) |
| `financialRatios.assetTurnover` | Asset turnover ratio |
| `financialRatios.interestCoverageRatio` | Interest coverage ratio (EBIT / interest expense) |
| `financialRatios.debtServiceCoverageRatio` | DSCR (net operating income / debt obligations) |
| `financialRatios.latestYearBoolean` | `true` = most recent year |

---

## CAGR (nested inside `cagr[]`)

| Field | Description |
|---|---|
| `cagr.turnover_3yr` | 3-year CAGR for turnover (%) |
| `cagr.turnover_5yr` | 5-year CAGR for turnover (%) |
| `cagr.employees_3yr` | 3-year CAGR for employees (%) |
| `cagr.employees_5yr` | 5-year CAGR for employees (%) |

---

## M&A READINESS — PROPENSITY SCORE (nested inside `propensity_score[]`)

> ✅ **This is the primary field for M&A analysis.**

| Field | Description |
|---|---|
| `propensity_score.total_readiness` | Business lifecycle / M&A readiness stage (keyword) |
| `propensity_score.readiness_score` | Numeric readiness score |

**`total_readiness` values and M&A meaning:**

| Value | M&A Meaning |
|---|---|
| `growth` | Actively growing — revenues/headcount expanding |
| `start-up` | Early stage, still establishing |
| `not ready` | Potential exists but not deal-ready yet |
| `maturity` | Stable, established — **Prime M&A target** |
| `synergy` | Strong complementary fit — **Top M&A signal** |
| `revital` | Declining or distressed — turnaround play |
| `the board` | Board/director-controlled, succession scenario |

**Filter for prime M&A targets:**
```json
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
```

---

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
| `company_contact_info_latest.twitter_url` | Twitter/X URL |
| `company_contact_info_latest.facebook_url` | Facebook URL |
| `company_contact_info_latest.instagram_url` | Instagram URL |

> ⚠️ This is **NOT** a nested field — use regular `term`/`match` queries.

---

## DIRECTORS (nested inside `directorsData[]`)

> ⚠️ `directorsData` is **nested** — always use nested queries with `path: "directorsData"`.

### Active vs Former Status

| Value | Meaning |
|---|---|
| `"current appointment"` | ✅ Active director |
| `"previous appointment"` (or any other value) | ❌ Former director |

> 🚨 **CRITICAL:** Always use `directorsData.appointment.keyword` for term/filter queries.
> ✅ CORRECT: `{ "term": { "directorsData.appointment.keyword": "current appointment" } }`
> ❌ WRONG: `{ "term": { "directorsData.appointment": "current appointment" } }`

### Director Fields

| Field | Path | Notes |
|---|---|---|
| `directorsData.appointment` | top-level on director | `"current appointment"` = active |
| `directorsData.fromDate` | top-level on director | Appointment start date (dd/MM/yyyy) |
| `directorsData.toDate` | top-level on director | Resignation date (dd/MM/yyyy), null if active |
| `directorsData.directorRole` | top-level on director | e.g. `"director"` |
| `directorsData.personPosition` | top-level on director | e.g. `"chief executive officer and founder"` |
| `directorsData.directorPnr` | top-level on director | Unique director ID |
| `directorsData.directorGender` | top-level on director | `"male"` / `"female"` |
| `directorsData.directorJobRole` | top-level on director | e.g. `"it professional"` |
| `directorsData.directorOccupation` | top-level on director | Occupation string |
| `directorsData.directorshipCount` | top-level on director | Total directorships held |
| `directorsData.directorshipCountUpdated.active_count` | nested object | Active directorships |
| `directorsData.directorshipCountUpdated.non_active_count` | nested object | Non-active directorships |
| `directorsData.email` | top-level on director | Director's email |
| `directorsData.linkedin_url` | top-level on director | LinkedIn URL |
| `directorsData.hasPersonalLinkedinUrl` | top-level on director | Boolean |
| `directorsData.emailStatus` | top-level on director | e.g. `"verified"` |
| `directorsData.detailedInformation.fullName` | nested inside detailedInformation | Director's full name |
| `directorsData.detailedInformation.forename` | nested inside detailedInformation | First name |
| `directorsData.detailedInformation.surname` | nested inside detailedInformation | Surname |
| `directorsData.detailedInformation.middlename` | nested inside detailedInformation | Middle name |
| `directorsData.detailedInformation.birthdDate` | nested inside detailedInformation | DOB in dd/MM/yyyy — **use to calculate age** (note spelling: `birthdDate`) |
| `directorsData.detailedInformation.nationality` | nested inside detailedInformation | e.g. `"british"` |
| `directorsData.detailedInformation.nationalityName` | nested inside detailedInformation | e.g. `"u.kingdom"` |
| `directorsData.detailedInformation.country` | nested inside detailedInformation | Country of residence |
| `directorsData.detailedInformation.postalCode` | nested inside detailedInformation | Director's postcode |
| `directorsData.detailedInformation.directorAge` | nested inside detailedInformation | ❌ **DO NOT USE** — stale pre-computed value |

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

## BANK DETAILS (nested inside `bankDetails[]`)

| Field | Description |
|---|---|
| `bankDetails.bankName` | Name of the bank |
| `bankDetails.sortCode` | Sort code |
| `bankDetails.accountNumber` | Account number |
| `bankDetails.iban` | IBAN |
| `bankDetails.bic` | BIC/SWIFT code |
| `bankDetails.accountType` | Account type |

---

## COMPANY EVENTS (nested inside `companyEvents[]`)

| Field | Description |
|---|---|
| `companyEvents.eventType` | Type of event (e.g. `"filing"`, `"appointment"`) |
| `companyEvents.eventDate` | Date of event (dd/MM/yyyy) |
| `companyEvents.eventDescription` | Description of the event |

---

## ESG (nested inside `esgSmeBand[]`)

| Field | Description |
|---|---|
| `esgSmeBand.esg_score` | Overall ESG score |
| `esgSmeBand.environmental_score` | Environmental score |
| `esgSmeBand.social_score` | Social score |
| `esgSmeBand.governance_score` | Governance score |
| `esgSmeBand.esg_band` | ESG band/rating label |

---

## LAND & PROPERTY (nested inside `landCoporateDetails[]`)

| Field | Description |
|---|---|
| `landCoporateDetails.titleNumber` | Land registry title number |
| `landCoporateDetails.propertyAddress` | Property address |
| `landCoporateDetails.tenure` | Tenure type (freehold/leasehold) |
| `landCoporateDetails.proprietorName` | Registered proprietor name |
| `landCoporateDetails.price` | Price paid / property value (£) |
| `landCoporateDetails.priceDate` | Date of price paid (dd/MM/yyyy) |

---

## PROCUREMENT / SUPPLY CHAIN

### Supplying (nested inside `supplyingDetails[]`)

| Field | Description |
|---|---|
| `supplyingDetails.buyerName` | Name of the buyer/customer |
| `supplyingDetails.contractValue` | Contract value (£) |
| `supplyingDetails.contractDate` | Contract date (dd/MM/yyyy) |
| `supplyingDetails.category` | Contract category/sector |

### Buying (nested inside `buyingDetails[]`)

| Field | Description |
|---|---|
| `buyingDetails.supplierName` | Name of the supplier |
| `buyingDetails.contractValue` | Contract value (£) |
| `buyingDetails.contractDate` | Contract date (dd/MM/yyyy) |
| `buyingDetails.category` | Contract category/sector |

---

## BOOLEAN FLAGS (top-level)

| Field | Description |
|---|---|
| `hasCharges` | Has registered charges |
| `hasCCJs` | Has County Court Judgements |
| `hasDirectors` | Has director records |
| `hasAccounts` | Has filed accounts |
| `hasContactInfo` | Has contact information |
| `hasLinkedIn` | Has LinkedIn profile |
| `hasWebsite` | Has a website |
| `isExporter` | Is an exporter |
| `isImporter` | Is an importer |
| `isFranchise` | Is a franchise |
| `isStartup` | Classified as a startup |
| `hasGrowthScore` | Has a computed growth score |
| `hasPropensityScore` | Has M&A propensity score |
| `hasLandRegistry` | Has land registry records |
| `hasSupplyChainData` | Has procurement/supply chain data |

---

## DATE FORMAT
All date fields use: **`dd/MM/yyyy`** (e.g. `"15/03/2023"`)

---

## STANDARD QUERY TEMPLATE

```json
{
  "index": "maincompanyindex_28122023",
  "size": 10,
  "query": {
    "bool": {
      "must": [
        { "term": { "companyStatus.keyword": "live" } }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        {
          "nested": {
            "path": "sicCode07",
            "query": {
              "terms": { "sicCode07.SicNumber_1": ["99999", "74990", "7499", "9999"] }
            }
          }
        }
      ],
      "filter": []
    }
  },
  "_source": [
    "businessName", "companyRegistrationNumber", "companyStatus",
    "industryTag", "msmeCategory", "outstandingCount", "satifiedCount",
    "CCJCount", "1YearGrowth.turnover", "company_contact_info_latest"
  ]
}
```

---


---

## GROUP STRUCTURE INDEX (`groupstructure_27082025`)

This index is also available on the business-intelligence endpoint via `search_group_structure` and `execute_group_structure_query`.

> ⚠️ **Fully flat — no nested fields.** Every field is top-level. Do NOT use dormant/dissolved `must_not` blocks here — those apply only to `execute_query` on the main company index.
> ⚠️ Use `.keyword` suffix for exact `term` filters on all string fields.

**One document = one company node in a corporate hierarchy.** Each record stores three company links: the company itself, its immediate parent, and its ultimate parent.

| Field | Type | Description |
|---|---|---|
| `companyRegistrationNumber` | keyword | The company's own reg number |
| `businessName` | text / keyword | The company's name |
| `parentCompanyRegistrationNumber` | keyword | Immediate parent reg number |
| `parentBusinessName` | text / keyword | Immediate parent name |
| `ultimateParentCompanyRegistrationNumber` | keyword | Root/ultimate parent reg number |
| `ultimateParentBusinessName` | text / keyword | Ultimate parent name |
| `companyLevelGroup` | long | Depth in the hierarchy — lower = closer to the top |
| `country` | text / keyword | Jurisdiction of the company |
| `holdingType` | text / keyword | Ownership/holding relationship type |
| `id` | keyword | Record identifier |

**Common use cases:**

| Question | Filter to use |
|---|---|
| What group does company X belong to? | `{"term": {"companyRegistrationNumber.keyword": "01234567"}}` |
| Who are the direct subsidiaries of parent Y? | `{"term": {"parentCompanyRegistrationNumber.keyword": "07654321"}}` |
| Every entity anywhere in a group | `{"term": {"ultimateParentCompanyRegistrationNumber.keyword": "07654321"}}` |
| Multi-jurisdictional spread of a group | `aggs` on `country.keyword` filtered by ultimate parent |
| Subsidiary count per group | `aggs` on `ultimateParentCompanyRegistrationNumber.keyword` |

**Cross-index workflow (group-wide financial view):**
1. `execute_group_structure_query` → get all reg numbers under one ultimate parent
2. `execute_query` on the main index with a `terms` filter on those reg numbers → aggregate financials, growth, stress scores at group level

---

## Scope — indices available on this endpoint

This plugin connects to `/sse` (dg-intelligence-uat) which exposes **all** datasets.

| Index | Tools | Purpose |
|---|---|---|
| `maincompanyindex_28122023` | `search_companies`, `execute_query` | Company financials, growth, directors, risk, contacts, KPIs |
| `groupstructure_27082025` | `search_group_structure`, `execute_group_structure_query` | Corporate hierarchy — parents, subsidiaries, group structure |
| `accountsdatasearch_14112025` | `search_accounts_data`, `execute_accountsdata_query` | Accounts filing full-text search |
| `investor_data_enriched_18112025` | `search_investor`, `execute_investor_query` | VC / investor portfolio data |
| `corporateland_17102023` | `search_corporate_land`, `execute_corporate_land_query` | Corporate land titles |
| `landregistry_23102023` | `search_land_registry`, `execute_land_registry_query` | Land Registry property sales |
| `contract_finder_06012025` | `search_contracts`, `execute_procurement_query` | Government procurement contracts |
| Global Revenue dataset | `search_global_revenue_people`, `search_global_revenue_companies`, `execute_global_revenue_query` | Global B2B firmographics |

All tools are available on this endpoint — no plugin switching needed.
