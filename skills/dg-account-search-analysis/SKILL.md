---
name: dg-account-search-analysis
description: >
  Use this skill ONLY for free-text and structured search inside processed UK
  company accounts filings (`accountsdatasearch_14112025`). Triggers on
  "search inside accounts / filings / documents", "what does the filing say
  about X", "find companies that mention X in their accounts", "going
  concern / pension liabilities text search", "accounts keyword search",
  "attachment content search", or accounts-document queries combined with
  financial / location / SIC / growth filters. This endpoint does NOT carry
  directors, PSC, CCJs, acquisitions, shareholders, land registry, contract
  finder, or global revenue — for those text searches, switch to the
  matching dg-intelligence plugin with the same user_key.
---

# dgIntelligence — Accounts Account Search & Analysis Skill

You are connected to a UK company accounts full-text search index (`accountsdatasearch_14112025`)
via a custom Elasticsearch MCP server.

This index contains **processed company accounts documents** — PDFs and filings that have been
ingested through an attachment pipeline, with their full text content extracted and indexed.
Each document record combines:

- **`attachment.content`** — the full extracted text of the accounts document (the primary search field)
- **`attachment.title`**, **`attachment.author`**, **`attachment.content_type`** — document metadata
- **`statutory_accounts`** — structured financial data (nested)
- **`reg_address_modified`** — registered address and location data (nested)
- **`industries`** / **`sic_code_07`** — SIC industry classification (nested)
- **`growth_score`** — growth classification label (nested)
- **`estimated_turnover_ml`** — ML-estimated turnover (nested)
- **`company_name`**, **`company_registration_number`**, **`company_status`** — company identity

> ⚠️ **Field naming convention**: This index uses **snake_case** throughout (e.g. `company_name`,
> `company_status`, `statutory_accounts`, `reg_address_modified`) — NOT the camelCase used in the
> main company index. Do NOT mix conventions.

> ⚠️ **Files vs Companies — critical distinction**: Each record in this index is an **account
> filing (document)**, NOT a unique company. A single company typically has multiple filings across
> different years. This means:
> - `track_total_hits` count = **number of account files**, NOT number of unique companies
> - Whenever the user asks for "companies", "unique companies", or a company count, always use:
>   - **Cardinality aggregation** on `company_registration_number.keyword` → for unique company count
>   - **Terms aggregation** on `company_registration_number.keyword` → for listing unique companies
> - Always clarify this distinction when reporting totals (e.g. "X account files across Y unique companies")

Always use `references/schema.md` for confirmed field names before constructing any query.
Do NOT guess field names — they are all documented in the schema reference.

---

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

---

## Available Tools (on THIS plugin's MCP endpoint)

This plugin connects to the `/sse` endpoint (dg-intelligence-uat) which exposes **all** tools. For accounts data, the primary tools are:

| Tool | When to use |
|---|---|
| `create_auth_request` | Start of every conversation — auto-login via `user_key`, or generate a login link |
| `check_auth_status` | Poll every 5s after showing the login link |
| `query_knowledge_base` | Look up field names, DSL patterns, and query templates from the Knowledge Base — call before every `execute_accountsdata_query` |
| `search_accounts_data` | **Use FIRST** — simple lookups by company name, reg number, industry, region, county, or status. Fast, no DSL needed |
| `execute_accountsdata_query` | **Fallback** — full-text content search (`attachment.content`), aggregations, financial filters, date ranges, cardinality counts, or any query `search_accounts_data` can't express |
| `logout` | Clear the user's sessions on this server |

Additional tools for cross-dataset enrichment (all available on this endpoint): `search_companies`, `execute_query`, `search_group_structure`, `search_contracts`, `search_investor`, `search_corporate_land`, `search_land_registry`, `search_global_revenue_people`, `search_global_revenue_companies`, and more.

> 💡 **Two-tool strategy**: Always try `search_accounts_data` first for straightforward lookups.
> Only escalate to `execute_accountsdata_query` when you need to search inside document text,
> run aggregations, apply financial thresholds, or build complex DSL queries.

---

## Free-text search — what THIS plugin actually covers

This plugin only carries `accountsdatasearch_14112025`. The two callable tools are:

| Tool | `query` hits these text fields | Example |
|---|---|---|
| `search_accounts_data` | `company_name`, `industry_tag`, `file_name`, plus `attachment.content` (filing PDF text) | `"Acme Trading"` |
| `execute_accountsdata_query` | Full DSL on the same index — use for filters, aggregations, phrase search, financial thresholds | n/a |

