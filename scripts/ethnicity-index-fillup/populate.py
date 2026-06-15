"""Orchestrator for the Ethnicity Index fillup skill.

Reads the Ethnicity Index workbook, applies the captured query results, and writes
a populated copy. The MCP `execute_query` calls live in the conversation — this
script just emits the queries and applies the results.

Typical flow:

  python3 populate.py --print-queries > queries.json
  # (Claude runs each query via execute_query and writes results.json)
  python3 populate.py --input "Ethnicity Index.xlsx" \
                     --output "Ethnicity_Index_populated.xlsx" \
                     --results results.json

------------------------------------------------------------------------------
v2 results.json shape
------------------------------------------------------------------------------
{
  "active": 5500944, "ethnic": 320000, "non_british": 38000, "british": 282000,
  "by_region":  {"london": 104000, ...},        # from "ethnic_breakdown"
  "by_risk":    {"low risk": 95000, ...},        # from "ethnic_breakdown"
  "by_turnover":{"1 to 500K": 4000, ...},        # from "ethnic_breakdown"
  "by_section": {"A": 1470, "B": 294, ... "U": 49}   # from sic_A … sic_U queries
}

`by_section` is keyed by SIC section letter and written straight to the
workbook. If a caller still supplies the old raw-code `by_sic` map instead,
populate.py falls back to bucketing it (sic_to_section) for compatibility.
"""

import argparse
import json
import sys

import openpyxl

