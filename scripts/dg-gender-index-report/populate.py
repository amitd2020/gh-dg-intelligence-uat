"""Orchestrator for the Gender Index monthly report skill.

Reads the Gender Index workbook, applies captured query results, and writes a
populated copy. The MCP `execute_query` calls live in the conversation — this
script emits the queries and applies the results.

Typical flow:

  python3 populate.py --print-queries > queries.json
  # (Claude runs each query via execute_query and saves results.json)
  python3 populate.py --input "Gender Index.xlsx" \\
                     --output "Gender Index - May 2026.xlsx" \\
                     --month "May 2026" \\
                     --results results.json

results.json format:
  {
    "active_total":     5500000,
    "female_total":     750000,
    "male_total":       3100000,
    "female_by_region": {"london": 150000, "north west": 80000, ...},
    "female_by_risk":   {"very low risk": 120000, ...},
    "female_by_sic":    {"69100": 10000, ...},
    "female_by_turnover": {"1 to 500K": 50000, ...},
    "male_by_region":   {...},    <- only if male breakdowns were run
    "male_by_risk":     {...},
    "male_by_sic":      {...},
    "male_by_turnover": {...}
  }

Pass --male-definition to override the default from queries.py.
Pass --male-breakdowns to fill Male-Owned columns even if RUN_MALE_BREAKDOWNS=False.
"""

import argparse
import json
import sys
from pathlib import Path

import openpyxl