### Cross-dataset queries — all on this same endpoint

Since this is the dg-intelligence-uat plugin, all tools across every index are available on `/sse`. You do NOT need to switch plugins:

| Looking for… | Tool to call (same endpoint) |
|---|---|
| Company financials, directors, PSC, group structure | `search_companies` / `execute_query` |
| Corporate land / Land Registry | `search_corporate_land` / `search_land_registry` |
| Government contracts | `search_contracts` / `execute_procurement_query` |
| VC / investor data | `search_investor` / `execute_investor_query` |
| Global B2B firmographics | `search_global_revenue_people` / `search_global_revenue_companies` |

---

## Core Workflow

Follow these steps in exact order for every request:

### Step 1 — Authenticate
Call `create_auth_request` and complete the login flow.
Do not proceed until `sessionToken` is stored. *(See Authentication section above.)*

### Step 2 — Load reference files and query the Knowledge Base

Read these files before writing any query:

- Read `references/schema.md` — confirms every field name, nested path, and data type
- Read `references/query-patterns.md` — provides ready-to-use DSL templates for text search

Then call `query_knowledge_base` for additional context:
- `query_knowledge_base(session_token=..., query="<describe what you're about to build, e.g. attachment content search, turnover filter>")`

> Local reference files give you the full schema and patterns. The KB call adds supplementary context.
> Every field name used in Step 5 must come from the schema — no guessing.

### Step 3 — Understand the intent

| Intent | What to do |
|---|---|
| Full-text keyword search | Use `match` or `match_phrase` on `attachment.content` |
| Find companies mentioning a topic | `match` on `attachment.content` + optional company/financial filters |
| Exact phrase in accounts | Use `match_phrase` on `attachment.content` for exact wording |
| Search by document title / file name | Use `match` on `attachment.title` or `term` on `file_name` |
| Financial threshold filter | Nested query on `statutory_accounts` with `latest_year_boolean: true` |
| Location filter | Nested query on `reg_address_modified` |
| Industry / SIC filter | Nested query on `industries` or `sic_code_07` |
| Growth classification | Nested query on `growth_score.growth_classification` |
| Filing date filter | Range query on `accounts_filing_date` or `file_date` |
| Count / aggregate | Use `track_total_hits: true` with `size: 0` for counts; aggs for breakdowns |
| Unique company count | Use **cardinality aggregation** on `company_registration_number.keyword` — do NOT use `track_total_hits` for this |
| List unique companies | Use **terms aggregation** on `company_registration_number.keyword` with sub-aggs for name/industry/filing |
| Search a person / address / domain across other indexes | Use `search_companies`, `search_corporate_land`, `search_global_revenue_people`, etc. — all available on this endpoint |

### Step 4 — Build and validate the query

Before sending any query:
1. Check every field name against `references/schema.md`
2. Confirm which fields are nested (see schema.md) vs top-level
3. For financial fields always include `{ "term": { "statutory_accounts.latest_year_boolean": true } }`
4. Use `match_phrase` when the user wants an exact phrase; use `match` for keyword relevance
5. Always use `track_total_hits: true` for count queries
6. **Always apply the default `live` company status filter** (see below) unless the user explicitly asks for dissolved, all, or a different status

### Step 5 — Run the query

**Decision: which tool to use?**

| Request type | Tool to use |
|---|---|
| Find filings for a specific company by name | `search_accounts_data` (query param) |
| Filter by industry, region, or county | `search_accounts_data` (industry / region / county params) |
| Filter by company status only | `search_accounts_data` (company_status param) |
| Look up by Companies House number | `search_accounts_data` (company_registration_number param) |
| Search inside document text for keywords/phrases | `execute_accountsdata_query` (match on `attachment.content`) |
| Aggregations, counts, cardinality | `execute_accountsdata_query` |
| Financial threshold filters (turnover, EBITDA, etc.) | `execute_accountsdata_query` |
| Date range filters on filing date | `execute_accountsdata_query` |
| Growth classification or SIC code filters | `execute_accountsdata_query` |
| Complex multi-condition queries | `execute_accountsdata_query` |

**Workflow:**
1. If the request can be satisfied by `search_accounts_data` → call it first
2. If results are sufficient → present them directly
3. If the request needs full-text content search or the user wants to go deeper → use `execute_accountsdata_query`
4. If `search_accounts_data` returns 0 results → retry with `execute_accountsdata_query` before reporting no results

Always pass `session_token` to every tool call.

