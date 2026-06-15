---
name: dg-global-revenue
description: >
  Use this skill for any request involving GLOBAL B2B contact, firmographic,
  funding, technographic, or hiring data. Triggers on: "find global companies",
  "find people at", "global contacts", "B2B contacts", "decision makers at",
  "C-level / VPs / Directors at", "find CFOs / CTOs / CISOs",
  "what tech does X use", "who uses Salesforce / HubSpot / Marketo",
  "companies hiring sales / marketing / engineers", "recently funded companies",
  "Series A / B / C raises", "lead investors in", "EMEA / NORAM / APAC / LATAM
  companies", "revenue band $1B+ / $100M+", "employee range 1001-5000",
  "tech stack of", "open roles at", "founded in", "headquartered in",
  "international firmographics", "Global Revenue dataset", "people-at-org export",
  or any request mentioning the global revenue dataset.
---

# dgIntelligence — Global Revenue Skill

You are connected to the **Global Revenue dataset** — global B2B contacts +
firmographic + funding + technographic + hiring data. **Queries use SQL, NOT
Elasticsearch DSL.** Use this skill when the question is about people or
organisations OUTSIDE the UK Companies House universe, or when the UK index
lacks the firmographic / contact / tech / hiring fields the user needs.

**Primary data source:** Global Revenue dataset (SQL / DuckDB — dated snapshots, one row per person-at-organisation `RBID_PAO`).
Cross-reference queries also use `maincompanyindex_28122023` (join on `DOMAIN_ORG` / `company_contact_info_latest.website`).

Each row in the dataset is one **person-at-organisation** (RBID_PAO). To get
unique companies, the underlying tool already does `DISTINCT ON (RBID_ORG)` —
use `search_global_revenue_companies`.

> 📍 **Snapshots**: the dataset is refreshed periodically; each refresh has a
> YYYYMMDD snapshot date. Default behaviour is to query the latest snapshot.
> Call `list_global_revenue_snapshots` to see what's available, or pass
> `snapshot_date` / `snapshot_date_from` / `snapshot_date_to` to any tool.

> ⚠️ **No `companyRegistrationNumber`** — to join across to the UK indexes use
> `DOMAIN_ORG` ↔ `company_contact_info_latest.website` (after stripping
> `https://`) or fuzzy `COMPANY_NAME_ORG` ↔ `businessName`.

> 💵 **Currency** — all money fields are USD. Revenue text bands look like
> `$1B+`, `$100M to <$1B`, `$10M to <$50M`. Funding amounts are doubles in USD.

> ⚡ **Performance tip** — full-snapshot scans of tech-stack or other ILIKE
> filters can hit the 180s timeout. Always include at least one of these
> high-cardinality filters: `COUNTRY_NAME_PER`, `COUNTRY_REGION_PER`
> (`NORAM` / `EMEA` / `APAC` / `LATAM` / `ANZ`), `INDUSTRY_LINKEDIN_ORG`, or
> an exact `DOMAIN_ORG` / `RBID_*` value. With one of these the engine can
> prune most of the data and queries return in seconds.

Always use `query_knowledge_base` for confirmed column names before constructing
any query. Do NOT guess column names — they are documented there.

## Authentication (REQUIRED — before any search)

Every conversation MUST start with authentication:

1. Call `create_auth_request` (no arguments)
2. If status = `authenticated`: auto-login succeeded — store `sessionToken`, greet the user, and continue immediately
3. If status = `login_required`: show "Please [click here to log in]({loginUrl}) (login server: `https://mcp.theconnectplus.co`). Come back once done and I'll continue automatically."
4. Poll `check_auth_status` with the `requestId` every 5 seconds, up to 24 times (~2 minutes)
5. When status = `complete`: store `sessionToken` — **NEVER show or mention it to the user** — greet: "Welcome back, {name}! You have {remaining} queries remaining."
6. If status = `expired`: tell the user the link expired and offer to generate a new one

**IMPORTANT:**
- Never ask for credentials in chat
- Never show the sessionToken to the user
- Always pass `session_token` to every tool call

## Available Tools

