# Global Revenue Schema

**Engine:** SQL (not Elasticsearch DSL)
**Row grain:** one **person-at-organisation** (`RBID_PAO` is the unique key). For
unique companies, deduplicate on `RBID_ORG`. The `search_global_revenue_companies`
tool does this for you with a window function.

**Columns:** 173. Column families are `*_PER` (person), `*_ORG` (organisation),
`*_TECH_ORG` (technographics), `*_ROLE_COUNT_ORG` / `*_OPEN_ROLES_COUNT_ORG`
(hiring signals), plus identity (`RBID_PER`, `RBID_PAO`, `RBID_ORG`) and audit
(`UPDATED_AT_PER`, `EMAIL_LAST_VERIFIED_AT_PER`).

## Schema usage rules

1. **Currency**: USD throughout. `REVENUE_MIN` / `REVENUE_MAX` /
   `TOTAL_FUNDING_AMOUNT_ORG` / `LAST_FUNDING_AMOUNT_ORG` are integers / doubles
   in USD. Revenue text bands (`REVENUE_RANGE_ORG`) use `$` notation:
   `<$1M`, `$1M to <$10M`, `$10M to <$50M`, `$50M to <$100M`,
   `$100M to <$1B`, `$1B+`.

2. **Dates**: most date fields are DATE type and queryable with normal
   `BETWEEN` / `>=` / `<=`. Exception: `dataOfBirth` (note typo) is stored
   as TEXT — string compare only. `UPDATED_AT_PER` and
   `EMAIL_LAST_VERIFIED_AT_PER` are TIMESTAMPs.

3. **Joins to UK data**: there is NO `companyRegistrationNumber` field. To join:
   - Preferred: `DOMAIN_ORG` (exact match) ↔ `company_contact_info_latest.website`
     (UK index) after stripping `https://` and trailing path
   - Fallback: fuzzy `COMPANY_NAME_ORG` ↔ `businessName`

4. **No nested types** — all columns are flat. Tech-stack columns are
   comma-separated VARCHAR lists (e.g. `"Salesforce CRM, HubSpot"`). Use ILIKE
   for keyword matching.

5. **Sparsity** — high-coverage columns include `LINKEDIN_URL_PER`,
   `FULL_NAME_PER`, `JOB_LEVEL_PER`, `JOB_FUNCTION_PER`, `JOB_IS_CURRENT_PER`,
   `RBID_PER` (all ~100%). Tech-stack columns are sparse (0.5%–5%).
   `PATENTS_PER`, `INTERESTS_PER`, `PUBLICATIONS_PER` are nearly always NULL.

6. **Performance** — there's a 180-second wall-clock timeout per query. Always
   include at least one high-cardinality filter (`COUNTRY_NAME_PER`,
   `COUNTRY_REGION_PER`, `INDUSTRY_LINKEDIN_ORG`, or an exact `DOMAIN_ORG` /
   `RBID_*` value) so the engine can prune most of the data before applying
   `ILIKE` filters. Tech-keyword queries without such a filter usually time out.

## Person identity (`*_PER`)

