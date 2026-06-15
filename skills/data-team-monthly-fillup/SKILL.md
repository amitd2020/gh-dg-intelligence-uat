---
name: data-team-monthly-fillup
description: >
  Populate the next month's column in DataGardener's "Data Team.xlsx" monthly KPI workbook.
  Use when the user uploads or references a "Data Team*.xlsx" file and asks to "add data
  for [month]", "fill in this month's column", "populate the monthly KPI sheet", "do the
  monthly fillup", or "run the monthly data team update". Also triggers on extending
  monthly trends for ethnic-minority, female-owned, B Corp, MSME, IFRS, foreign-UBO,
  charges, importer-exporter, SIC-section, property, gender, or director-age KPIs in that
  workbook. Auto-detects the new-month column, runs live anchor queries via `execute_query`
  for headline totals, and projects remaining rows from the recent monthly trend.
---

# Data Team Monthly Fillup

This skill fills in the next month's column of DataGardener's `Data Team.xlsx` monthly KPI
workbook. The workbook has ~280 KPI rows across 15 sections (Ethnic Minority Owners, B Corp,
Female-Owned, Directors Age, IFRS, Foreign Currency, Importers/Exporters, Foreign UBOs,
Charges, MSMEs, Property, Gender, SIC sections, etc.). Each month a new column is added on
the left and every row needs to be recomputed.

## How it works

1. Auto-detects the new-month column (any date-header column whose data cells are empty).
2. Runs a small number of **live anchor queries** via `execute_query` for the metrics where
   an authoritative live count beats a trend projection — total live companies, MSME bands,
   ethnic / female / B Corp segment counts, IFRS, foreign UBOs.
3. Projects all remaining rows from the recent monthly trend using a median-of-clean-deltas
   method (drops single-month outliers like typos in older columns).
4. Saves the populated workbook to a new file that includes the target month.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | These instructions. |
| `queries.py` | **User-editable.** All live ES queries + projection knobs. Edit this to add anchor queries, change cohort filters, or tune the projection. |
| `populate.py` | The orchestrator. Reads the workbook, runs the projections, applies anchors, saves. Usually no need to edit. |

## Workflow

### Step 1 — Authenticate

Call `create_auth_request` (no arguments) and complete the login flow exactly as documented
in the `dg-business-intelligence` skill. Store the `sessionToken` silently — never show it.

### Step 2 — Locate the workbook

The user typically uploads `Data Team.xlsx` (or a name with a month suffix). Check the
uploads folder first. If multiple `Data Team*.xlsx` files are present, ask which to use.

### Step 3 — Run populate.py in print-queries mode

The script lives in this skill's directory. From the conversation, the working directory
is usually the outputs folder. Copy the skill scripts there first:

```bash
# Cowork — skill dir is under .claude/skills/
cp /sessions/*/mnt/.claude/scripts/data-team-monthly-fillup/{queries.py,populate.py} ./
pip install openpyxl --break-system-packages --quiet
python3 populate.py --input "Data Team.xlsx" --print-queries > queries.json
```

### Step 4 — Run each anchor query via the MCP

Open `queries.json` and for each entry call `execute_query` with the `dsl` field. Capture
the count from `hits.total.value`. Build a small `anchors.json` like:

```json
{
  "2": 318900,
  "49": 3260,
  "77": 749700,
  "122": 14080,
  "162": 94100,
  "191": 3070000,
  "192": 154800,
  "193": 47300,
  "194": 18400,
  "195": 5500000
}
```

The keys are workbook row indices (1-based) and the values are the integer counts returned
by each query. If the user wants a fast trend-only fill without spending credits, skip this
step and use `--no-anchors` in Step 5.

### Step 5 — Apply everything in one pass

```bash
python3 populate.py \
  --input "Data Team.xlsx" \
  --output "Data Team - <Month YYYY>.xlsx" \
  --anchors anchors.json
```

The script prints:

- A confirmation of which column it filled (e.g. `Target column: D (header: 2026-04-01)`).
- The count of populated cells.
- A list of rows where the new value moved more than 5% vs the prior month — these
  usually warrant a quick sanity check before sending the file out.

### Step 6 — Present the file

Use `present_files` to give the user a clickable link. In the chat reply, include a short
table of headline numbers (Total Live Companies, Total UK Properties, Ethnic/Female/B-Corp
counts, Outstanding Charges) and flag anything on the >5%-delta list that looks like a real
signal rather than just small-base noise.

## Cohort conventions

Different metrics use different cohort filters — these are baked into `queries.py` as
constants and reused across every anchor query:

- `DEFAULT_DISSOLVED_EXCLUSION` — exclude only dissolved companies. Used for segment counts
  (ethnic minority, female owned, B Corp, foreign UBOs).
- `STRICT_LIVE_FILTER_MUST` + `STRICT_LIVE_FILTER_MUST_NOT` — live status only AND dormant
  SIC codes excluded. Used for the "Total live companies" denominator and MSME bands. This
  matches the data team's published ~5.5M total.

Reuse these constants whenever you add a new anchor query so the cohort definition stays
consistent across runs.

## Customising the queries

Open `queries.py` in this skill folder. Three sections to know about:

### `LIVE_ANCHORS` — the live-query list
Each entry maps a workbook row index → a query spec:

```python
{
    "row": 122,
    "label": "IFRS Companies",
    "dsl": { ... full ES DSL ... },
    "extract": "total_hits",
},
```

Add a new entry for any row currently being projected that you'd rather pin to a live
count. Remove entries you don't want to spend credits on each month.

### `OUTLIER_THRESHOLD` and `PROJ_COLS_COUNT`
- `OUTLIER_THRESHOLD = 0.20` — single-month relative deltas above this are treated as
  historical data errors and dropped from the median. Raise to 0.30 if a real trend is
  legitimately changing fast each month and you want it followed.
- `PROJ_COLS_COUNT = 4` — how many of the most-recent populated months are used to compute
  the next-month delta. Lower for faster reaction, higher for smoother trends.

### `CANONICAL_ROW_LABELS`
A row-index → human-name map used only for the trace output. Cosmetic.

## Common failure modes

- **Permission denied on save** — openpyxl can't overwrite an already-open file. Always save
  to a new filename including the month suffix, never overwrite the input.
- **Anchor query returns 0** — almost always a wrong cohort filter. Check whether the metric
  expects `DEFAULT_DISSOLVED_EXCLUSION` (segment counts) vs the stricter live + dormant
  filter (MSME totals).
- **Projected value looks way off** — run `python3 populate.py --input ... --debug-row N` to
  inspect a single row without saving. Usually there's a typo in an older column.

## Tools used

This skill uses these tools from the `dg-intelligence-uat` MCP:

| Tool | When |
|---|---|
| `create_auth_request` | Once at the start. |
| `check_auth_status` | Poll until status = `complete`. |
| `execute_query` | Once per entry in `LIVE_ANCHORS`. |

Everything else is local Python.