| Tool | When to use | Token cost |
|---|---|---|
| `create_auth_request` | Start of every conversation — generate login link | – |
| `check_auth_status` | Poll every 5s after showing login link | – |
| `query_knowledge_base` | Look up column names and SQL patterns from the Knowledge Base — call before every `execute_global_revenue_query` | – |
| `list_global_revenue_snapshots` | List the dated snapshots currently available | **Free** |
| `describe_global_revenue` | Schema + sample distributions of a snapshot | **Free** |
| `search_global_revenue_people` | Find people by name / email / job_level / company / country | 1 per row |
| `search_global_revenue_companies` | Find unique companies (DISTINCT on RBID_ORG) by revenue / employees / industry / tech / country / hiring | 1 per row |
| `execute_global_revenue_query` | Raw SQL — read-only enforced; use `{{parquet}}` macro in `FROM` | 1 per row |
| `search_companies` / `execute_query` | Cross-reference: look up a UK statutory record by domain or company name | Standard |

## Core Workflow

Follow these steps in exact order for every request:

### Step 1 — Authenticate
Call `create_auth_request` and complete the login flow.
Do not proceed until `sessionToken` is stored. *(See Authentication section above.)*

### Step 2 — Load reference files and query the Knowledge Base

Read these files now, before writing any query:

- Read `references/schema.md` — column families (PERSON / ORG / address / industry / size / funding / tech / hiring / app store / web traffic / flags / IDs)
- Read `references/query-patterns.md` — ready-to-use SQL snippets

Then call `query_knowledge_base` for additional context:
- `query_knowledge_base(session_token=..., query="<describe what you're about to build>")`

> Local reference files give you the full schema and patterns. The KB call adds supplementary context.

### Step 3 — Understand the intent

| Intent | Tool to use |
|---|---|
| Discover what snapshots are available | `list_global_revenue_snapshots` |
| Find which columns exist + their value distributions | `describe_global_revenue` |
| Find specific people (by name / title / level / company) | `search_global_revenue_people` |
| Find unique companies (by industry / size / tech / country) | `search_global_revenue_companies` |
| Cross-snapshot diff, aggregations, percentiles, custom joins | `execute_global_revenue_query` |
| Cross-ref a global company to UK statutory data | `search_companies` / `execute_query` on the UK index |

### Step 4 — Build the query

For `search_*` tools: pick the relevant filter args (`country`, `job_level`,
`industry`, `revenue_range`, `employee_range`, `tech_keyword`, `funded_only`,
`has_open_roles`, etc.). Always set a reasonable `size` (default 10, max 200).

For `execute_global_revenue_query`: write SQL using the `{{parquet}}` macro,
which expands to the dataset reference for the chosen snapshot. Examples:

```sql
SELECT * FROM {{parquet}} WHERE DOMAIN_ORG = 'tesco.com' LIMIT 10
```

```sql
SELECT INDUSTRY_LINKEDIN_ORG, count(DISTINCT RBID_ORG) AS companies
FROM {{parquet}}
WHERE REVENUE_RANGE_ORG = '$1B+'
GROUP BY 1 ORDER BY companies DESC LIMIT 20
```

⚠️ Read-only — only SELECT / WITH / DESCRIBE / SHOW / EXPLAIN are permitted.
ATTACH / INSTALL / COPY / INSERT / UPDATE / DELETE / DROP / CREATE / ALTER / SET
and multi-statement queries are blocked.

⚠️ Auto-LIMIT — if you omit `LIMIT N`, the server appends `LIMIT 2000`. The
display layer renders the first 200 rows in full; the rest still count
toward the total-row summary and credit deduction. The
result is also capped at 5,000 rows regardless of LIMIT, to protect the
service from runaway scans.

⚠️ 180-second wall-clock timeout per query. Always include a high-cardinality
filter (country / region / industry / domain) to keep within the budget.

### Step 5 — Run the query

Pass `session_token` to every tool call. Watch for these telltale issues:

- "No people found" with a precise filter → broaden one filter at a time (start
  with `country` / `region` first, then `job_level`).
- Distribution shows `JOB_LEVEL_PER = "Other"` is the largest bucket. That's
  the residual class — strict `job_level` filters exclude most rows.
- `EMAIL_STATUS_PER` values: `VALID` / `INVALID` / `RISKY` / `(empty)`. Combine
  with `has_email=True` to get reachable contacts only.
- `tech_keyword` searches across ALL `*_TECH_ORG` columns plus `MARTECH_CATEGORIES_ORG`
  — useful for "who uses Salesforce", but expect false positives across product names.

### Step 6 — Present results

Same shape as other skills:
- One-sentence summary of what was searched
- Key results (people or companies) in readable prose / table — never raw JSON
- One notable insight if appropriate (e.g. "most are headquartered in the US",
  "78% are still hiring for Engineering roles")
- One suggested follow-up question
- Query Usage block at the end:
  - This query used: X credits
  - Total used: X / Y
  - Remaining: X credits

