# Lending Intelligence — Schema Reference

## Index Details
- **Index name:** `maincompanyindex_28122023`

---

## QUICK FIELD LOOKUP

| What you want | Field | Nested? | Notes |
|---|---|---|---|
| Company name | `businessName` | No | |
| Registration number | `companyRegistrationNumber` | No | |
| Company status | `companyStatus` | No | `"live"`, `"dissolved"` |
| Company type | `companyType` | No | |
| Incorporation date | `companyRegistrationDate` | No | dd/MM/yyyy — calculate age from this |
| Industry | `industryTag` | No | |
| MSME size band | `msmeCategory` | No | micro/small/medium/large |
| Region | `RegAddress_Modified.region` | Yes | path: `RegAddress_Modified` |
| County | `RegAddress_Modified.county` | Yes | path: `RegAddress_Modified` |
| Postcode | `RegAddress_Modified.postalCode` | Yes | path: `RegAddress_Modified` |
| Has any charges | `hasCharges` | No | Boolean |
| Is unsecured | `isUnsecured` | No | Boolean |
| Total charges count | `chargesCount` | No | ⚠️ lowercase `c` |
| Outstanding charges | `outstandingCount` | No | ✅ use for live companies |
| Satisfied charges | `satifiedCount` | No | ⚠️ typo: `satified` not `satisfied` |
| Partial satisfied | `partialSatisfiedCount` | No | |
| Lending tag list | `lendingTagList` | No | |
| Property finance (accounts) | `property_finance_exists_by_account_data` | No | Boolean |
| Asset finance (accounts) | `assets_finance_exists_by_account_data` | No | Boolean |
| **Charge code** | **`mortgagesObj.chargeCode`** | **Yes** | path: `mortgagesObj` |
| **Charge created date** | **`mortgagesObj.createdDate`** | **Yes** | dd/MM/yyyy |
| **Charge registered date** | **`mortgagesObj.regDate`** | **Yes** | dd/MM/yyyy |
| **Charge satisfied date** | **`mortgagesObj.satisfiedDate`** | **Yes** | dd/MM/yyyy |
| **Lender (canonical)** | **`mortgagesObj.mortgageDetails.groupName`** | **Double-nested** | ✅ Pair with `mortgageDetails.recordType.keyword = "persons entitled"`. Covers every charge. |
| **Charge row type** | **`mortgagesObj.mortgageDetails.recordType`** | **Double-nested** | `"persons entitled"`, `"short particulars"`, `"brief description"`, etc. |
| **Raw lender description** | **`mortgagesObj.mortgageDetails.description`** | **Double-nested** | Free-text on the `recordType = "persons entitled"` row |
| **Charges tag** | **`mortgagesObj.mortgageDetails.tagName`** | **Double-nested** | Nested within `mortgagesObj` |
| Turnover (current) | `statutoryAccounts.turnover` | Yes | Add `latestYearBoolean: true` |
| Net assets | `statutoryAccounts.netAssets` | Yes | Add `latestYearBoolean: true` |
| Total liabilities | `statutoryAccounts.totalLiabilities` | Yes | Add `latestYearBoolean: true` |
| Working capital | `statutoryAccounts.workingCapital` | Yes | Add `latestYearBoolean: true` |
| Cash | `statutoryAccounts.cash` | Yes | Add `latestYearBoolean: true` |
| Employees | `statutoryAccounts.numberOfEmployees` | Yes | Add `latestYearBoolean: true` |
| 1-yr turnover growth % | `1YearGrowth.turnover` | No | Percentage value — NOT £ |
| Growth score (ranking) | `growth_score.future_Growth_Score` | Yes | path: `growth_score`, 0–100 |
| Current ratio | `financialRatios.currentRatio` | Yes | path: `financialRatios`, add `latestYearBoolean: true` |
| Debt-to-equity | `financialRatios.debtToEquityRatio` | Yes | path: `financialRatios` |
| Interest coverage | `financialRatios.interestCoverageRatio` | Yes | path: `financialRatios` |
| DSCR | `financialRatios.debtServiceCoverageRatio` | Yes | path: `financialRatios` |
| CCJ count | `CCJCount` | No | |
| Stress score | `financial_stress_score.stress_score` | No (object) | |
| iScore credit risk | `iScore.iScore` | No (object) | |
| Altman Z-Score | `zScore.zScore` | No (object) | |
| Director name | `directorsData.detailedInformation.fullName` | Yes | path: `directorsData` |
| Director DOB | `directorsData.detailedInformation.birthdDate` | Yes | ⚠️ Spelling: `birthdDate` (single `h`) |
| Director active? | `directorsData.appointment.keyword` | Yes | `"current appointment"` = active |
| Director email | `directorsData.email` | Yes | For personal guarantee outreach |
| Phone | `company_contact_info_latest.telephone` | No | NOT nested |
| Email | `company_contact_info_latest.email` | No | NOT nested |
| Website | `company_contact_info_latest.website` | No | NOT nested |
| Property title | `landCoporateDetails.titleNumber` | Yes | path: `landCoporateDetails` |
| Property tenure | `landCoporateDetails.tenure` | Yes | Freehold / Leasehold |
| Property value | `landCoporateDetails.price` | Yes | Price paid / estimated value |
| Estimated turnover (ML) | `estimated_turnover_ML` | No | When accounts absent |