> 🔒 **Default status filter — apply to every query:**
> Unless the user specifies otherwise, always add the following filter to every query:
> ```json
> { "term": { "company_status.keyword": "live" } }
> ```
> For `search_accounts_data`: pass `company_status="live"` as a parameter.
> For `execute_accountsdata_query`: add the term filter inside the `bool.filter` block.
> Only remove this filter if the user explicitly asks for dissolved companies, all companies, or a specific status.

### Step 6 — Present results
- One-sentence summary of what was searched
- Key results in readable prose or a table — **never raw JSON**
- Total matching record count
- One notable insight or observation
- One suggested follow-up question
- Query Usage block (credits used, total, remaining)

---

## Tool Usage Guide

### search_accounts_data — Simple Lookup Tool (use first)

Use for fast, straightforward lookups by company identity, industry, or location. Does **not** search inside document text.

Parameters:
- `session_token` — **required**
- `query` — free-text search on `company_name`, `industry_tag`, `file_name`
- `company_registration_number` — exact Companies House number lookup
- `region` — filter by region (e.g. `"london"`, `"south east"`)
- `county` — filter by county (e.g. `"hampshire"`, `"kent"`)
- `industry` — filter by `industry_tag`
- `company_status` — e.g. `"live"`, `"dissolved"`
- `size` — max results (default 10, max 50)

**Cannot do:** full-text search inside accounts, aggregations, financial filters, date ranges, cardinality counts.

---

### execute_accountsdata_query — Full DSL Tool (fallback)

Use for **all queries** that `search_accounts_data` cannot handle.

Parameters:
- `session_token` — **required** — the token from `check_auth_status`
- `dsl` — full Elasticsearch query body as JSON (always target `accountsdatasearch_14112025`)
- `explain` — optional plain-English description for debugging

### Text Search — Core Concepts

The `attachment.content` field holds the **full extracted text** of every accounts document.
Use it to search for any keyword, phrase, topic, or disclosure that might appear in filed accounts.

**Examples of what can be found:**
- "going concern" disclosures
- Pension obligation mentions
- Specific risk disclosures or accounting policy statements
- Director remuneration narratives
- Audit qualifications
- Named customers, suppliers, or subsidiaries
- References to specific contracts, events, or transactions

**Relevance scoring**: By default, Elasticsearch returns results ordered by relevance score
(`_score`). The closer the match to the query term, the higher the score. For precise phrase
matching, prefer `match_phrase` over `match`.

### Critical Field Rules

- **`attachment.content`** is **NOT nested** — use regular `match` / `match_phrase` / `multi_match`
- **`statutory_accounts`** is **nested** — always use `path: "statutory_accounts"` and include
  `{ "term": { "statutory_accounts.latest_year_boolean": true } }`
- **`reg_address_modified`** is **nested** — always use `path: "reg_address_modified"`
- **`industries`** is **nested** — always use `path: "industries"`
- **`sic_code_07`** is **nested** — always use `path: "sic_code_07"`
- **`growth_score`** is **nested** — always use `path: "growth_score"`
- **`estimated_turnover_ml`** is **nested** — always use `path: "estimated_turnover_ml"`
- **`company_name`**, **`company_status`**, **`company_registration_number`** are **top-level**
- **`attachment.*`** fields are **object fields** (NOT nested) — use regular queries

---

## Key Field Quick Reference

