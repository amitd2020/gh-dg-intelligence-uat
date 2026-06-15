---
name: monthly-insights-report-fillup
description: >
  Populate the new month's column of DataGardener's "Monthly Insights Report.xlsx" with live
  cohort data from the dg-intelligence index. Use when the user uploads or references a
  "Monthly Insights Report*.xlsx" (or "monthly insights", "insights report") and asks to
  "fill the report for [month]", "populate the monthly insights", "run the monthly insights
  update", or "do the month-on-month report". Covers Companies-Incorporated, Charges-Registered,
  CCJs-Filed, Company-Dissolution, and Female-Owned-incorporations cohort KPIs. Auto-detects
  the target month from column headers, runs date-range queries against `maincompanyindex_28122023`,
  aggregates SIC breakdowns into the 21 UK SIC sections (A-U), and writes counts + percentages
  into the region and industry tables.
---

# Monthly Insights Report Fillup

This skill populates DataGardener's `Monthly Insights Report.xlsx` for a specific calendar
month. Unlike the `data-team-monthly-fillup` skill (which projects from a running trend),
this one runs **live cohort queries** for the exact target month — incorporations,
charges, CCJs and female-owned registrations within a date range.

## Sections covered

| # | Section | Workbook rows | Query |
|---|---|---|---|
| 1 | Companies Incorporated — total + region | 8, 16–27 | `companyRegistrationDate` in target-month range |
| 2 | Charges Registered — total + region | 34, 42–53 | nested `mortgagesObj.createdDate` in target-month range |
| 3 | CCJs Filed — total + region | 60, 68–79 | nested `ccjDetails.ccjDate` in target-month range |
| 4 | Company Dissolutions — total | 86 | **estimated** (see note below) |
| 5 | New companies by SIC section — total + 21 sections | 94–115 | incorporations grouped by SIC section letter |
| 6 | Female-owned incorporations — total + region + industry | 123, 129–148, 153–164 | incorporation date + `industryTagList:"female owned"` |

**Note on dissolutions:** the dissolution-date field is not directly queryable in the
current index (`companyEvents.eventDate` returns zero results, and there's no top-level
`dissolutionDate`). The skill estimates April dissolutions as
`Mar_dissolutions × (Apr_incorporations / Mar_incorporations)`. If your team identifies
the right field, edit the `dissolutions_total` block in `populate.py` to switch to a live
count.

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | These instructions. |
| `queries.py` | **User-editable.** Query templates parameterised by `{date_from}` / `{date_to}`. Edit cohort filters here. |
| `populate.py` | Orchestrator — detects the month, runs queries, applies SIC bucketing, writes back. |

## Workflow

### Step 1 — Authenticate
Call `create_auth_request` and complete the login flow as documented in the
`dg-business-intelligence` skill. Store `sessionToken` silently.

### Step 2 — Identify the target month
The workbook has labels like `"Regional Distribution of Companies Incorporated Apr'26"` —
the month is right there in column I header rows. The skill's `populate.py` auto-detects
this. If you're invoking manually, pass the month explicitly:

```bash
python3 populate.py \
  --input "Monthly Insights Report.xlsx" \
  --output "Monthly Insights Report - April 2026.xlsx" \
  --month 2026-04
```

### Step 3 — Run populate.py in print-queries mode

```bash
# Cowork — skill scripts live under .claude/skills/
cp /sessions/*/mnt/.claude/scripts/monthly-insights-report-fillup/{queries.py,populate.py} ./
pip install openpyxl --break-system-packages --quiet
python3 populate.py --input "Monthly Insights Report.xlsx" --month 2026-04 --print-queries > queries.json
```

This prints each query with date placeholders already substituted for the target month.

### Step 4 — Run each query via `execute_query`

There are 4 live queries (one for each cohort). For each entry in `queries.json`, call
`execute_query` with the `dsl` field and capture the response. Save the captured numbers
into `results.json` in this shape:

```json
{
  "incorporations": {
    "total": 67994,
    "by_region": {"london": 23169, "south east": 7180, ...},
    "by_sic": {"47910": 4712, "70229": 3099, ...}
  },
  "charges": {
    "total": 14849,
    "by_region": {"london": 4064, ...}
  },
  "ccjs": {
    "total": 11689,
    "by_region": {"london": 3860, ...}
  },
  "female_owned": {
    "total": 7959,
    "by_region": {"london": 2692, ...},
    "by_sic": {"47910": 638, ...}
  }
}
```

The fastest path is to use the `--show-region-aggs` and `--show-sic-aggs` flags on the
queries — they ask `execute_query` to return the aggregations directly so no parsing is
needed.

### Step 5 — Apply everything

```bash
python3 populate.py \
  --input "Monthly Insights Report.xlsx" \
  --output "Monthly Insights Report - <Month YYYY>.xlsx" \
  --month 2026-04 \
  --results results.json
```

The script writes:
- Column J (count) and K (%) for region tables.
- Column B (count) and C (%) for SIC industry tables.
- The month total in column J of the section header row.
- A dissolutions row 86 estimate based on the incorporation ratio.

### Step 6 — Present the file
Use `present_files` to give the user a clickable link. In the chat reply, include the
five headline totals (Incorporations / Charges / CCJs / Dissolutions / Female-Owned)
side-by-side with the prior month for sanity-check.

## How to customise the queries

Open `queries.py`. The three things you'll typically want to change:

### `QUERY_TEMPLATES`
A dict of cohort name → DSL template. Each template uses `{date_from}` and `{date_to}`
placeholders that the orchestrator fills in for the target month. Add a new template if you
need a new cohort (e.g. "dissolutions with a real dissolution date field"). Remove ones you
don't need to save credits.

### `SIC_TO_SECTION` and `SECTION_LABELS`
The UK SIC 2007 mapping from 5-digit SIC codes to section letters A-U, and the section
letter to the workbook's industry label. Edit if the workbook's industry rows ever change
wording.

### Cohort filters
The incorporation query uses no `must_not` block (i.e. includes dormant + dissolved
companies). That matches how the data team currently produces this report. If you want to
filter dormant or dissolved companies out of monthly cohort counts, add a `must_not`
clause to the relevant `QUERY_TEMPLATES` entry.

## Common failure modes

- **Permission denied on save** — never overwrite the input file; always save to a fresh
  filename including the month suffix. The orchestrator does this automatically when given
  `--output`.
- **Zero results on dissolutions** — expected. The skill falls back to a proportional
  estimate. Treat the dissolutions number as a directional indicator until the dissolution
  date field is wired up.
- **A region label in the workbook doesn't match the query response** — `populate.py`
  normalises labels (lower-case, trim, drop trailing whitespace, map "West Midland" →
  "west midlands"). If you've renamed a region row, update the normaliser at the top of
  `populate.py`.

## Tools used

| Tool | When |
|---|---|
| `create_auth_request` | Once at the start. |
| `check_auth_status` | Poll until status = `complete`. |
| `execute_query` | Four times — one per live cohort. |