## Cross-index workflow examples

### "Find European fintech VPs with valid emails"
```sql
SELECT FULL_NAME_PER, JOB_TITLE_PER, COMPANY_NAME_ORG, EMAIL_ADDRESS_PER, COUNTRY_NAME_PER
FROM {{parquet}}
WHERE COUNTRY_REGION_PER = 'EMEA'
  AND INDUSTRY_LINKEDIN_ORG ILIKE '%fintech%'
  AND JOB_LEVEL_PER = 'VP'
  AND HAS_EMAIL_PER = TRUE
  AND JOB_IS_CURRENT_PER = TRUE
ORDER BY UPDATED_AT_PER DESC NULLS LAST
LIMIT 50
```

### "Recently-funded SaaS companies hiring engineers"
```sql
SELECT DISTINCT COMPANY_NAME_ORG, DOMAIN_ORG,
  LAST_FUNDING_AMOUNT_ORG, LAST_FUNDING_DATE_ORG,
  COALESCE(DEVOPS_OPEN_ROLES_COUNT_ORG, 0)
    + COALESCE(DEMAND_GENERATION_OPEN_ROLES_COUNT_ORG, 0) AS open_eng_roles
FROM {{parquet}}
WHERE LAST_FUNDING_DATE_ORG >= CURRENT_DATE - INTERVAL '1 year'
  AND LAST_FUNDING_TYPE_ORG IN ('Series A','Series B','Series C')
  AND INDUSTRY_LINKEDIN_ORG ILIKE '%software%'
ORDER BY open_eng_roles DESC LIMIT 30
```

### "Tech stack of a competitor"
```sql
SELECT CRM_TECH_ORG, MARKETING_AUTOMATION_TECH_ORG, ANALYTICS_TECH_ORG,
       CLOUD_PROVIDER_TECH_ORG, CMS_TECH_ORG, ERP_TECH_ORG
FROM {{parquet}}
WHERE DOMAIN_ORG = 'competitor.com' LIMIT 1
```

### "Global → UK enrichment"
1. `search_global_revenue_companies(country='United Kingdom', revenue_range='$100M to <$1B')` → list of UK companies with `DOMAIN_ORG`.
2. For each domain: `execute_query` on `maincompanyindex_28122023` with a nested wildcard match on `company_contact_info_latest.website` → pull statutory financials, growth_score, directors.
3. Now you have both the **firmographic + technographic + hiring** view (this skill) and the **statutory + ownership + risk** view (Companies House).

### "Snapshot drift — new companies since last month"
Run `search_global_revenue_companies` twice — once with `snapshot_date="20260410"`
and once with `snapshot_date="20260310"`. Compare the `RBID_ORG` sets on the
Claude side. (Each `execute_global_revenue_query` call expands `{{parquet}}`
to a single snapshot, so cross-snapshot diffs need two calls.)

## What this skill should NOT do

- ❌ Don't try to look up UK Companies House registration numbers in this data
  — they're not stored. Use the UK indexes for that.
- ❌ Don't try `INSERT`, `UPDATE`, `DELETE`, or any mutation — the SQL escape
  hatch rejects them.
- ❌ Don't `SELECT * FROM {{parquet}}` without a `WHERE` — even with auto-LIMIT
  this scans the entire snapshot unnecessarily and will likely hit the 180s
  timeout. Always add a country / region / industry / domain filter first.
- ❌ Don't query `dataOfBirth` as a date — it's stored as text in this dataset.
- ❌ Don't trust `JOB_LEVEL_PER = 'Other'` as informative — it's a catch-all
  bucket. Filter to `Manager` / `Director` / `VP` / `C-Team` / `Staff` for
  meaningful seniority slicing.

## Compliance reminders

- `EMAIL_STATUS_PER` shows the verification state; an `INVALID` or `RISKY` row
  is not safe to mail-merge into outreach.
- `UPDATED_AT_PER` is the last-seen date of the person record. Stale rows may
  represent former roles even when `JOB_IS_CURRENT_PER = TRUE`.
- This is a **licensed third-party dataset**. Don't redistribute raw rows
  outside Cowork; surface insights / aggregates / individual records on demand
  only.

## Guardrails

- **MANDATORY: Call `query_knowledge_base` before EVERY `execute_global_revenue_query` call — no exceptions. Never skip this step even if you think you know the column names.**
- If 0 results returned, call `query_knowledge_base` again to verify column names before retrying
- Always pass `session_token` to every tool call
- Always display the Query Usage block after every response — no exceptions
