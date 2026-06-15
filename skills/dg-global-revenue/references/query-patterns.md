# Global Revenue Query Patterns

All examples use SQL. Inside `execute_global_revenue_query`, write `{{parquet}}`
in your `FROM` clause — it expands to the dataset reference for the chosen
snapshot.

Default behaviour: queries hit the **latest snapshot** unless `snapshot_date`,
`snapshot_date_from`, `snapshot_date_to`, or `snapshot_date="all"` is passed.

## ⚡ Performance — always include a high-cardinality filter

There is a **180-second wall-clock timeout per query**. Tech-stack ILIKE
filters scan the full snapshot unless paired with one of these
high-cardinality filters that lets the engine prune:

- `COUNTRY_NAME_PER` or `COUNTRY_REGION_PER` (NORAM / EMEA / APAC / LATAM / ANZ)
- `INDUSTRY_LINKEDIN_ORG`
- exact `DOMAIN_ORG` or `RBID_*` value

Add at least one. Otherwise expect a timeout.

## Discovery

### List available snapshots
```python
list_global_revenue_snapshots(session_token=...)
```
Returns the dated snapshots currently available (cached 5 min server-side). Free.

### Inspect schema + distributions for a snapshot
```python
describe_global_revenue(session_token=..., snapshot_date="20260410")
```
Returns the 173-column schema + value distributions for `COUNTRY_NAME_ORG`,
`REVENUE_RANGE_ORG`, `EMPLOYEE_COUNT_RANGE_ORG`, `JOB_LEVEL_PER`, `JOB_FUNCTION_PER`.
Sampled from one segment of the snapshot — fast, free.

## People (`search_global_revenue_people`)

### UK C-Team execs with valid email
```python
search_global_revenue_people(
    session_token=...,
    country="United Kingdom",
    job_level="C-Team",
    has_email=True,
    current_only=True,
    size=20,
)
```

### Find a single person by email
```python
search_global_revenue_people(
    session_token=...,
    email="jane.doe@example.com",
)
```

### EMEA marketing managers at Salesforce-using companies
This needs cross-column logic — drop into the SQL escape hatch:

```sql
SELECT FULL_NAME_PER, JOB_TITLE_PER, COMPANY_NAME_ORG, EMAIL_ADDRESS_PER
FROM {{parquet}}
WHERE COUNTRY_REGION_PER = 'EMEA'
  AND JOB_LEVEL_PER = 'Manager'
  AND JOB_FUNCTION_PER ILIKE '%Marketing%'
  AND CRM_TECH_ORG ILIKE '%Salesforce%'
  AND HAS_EMAIL_PER = TRUE
  AND JOB_IS_CURRENT_PER = TRUE
ORDER BY UPDATED_AT_PER DESC NULLS LAST
LIMIT 50
```

### All people at a known domain
```python
search_global_revenue_people(
    session_token=...,
    company_domain="argenx.com",
    current_only=True,
    size=50,
)
```

## Companies (`search_global_revenue_companies`)

### Mid-market US SaaS
```python
search_global_revenue_companies(
    session_token=...,
    country="United States",
    industry="Software Development",
    revenue_range="$10M to <$50M",
    employee_range="51 to 200",
    size=20,
)
```

### Funded, hiring engineers in EMEA
```python
search_global_revenue_companies(
    session_token=...,
    region="EMEA",
    funded_only=True,
    has_open_roles=True,
    size=20,
)
```

### Find companies using a specific tech
```python
search_global_revenue_companies(
    session_token=...,
    tech_keyword="HubSpot",
    revenue_range="$100M to <$1B",
    size=30,
)
```

### Single company lookup by domain
```python
search_global_revenue_companies(
    session_token=...,
    domain="tesco.com",
    size=1,
)
```

## Custom SQL (`execute_global_revenue_query`)

### Aggregations (always scope these with at least one high-cardinality filter)

#### Distribution of seniority levels for US companies
```sql
SELECT JOB_LEVEL_PER, count(*) AS n
FROM {{parquet}}
WHERE COUNTRY_NAME_PER = 'United States'
  AND JOB_LEVEL_PER IS NOT NULL
GROUP BY 1 ORDER BY n DESC
```

#### Top 30 industries among $1B+ companies in NORAM
```sql
SELECT INDUSTRY_LINKEDIN_ORG, count(DISTINCT RBID_ORG) AS companies
FROM {{parquet}}
WHERE REVENUE_RANGE_ORG = '$1B+'
  AND COUNTRY_REGION_ORG = 'NORAM'
  AND INDUSTRY_LINKEDIN_ORG IS NOT NULL
GROUP BY 1 ORDER BY companies DESC LIMIT 30
```

#### Average employee count by country (within EMEA)
```sql
SELECT COUNTRY_NAME_ORG,
       count(DISTINCT RBID_ORG) AS companies,
       avg((EMPLOYEE_COUNT_MIN + EMPLOYEE_COUNT_MAX) / 2.0) AS avg_employees
FROM {{parquet}}
WHERE COUNTRY_REGION_ORG = 'EMEA'
  AND COUNTRY_NAME_ORG IS NOT NULL
GROUP BY 1
HAVING count(DISTINCT RBID_ORG) >= 20
ORDER BY avg_employees DESC LIMIT 30
```

### Decision-maker discovery

