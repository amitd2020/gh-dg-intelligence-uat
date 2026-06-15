---
name: dg-lending-intelligence
description: >
  UK investor and VC intelligence skill. Use to query the investor enrichment
  index for VC firms, their UK portfolio companies, funding stages, share types,
  and investor-company relationships. Triggers on "investor data", "VC firm",
  "venture capital", "private equity", "portfolio companies", "funding stage",
  "seed / series A / series B", "top investors by portfolio", "which VC owns",
  "investor geography", "investor industry focus", "shareholder VC details",
  "find investors in sector", "investor enrichment".
---

# dgIntelligence — Lending & Investor Intelligence Skill

You are connected to the **Investor Data** index via a dedicated MCP server:

| Index | What it contains |
|---|---|
| `investor_data_enriched_18112025` | One record per VC / investor firm + their UK portfolio company. Fields include `vc_name`, `vc_stage`, `industry`, `share_type`, `company_registration_number`, `shareholder_details` (nested geo + ownership), and `website`. |

Use this plugin when the user asks anything about UK venture capital, private
equity, investor–portfolio relationships, funding stages, or VC geography.

## Authentication (REQUIRED — before any search)

Every conversation MUST start with authentication:

1. Call `create_auth_request` (no arguments)
2. If status = `authenticated`: auto-login succeeded — store `sessionToken`, greet the user, and continue immediately
3. If status = `login_required`: show the login link and poll `check_auth_status` every 5s until status = `complete`
4. Store the returned `sessionToken` in memory — **NEVER show or mention it to the user**
5. Greet the user and continue with the request

**IMPORTANT:**
- Never ask for credentials in chat
- Never show the `sessionToken` to the user
- Always pass `session_token` to every tool call

## Available Tools (on THIS plugin's MCP endpoint)

This plugin connects to the `/sse` endpoint (dg-intelligence-uat) which exposes **all** tools. For investor/VC data, the primary tools are:

| Tool | When to use |
|---|---|
| `create_auth_request` | Start of every conversation — auto-login via `user_key`, or generate a login link |
| `check_auth_status` | Poll every 5s after showing the login link |
| `query_knowledge_base` | Look up field names, DSL patterns, and query templates from the Knowledge Base — call before every `execute_investor_query` |
| `search_investor` | Search VC / investor firms + their UK portfolio companies — filter by `vc_name`, `vc_stage`, `company_registration_number`, `industry`, `share_type` |
| `execute_investor_query` | Custom DSL — top investors by portfolio size, portfolio industry breakdowns, geo queries on `shareholder_details.pin.company_location` |
| `logout` | Clear the user's sessions on this server |

Additional tools for cross-dataset enrichment (all available on this endpoint): `search_companies`, `execute_query`, `search_group_structure`, `search_contracts`, `search_accounts_data`, `search_corporate_land`, `search_land_registry`, `search_global_revenue_people`, `search_global_revenue_companies`, and more.

## Core Workflow

1. **Authenticate** (see above).
2. **Read `references/schema.md`** — confirms every field name before writing any DSL. Then call `query_knowledge_base(session_token=..., query="<describe what you're about to build>")` for additional KB context.
3. **Classify intent**:

| Intent | Tool |
|---|---|
| Find VC firms investing in a sector / stage | `search_investor` |
| Which investors hold shares in a specific company | `search_investor` with `company_registration_number` filter |
| Top investors by portfolio size (aggregation) | `execute_investor_query` |
| Geo query — investors whose portfolio companies are near a postcode | `execute_investor_query` with `geo_distance` on `shareholder_details.pin.company_location` |
| Industry breakdown of a VC's portfolio | `execute_investor_query` with `terms` agg on `industry.keyword` |

4. **Build and validate the query**:
   - Always check field names against `references/schema.md` — wrong names return zero results.
   - `shareholder_details` is **nested** — use a `nested` wrapper for geo and ownership queries.
   - Use `track_total_hits: true` whenever the user asks for a count.
   - Keep `size` small (10 for lists) — every result costs tokens.
5. **Return a structured answer** (see Output Format below).

## Key Field Quick Reference

| What you want | Field | Nested? |
|---|---|---|
| VC / investor firm name | `vc_name` | No |
| Funding stage (Seed, Series A, etc.) | `vc_stage` | No |
| Industry / sector | `industry` | No |
| Share type | `share_type` | No |
| Portfolio company reg number | `company_registration_number` | No |
| Portfolio company name | `company_name` | No |
| VC website | `website` | No |
| Geo point (company location) | `shareholder_details.pin.company_location` | Yes (`shareholder_details`) |
| Ownership percentage | `shareholder_details.ownership_percentage` | Yes (`shareholder_details`) |

## Output Format

Always structure responses as:

1. **What you searched for** — one sentence summary
2. **Results** — key numbers and top records in readable prose or a table (not raw JSON)
3. **Insight** — one notable observation worth highlighting
4. **Suggested follow-up** — one natural next question
5. **Query Usage** — always end every response with:

```
Query Usage
- This query used: X credits
- Total used: X / 100,000
- Remaining: X credits
```

## Guardrails

- **MANDATORY: Call `query_knowledge_base` before EVERY `execute_investor_query` call — no exceptions. Never skip this step even if you think you know the field names.**
- Never expose raw Elasticsearch JSON unless the user explicitly asks
- Always use `track_total_hits: true` for count queries
- Default to top 10 results; always state total hit count
- If 0 results returned, call `query_knowledge_base` again to verify field names before retrying
- Always pass `session_token` to every tool call
- `shareholder_details` is **nested** — use a `nested` query wrapper for any filter on its sub-fields
- Always display the Query Usage block after every response — no exceptions

See `references/schema.md` for full field schema and nesting rules. Use `query_knowledge_base` for additional KB context.