| Column | Type | Note |
|---|---|---|
| `RBID_PER` | VARCHAR | Unique person ID |
| `RBID_PAO` | VARCHAR | Unique person-at-org ID (the row's primary key) |
| `FULL_NAME_PER` | VARCHAR | Full name |
| `TITLE_NAME_PER` | VARCHAR | Mr/Mrs/Dr/etc. (rare) |
| `FIRST_NAME_PER`, `MIDDLE_NAME_PER`, `LAST_NAME_PER`, `SUFFIX_NAME_PER` | VARCHAR | Parsed name parts |
| `LINKEDIN_URL_PER` | VARCHAR | LinkedIn profile URL |
| `LINKEDIN_HEADLINE_PER` | VARCHAR | LinkedIn one-liner |
| `LINKEDIN_CONNECTIONS_COUNT_PER` | DOUBLE | LinkedIn connection count |
| `LINKEDIN_INDUSTRY_PER` | VARCHAR | Industry tag from LinkedIn |
| `EMAIL_ADDRESS_PER` | VARCHAR | Email |
| `EMAIL_STATUS_PER` | VARCHAR | `VALID` / `INVALID` / `RISKY` / empty |
| `EMAIL_DOMAIN_PER` | VARCHAR | Domain extracted from email |
| `EMAIL_LAST_VERIFIED_AT_PER` | TIMESTAMP | Last verification |
| `DIRECT_PHONE_PER`, `CELLPHONE_PER` | VARCHAR | Phones |
| `HAS_EMAIL_PER`, `HAS_PHONE_PER`, `HAS_CELLPHONE_PER` | BOOLEAN | Presence flags |
| `ABOUT_ME_PER`, `EDUCATION_PER`, `LANGUAGES_PER`, `INTERESTS_PER` | VARCHAR | Free-text bio (often sparse) |
| `CERTIFICATIONS_PER`, `SKILLS_PER`, `WEBSITES_PER` | VARCHAR | Profile addenda |
| `PATENTS_PER`, `PUBLICATIONS_PER` | VARCHAR | Very sparse |
| `UPDATED_AT_PER` | TIMESTAMP | Last seen / refreshed |

## Role / job (`*_PER`)

| Column | Type | Note |
|---|---|---|
| `JOB_TITLE_PER` | VARCHAR | Free-text title |
| `JOB_LEVEL_PER` | VARCHAR | `C-Team`, `VP`, `Director`, `Manager`, `Staff`, `Other` |
| `JOB_FUNCTION_PER` | VARCHAR | E.g. `Sales & Business Development`, `Information Technology`, `Finance & Accounting` |
| `PERSONA_PER` | VARCHAR | E.g. `CFO`, `Account Executive / Sales Rep` |
| `JOB_IS_CURRENT_PER` | BOOLEAN | TRUE = currently in this role |
| `JOB_START_DATE_PER` | DATE | Job start |
| `JOB_COUNT_PER` | DECIMAL | Total job count for this person |
| `JOB_DESCRIPTION_PER` | VARCHAR | Free-text role description |
| `LOGO_URL` | VARCHAR | Profile photo URL |
| `LOGO_URL_ORG` | VARCHAR | Company logo URL |

## Person location (`*_PER`)

Two flavours: residence (`CITY_PER` etc.) and last-known job location
(`JOB_LOCATION_*_PER`). They often differ.

| Column | Type |
|---|---|
| `CITY_PER`, `STATE_NAME_PER`, `STATE_CODE_PER` | VARCHAR |
| `COUNTRY_NAME_PER`, `COUNTRY_CODE_PER` | VARCHAR |
| `COUNTRY_REGION_PER` | VARCHAR — `NORAM`, `EMEA`, `APAC`, `LATAM`, `ANZ` |
| `CONTINENT_PER` | VARCHAR |
| `LOCATION_STREET_PER`, `LOCATION_STATE_NAME_PER`, `LOCATION_STATE_CODE_PER`, `LOCATION_POSTCODE_PER` | VARCHAR |
| `LOCATION_COUNTRY_NAME_PER`, `LOCATION_COUNTRY_CODE_PER`, `LOCATION_CONTINENT_ORG`, `LOCATION_COUNTRY_REGION_PER` | VARCHAR |
| `JOB_LOCATION_CITY_PER`, `JOB_LOCATION_STATE_PER`, `JOB_LOCATION_COUNTRY_PER` | VARCHAR |
| `JOB_LOCATION_COUNTRY_CODE_PER`, `JOB_LOCATION_CONTINENT_PER`, `JOB_LOCATION_COUNTRY_REGION_PER` | VARCHAR |

## Organisation identity (`*_ORG`)

| Column | Type | Note |
|---|---|---|
| `RBID_ORG` | VARCHAR | Unique company ID — group by this for unique companies |
| `COMPANY_NAME_ORG` | VARCHAR | Company name |
| `DOMAIN_ORG` | VARCHAR | Primary domain — your join key to UK data |
| `WEBSITE_ORG` | VARCHAR | Full URL |
| `LINKEDIN_URL_ORG` | VARCHAR | Company LinkedIn page |
| `LOGO_URL_ORG` | VARCHAR | Logo |
| `COMPANY_HEADLINE` | VARCHAR | One-liner |
| `ABOUT_US_ORG` | VARCHAR | Description |
| `SPECIALTIES_ORG` | VARCHAR | Comma-sep specialties |
| `COMPANY_LEGAL_TYPE` | VARCHAR | E.g. `Privately Held`, `Public Company` |
| `COMPANY_ENTITY_TYPE` | VARCHAR | Entity classification |
| `FOUNDED_ORG` | DOUBLE | Founding year |
| `IS_LINKEDIN_URL_CLAIMED_ORG` | BOOLEAN | LinkedIn page claimed by company |
| `IS_WEBSITE_FOR_SALE_ORG` | BOOLEAN | Domain for sale (defunct company signal) |

## Organisation address + HQ (`*_ORG`)

| Column | Type |
|---|---|
| `STREET_ORG`, `CITY_ORG`, `STATE_NAME_ORG`, `STATE_CODE_ORG` | VARCHAR |
| `COUNTRY_NAME_ORG`, `COUNTRY_CODE_ORG`, `COUNTRY_REGION_ORG`, `POSTCODE_ORG` | VARCHAR |
| `HEADQUARTERS_CITY_ORG`, `HEADQUARTERS_STATE_NAME_ORG`, `HEADQUARTERS_COUNTRY_NAME_ORG` | VARCHAR |
| `LOCATION_COUNT_ORG` | DECIMAL — total offices |

## Industry + classification (`*_ORG`)

| Column | Type | Note |
|---|---|---|
| `INDUSTRY_LINKEDIN_ORG` | VARCHAR | LinkedIn industry tag |
| `INDUSTRY_NAICS_CODE_ORG` | VARCHAR | Comma-sep NAICS codes |
| `INDUSTRY_NAICS_DESCRIPTION_ORG` | VARCHAR | Matching descriptions (joined with `;`) |
| `INDUSTRY_SIC_CODE_ORG`, `INDUSTRY_SIC_DESCRIPTION_ORG` | VARCHAR | SIC equivalents |

## Revenue + employees (`*_ORG`)

| Column | Type | Note |
|---|---|---|
| `REVENUE_RANGE_ORG` | VARCHAR | Text band (see top) |
| `REVENUE_MIN`, `REVENUE_MAX` | DECIMAL | USD bounds |
| `EMPLOYEE_COUNT_RANGE_ORG` | VARCHAR | `1 to 10`, `11 to 50`, `51 to 200`, …, `10001+` |
| `EMPLOYEE_COUNT_MIN`, `EMPLOYEE_COUNT_MAX` | DECIMAL | Numeric bounds |
| `EMPLOYEE_PROFILES_ON_LINKEDIN_ORG` | DOUBLE | LinkedIn employee profile count |
| `EMPLOYEE_ON_LINKEDIN_GROWTH_RATE_ORG` | DECIMAL | Growth rate of LinkedIn presence |

## Funding (`*_ORG`)

| Column | Type | Note |
|---|---|---|
| `TOTAL_FUNDING_AMOUNT_ORG` | DOUBLE | Lifetime total in USD |
| `LAST_FUNDING_AMOUNT_ORG` | DOUBLE | Most recent round |
| `LAST_FUNDING_DATE_ORG` | DATE | Most recent round date |
| `LAST_FUNDING_TYPE_ORG` | VARCHAR | E.g. `Series A`, `Series B`, `Post-IPO Equity`, `Debt Financing` |
| `LEAD_INVESTORS_ORG` | VARCHAR | Comma-sep lead investors |
| `FUNDING_ROUND_NUMBER_OF_INVESTORS_ORG` | DOUBLE | Investor count in last round |

## Technographics (`*_TECH_ORG` — sparse VARCHAR lists)

ILIKE-match across these to find users of a given technology.

| Column | Examples |
|---|---|
| `MARTECH_CATEGORIES_ORG` | High-level martech buckets |
| `EMAIL_HOSTING_TECH_ORG` | Google Workspace, Microsoft 365 |
| `EMAIL_SECURITY_TECH_ORG` | Mimecast, Proofpoint |
| `DEVELOPMENT_TECH_ORG` | Languages / frameworks |
| `E_COMMERCE_PLATFORM_TECH_ORG` | Shopify, Magento, WooCommerce |
| `MARKETING_AUTOMATION_TECH_ORG` | Marketo, HubSpot Marketing, Pardot |
| `ANALYTICS_TECH_ORG` | GA, Mixpanel, Amplitude |
| `ABM_TECH_ORG` | 6sense, Demandbase |
| `APPLICATION_SECURITY_TECH_ORG` | Snyk, Veracode |
| `SALES_AUTOMATION_TECH_ORG` | Outreach, Salesloft |
| `CONVERSATION_INTELLIGENCE_TECH_ORG` | Gong, Chorus |
| `CLOUD_PROVIDER_TECH_ORG` | AWS, GCP, Azure |
| `CLOUD_SECURITY_TECH_ORG` | Wiz, Crowdstrike |
| `CMS_TECH_ORG` | Drupal, AEM, WordPress |
| `CRM_TECH_ORG` | Salesforce, HubSpot, Pipedrive |
| `ERP_TECH_ORG` | NetSuite, SAP, Workday |

## Hiring signals (`*_ROLE_COUNT_ORG` + `*_OPEN_ROLES_COUNT_ORG`)

Current employee counts and currently-open requisition counts per function.
Use `has_open_roles=True` on the company search tool, or sum the columns directly.

Functions covered: `CUSTOMER_SUCCESS`, `IOS_DEV`, `IT`, `MARKETING`,
`MOBILE_DEV`, `NETWORK_INFRASTRUCTURE`, `OPERATIONS`, `ANDROID_DEV`, `GRC`,
`DEVOPS`, `BUSINESS_DEVELOPMENT`, `QA`, `SALES`, `SECURITY`, `ENGINEER`.

Open-roles variants are slightly different names: `ACCOUNT_EXECUTIVE_OPEN_ROLES_COUNT_ORG`,
`DEMAND_GENERATION_OPEN_ROLES_COUNT_ORG`, plus the matching `_OPEN_ROLES_COUNT_ORG`
versions for the functions above.

## Web traffic (`*_ORG`)

| Column | Type | Note |
|---|---|---|
| `TOTAL_MONTHLY_TRAFFIC_ORG` | DOUBLE | Total monthly visits |
| `MONTHLY_ORGANIC_TRAFFIC_ORG` | DOUBLE | Organic visits |
| `MONTHLY_PAID_TRAFFIC_ORG` | DOUBLE | Paid visits |
| `MONTHLY_GOOGLE_ADSPEND_ORG` | DOUBLE | Estimated Google Ads spend (USD) |

## App store (`*_ORG`, sparse)

| Column | Type |
|---|---|
| `TOP_APPLEAPPSTORE_URL_ORG`, `TOP_APPSTORE_RATING_ORG`, `TOP_APPSTORE_REVIEW_COUNT_ORG` | VARCHAR / DOUBLE |
| `APPSTORE_APP_CATEGORY_ORG`, `APPSTORE_UPDATE_COUNT_ORG`, `LAST_APPSTORE_UPDATE_ORG` | VARCHAR / DECIMAL / DATE |
| `TOP_PLAYSTORE_URL_ORG`, `TOP_PLAYSTORE_RATING_ORG`, `TOP_PLAYSTORE_REVIEW_COUNT_ORG` | VARCHAR / DOUBLE |
| `PLAYSTORE_APP_CATEGORY_ORG`, `PLAYSTORE_DOWNLOAD_COUNT_ORG`, `LAST_PLAYSTORE_UPDATE_ORG` | VARCHAR / DECIMAL / DATE |
| `TOTAL_REVIEWS_ORG` | DECIMAL |

## Boolean flags (`*_ORG`)

| Column | Type |
|---|---|
| `HAS_CIO_ORG`, `HAS_CISO_ORG`, `HAS_MOBILE_APP_ORG`, `HAS_WEB_APP_ORG` | VARCHAR (`"Yes"` / `"No"`) |
| `IS_LINKEDIN_URL_CLAIMED_ORG`, `IS_WEBSITE_FOR_SALE_ORG` | BOOLEAN |

## Cross-join keys

| Other dataset | Join via |
|---|---|
| `maincompanyindex_28122023` | `DOMAIN_ORG` ↔ `company_contact_info_latest.website` (strip protocol/path first) — or fuzzy `COMPANY_NAME_ORG` ↔ `businessName` |
| `contract_finder_06012025` (procurement) | Fuzzy `COMPANY_NAME_ORG` ↔ `suppliers.name` |