---

## TOP-LEVEL CHARGE & LENDING FLAGS (NOT nested)

| Field | Type | Description |
|---|---|---|
| `hasCharges` | boolean | Company has registered charges |
| `isUnsecured` | boolean | Company is involved in unsecured lending |
| `chargesCount` | long | Total registered charges count |
| `ChargesCount` | long | Alias — same field, different casing — prefer `chargesCount` |
| `outstandingCount` | long | Outstanding charges count ✅ use this for live companies |
| `satifiedCount` | long | Satisfied charges count ⚠️ typo in index: `satified` |
| `partialSatisfiedCount` | long | Partial satisfied charges count |
| `lendingTagList` | text | Lending category tags |
| `sorting_count_lending_table` | long | Internal sort field for lending table |
| `property_finance_exists_by_account_data` | boolean | Property finance detected from account data |
| `assets_finance_exists_by_account_data` | boolean | Assets finance detected from account data |

> ⚠️ `satifiedCount` is a known typo in the index. Always use `satifiedCount` (one `s`), never `satisfiedCount`.

---

## mortgagesObj (nested — path: `"mortgagesObj"`)

> ✅ **Primary object for all charges/lending queries.**
> Always wrap in `"nested": { "path": "mortgagesObj", ... }`.

### Top-level mortgagesObj fields

| Field | Type | Description | Example |
|---|---|---|---|
| `mortgagesObj.chargeCode` | text | Unique charge code / reference | `"0086 2019 0441"` |
| `mortgagesObj.charge_number` | float | Charge sequence number | `1`, `2`, `3` |
| `mortgagesObj.createdDate` | date (dd/MM/yyyy) | Date charge was created | `"15/03/2019"` |
| `mortgagesObj.createdMonth` | text | Month charge was created | `"March 2019"` |
| `mortgagesObj.regDate` | date (dd/MM/yyyy) | Date charge was registered at Companies House | `"22/03/2019"` |
| `mortgagesObj.regMonth` | text | Month charge was registered | `"March 2019"` |
| `mortgagesObj.satisfiedDate` | date (dd/MM/yyyy) | Date charge was satisfied | `"10/01/2024"` |
| `mortgagesObj.satisfiedMonth` | text | Month charge was satisfied | `"January 2024"` |
| `mortgagesObj.memorandumNature` | text | Nature of memorandum | |
| `mortgagesObj.assets_finance_exists` | boolean | Assets finance detected on this charge | |
| `mortgagesObj.property_finance_exists` | boolean | Property finance detected on this charge | |
| `mortgagesObj.invoice_finance` | text | Invoice finance classification | |
| `mortgagesObj.competitor_tag` | text | Competitor lender tag | |
| `mortgagesObj.excluded_keywords_exists` | boolean | Excluded keywords found | |
| `mortgagesObj.include_keywords_exists` | boolean | Include keywords found | |

---

## mortgagesObj.mortgageDetails (nested within mortgagesObj — DOUBLE NESTED)