from queries import (
    DEFAULT_MALE_DEFINITION,
    MALE_OWNED_DEFINITIONS,
    RUN_MALE_BREAKDOWNS,
    WORKBOOK_LAYOUT,
    TURNOVER_ROW_TO_KEY,
    RISK_BAND_LABEL_MAP,
    build_query_templates,
    sic_to_section,
    normalise_region,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def pct(part, total, decimals=2):
    if not total:
        return ""
    return f"{round(part / total * 100, decimals)}%"


def bucket_sic_by_section(by_sic):
    """Aggregate raw SicNumber_1 counts into section letters."""
    out = {}
    for sic, count in (by_sic or {}).items():
        sec = sic_to_section(sic)
        if sec:
            out[sec] = out.get(sec, 0) + count
    return out


def remap_risk_labels(by_risk):
    """Rename ES risk bucket labels to the workbook's Title-Case labels."""
    out = {}
    for k, v in (by_risk or {}).items():
        new_label = RISK_BAND_LABEL_MAP.get(k.strip().lower(), k)
        out[new_label] = out.get(new_label, 0) + v
    return out


def collapse_turnover_buckets(by_turnover):
    """Fold the 500M-1B ES bucket into 100M-500M (workbook has no 500M-1B row)."""
    out = dict(by_turnover or {})
    if "500M to 1B" in out:
        out["100M to 500M"] = out.get("100M to 500M", 0) + out.pop("500M to 1B")
    return out


# ---------------------------------------------------------------------------
# Month column detection / creation
# ---------------------------------------------------------------------------

def find_or_create_month_col(ws, month_label):
    """Return the column index for month_label in the header row.

    If the label already exists, returns that column. If not found, appends
    it to the next empty column in the header row.
    """
    layout = WORKBOOK_LAYOUT
    header_row = layout["month_header_row"]
    start_col = layout["month_header_start_col"]
    label_normalised = month_label.strip().lower()

    for col in range(start_col, ws.max_column + 2):
        val = ws.cell(row=header_row, column=col).value
        if val is None:
            ws.cell(row=header_row, column=col).value = month_label
            print(f"  Month '{month_label}' not found — added to column {openpyxl.utils.get_column_letter(col)}.")
            return col
        if str(val).strip().lower() == label_normalised:
            print(f"  Found month '{month_label}' in column {openpyxl.utils.get_column_letter(col)}.")
            return col
    return None


# ---------------------------------------------------------------------------
# Section writers
# ---------------------------------------------------------------------------

def write_totals(ws, month_col, results):
    layout = WORKBOOK_LAYOUT["totals"]
    ws.cell(row=layout["active"]["row"], column=month_col).value = results.get("active_total")
    ws.cell(row=layout["female"]["row"], column=month_col).value = results.get("female_total")
    ws.cell(row=layout["male"]["row"],   column=month_col).value = results.get("male_total")


def _write_breakdown_table(ws, layout_key, results_prefix, results, total_key, run_male):
    section = WORKBOOK_LAYOUT[layout_key]
    rows = section["rows"]
    label_col = section["label_col"]
    # The Male table may have its OWN label column with a different row order
    # (e.g. the Industry table sorts by Male count for the Male side, with
    # labels in col E). Fall back to the Female label column if not specified.
    male_label_col = section.get("male_label_col", label_col)
    f_cnt = section["female_count_col"]
    f_pct = section["female_pct_col"]
    m_cnt = section["male_count_col"]
    m_pct = section["male_pct_col"]

    female_total = results.get("female_total", 0) or 0
    male_total   = results.get("male_total", 0) or 0

    # Build data dicts once per table.
    if layout_key == "industry":
        if f"{results_prefix}_by_section" in results:
            f_data = results.get(f"{results_prefix}_by_section", {})
        else:
            f_data = bucket_sic_by_section(results.get(f"{results_prefix}_by_sic", {}))
        if run_male:
            if "male_by_section" in results:
                m_data = results.get("male_by_section", {})
            else:
                m_data = bucket_sic_by_section(results.get("male_by_sic", {}))
        else:
            m_data = {}
    elif layout_key == "regions":
        f_data = {normalise_region(k): v for k, v in results.get(f"{results_prefix}_by_region", {}).items()}
        m_data = {normalise_region(k): v for k, v in results.get("male_by_region", {}).items()} if run_male else {}
    elif layout_key == "risk":
        f_data = remap_risk_labels(results.get(f"{results_prefix}_by_risk", {}))
        m_data = remap_risk_labels(results.get("male_by_risk", {})) if run_male else {}
    elif layout_key == "turnover":
        f_data = collapse_turnover_buckets(results.get(f"{results_prefix}_by_turnover", {}))
        m_data = collapse_turnover_buckets(results.get("male_by_turnover", {})) if run_male else {}

    def _row_key(raw_label):
        if not raw_label:
            return ""
        if layout_key == "industry":
            return str(raw_label).strip()[0].upper()
        elif layout_key == "regions":
            return normalise_region(raw_label)
        else:
            return str(raw_label).strip()

    for row in range(rows[0], rows[1] + 1):
        # Female side keyed off the female label column.
        f_raw = ws.cell(row=row, column=label_col).value
        f_key = _row_key(f_raw)
        if f_key:
            f_count = f_data.get(f_key, 0)
            ws.cell(row=row, column=f_cnt).value = f_count
            ws.cell(row=row, column=f_pct).value = pct(
                f_count,
                sum(f_data.values()) if layout_key in ("risk",) else female_total,
                decimals=4 if layout_key == "turnover" else 2
            )

        if run_male:
            # Male side keyed off the male label column (may differ from female).
            m_raw = ws.cell(row=row, column=male_label_col).value
            m_key = _row_key(m_raw)
            if m_key:
                m_count = m_data.get(m_key, 0)
                ws.cell(row=row, column=m_cnt).value = m_count
                ws.cell(row=row, column=m_pct).value = pct(
                    m_count,
                    sum(m_data.values()) if layout_key in ("risk",) else male_total,
                    decimals=4 if layout_key == "turnover" else 2
                )


# ---------------------------------------------------------------------------
# Print queries
# ---------------------------------------------------------------------------

def print_queries(male_definition=None, run_male=None):
    templates = build_query_templates(male_definition)
    run_male_flag = run_male if run_male is not None else RUN_MALE_BREAKDOWNS
    out = {}
    for name, spec in templates.items():
        if spec.get("optional") and not run_male_flag:
            continue
        out[name] = {
            "label": spec["label"],
            "dsl": spec["dsl"],
            "extract": spec["extract"],
        }
    print(json.dumps(out, indent=2))
    if not run_male_flag:
        print("\n# NOTE: male_breakdown omitted. Pass --male-breakdowns to include it.",
              file=sys.stderr)


# ---------------------------------------------------------------------------
# Main fill logic
# ---------------------------------------------------------------------------

def apply_results(input_path, output_path, month_label, results, run_male=None):
    run_male_flag = run_male if run_male is not None else RUN_MALE_BREAKDOWNS

    wb = openpyxl.load_workbook(input_path)
    sheet_name = WORKBOOK_LAYOUT["sheet_name"]
    try:
        ws = wb[sheet_name]
    except KeyError:
        ws = wb.worksheets[0]
        print(f"WARNING: sheet '{sheet_name}' not found, using '{ws.title}'", file=sys.stderr)

    month_col = find_or_create_month_col(ws, month_label)
    if month_col is None:
        print("ERROR: could not locate or create month column.", file=sys.stderr)
        sys.exit(1)

    write_totals(ws, month_col, results)

    for section_key in ("industry", "regions", "risk", "turnover"):
        _write_breakdown_table(ws, section_key, "female", results, "female_total", run_male_flag)

    wb.save(output_path)
    print(f"\n=== Gender Index filled ===")
    print(f"Month:    {month_label}")
    print(f"Output:   {output_path}")
    print(f"\nHeadline totals:")
    print(f"  Active companies:    {results.get('active_total', 'n/a')}")
    print(f"  Female-Owned:        {results.get('female_total', 'n/a')}")
    print(f"  Male-Owned:          {results.get('male_total', 'n/a')}")
    if run_male_flag:
        print(f"  Male breakdowns:     filled (cols F-G)")
    else:
        print(f"  Male breakdowns:     skipped (pass --male-breakdowns to enable)")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input",  help="Path to Gender Index.xlsx")
    ap.add_argument("--output", help="Output path (required unless --print-queries)")
    ap.add_argument("--month",  help="Target month label as it appears in row 2, e.g. 'May 2026'")
    ap.add_argument("--results", help="Path to results.json containing captured query outputs")
    ap.add_argument("--male-definition", choices=list(MALE_OWNED_DEFINITIONS.keys()),
                    default=None, help="Override the male-owned definition from queries.py")
    ap.add_argument("--male-breakdowns", action="store_true",
                    help="Fill Male-Owned breakdown columns (cols F-G)")
    ap.add_argument("--no-male-breakdowns", action="store_true",
                    help="Skip Male-Owned breakdown columns even if RUN_MALE_BREAKDOWNS=True")
    ap.add_argument("--print-queries", action="store_true",
                    help="Emit queries as JSON to stdout and exit")
    args = ap.parse_args()

    run_male = None
    if args.male_breakdowns:
        run_male = True
    elif args.no_male_breakdowns:
        run_male = False

    if args.print_queries:
        print_queries(male_definition=args.male_definition, run_male=run_male)
        return

    missing = [f for f, v in [("--input", args.input), ("--output", args.output),
                               ("--month", args.month), ("--results", args.results)] if not v]
    if missing:
        print(f"ERROR: {', '.join(missing)} required unless --print-queries.", file=sys.stderr)
        sys.exit(2)

    if Path(args.output).resolve() == Path(args.input).resolve():
        print("ERROR: --output must differ from --input.", file=sys.stderr)
        sys.exit(2)

    with open(args.results) as f:
        results = json.load(f)

    apply_results(args.input, args.output, args.month, results, run_male=run_male)


if __name__ == "__main__":
    main()
