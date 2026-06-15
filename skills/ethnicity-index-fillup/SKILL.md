---
name: ethnicity-index-fillup
description: >
  Populate DataGardener's "Ethnicity Index.xlsx" snapshot workbook with live counts from
  the dg-intelligence index. Use when the user uploads or references an "Ethnicity Index*.xlsx"
  (or "ethnic minority snapshot", "diversity index workbook") and asks to "fill the ethnicity
  index", "refresh the ethnic minority snapshot", "populate the diversity index", "run the
  ethnicity report", or "give me the latest ethnic-owned company numbers". Runs five
  aggregation queries scoped to the ethnic-minority cohort and writes back headline totals,
  regional breakdown, SIC industry sections (A-U), credit risk bands, and turnover bands.
  Also triggers on "British vs non-British ethnic ownership", "ethnic minority by region",
  or "ethnic-owned companies by turnover" framed in that workbook context.
---

# Ethnicity Index Fillup

This skill populates the `Ethnicity Index.xlsx` snapshot — five sections covering UK
ethnic-minority-owned companies. It's a snapshot report (no monthly column shifting like the
other two skills) — every run produces a fresh state-of-the-index view.

## Sections covered

| # | Section | Workbook rows | Cohort filter |
|---|---|---|---|
| 1 | Headline totals (Active, Ethnic, Non-British, British) | 3–6, column B | mixed (see below) |
| 2 | Regional distribution | 11–22, columns B/C | ethnic cohort, by `RegAddress_Modified.region` |
| 3 | Industry breakdown (SIC sections A–U) | 27–47, columns B/C | ethnic cohort, raw SIC bucketed to section letters |
| 4 | Risk profile (5 bands) | 52–56, columns B/C | ethnic cohort, by `internationalScoreDescription` |
| 5 | Turnover bands | 65–71, columns B/C | ethnic cohort with filed turnover, nested `statutoryAccounts` range |

**Cohort definitions:**
- **Active Companies** (row 3): `companyStatus = "live"` AND dormant SIC excluded. This is the
  ~5.5M UK active company denominator, same as the data team uses.
- **Ethnic Minorities** (row 4): `is_ethnic_ownership = true` AND `companyStatus != "dissolved"`.
- **Non-British Ethnic Minorities** (row 5): `is_non_british_owned = true` AND `!= dissolved`.
- **British Ethnic Minorities** (row 6): `is_ethnic_ownership = true` AND `!= dissolved` AND
  NOT `is_non_british_owned = true`. (British_ethnic + Non_british_ethnic should ≈ Total_ethnic.)

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | These instructions. |
| `queries.py` | **User-editable.** Five query templates + SIC mapping + workbook layout. |
| `populate.py` | Orchestrator — runs the queries, buckets SIC codes into sections, writes the workbook. |

## Workflow

### Step 1 — Authenticate
Call `create_auth_request` and complete the login flow exactly as documented in the
`dg-business-intelligence` skill. Store the `sessionToken` silently.

### Step 2 — Print the query list
The script can't itself call MCP tools. Generate the queries file first:

```bash
cp /sessions/*/mnt/.claude/scripts/ethnicity-index-fillup/{queries.py,populate.py} ./
pip install openpyxl --break-system-packages --quiet
python3 populate.py --print-queries > queries.json
```

That emits 5 queries — one for each cohort metric.

### Step 3 — Run each query via `execute_query`

For each entry in `queries.json`, call `execute_query` with the `dsl` field and capture
the response. Save into `results.json` in this shape:

```json
{
  "active_total":  5499096,
  "ethnic_total":  329236,
  "non_british":   38581,
  "british":       290655,
  "by_region":     {"london": 107407, "south east": 36901, ...},
  "by_risk":       {"low risk": 95727, "not scored": 93427, ...},
  "by_sic":        {"68209": 18720, "68100": 18603, ...},
  "by_turnover":   {"1 to 500K": 4038, "500K to 1M": 141, ...}
}
```

Use the `extract` hint on each query to know what to pull from the response.

### Step 4 — Apply

```bash
python3 populate.py \
  --input "Ethnicity Index.xlsx" \
  --output "Ethnicity_Index_populated.xlsx" \
  --results results.json
```

`populate.py` will:
- Bucket raw SIC codes (e.g. `68209`, `47910`) into section letters (L, G, …) using the UK
  SIC 2007 mapping.
- Map the `not scored` risk bucket to the workbook's "Very High Risk" label.
- Fold the 500M-1B turnover bucket into 100M-500M (the workbook skips 500M-1B as its own row).
- Write counts + percentages and save.

### Step 5 — Present
Use `present_files` to surface the file. Headline numbers worth flagging in chat:

- Total Active vs Total Ethnic — gives the ethnic-ownership share of UK active companies.
- British vs Non-British split (should be ~88% / 12% based on the May 2026 snapshot).
- Top 3 SIC sections (G Wholesale & Retail, L Real Estate, M Professional usually lead).

## How to customise

### Change the cohort
Open `queries.py` and edit `ETHNIC_COHORT_FILTER`. By default it's the "non-dissolved" cohort
the data team uses. If you want stricter (e.g. live-only) or broader (include dissolved) just
modify the `must` / `must_not` arrays.

### Add a new metric
Append to `QUERY_TEMPLATES`. Each entry has `label`, `dsl`, and an `extract` hint. Add a
matching row block in `WORKBOOK_LAYOUT` and a write step in `populate.py`'s apply loop.

### Tune the SIC section mapping
`sic_to_section()` follows the standard UK SIC 2007. If the official mapping changes (or you
want a custom rollup), edit the `if/elif` ladder.

### Risk band renaming
The data team labels the "not scored" ES bucket as "Very High Risk" in the workbook. If your
team uses different labels, edit `RISK_BAND_LABEL_MAP`.

## Tools used

| Tool | When |
|---|---|
| `create_auth_request` | Once at the start. |
| `check_auth_status` | Poll until status = `complete`. |
| `execute_query` | Five times — one per cohort metric. |