> ⚠️ **Requires two levels of nesting.** Wrap with `nested: { path: "mortgagesObj" }` first, then `nested: { path: "mortgagesObj.mortgageDetails" }` inside.
> Only the 8 fields below live here. For lender lookups always pair
> `recordType.keyword = "persons entitled"` with `groupName.keyword = "<lender>"`.

| Field | Type | Description | Example |
|---|---|---|---|
| `mortgagesObj.mortgageDetails.recordType` | text + `.keyword` | Row type — `"persons entitled"`, `"short particulars"`, `"brief description"`, etc. | `"persons entitled"` |
| `mortgagesObj.mortgageDetails.groupName` | text + `.keyword` | **Normalised lender group** (only on `recordType = "persons entitled"`) | `"metro bank"`, `"hsbc"` |
| `mortgagesObj.mortgageDetails.description` | text + `.keyword` | Free-text description for this row | |
| `mortgagesObj.mortgageDetails.tagName` | text + `.keyword` | **Charges Tag (UI: Charges Tag)** | `"Invoice Finance"`, `"Property Finance"` |
| `mortgagesObj.mortgageDetails.tagNameOld` | text + `.keyword` | Previous tag name | |
| `mortgagesObj.mortgageDetails.sector` | text + `.keyword` | Lender sector classification | |
| `mortgagesObj.mortgageDetails.seqNumber` | float | Sequence number | |
| `mortgagesObj.mortgageDetails.chargeCode` | text + `.keyword` | Charge code reference | |

---

## CHARGE STATUS — How to Derive

There is no single `chargeStatus` field. Use these top-level count fields:

| Status | Field | How |
|---|---|---|
| Has outstanding | `outstandingCount` | `range: { gt: 0 }` — NOT nested |
| Has satisfied | `satifiedCount` | `range: { gt: 0 }` — NOT nested, ⚠️ typo |
| Has partial satisfied | `partialSatisfiedCount` | `range: { gt: 0 }` — NOT nested |
| No charges at all | `hasCharges` | `term: { hasCharges: false }` — NOT nested |

---

## UI FIELD MAPPING

| UI Label (from image) | Elasticsearch Field |
|---|---|
| Charges Person Entitled (canonical) | `mortgagesObj.mortgageDetails.groupName` (double-nested, where `recordType = "persons entitled"`) |
| Charges Person Entitled (raw) | `mortgagesObj.mortgageDetails.description` (double-nested, where `recordType = "persons entitled"`) |
| Charges Tag | `mortgagesObj.mortgageDetails.tagName` (double-nested) |
| Charges Status | Derived from `outstandingCount` / `satifiedCount` / `partialSatisfiedCount` |
| Charge Code | `mortgagesObj.chargeCode` |
| Outstanding Charges Count | `outstandingCount` (top-level) |
| Charges Created On | `mortgagesObj.createdDate` |
| Charges Registered On | `mortgagesObj.regDate` (top-level) |
| Charge Created Year | Extract from `mortgagesObj.createdDate` |
| Charge Created Month | `mortgagesObj.createdMonth` |
| Charge Satisfied On | `mortgagesObj.satisfiedDate` |

---

## LOCATION FIELDS (nested inside `RegAddress_Modified`)

> Used for: regional portfolio analysis, geographic concentration risk, territory-based lender outreach.
> Always use `path: "RegAddress_Modified"` in nested queries.

| Field | Description | Example |
|---|---|---|
| `RegAddress_Modified.region` | Broad UK region | `"london"`, `"south east"`, `"scotland"` |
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

> Used for: borrower identification, company seniority/age, industry risk classification, MSME segmentation.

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

> Used for: industry risk segmentation, dormant company exclusion, sector-based lending analysis.

| Field | Description |
|---|---|
| `sicCode07.SicNumber_1` | Primary SIC code (string) |
| `sicCode07.SicNumber_2` | Secondary SIC code |
| `sicCode07.SicNumber_3` | Tertiary SIC code |
| `sicCode07.SicNumber_4` | Quaternary SIC code |
| `sicCode07.SicText_1` | SIC description text |

> ⚠️ **Dormant exclusion SIC codes:** `"99999"`, `"74990"`, `"7499"`, `"9999"` — always exclude across all four SicNumber fields.

---