#### CFOs at recently-funded US companies
```sql
SELECT FULL_NAME_PER, JOB_TITLE_PER, COMPANY_NAME_ORG,
       LAST_FUNDING_AMOUNT_ORG, LAST_FUNDING_DATE_ORG, LAST_FUNDING_TYPE_ORG
FROM {{parquet}}
WHERE COUNTRY_NAME_PER = 'United States'
  AND PERSONA_PER = 'CFO'
  AND LAST_FUNDING_DATE_ORG >= CURRENT_DATE - INTERVAL '12 months'
  AND LAST_FUNDING_AMOUNT_ORG > 10000000
  AND JOB_IS_CURRENT_PER = TRUE
ORDER BY LAST_FUNDING_AMOUNT_ORG DESC NULLS LAST
LIMIT 50
```

#### CIOs at companies with no MAR (marketing-automation) tech yet
```sql
SELECT FULL_NAME_PER, JOB_TITLE_PER, COMPANY_NAME_ORG, COUNTRY_NAME_ORG
FROM {{parquet}}
WHERE COUNTRY_REGION_ORG = 'NORAM'
  AND PERSONA_PER ILIKE '%CIO%'
  AND MARKETING_AUTOMATION_TECH_ORG IS NULL
  AND REVENUE_MIN >= 50000000
  AND HAS_EMAIL_PER = TRUE
  AND JOB_IS_CURRENT_PER = TRUE
LIMIT 30
```

### Cross-snapshot diffs

The `{{parquet}}` macro expands to a single snapshot per call. To diff two
snapshots, call `execute_global_revenue_query` twice with different
`snapshot_date` values and diff the `RBID_ORG` sets on the Claude side.

Example call 1:
```python
execute_global_revenue_query(
    sql="SELECT DISTINCT RBID_ORG, COMPANY_NAME_ORG FROM {{parquet}} WHERE COUNTRY_REGION_ORG = 'NORAM'",
    snapshot_date="20260410",
)
```

Example call 2:
```python
execute_global_revenue_query(
    sql="SELECT DISTINCT RBID_ORG FROM {{parquet}} WHERE COUNTRY_REGION_ORG = 'NORAM'",
    snapshot_date="20260310",
)
```

Then diff `set_call_1 - set_call_2` in Claude's reasoning.

### Hiring + funding signal stack

#### Companies hiring across multiple functions (good-prospect signal)
```sql
SELECT DISTINCT COMPANY_NAME_ORG, DOMAIN_ORG,
  COALESCE(SALES_OPEN_ROLES_COUNT_ORG, 0)
    + COALESCE(MARKETING_OPEN_ROLES_COUNT_ORG, 0)
    + COALESCE(DEVOPS_OPEN_ROLES_COUNT_ORG, 0)
    + COALESCE(IT_OPEN_ROLES_COUNT_ORG, 0)
    + COALESCE(SECURITY_OPEN_ROLES_COUNT_ORG, 0) AS total_open_roles
FROM {{parquet}}
WHERE COUNTRY_NAME_ORG = 'United Kingdom'
  AND TOTAL_FUNDING_AMOUNT_ORG > 1000000
ORDER BY total_open_roles DESC LIMIT 50
```

## Cross-skill workflows

### Global → UK enrichment (Global Revenue → Companies House)

```sql
-- Step 1 (this skill): find global companies of interest by domain
SELECT DISTINCT COMPANY_NAME_ORG, DOMAIN_ORG, REVENUE_RANGE_ORG, COUNTRY_NAME_ORG
FROM {{parquet}}
WHERE COUNTRY_REGION_ORG = 'EMEA'
  AND REVENUE_RANGE_ORG = '$100M to <$1B'
LIMIT 30
```

Then for each `DOMAIN_ORG`, switch to the UK index and call `execute_query`:

```json
{
  "size": 1,
  "query": {"nested": {
    "path":  "company_contact_info_latest",
    "query": {"wildcard": {"company_contact_info_latest.website": "*tesco.com*"}}
  }}
}
```

That returns the statutory profile (financials, directors, group, growth_score) of
the same legal entity — combining global firmographic + UK statutory views.

### Global → UK risk view

For a high-firmographic-score global company that's UK-registered:
1. `search_global_revenue_companies` → get `DOMAIN_ORG`
2. `execute_query` on `maincompanyindex` → resolve `companyRegistrationNumber`
3. `search_ccj` + `search_possible_ccj` for the reg number → credit-risk overlay
4. `search_company_commentary` → analyst flags
5. `search_financial_ratios` → quantitative ratios

## Compliance + ops reminders

- `EMAIL_STATUS_PER` controls outreach safety. `VALID` is mailable, others are not.
- `UPDATED_AT_PER` is the freshness signal — older rows = more likely the person
  has moved roles. Combine with `JOB_IS_CURRENT_PER` for the safest view.
- `dataOfBirth` (note typo in source) is TEXT — `BETWEEN` comparisons treat it
  as strings, not dates.
- Server-side row cap: 5,000 rows per query regardless of `LIMIT`. The auto-LIMIT
  appends `LIMIT 2000` if you omit one. Display renders the first 200 rows;
  the rest still count toward the total. To pull more, page with `OFFSET` or
  filter more aggressively.
- 180-second wall-clock timeout per query. Narrow with high-cardinality filters
  to stay inside the budget.
- 2 GB working-memory cap. Joins/aggregations across the whole snapshot can
  fail if intermediate results are very large — narrow with `WHERE` first.
