"""Orchestrator for the Monthly Insights Report fillup skill.

Reads the workbook, computes the target month's date range, prints the live queries
that need to be run, and writes back counts + percentages into the right cells.

Typical flow from a Claude conversation:

  1. python3 populate.py --input "Monthly Insights Report.xlsx" --month 2026-04 --print-queries > queries.json
  2. (Claude runs each query via execute_query on dg-intelligence-uat and writes
     the captured response totals + aggregations into results.json)
  3. python3 populate.py --input "Monthly Insights Report.xlsx" \
                       --output "Monthly Insights Report - April 2026.xlsx" \
                       --month 2026-04 \
                       --results results.json
"""

import argparse
import calendar
import json
import sys

import openpyxl

from queries import (
    QUERY_TEMPLATES,
    render,
    sic_to_section,
    LABEL_TO_SECTION,
    normalise_region,
    WORKBOOK_LAYOUT,
)

MONTH_NAMES = ["", "January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]


# ---------------------------------------------------------------------------
# Month detection + date range
# ---------------------------------------------------------------------------

def parse_month(month_arg):
    """Accept '2026-04', 'Apr 2026', '04/2026' etc. Return (year, month, label)."""
    s = month_arg.strip()
    if "-" in s:
        y, m = s.split("-")
        return int(y), int(m), f"{MONTH_NAMES[int(m)]} {y}"
    if "/" in s:
        m, y = s.split("/")
        return int(y), int(m), f"{MONTH_NAMES[int(m)]} {y}"
    # "Apr 2026"
    parts = s.split()
    if len(parts) == 2:
        name, y = parts
        for i, n in enumerate(MONTH_NAMES):
            if n.lower().startswith(name.lower()):
                return int(y), i, f"{n} {y}"
    raise ValueError(f"Could not parse month: {month_arg!r}")


def detect_month_from_workbook(ws):
    """Look at the section header rows for 'Apr'26' style hints. Returns 'YYYY-MM' or None."""
    import re
    pattern = re.compile(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)['\s]*(\d{2,4})", re.I)
    for r in range(1, ws.max_row + 1):
        for c in range(1, ws.max_column + 1):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str) and "apr'26" in v.lower() or (isinstance(v, str) and "apr 2026" in v.lower()):
                pass
            if isinstance(v, str):
                m = pattern.search(v)
                if m and ("regional distribution" in v.lower() or "registered in" in v.lower() or "filed in" in v.lower()):
                    mon_str = m.group(1).lower()
                    yr_str = m.group(2)
                    months = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12}
                    mo = months.get(mon_str[:3])
                    yr = int(yr_str)
                    if yr < 100:
                        yr += 2000
                    return f"{yr:04d}-{mo:02d}"
    return None


def month_to_range(year, month):
    last = calendar.monthrange(year, month)[1]
    return f"01/{month:02d}/{year}", f"{last:02d}/{month:02d}/{year}"


# ---------------------------------------------------------------------------
# Print queries
# ---------------------------------------------------------------------------

def print_queries(year, month, label):
    date_from, date_to = month_to_range(year, month)
    out = {}
    for name, spec in QUERY_TEMPLATES.items():
        out[name] = {
            "label": spec["label"].replace("{month}", label),
            "dsl": render(spec["dsl_template"], date_from, date_to, label),
            "extract": spec["extract"],
        }
    print(json.dumps(out, indent=2))


# ---------------------------------------------------------------------------
# Apply results to the workbook
# ---------------------------------------------------------------------------

def pct(part, total):
    if not total:
        return ""
    return f"{round(part / total * 100, 2)}%"


def fill_region_table(ws, start_row, end_row, total, regions_map,
                      label_col, count_col, pct_col):
    for r in range(start_row, end_row + 1):
        label = ws.cell(row=r, column=label_col).value
        key = normalise_region(label)
        if not key:
            continue
        cnt = regions_map.get(key, 0)
        ws.cell(row=r, column=count_col).value = cnt
        ws.cell(row=r, column=pct_col).value = pct(cnt, total)


def fill_industry_table(ws, start_row, end_row, total, sections_map):
    for r in range(start_row, end_row + 1):
        label = ws.cell(row=r, column=1).value
        if not label:
            continue
        sec = LABEL_TO_SECTION.get(label.strip().lower())
        if sec is None:
            continue
        cnt = sections_map.get(sec, 0)
        ws.cell(row=r, column=2).value = cnt
        ws.cell(row=r, column=3).value = pct(cnt, total)


def bucket_sic_by_section(by_sic):
    """Aggregate SicNumber_1 counts into UK SIC section letters."""
    out = {}
    for sic, count in by_sic.items():
        sec = sic_to_section(sic) or "Not Specified"
        out[sec] = out.get(sec, 0) + count
    return out


def sections_map_for(cohort):
    """Section-letter -> count map for a cohort.

    Prefers the data-team `by_section` block (counts already keyed by SIC
    section letter A-U, produced by the Industries.SicIndustry name match).
    Falls back to bucketing a legacy `by_sic` block if `by_section` is absent.
    """
    if cohort.get("by_section"):
        return cohort["by_section"]
    return bucket_sic_by_section(cohort.get("by_sic", {}))