## FINANCIALS (nested inside `statutoryAccounts[]`)

> Used for: turnover capacity assessment, working capital analysis, debt service estimation, net asset coverage, underwriting decisions.
> Always include `{"term": {"statutoryAccounts.latestYearBoolean": true}}` for current-year financials.

| Field | Description | Lending Relevance |
|---|---|---|
| `statutoryAccounts.turnover` | Annual turnover (£) | Revenue capacity for debt service |
| `statutoryAccounts.grossProfit` | Gross profit (£) | Margin quality signal |
| `statutoryAccounts.operatingProfit` | Operating profit (£) | EBIT proxy for interest coverage |
| `statutoryAccounts.profitBeforeTax` | Profit before tax (£) | Repayment capacity indicator |
| `statutoryAccounts.netAssets` | Net assets (£) | Security/collateral buffer |
| `statutoryAccounts.netWorth` | Net worth (£) | Book value of owner equity |
| `statutoryAccounts.totalAssets` | Total assets (£) | Gross balance sheet size |
| `statutoryAccounts.numberOfEmployees` | Headcount | Company scale / MSME band proxy |
| `statutoryAccounts.cash` | Cash (£) | Liquidity — can service near-term debt |
| `statutoryAccounts.workingCapital` | Working capital (£) | Short-term financial health |
| `statutoryAccounts.totalLiabilities` | Total liabilities (£) | Total debt burden |
| `statutoryAccounts.currentLiabilities` | Current liabilities (£) | Short-term obligations |
| `statutoryAccounts.longTermLiabilities` | Long-term liabilities (£) | Long-term debt load |
| `statutoryAccounts.fixedAssets` | Fixed assets (£) | Hard asset collateral base |
| `statutoryAccounts.currentAssets` | Current assets (£) | Liquid asset pool |
| `statutoryAccounts.tangibleAssets` | Tangible assets (£) | Physical collateral |
| `statutoryAccounts.intangibleAssets` | Intangible assets (£) | Non-physical assets (trademarks, IP) |
| `statutoryAccounts.depreciation` | Depreciation (£) | Asset age / replacement cost signal |
| `statutoryAccounts.tradeDebtors` | Trade debtors (£) | Invoice finance collateral pool |
| `statutoryAccounts.tradeCreditors` | Trade creditors (£) | Supplier credit dependency |
| `statutoryAccounts.equity` | Shareholders' equity (£) | Owner skin-in-the-game |
| `statutoryAccounts.retainedEarnings` | Retained earnings (£) | Accumulated profit / financial cushion |
| `statutoryAccounts.dividendsPaid` | Dividends paid (£) | Cash outflow to owners |
| `statutoryAccounts.directorRemunerations` | Director remunerations (£) | Owner remuneration profile |
| `statutoryAccounts.auditFees` | Audit fees (£) | Accounts quality signal |
| `statutoryAccounts.yearEndDate` | Year end date (dd/MM/yyyy) | Recency of financial data |
| `statutoryAccounts.filingDate` | Date accounts filed (dd/MM/yyyy) | Filing timeliness |
| `statutoryAccounts.accountsType` | Type of accounts filed | Micro/small = limited disclosure |
| `statutoryAccounts.latestYearBoolean` | `true` = most recent filing year | **Always filter true for current figures** |
| `statutoryAccounts.year` | Accounts year (integer) | |

> ⚠️ Always filter `latestYearBoolean: true` for current financials.
> ⚠️ Use **nested sort** when ordering results by financial fields.

---

## PRE-COMPUTED GROWTH (top-level — NOT nested)

> Used for: lending propensity signals — growing businesses are prime new lending targets.
> ⚠️ All growth fields store **percentage (%) change** — NOT absolute £ values.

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

> ✅ **Growth fields store percentage (%) values.**
> To find companies with 15%+ YoY turnover growth: `{ "range": { "1YearGrowth.turnover": { "gte": 15 } } }`
> **For growth ranking use `growth_score.future_Growth_Score`** — the normalised 0–100 score.

---

## GROWTH SCORE (nested inside `growth_score[]`)

> Used for: identifying growth-stage borrowers most likely to need new financing.

