---
name: xlsx-author
description: >
  Produce a formatted .xlsx Excel workbook from data pulled via the dg-intelligence index.
  Use when any other skill (portfolio-monitoring, returns-analysis, ic-memo, valuation-reviewer)
  needs to export results to Excel. Triggers on "export to Excel", "create spreadsheet",
  "save as xlsx", "download as Excel", "make a workbook", or when another skill calls for
  an Excel output step. Also triggers on "export directors", "export PSC", "export CCJs",
  "export shareholdings", "export ratios", "export acquisitions", "export group structure",
  "export Global Revenue rows", or any export coming from a new `search_*` tool.
---

# dgIntelligence — Excel Author Skill

Use this skill to produce .xlsx files from data already retrieved via the dg-intelligence index.
All workbooks follow a consistent convention: blue = hardcoded inputs, black = formulas, green = links.

## Output path

Always save to: `/sessions/sweet-wizardly-meitner/mnt/outputs/<filename>.xlsx`

## Setup

```bash
pip install openpyxl pandas --break-system-packages --quiet
```

## Standard conventions

- **Blue cells** (`0000FF` font) — hardcoded inputs from index or user
- **Black cells** — formulas
- **Green cells** (`00AA00` font) — links to another sheet
- **Inputs tab** — all raw data and assumptions (blue)
- **Model/Analysis tab** — calculations (black formulas referencing Inputs)
- **Summary tab** — one-page output for printing/presentation
- **Checks tab** — balance/tie-out checks returning TRUE/FALSE

## Template per skill output

### Portfolio Monitoring export
```python
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

wb = openpyxl.Workbook()

# Sheet 1: KPI Dashboard
ws1 = wb.active
ws1.title = "KPI Dashboard"
ws1.freeze_panes = "A2"

blue  = Font(color="0000FF", bold=False)
red   = Font(color="CC0000", bold=True)
green_fill = PatternFill("solid", fgColor="C6EFCE")
red_fill   = PatternFill("solid", fgColor="FFC7CE")
amber_fill = PatternFill("solid", fgColor="FFEB9C")

headers = ["Metric", "Actual (£)", "Budget (£)", "Variance (£)", "Variance (%)", "Status"]
ws1.append(headers)
for col in range(1, len(headers)+1):
    ws1.cell(1, col).font = Font(bold=True)

# Add KPI rows from index data here
# ws1.append(["Revenue", actual_turnover, budget_revenue, ...])

# Sheet 2: Growth Trend
ws2 = wb.create_sheet("Growth Trend")
ws2.append(["Period", "Turnover Change (%)", "Gross Profit Change (%)", "Growth Score"])

# Sheet 3: Risk Summary
ws3 = wb.create_sheet("Risk Summary")
ws3.append(["Risk Factor", "Value", "Threshold", "Status"])

wb.save("/sessions/sweet-wizardly-meitner/mnt/outputs/portfolio_monitor_<company>.xlsx")
```

### Returns Analysis export
```python
wb = openpyxl.Workbook()

# Sheet 1: Inputs (blue = from index or user)
ws_inputs = wb.active
ws_inputs.title = "Inputs"
blue = Font(color="0000FF")
ws_inputs["B2"] = "Entry EBITDA (£) — from index grossProfit"
ws_inputs["C2"] = entry_ebitda
ws_inputs["C2"].font = blue
ws_inputs["B3"] = "Entry Multiple (x)"
ws_inputs["C3"] = entry_multiple
ws_inputs["C3"].font = blue
# ... more inputs

# Sheet 2: Returns (black = formulas)
ws_returns = wb.create_sheet("Returns")
ws_returns["C5"] = "=Inputs!C2*Inputs!C3"   # Entry EV

# Sheet 3: Sensitivity table
ws_sens = wb.create_sheet("Sensitivity")
# Build 2-way IRR/MOIC table

wb.save("/sessions/sweet-wizardly-meitner/mnt/outputs/returns_<company>.xlsx")
```

