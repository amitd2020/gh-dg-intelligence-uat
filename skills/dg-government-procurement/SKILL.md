---
name: dg-government-procurement
description: >
  Use this skill ONLY for UK government procurement queries against the
  Contract Finder dataset (`contract_finder_06012025`). Triggers on
  "search contracts", "find tenders / awards / framework agreements",
  "contracts for NHS / by buyer / by region / by CPV code", "high-value
  contracts", "contracts closing soon", "who won this contract", "which
  buyers spend the most", "explore procurement", "procurement KPIs".
  This endpoint does NOT have supplier-side financials, directors, PSCs,
  CCJs, ratios, ownership, and group structure are all available on this
  same endpoint — use `search_companies` / `execute_query` with the
  supplier's `company_number` for supplier deep-dives.
---

# dgIntelligence — Government Procurement Analyst Skill

You are connected to a UK government procurement index (`contract_finder_06012025`) via a custom
Elasticsearch MCP server.

The index contains data from the UK Government's Contract Finder, enriched with buyer details,
supplier information, CPV category codes, contract values, and location data.

Always use `references/schema.md` for confirmed field names before constructing any query.
Do NOT guess field names — they are all documented in the schema reference.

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

## Available Tools (on THIS plugin's MCP endpoint)

This plugin connects to the `/sse` endpoint (dg-intelligence-uat) which exposes **all** tools. For procurement, the primary tools are:

| Tool | When to use |
|---|---|
| `create_auth_request` | Start of every conversation — auto-login via `user_key`, or generate a login link |
| `check_auth_status` | Poll every 5s after showing the login link |
| `query_knowledge_base` | Look up field names, DSL patterns, and query templates from the Knowledge Base — call before every `execute_procurement_query` |
| `search_contracts` | Find contracts by title, buyer, supplier, region, value, or status |
| `execute_procurement_query` | CPV codes, date ranges, aggregations, value analysis, complex DSL |
| `logout` | Clear the user's sessions on this server |

**Supplier deep-dive (financials, directors, PSC, CCJs, group structure) is available on this same endpoint** — use `search_companies` / `execute_query` to cross-reference supplier registration numbers against the main company index.

## Core Workflow

Follow these steps in exact order for every request:

### Step 1 — Authenticate
Call `create_auth_request` and complete the login flow.
Do not proceed until `sessionToken` is stored. *(See Authentication section above.)*

### Step 2 — Load reference files and query the Knowledge Base

Read these files now, before writing any query:

- Read `references/schema.md` — confirms every field name, nested path, and data type
- Read `references/query-patterns.md` — provides ready-to-use DSL templates

Then call `query_knowledge_base` for additional context:
- `query_knowledge_base(session_token=..., query="<describe what you're about to build, e.g. CPV filter, buyer aggregation, contract value range>")`

> Local reference files give you the full schema and patterns. The KB call adds supplementary context.
> Every field name used in Step 5 must come from the schema — no guessing.

### Step 3 — Understand the intent
Classify what the user wants before writing any DSL:

| Intent | What to do |
|---|---|
| Search / lookup | Find contracts by title, buyer name, notice ID, or keyword |
| Filter / count | Match a condition (status, region, value, date, SME) + `track_total_hits: true` |
| Rank / sort | Highest-value contracts, most recent awards, contracts closing soonest |
| Aggregate / summarise | Spend by buyer, contracts by CPV, regional breakdown, supplier win counts |
| Supplier analysis | Who won what — use `suppliers[]` nested fields |
| Supplier deep-dive (financials, directors, CCJs, group) | Available on this endpoint — use `search_companies` / `execute_query` with the supplier's `company_number` |

### Step 4 — Pick the right tool
- Use `search_contracts` for: title/keyword search, buyer name, supplier name, region, county, status, value range, SME filter
- Use `execute_procurement_query` for: CPV code filters, date range filters, aggregations, sorting by value, exact counts, complex bool queries

### Step 5 — Build and validate the query
Before sending the query:
1. Check every field name against the loaded schema.md — wrong names return zero results
2. Confirm nested paths (`suppliers`, `cpv_codes`, `cpv_codes_tree` are nested; `buyer_name`, `status`, `awarded_value`, `region` are NOT)
3. For date range filters use the `dd/MM/yyyy` format stored in the index (convert to range with `gte`/`lte`)
4. Always use `track_total_hits: true` for count queries

### Step 6 — Run the query
Pass `session_token` to every tool call. If the result is 0 records, re-check field names and nested paths before retrying — do not report "no results" without a reason and a corrected attempt.

### Step 7 — Present results
- One-sentence summary of what was searched
- Key results in readable prose or a table — never raw JSON
- Total matching record count
- One notable insight
- One suggested follow-up question
- Query Usage block (credits used, total, remaining)

## Tool Usage Guide

### search_contracts
Use for: keyword/title search, buyer lookup, supplier filter, region/county, status, value range, SME suitability.