from queries import (
    QUERY_TEMPLATES,
    sic_to_section,
    RISK_BAND_LABEL_MAP,
    normalise_region,
    WORKBOOK_LAYOUT,
    TURNOVER_ROW_TO_KEY,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def pct_str(part, total):
    if not total:
        return ""
    return f"{round(part / total * 100, 2)}%"


def bucket_sic_by_section(by_sic):
    """Aggregate raw SicNumber_1 counts into section letters (legacy fallback)."""
    out = {}
    for sic, count in (by_sic or {}).items():
        sec = sic_to_section(sic) or "Not Specified"
        out[sec] = out.get(sec, 0) + count
    return out


def resolve_sic_sections(results):
    """Return a {section_letter: count} map.

    Preferred (v2): results["by_section"] built from the sic_A … sic_U
    per-section count queries. Legacy fallback: bucket results["by_sic"]
    raw codes into section letters.
    """
    by_section = results.get("by_section")
    if by_section:
        return dict(by_section)
    return bucket_sic_by_section(results.get("by_sic", {}))


def remap_risk_labels(by_risk):
    """Rename ES risk bucket labels to the workbook's Title-Case labels."""
    out = {}
    for k, v in (by_risk or {}).items():
        new_label = RISK_BAND_LABEL_MAP.get(k.strip().lower(), k)
        out[new_label] = out.get(new_label, 0) + v
    return out


def collapse_turnover_buckets(by_turnover):
    """Fold the 500M-1B bucket into 100M-500M (workbook skips 500M-1B as its own row)."""
    out = dict(by_turnover or {})
    if "500M to 1B" in out:
        out["100M to 500M"] = out.get("100M to 500M", 0) + out.pop("500M to 1B")
    return out


# ---------------------------------------------------------------------------
# Print queries
# ---------------------------------------------------------------------------

def print_queries():
    out = {}
    for name, spec in QUERY_TEMPLATES.items():
        entry = {
            "label": spec["label"],
            "dsl": spec["dsl"],
            "extract": spec["extract"],
        }
        # SIC-section queries carry the workbook letter they feed.
        if "sic_section" in spec:
            entry["sic_section"] = spec["sic_section"]
        # Turnover-band queries carry the workbook row label they feed.
        if "turnover_band" in spec:
            entry["turnover_band"] = spec["turnover_band"]
        out[name] = entry
    print(json.dumps(out, indent=2))


# ---------------------------------------------------------------------------
# Apply results
# ---------------------------------------------------------------------------

def apply_results(input_path, output_path, results):
    wb = openpyxl.load_workbook(input_path)
    ws = wb["Ethnicity Index"]

    layout = WORKBOOK_LAYOUT

    # ----- Section 1: top totals -----
    for key, loc in layout["totals"].items():
        val = results.get(key)
        if val is not None:
            ws.cell(row=loc["row"], column=loc["col"]).value = val

    ethnic_total = results.get("ethnic", 0) or results.get("ethnic_total", 0)

    # ----- Section 2: regional breakdown -----
    by_region = results.get("by_region", {}) or {}
    r_layout = layout["regions"]
    for r in range(r_layout["rows"][0], r_layout["rows"][1] + 1):
        label = ws.cell(row=r, column=r_layout["label_col"]).value
        key = normalise_region(label)
        if not key:
            continue
        cnt = by_region.get(key, 0)
        ws.cell(row=r, column=r_layout["count_col"]).value = cnt
        ws.cell(row=r, column=r_layout["pct_col"]).value = pct_str(cnt, ethnic_total)

    # ----- Section 3: SIC sections -----
    # v2: counts come from the per-section sic_A … sic_U queries
    # (results["by_section"], keyed by letter). Legacy raw-code maps still work.
    by_section = resolve_sic_sections(results)
    s_layout = layout["sic_sections"]
    for r in range(s_layout["rows"][0], s_layout["rows"][1] + 1):
        letter = ws.cell(row=r, column=s_layout["label_col"]).value
        if not letter:
            continue
        letter = str(letter).strip()
        cnt = by_section.get(letter, 0)
        ws.cell(row=r, column=s_layout["count_col"]).value = cnt
        ws.cell(row=r, column=s_layout["pct_col"]).value = pct_str(cnt, ethnic_total)

    # ----- Section 4: risk bands -----
    by_risk = remap_risk_labels(results.get("by_risk", {}))
    risk_total = sum(by_risk.values())
    rk_layout = layout["risk"]
    for r in range(rk_layout["rows"][0], rk_layout["rows"][1] + 1):
        band = ws.cell(row=r, column=rk_layout["label_col"]).value
        if not band:
            continue
        cnt = by_risk.get(str(band).strip(), 0)
        ws.cell(row=r, column=rk_layout["count_col"]).value = cnt
        ws.cell(row=r, column=rk_layout["pct_col"]).value = pct_str(cnt, risk_total)

    # ----- Section 5: turnover -----
    by_turnover = collapse_turnover_buckets(results.get("by_turnover", {}))
    turnover_total = sum(by_turnover.values())
    t_layout = layout["turnover"]
    for r in range(t_layout["rows"][0], t_layout["rows"][1] + 1):
        label = ws.cell(row=r, column=t_layout["label_col"]).value
        if not label:
            continue
        key = TURNOVER_ROW_TO_KEY.get(str(label).strip(), str(label).strip())
        cnt = by_turnover.get(key, 0)
        ws.cell(row=r, column=t_layout["count_col"]).value = cnt
        ws.cell(row=r, column=t_layout["pct_col"]).value = pct_str(cnt, turnover_total)

    wb.save(output_path)
    print(f"Saved: {output_path}")
    print()
    print("=== Headline totals ===")
    for key, loc in layout["totals"].items():
        val = ws.cell(row=loc["row"], column=loc["col"]).value
        label = ws.cell(row=loc["row"], column=1).value
        print(f"  {label:35s} {val}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="Path to Ethnicity Index.xlsx")
    ap.add_argument("--output", help="Output path (required unless --print-queries)")
    ap.add_argument("--results", help="Path to results.json containing the captured query outputs")
    ap.add_argument("--print-queries", action="store_true",
                    help="Emit the queries as JSON to stdout and exit")
    args = ap.parse_args()

    if args.print_queries:
        print_queries()
        return

    if not args.input or not args.output or not args.results:
        print("ERROR: --input, --output and --results are required unless --print-queries.", file=sys.stderr)
        sys.exit(2)

    with open(args.results) as f:
        results = json.load(f)

    apply_results(args.input, args.output, results)


if __name__ == "__main__":
    main()