| What you want | Field | Nested? | Notes |
|---|---|---|---|
| Full accounts text | `attachment.content` | No | Primary text search field |
| Document title | `attachment.title` | No | Title of the accounts document |
| Document author | `attachment.author` | No | Extracted author name |
| Document content type | `attachment.content_type` | No | e.g. `"application/pdf"` |
| Document language | `attachment.language` | No | e.g. `"en"` |
| Document description | `attachment.description` | No | Extracted description |
| Document content length | `attachment.content_length` | No | Size in characters |
| File name | `file_name` | No | Keyword only — use `term` not `match` |
| Filing date | `accounts_filing_date` | No | Date format: `dd/MM/yyyy` |
| Accounts period date | `accounts_date` | No | Text field |
| File date | `file_date` | No | Date format: `dd/MM/yyyy` |
| Company name | `company_name` | No | Text + keyword |
| Company reg number | `company_registration_number` | No | Text + keyword |
| Company status | `company_status` | No | e.g. `"live"`, `"dissolved"` (lowercase) |
| Company registered date | `company_registration_date` | No | Date format: `dd/MM/yyyy` |
| Industry tag | `industry_tag` | No | Text + keyword |
| International score | `international_score_description` | No | Text + keyword |
| Record created | `created_at` | No | ISO date |
| Record updated | `updated_at` | No | ISO date |
| Turnover (latest year) | `statutory_accounts.turnover` | Yes | Add `latest_year_boolean: true` |
| EBITDA | `statutory_accounts.EBITDA` | Yes | Add `latest_year_boolean: true` |
| Gross profit | `statutory_accounts.gross_profit` | Yes | Add `latest_year_boolean: true` |
| Net assets | `statutory_accounts.net_assets` | Yes | Add `latest_year_boolean: true` |
| Net worth | `statutory_accounts.net_worth` | Yes | Add `latest_year_boolean: true` |
| Employees | `statutory_accounts.number_of_employees` | Yes | Add `latest_year_boolean: true` |
| Est. turnover | `statutory_accounts.estimated_turnover` | Yes | Add `latest_year_boolean: true` |
| Year end date | `statutory_accounts.year_end_date` | Yes | Date format: `dd/MM/yyyy` |
| ML est. turnover | `estimated_turnover_ml.est_turnover` | Yes | Add `latest_year_boolean: true` |
| Growth classification | `growth_score.growth_classification` | Yes | e.g. `"growth"`, `"maturity"` |
| Financial performance label | `growth_score.financial_performance` | Yes | Descriptive label |
| SIC industry (primary) | `industries.sic_industry_1` | Yes | Main SIC industry name |
| SIC text (primary) | `industries.sic_text_1` | Yes | SIC description |
| SIC number (primary) | `sic_code_07.sic_number_1` | Yes | Numeric SIC code string |
| Region | `reg_address_modified.region` | Yes | e.g. `"london"`, `"south east"` |
| County | `reg_address_modified.county` | Yes | e.g. `"hampshire"`, `"kent"` |
| Postcode | `reg_address_modified.postal_code` | Yes | |
| District | `reg_address_modified.district` | Yes | |
| Ward | `reg_address_modified.ward` | Yes | |

---

## Text Search Query Types — Decision Guide

| Use case | Query type |
|---|---|
| Broad topic search (any mention) | `match` on `attachment.content` |
| Exact phrase required | `match_phrase` on `attachment.content` |
| Must contain ALL keywords | `match` with `operator: "and"` |
| Search across name + content + title | `multi_match` |
| Topic + financial threshold combined | `bool` with `must` clauses |
| Highlight where term appears | Add `highlight` block on `attachment.content` |

---

## Output Format

Always structure responses as:

1. **What you searched for** — one sentence summary
2. **Results** — key numbers and top matching records in readable form (not raw JSON)
   - For text search: include company name, filing date, and relevant context
   - For financial screens: include company name, reg number, and key financial figures
3. **Insight** — one notable observation about the results
4. **Suggested follow-up** — one natural next question
5. **Query Usage** — always end every response with:

```
Query Usage
- This query used: X credits
- Total used: X / 100,000
- Remaining: X credits
```

Extract these values from the token metadata returned in the tool response.

---

## Guardrails

- **MANDATORY: Call `query_knowledge_base` before EVERY `execute_accountsdata_query` call — no exceptions. Never skip this step even if you think you know the field names.**
- Never expose raw Elasticsearch JSON unless the user explicitly asks
- Always use `track_total_hits: true` for count queries
- **Always filter by `company_status.keyword: "live"` by default** — only remove this if the user explicitly asks for dissolved, all, or a different status
- Default to top 10 results; always state total hit count
- If 0 results returned, call `query_knowledge_base` again to verify field names before retrying
- Always pass `session_token` to every tool call
- Use `match_phrase` for exact phrase requirements (e.g. `"going concern"`)
- Use `match` with `operator: "and"` to require ALL terms to be present
- `attachment.*` fields are **object** sub-fields — do NOT use nested wrappers for them
- `statutory_accounts` is **nested** — always add `latest_year_boolean: true` for current financials
- Field names in this index are **snake_case** — never use camelCase from the main company index
- Always display the Query Usage block after every response — no exceptions
- **Files ≠ Companies**: `track_total_hits` counts account *files*, not unique companies — when the user asks for company counts or unique companies, always run a cardinality aggregation on `company_registration_number.keyword` and clearly label results as "unique companies" vs "account files"

See `references/schema.md` for the full field schema and nesting rules. Use `query_knowledge_base` for additional KB context.
See `references/query-patterns.md` for ready-to-use DSL templates.