| Field | Description | Scale |
|---|---|---|
| `growth_score.future_Growth_Score` | Normalised future growth score | **0–100** (100 = highest growth) |
| `growth_score.historical_Growth_Score` | Historical growth score | 0–100 |
| `growth_score.overall_Growth_Score` | Combined growth score | 0–100 |

**Key facts:**
- **Use this field for any growth ranking or lending propensity query**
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

> Used for: trending analysis, charting borrower financial trajectory over time.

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

## RISK & CREDIT SCORES (top-level)

> Core underwriting signals — use these to filter, rank, and segment by credit risk.

| Field | Description | Lending Use |
|---|---|---|
| `CCJCount` | County Court Judgements count (integer) | Non-zero = significant default risk signal |
| `outstandingCount` | Outstanding charges count (integer) ✅ use for live companies | Total secured debt obligations |
| `satifiedCount` | Satisfied charges count ⚠️ typo: `satified` | History of borrowing and repayment |
| `partialSatisfiedCount` | Partial satisfied charges count | Partial repayment history |
| `financial_stress_score.stress_score` | Financial stress score | Higher = more distressed |
| `financial_stress_score.stress_band` | Stress band label | |
| `iScore.iScore` | iScore credit risk score | Proprietary credit risk indicator |
| `zScore.zScore` | Altman Z-Score (financial distress predictor) | <1.8 = distress zone, >3.0 = safe zone |

---

## FINANCIAL RATIOS (nested inside `financialRatios[]`)

> Used for: loan underwriting — current ratio, gearing, interest cover, DSCR are standard credit metrics.
> Always include `{"term": {"financialRatios.latestYearBoolean": true}}` for current ratios.

| Field | Description | Lending Significance |
|---|---|---|
| `financialRatios.currentRatio` | Current assets / current liabilities | <1 = potential liquidity issue |
| `financialRatios.quickRatio` | Liquid assets / current liabilities | Tighter liquidity measure |
| `financialRatios.debtToEquityRatio` | Total debt / shareholders equity | Gearing — higher = more leveraged |
| `financialRatios.returnOnAssets` | Return on assets (%) | Asset efficiency |
| `financialRatios.returnOnEquity` | Return on equity (%) | Owner return signal |
| `financialRatios.grossProfitMargin` | Gross profit margin (%) | Trading margin quality |
| `financialRatios.netProfitMargin` | Net profit margin (%) | Overall profitability |
| `financialRatios.assetTurnover` | Revenue / total assets | Asset utilisation |
| `financialRatios.interestCoverageRatio` | EBIT / interest expense | Ability to service interest — <2 = concern |
| `financialRatios.debtServiceCoverageRatio` | Net operating income / total debt obligations | **Primary DSCR — key lending metric** |
| `financialRatios.latestYearBoolean` | `true` = most recent year | **Always filter true** |

---

## CAGR (nested inside `cagr[]`)

> Used for: assessing sustained growth trajectory over 3–5 years as a lending propensity signal.

| Field | Description |
|---|---|
| `cagr.turnover_3yr` | 3-year compound annual growth rate for turnover (%) |
| `cagr.turnover_5yr` | 5-year CAGR for turnover (%) |
| `cagr.employees_3yr` | 3-year CAGR for employees (%) |
| `cagr.employees_5yr` | 5-year CAGR for employees (%) |

---

## CCJ DETAILS (nested inside `ccjDetails[]`)

> Used for: credit risk assessment — CCJ history, outstanding judgements, amounts owed.

| Field | Description |
|---|---|
| `ccjDetails.ccjDate` | Date of CCJ (dd/MM/yyyy) |
| `ccjDetails.ccjAmount` | CCJ amount (£) |
| `ccjDetails.ccjCourtName` | Name of the court |
| `ccjDetails.ccjCaseNumber` | Court case reference number |
| `ccjDetails.ccjStatus` | Status — `"active"`, `"satisfied"` |
| `ccjDetails.ccjSatisfiedDate` | Date CCJ was satisfied (dd/MM/yyyy) |

---

## DIRECTORS (nested inside `directorsData[]`)