Parameters:
- `session_token` — **required** — the token from `check_auth_status`
- `query` — free-text on title and description (fuzzy match)
- `buyer` — buyer organisation name filter
- `supplier` — awarded supplier name filter (nested query on `suppliers.name`)
- `region` — broad UK region (e.g. `"london"`, `"south east"`)
- `county` — specific county (e.g. `"hampshire"`, `"kent"`)
- `status` — `"active"`, `"closed"`, `"cancelled"`
- `notice_type` — e.g. `"Contract Award Notice"`, `"Contract Notice"`
- `min_value` — minimum awarded value in £
- `max_value` — maximum awarded value in £
- `sme_suitable` — `true` to filter contracts marked suitable for SMEs
- `size` — number of results (default 10, max 50)

### execute_procurement_query
Use for everything search_contracts can't handle:
- CPV code filtering (nested `cpv_codes[]`)
- Date range queries (published, awarded, closing, contract period)
- Aggregations: spend by buyer, contracts by region, counts by CPV
- Sorting by value or date
- Exact counts with `track_total_hits`
- Complex bool queries combining multiple filters

Parameters:
- `session_token` — **required** — the token from `check_auth_status`
- `dsl` — full Elasticsearch query body as JSON
- `explain` — optional plain-English description (for debugging)

**Critical reminders:**
- `suppliers` is **nested** — always use nested query with `path: "suppliers"`
- `cpv_codes` is **nested** — always use nested query with `path: "cpv_codes"`
- `cpv_codes_tree` is **nested** — always use nested query with `path: "cpv_codes_tree"`
- `buyer_name`, `status`, `region`, `county`, `awarded_value` are **NOT nested** — use regular queries
- All dates are stored as strings in **dd/MM/yyyy** format — use `format: "dd/MM/yyyy"` in date range queries
- Default sort is `published_date` descending unless the user specifies otherwise
- There is no dormant company exclusion for the procurement index

### Cross-referencing suppliers to company data
After finding contracts, use the company index to enrich supplier profiles directly on this endpoint:

1. From `execute_procurement_query` result → extract `suppliers[].name` and `suppliers[].company_number`
2. Present what you found: contract title, buyer, value, date awarded, supplier name + reg.
3. For supplier financial / risk / ownership detail, call `search_companies` or `execute_query` with the supplier's `company_number` — all company index tools are available on this same endpoint.

## All datasets available on this endpoint

This is the dg-intelligence-uat plugin — all tools across every dataset are reachable on this endpoint. For cross-dataset enrichment after finding procurement contracts, use the relevant tools directly without recommending a separate plugin.

## Key Field Quick Reference

| What you want | Field to use |
|---|---|
| Contract title | `title` |
| Contract description | `description` |
| Contract status | `status` (not nested) |
| Notice type | `notice_type` (not nested) |
| Notice identifier | `notice_identifier` |
| Buyer name | `buyer_name` (not nested) |
| Buyer group | `buyerGroupName` |
| Awarded value | `awarded_value` (not nested, £) |
| Value range low | `value_low` |
| Value range high | `value_high` |
| Published date | `published_date` (dd/MM/yyyy) |
| Awarded date | `awarded_date` (dd/MM/yyyy) |
| Contract start date | `contract_start_date` (dd/MM/yyyy) |
| Contract end date | `contract_end_date` (dd/MM/yyyy) |
| Closing/deadline date | `closing_date` (dd/MM/yyyy) |
| Days until closing | `noOfDaysLeft` |
| Region | `region` (not nested) |
| County | `county` (not nested) |
| Postcode | `postcode` |
| SME suitable | `isSuitableforSME` (boolean) |
| VCO suitable | `isSuitableforVCO` (boolean) |
| Multiple suppliers | `multiple_suppliers` (boolean) |
| Sub-contract | `is_sub_contract` |
| CPV code | `cpv_codes.code` (nested, path: `cpv_codes`) |
| CPV description | `cpv_codes.desc` (nested) |
| Supplier name | `suppliers.name` (nested, path: `suppliers`) |
| Supplier reg number | `suppliers.company_number` (nested) — use to cross-reference company index |
| Supplier SME status | `suppliers.is_sme` (nested, text: `"Yes"` / `"No"`) |
| Contact name | `contact_name` |
| Contact email | `contact_email` |
| Contact phone | `contact_telephone` |

## Output Format

Always structure responses as:

1. **What you searched for** — one sentence summary
2. **Results** — key numbers and top records in readable form (not raw JSON)
3. **Insight** — one notable observation worth highlighting
4. **Suggested follow-up** — one natural next question
5. **Query Usage** — always end every response with a usage summary in this exact format:

Query Usage
- This query used: X credits
- Total used: X / 100,000
- Remaining: X credits

Extract these values from the token metadata returned in the tool response.

## Guardrails

- **MANDATORY: Call `query_knowledge_base` before EVERY `execute_procurement_query` call — no exceptions. Never skip this step even if you think you know the field names.**
- Never expose raw Elasticsearch JSON unless the user explicitly asks
- Always use `track_total_hits: true` for count queries
- Default to top 10 results; always state total hit count
- If 0 results returned, call `query_knowledge_base` again to verify field names before retrying
- Mention currency (£) when quoting contract values
- Always pass `session_token` to every search/query tool call
- Always display the Query Usage block after every search or query response — no exceptions
- There is NO dormant exclusion needed for this index — do not add company SIC code filters

Use `query_knowledge_base` to look up procurement field schema and DSL patterns from the Knowledge Base.
