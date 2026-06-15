---
name: dg-gender-index-report
description: >
  Populate a DataGardener "Gender Index" monthly insights workbook with fresh figures
  pulled from the UK companies index. The user attaches an existing Gender Index .xlsx
  template (with month headers in row 2 and labelled tables for Industry / Region /
  Risk / Turnover) and names the target month — the skill fills in Active / Female-Owned /
  Male-Owned totals plus the four Female-Owned breakdown tables. Triggers on
  "gender index report", "populate gender index", "gender index for [month]",
  "monthly gender breakdown", "fill in gender index xlsx", "update gender index template",
  "female-owned vs male-owned report", "add [month] data to gender index",
  "refresh gender index workbook", or any request to refresh a Gender Index template
  for a specific month from the dg-intelligence index.
---

# Gender Index Report Skill

This skill populates a Gender Index monthly workbook with live UK company data —
Active company totals, Female-Owned and Male-Owned counts, and four breakdown tables
(Industry, Region, Risk, Turnover).

## Workbook layout (tab: Gender Index)

| Row | Content |
|---|---|
| 2 | Month-header row — labels in cols C+ |
| 3 | Active Companies |
| 4 | Female-Owned Businesses |
| 5 | Male-Owned Businesses |
| 12–32 | 21 SIC section rows (A–U) — Female labels col A + counts B/C, **Male labels col E + counts F/G** |
| 39–50 | 12 UK regions — Female cols B/C, Male cols F/G (same row labels in cols A and E) |
| 57–61 | Risk bands (Very Low / Low / Moderate / High / Very High) — same labels both sides |
| 68–74 | Turnover bands — same labels both sides |

### ⚠ Critical: Industry table has TWO label columns

The Industry breakdown (rows 12–32) is the **only** table where the Female and Male
sides use **different row orderings**:

- **Female side** — SIC section labels in column **A**, sorted ascending by Female count.
- **Male side** — SIC section labels in column **E**, sorted ascending by **Male** count.

The same section letter therefore lives on **different rows** in the two sides
(e.g. F-Construction sits near the bottom on the Male side because it's the largest
Male sector, but mid-table on the Female side). When writing male counts you MUST
key off the column E label for the row, NOT the column A label, or every male count
will land next to the wrong section.

This is encoded in `queries.py` → `WORKBOOK_LAYOUT["industry"]["male_label_col"] = 5`
and consumed in `populate.py` → `_write_breakdown_table` via `male_label_col`.

The Region / Risk / Turnover tables have identical labels in cols A and E, so
`male_label_col` is omitted and the script falls back to `label_col` for both sides.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | These instructions. |
| `queries.py` | User-editable: cohort filters (Female = `female owned` tag, Male = `founded_by = male`), breakdown aggs, workbook layout. |
| `populate.py` | Orchestrator — emits queries, applies results, writes workbook. |

## Workflow

### Step 1 — Authenticate
Call `create_auth_request` and complete the login flow exactly as documented in the
`dg-business-intelligence` skill. Store the `sessionToken` silently.

### Step 2 — Confirm month (and male breakdowns, optionally)

Do NOT ask the user which "Male-Owned definition" to use. Male-Owned is fixed:
it is the `founded_by = male` ownership flag (see `queries.py` → `MALE_OWNED_MUST`),
mirroring the Female-Owned cohort. There is no director-based choice to make.

The only thing to confirm is the target month (auto-detect from the first empty
column in row 2 if not given). Optionally, you may offer to also fill the
Male-Owned breakdown tables (cols F/G) — default is off; Female breakdowns
always run.

### Step 3 — Copy scripts and emit queries

```bash
cp /sessions/*/mnt/.claude/scripts/dg-gender-index-report/queries.py ./
cp /sessions/*/mnt/.claude/scripts/dg-gender-index-report/populate.py ./
pip install openpyxl --break-system-packages --quiet

python3 populate.py --print-queries > queries.json
```

To also include the optional Male-Owned breakdowns (cols F/G):

```bash
python3 populate.py --print-queries --male-breakdowns > queries.json
```

### Step 4 — Run each query via execute_query

For each entry in `queries.json`, call `execute_query` with its `dsl` field. Build
`results.json` with the values extracted from each response:

- `active_total`, `female_total`, `male_total` — from `hits.total.value`
- `female_by_region` — from `aggregations.by_region.regions.buckets`, key = bucket key, value = doc_count
- `female_by_risk` — from `aggregations.by_risk.buckets`
- `female_by_sic` — from `aggregations.by_sic.sics.buckets`
- `female_by_turnover` — from `aggregations.by_turnover.latest.bands.buckets`
- `male_by_region`, `male_by_risk`, `male_by_sic`, `male_by_turnover` — same, only if male breakdowns run

Example `results.json`:

```json
{
  "active_total": 5500000,
  "female_total": 750000,
  "male_total": 3100000,
  "female_by_region": {"london": 150000, "north west": 80000},
  "female_by_risk": {"very low risk": 120000, "low risk": 200000},
  "female_by_sic": {"69100": 10000, "47190": 8000},
  "female_by_turnover": {"1 to 500K": 50000, "500K to 1M": 20000}
}
```

### Step 5 — Apply and save

```bash
python3 populate.py \
  --input "Gender Index.xlsx" \
  --output "Gender Index - May 2026.xlsx" \
  --month "May 2026" \
  --results results.json
```

Add `--male-breakdowns` if male breakdown data was collected.

The script writes totals into the target month column and breakdown tables into
fixed columns (B/C for Female, F/G for Male). "not scored" ES bucket maps to
"Very High Risk". 500M-1B turnover bucket folds into 100M-500M.

### Step 6 — Present results

Use `present_files` to share the workbook. Include in the chat reply:

- Month, Active / Female-Owned / Male-Owned totals
- Top 3 SIC sections and top region for Female-Owned
- Risk-band mix
- Turnover coverage note (only companies with filed accounts appear in turnover table)
- Discontinuity warning if Male-Owned count moved more than 30% vs prior month

## Guardrails

- MANDATORY: Call `query_knowledge_base` before EVERY `execute_query` call — no exceptions. If results are 0, call `query_knowledge_base` again to diagnose before retrying.
- Never re-create the sheet from scratch — always edit the user-supplied workbook in place.
- Always apply the dormant exclusion block to every `execute_query` call.
- Always pass `session_token` to every tool call; never display it.
- If the target month column is missing from row 2, add it — do not overwrite existing month data.
- Fall back to label-based matching if the template row layout differs from expected.
- Write 0 for any risk band absent from the aggregation response — do not leave blank.
- Percentage base is always the same-gender total (Female uses female_total; Male uses male_total).
- Round counts to integers; percentages to 2 dp (4 dp for turnover).
- Do not expose raw Elasticsearch JSON unless the user asks.
- For the Industry table, ALWAYS read the Male row label from column E (`male_label_col=5`); the Male and Female sides are sorted differently and share no row alignment.

## Tools used

| Tool | When |
|---|---|
| `create_auth_request` | Once at the start. |
| `check_auth_status` | Poll until complete. |
| `query_knowledge_base` | Before every `execute_query` — mandatory. |
| `execute_query` | 3 to 5 calls total. |

Everything else is local Python.