> Used for: personal guarantee identification, guarantor due diligence, director-level outreach for SME lending.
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
| `directorsData.directorshipCount` | top-level on director | Total directorships held — high count = risk flag |
| `directorsData.directorshipCountUpdated.active_count` | nested object | Active directorships |
| `directorsData.directorshipCountUpdated.non_active_count` | nested object | Non-active directorships |
| `directorsData.email` | top-level on director | Director's email — **use for personal guarantee outreach** |
| `directorsData.linkedin_url` | top-level on director | LinkedIn URL |
| `directorsData.hasPersonalLinkedinUrl` | top-level on director | Boolean |
| `directorsData.emailStatus` | top-level on director | e.g. `"verified"` |
| `directorsData.detailedInformation.fullName` | nested inside detailedInformation | Director's full name |
| `directorsData.detailedInformation.forename` | nested inside detailedInformation | First name |
| `directorsData.detailedInformation.surname` | nested inside detailedInformation | Surname |
| `directorsData.detailedInformation.middlename` | nested inside detailedInformation | Middle name |
| `directorsData.detailedInformation.birthdDate` | nested inside detailedInformation | DOB in dd/MM/yyyy — **use to calculate guarantor age** (note spelling: `birthdDate`) |
| `directorsData.detailedInformation.nationality` | nested inside detailedInformation | e.g. `"british"` |
| `directorsData.detailedInformation.nationalityName` | nested inside detailedInformation | e.g. `"u.kingdom"` |
| `directorsData.detailedInformation.country` | nested inside detailedInformation | Country of residence |
| `directorsData.detailedInformation.postalCode` | nested inside detailedInformation | Director's postcode |
| `directorsData.detailedInformation.directorAge` | nested inside detailedInformation | ❌ **DO NOT USE** — stale pre-computed value |

### Director Age Calculation (Python)

```python
from datetime import date

def calc_director_age(bdate_str):
    if not bdate_str:
        return "DOB not filed"
    try:
        day, month, year = map(int, bdate_str.split("/"))
        today = date.today()
        return today.year - year - ((today.month, today.day) < (month, day))
    except Exception:
        return "DOB not filed"
```

---

## CONTACT INFO (top-level object — NOT nested)

> Used for: lender outreach, direct marketing to identified borrowing targets.
> Field: `company_contact_info_latest`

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

> ⚠️ This is **NOT** a nested field — use regular `term`/`match` queries directly.

---

## LAND & PROPERTY (nested inside `landCoporateDetails[]`)

> Used for: collateral verification — confirms property assets available to secure a charge.
> Always use `path: "landCoporateDetails"` in nested queries.

| Field | Description |
|---|---|
| `landCoporateDetails.titleNumber` | Land registry title number |
| `landCoporateDetails.propertyAddress` | Property address |
| `landCoporateDetails.tenure` | Tenure type (`"Freehold"`, `"Leasehold"`) |
| `landCoporateDetails.proprietorName` | Registered proprietor name |
| `landCoporateDetails.price` | Price paid / property value (£) |
| `landCoporateDetails.priceDate` | Date of price paid (dd/MM/yyyy) |

---

## BOOLEAN FLAGS (top-level)

> Quick pre-filter flags — use to narrow the dataset before applying heavier nested queries.

| Field | Description | Lending Use |
|---|---|---|
| `hasCharges` | Has registered charges | Core lending indicator |
| `isUnsecured` | Has unsecured lending | Flag for unsecured exposure |
| `hasCCJs` | Has County Court Judgements | Credit risk / default history |
| `hasDirectors` | Has director records | Required for personal guarantee lookups |
| `hasAccounts` | Has filed accounts | Required for financial underwriting |
| `hasContactInfo` | Has contact information | Required for outreach campaigns |
| `hasLinkedIn` | Has LinkedIn profile | Director / company profile enrichment |
| `hasWebsite` | Has a website | Online presence signal |
| `isExporter` | Is an exporter | International trading risk profile |
| `isImporter` | Is an importer | Supply chain / FX risk exposure |
| `isStartup` | Classified as a startup | Higher risk / growth lending segment |
| `hasGrowthScore` | Has a computed growth score | Filter for scoreable companies only |
| `hasLandRegistry` | Has land registry records | Property collateral available to verify |
| `property_finance_exists_by_account_data` | Property finance from account data | Boolean — detected from accounts |
| `assets_finance_exists_by_account_data` | Assets finance from account data | Boolean — detected from accounts |