def apply_results(input_path, output_path, year, month, label, results):
    wb = openpyxl.load_workbook(input_path)
    ws = wb["Monthly Insights Report"]

    # 1) Incorporations
    incorp = results.get("incorporations", {})
    if incorp:
        layout = WORKBOOK_LAYOUT["incorporations"]
        ws.cell(row=layout["total_row"], column=9).value = label
        ws.cell(row=layout["total_row"], column=10).value = incorp.get("total")
        fill_region_table(ws, *layout["region_rows"], total=incorp.get("total", 0),
                          regions_map=incorp.get("by_region", {}),
                          label_col=9, count_col=10, pct_col=11)
        # Industry table for all incorporations
        ind_layout = WORKBOOK_LAYOUT["industry_incorporations"]
        sections = sections_map_for(incorp)
        fill_industry_table(ws, *ind_layout["rows"], total=incorp.get("total", 0),
                            sections_map=sections)

    # 2) Charges
    charges = results.get("charges", {})
    if charges:
        layout = WORKBOOK_LAYOUT["charges"]
        ws.cell(row=layout["total_row"], column=9).value = label
        ws.cell(row=layout["total_row"], column=10).value = charges.get("total")
        fill_region_table(ws, *layout["region_rows"], total=charges.get("total", 0),
                          regions_map=charges.get("by_region", {}),
                          label_col=9, count_col=10, pct_col=11)

    # 3) CCJs
    ccjs = results.get("ccjs", {})
    if ccjs:
        layout = WORKBOOK_LAYOUT["ccjs"]
        ws.cell(row=layout["total_row"], column=9).value = label
        ws.cell(row=layout["total_row"], column=10).value = ccjs.get("total")
        fill_region_table(ws, *layout["region_rows"], total=ccjs.get("total", 0),
                          regions_map=ccjs.get("by_region", {}),
                          label_col=9, count_col=10, pct_col=11)

    # 4) Dissolutions — NOT available from the index.
    # The index has no queryable dissolution-date field, so the monthly
    # dissolution count cannot be derived here. Instead of a misleading
    # estimate, point the reader to the authoritative source (Companies House).
    diss_layout = WORKBOOK_LAYOUT["dissolutions"]
    ws.cell(row=diss_layout["total_row"], column=9).value = label
    ws.cell(row=diss_layout["total_row"], column=10).value = "Refer to Companies House"

    # 5) Female-owned
    fo = results.get("female_owned", {})
    if fo:
        fo_layout = WORKBOOK_LAYOUT["female_owned"]
        ws.cell(row=fo_layout["total_row"], column=9).value = label
        ws.cell(row=fo_layout["total_row"], column=10).value = fo.get("total")
        # Industry table (column A label, B count, C %)
        sections = sections_map_for(fo)
        fill_industry_table(ws, *fo_layout["industry_rows"], total=fo.get("total", 0),
                            sections_map=sections)
        # Region table (column A label, B count, C %)
        fill_region_table(ws, *fo_layout["region_rows"], total=fo.get("total", 0),
                          regions_map=fo.get("by_region", {}),
                          label_col=1, count_col=2, pct_col=3)

    wb.save(output_path)
    print(f"Saved: {output_path}")

    # Summary
    print("\n=== Headline totals ===")
    print(f"  Incorporations:    {results.get('incorporations', {}).get('total', '—')}")
    print(f"  Charges:           {results.get('charges', {}).get('total', '—')}")
    print(f"  CCJs:              {results.get('ccjs', {}).get('total', '—')}")
    print(f"  Female-owned:      {results.get('female_owned', {}).get('total', '—')}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="Path to the Monthly Insights Report.xlsx input")
    ap.add_argument("--output", help="Output path (required unless --print-queries)")
    ap.add_argument("--month", help="Target month, e.g. 2026-04 or 'Apr 2026'. If omitted, auto-detected from workbook headers.")
    ap.add_argument("--results", help="Path to results.json with cohort totals + aggregations")
    ap.add_argument("--print-queries", action="store_true", help="Emit the live queries for the target month and exit")
    args = ap.parse_args()

    if args.month:
        year, month, label = parse_month(args.month)
    else:
        wb = openpyxl.load_workbook(args.input, data_only=True)
        ws = wb["Monthly Insights Report"]
        detected = detect_month_from_workbook(ws)
        if not detected:
            print("ERROR: --month not given and could not auto-detect from workbook.", file=sys.stderr)
            sys.exit(2)
        year, month, label = parse_month(detected)
    print(f"Target month: {label}", file=sys.stderr)

    if args.print_queries:
        print_queries(year, month, label)
        return

    if not args.output or not args.results:
        print("ERROR: --output and --results are required when not using --print-queries.", file=sys.stderr)
        sys.exit(2)

    with open(args.results) as f:
        results = json.load(f)

    apply_results(args.input, args.output, year, month, label, results)


if __name__ == "__main__":
    main()