### Valuation Review export
```python
wb = openpyxl.Workbook()

# Sheet 1: Valuation Summary
ws1 = wb.active
ws1.title = "Valuation Summary"
headers = [
    "Company", "GP Mark (£)", "Index Turnover (£)", "Index EBITDA Proxy (£)",
    "Growth Score", "Stress Score", "CCJs", "Charges", "Accounts Date", "Flag"
]
ws1.append(headers)

# Sheet 2: Waterfall
ws2 = wb.create_sheet("Waterfall")
ws2.append(["Item", "Amount (£)"])

# Sheet 3: LP Allocations
ws3 = wb.create_sheet("LP Allocations")
ws3.append(["LP Name", "Commitment (£)", "% Share", "NAV Share (£)", "Carry Share (£)"])

# Sheet 4: Flags Log
ws4 = wb.create_sheet("Reviewer Flags")
ws4.append(["Company", "Flag Type", "Detail", "Recommended Action"])

wb.save("/sessions/sweet-wizardly-meitner/mnt/outputs/valuation_review_<fund>_<date>.xlsx")
```

## Column width and number formatting

Always apply these after writing data:
```python
# Auto-size columns
for sheet in wb.worksheets:
    for col in sheet.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        sheet.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 40)

# Currency formatting
for sheet in wb.worksheets:
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, (int, float)) and cell.value > 1000:
                cell.number_format = '#,##0'
            elif isinstance(cell.value, float) and cell.value < 10:
                cell.number_format = '0.0x'  # for multiples
```

## New data sources (DG-11891 / DG-11892)

This skill doesn't query data itself — it consumes outputs from other skills. The new MCP tools each return rows with different column shapes, so column headers in the workbook should reflect the source schema, not be hard-coded for the company index.

| Source tool | Row schema convention |
|---|---|
| `search_companies` / `execute_query` | camelCase (e.g. `businessName`, `companyRegistrationNumber`) |
| `search_directors` / `execute_directors_query` | UPPERCASE (e.g. `FULL_NAME`, `DIRECTOR_ROLE`) |
| `search_psc` / `execute_psc_query` | camelCase (e.g. `personName`, `natureOfControl`) |
| `search_ccj` / `execute_ccj_query` | camelCase (e.g. `caseNumber`, `judgementAmount`) |
| `search_possible_ccj` / `execute_possible_ccj_query` | camelCase |
| `search_shareholdings` / `execute_shareholdings_query` | camelCase |
| `search_acquisitions` / `execute_acquisitions_query` | camelCase |
| `search_financial_ratios` / `execute_financial_ratios_query` | camelCase |
| `search_statutory_accounts` / `execute_statutory_accounts_query` | camelCase |
| `search_company_commentary` / `execute_company_commentary_query` | camelCase |
| `search_group_structure` / `execute_group_structure_query` | camelCase |
| `search_gs02` / `execute_gs02_query` | camelCase |
| `search_trading_address` / `execute_trading_address_query` | camelCase |
| `search_corporate_land` / `execute_corporate_land_query` | camelCase |
| `search_land_registry` / `execute_land_registry_query` | camelCase |
| `search_accounts_data` / `execute_accountsdata_query` | snake_case (e.g. `turnover_amount`, `year_end_date`) |
| `search_global_revenue_*` / `execute_global_revenue_query` | UPPERCASE (Global Revenue dataset) |

**Rule:** when authoring per-row Excel exports, the column header should match the source schema verbatim — do not transliterate UPPERCASE Global Revenue columns into camelCase or rename `FULL_NAME` to `fullName`. Preserve the original case so the workbook is round-trippable.

For mixed exports (multiple source tools into one workbook), put each source on its own sheet and label the sheet with the tool name, so the schema convention on that sheet is unambiguous.

## Important Notes

- Each `search_*` tool returns a typed row structure; when authoring Excel outputs, the column headers should reflect the source schema (e.g. UPPERCASE for directors / Global Revenue, camelCase for companies / CCJs, snake_case for accounts_data).
- Always save to `/sessions/sweet-wizardly-meitner/mnt/outputs/` — this is the user-accessible outputs folder
- Freeze row 1 on all sheets: `ws.freeze_panes = "A2"`
- Label currency columns with (£) in the header — store numbers without £ symbol in cells
- Index-sourced data should be noted in a footer row or separate Notes sheet
- Do not expose raw Elasticsearch JSON in any cell