---

## NESTING RULES — CRITICAL

| Field group | Nesting | Query approach |
|---|---|---|
| `mortgagesObj.*` | Nested | `"nested": { "path": "mortgagesObj", "query": { ... } }` |
| `mortgagesObj.mortgageDetails.*` | Plain object (inside the outer nested) | Query inside `mortgagesObj` nested — **no extra nested wrapper**. Holds `personEntitled`, `chargeClassification`, `chargeType`, `shortParticulars`, matched-year financials, etc. |
| `mortgagesObj.mortgageDetails.*` | Nested within nested | Two `nested` wrappers: outer `mortgagesObj`, inner `mortgagesObj.mortgageDetails`. Holds `recordType`, `groupName`, `description`, `tagName`, `tagNameOld`, `sector`, `seqNumber`, `chargeCode`. |
| `outstandingCount`, `satifiedCount`, `hasCharges` | Top-level | Direct `term`/`range` — **no nested** |
| `lendingTagList`, `isUnsecured`, `chargesCount` | Top-level | Direct `term`/`range` — **no nested** |
| `RegAddress_Modified.*` | Nested | `"nested": { "path": "RegAddress_Modified", ... }` |
| `statutoryAccounts.*` | Nested | `"nested": { "path": "statutoryAccounts", ... }` + `latestYearBoolean: true` |
| `financialRatios.*` | Nested | `"nested": { "path": "financialRatios", ... }` + `latestYearBoolean: true` |
| `growth_score.*` | Nested | `"nested": { "path": "growth_score", ... }` |
| `directorsData.*` | Nested | `"nested": { "path": "directorsData", ... }` |
| `ccjDetails.*` | Nested | `"nested": { "path": "ccjDetails", ... }` |
| `landCoporateDetails.*` | Nested | `"nested": { "path": "landCoporateDetails", ... }` |
| `financials_history.*` | Nested | `"nested": { "path": "financials_history", ... }` |
| `cagr.*` | Nested | `"nested": { "path": "cagr", ... }` |
| `sicCode07.*` | Nested | `"nested": { "path": "sicCode07", ... }` |
| `1YearGrowth.*`, `3YearsGrowth.*`, `5YearsGrowth.*` | Top-level | Direct `range` — **no nested** |
| `company_contact_info_latest.*` | Top-level object | Direct `term`/`match` — **no nested** |
| `CCJCount`, `financial_stress_score.*`, `iScore.*`, `zScore.*` | Top-level | Direct `term`/`range` — **no nested** |

---

## DATE FORMAT
All date fields use: **`dd/MM/yyyy`** (e.g. `"15/03/2023"`)

---

## STANDARD LENDING QUERY TEMPLATE

```json
{
  "index": "maincompanyindex_28122023",
  "size": 10,
  "track_total_hits": true,
  "query": {
    "bool": {
      "must": [
        {
          "nested": {
            "path": "mortgagesObj",
            "query": {
              "nested": {
                "path": "mortgagesObj.mortgageDetails",
                "query": {
                  "bool": {
                    "must": [
                      { "term": { "mortgagesObj.mortgageDetails.recordType.keyword": "persons entitled" } },
                      { "term": { "mortgagesObj.mortgageDetails.groupName.keyword":  "hsbc" } }
                    ]
                  }
                }
              }
            }
          }
        }
      ],
      "must_not": [
        { "terms": { "companyStatus.keyword": ["dissolved"] } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_1": ["99999","74990","7499","9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_2": ["99999","74990","7499","9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_3": ["99999","74990","7499","9999"] } } } },
        { "nested": { "path": "sicCode07", "query": { "terms": { "sicCode07.SicNumber_4": ["99999","74990","7499","9999"] } } } }
      ]
    }
  },
  "_source": [
    "businessName", "companyRegistrationNumber", "companyStatus",
    "outstandingCount", "satifiedCount", "partialSatisfiedCount",
    "chargesCount", "hasCharges", "isUnsecured", "lendingTagList",
    "CCJCount", "financial_stress_score", "msmeCategory",
    "company_contact_info_latest"
  ]
}
```

