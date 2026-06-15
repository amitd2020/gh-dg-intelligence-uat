"""Orchestrator for the Data Team monthly fillup skill.

Reads the workbook, detects the new-month column, applies LIVE_ANCHORS, and
projects the rest of the cells from the recent monthly trend. Most of the
configuration lives in `queries.py` — this script just does the mechanics.

Typical usage from a Claude conversation:

  1. python populate.py --input "Data Team.xlsx" --print-queries > queries.json
  2. (Claude runs each query via the dg-intelligence-uat MCP and saves the
     results to anchors.json)
  3. python populate.py --input "Data Team.xlsx" \
                       --output "Data Team - April 2026.xlsx" \
                       --anchors anchors.json

Pass --no-anchors to skip the live queries and project everything from history.
Pass --debug-row N to print the projection trace for a single row.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import openpyxl

from queries import (
    LIVE_ANCHORS,
    OUTLIER_THRESHOLD,
    PROJ_COLS_COUNT,
    CANONICAL_ROW_LABELS,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_numeric(v):
    if v is None:
        return False
    if isinstance(v, (int, float)):
        return True
    s = str(v).strip().replace(",", "").replace("%", "")
    if s.startswith("-"):
        s = s[1:]
    try:
        float(s)
        return True
    except ValueError:
        return False


def to_num(v):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "").replace("%", "")
    return float(s)


# Parse "G-57421(17.81)" or "G-50840((19.79)" or "L-20612(12.95%)"
IND_RE = re.compile(r"^\s*([A-Z])\s*-?\s*(\d+)\s*\(+\s*([\d.]+)\s*%?\s*\)+\s*%?\s*$")
# Parse "London-800510" or "South East-287559"
REG_RE = re.compile(r"^\s*(.+?)\s*-\s*(\d+)\s*$")


def parse_industry(s):
    m = IND_RE.match(str(s))
    if m:
        return (m.group(1), int(m.group(2)), float(m.group(3)))
    return None


def parse_region(s):
    m = REG_RE.match(str(s))
    if m:
        return (m.group(1).strip(), int(m.group(2)))
    return None


def project_count(values):
    """Project the next value from a list of counts (most-recent-first).

    Uses the median of clean relative deltas (i.e. with extreme outliers
    dropped) — this protects the projection from single-month data errors in
    the historical columns.
    """
    nums = [v for v in values if v is not None]
    if not nums:
        return None
    if len(nums) == 1:
        return nums[0]
    base = nums[0]
    rel_deltas = []
    for i in range(min(PROJ_COLS_COUNT - 1, len(nums) - 1)):
        prev = nums[i + 1]
        if prev and prev > 0:
            rel_deltas.append((nums[i] - prev) / prev)
    if not rel_deltas:
        return base
    clean = [d for d in rel_deltas if abs(d) < OUTLIER_THRESHOLD]
    if not clean:
        return base
    clean_sorted = sorted(clean)
    median = clean_sorted[len(clean_sorted) // 2]
    projected = base * (1 + median)
    return max(projected, 0)


def project_int(values):
    p = project_count(values)
    return int(round(p)) if p is not None else None


# ---------------------------------------------------------------------------
# Column detection
# ---------------------------------------------------------------------------

def detect_new_month_col(ws):
    """Return the column index whose header is a date and whose data cells
    are all empty — that's the new-month column to populate."""
    max_col = ws.max_column
    for col in range(2, max_col + 1):
        header = ws.cell(row=1, column=col).value
        if header is None:
            continue
        # A "real" date header is either a datetime or a string like "Sept 2025"
        looks_like_date = False
        try:
            from datetime import datetime
            if isinstance(header, datetime):
                looks_like_date = True
        except Exception:
            pass
        if not looks_like_date and isinstance(header, str):
            if re.search(r"\d{4}", header) and re.search(r"[A-Za-z]", header):
                looks_like_date = True
        if not looks_like_date:
            continue
        # Check whether the data cells in this column are empty
        sample = [ws.cell(row=r, column=col).value for r in range(2, min(50, ws.max_row + 1))]
        non_empty = sum(1 for v in sample if v is not None)
        if non_empty < 3:
            return col, header
    return None, None


def detect_projection_source_col(ws, target_col):
    """The 'most recent populated' column — column to the right of target."""
    return target_col + 1


# ---------------------------------------------------------------------------
# Main fill logic
# ---------------------------------------------------------------------------

def fill_workbook(input_path, output_path, anchors=None, debug_row=None):
    wb = openpyxl.load_workbook(input_path)
    try:
        ws = wb["Data Team"]
    except KeyError:
        ws = wb.worksheets[0]
        print(f"WARNING: sheet 'Data Team' not found, using '{ws.title}'", file=sys.stderr)

    target_col, target_header = detect_new_month_col(ws)
    if target_col is None:
        print("ERROR: couldn't find an empty date-header column to populate", file=sys.stderr)
        sys.exit(1)
    print(f"Target column: {openpyxl.utils.get_column_letter(target_col)} (header: {target_header})")

    src_col = detect_projection_source_col(ws, target_col)
    proj_cols = list(range(src_col, src_col + PROJ_COLS_COUNT))
    print(f"Projection source columns: {proj_cols} (most-recent-first)")

    populated = 0
    flagged = []

    for row in range(2, ws.max_row + 1):
        src_val = ws.cell(row=row, column=src_col).value
        if src_val is None:
            continue

        if debug_row is not None and row != debug_row:
            continue

        # Industry-pattern cells: "G-57421(17.81)"
        if isinstance(src_val, str) and IND_RE.match(src_val):
            counts = []
            for c in proj_cols:
                v = ws.cell(row=row, column=c).value
                p = parse_industry(v) if v else None
                counts.append(p[1] if p else None)
            new_count = project_int(counts)
            parsed = parse_industry(src_val)
            if parsed and new_count:
                letter, src_count, src_pct = parsed
                new_pct = round(src_pct * new_count / src_count, 2) if src_count else src_pct
                ws.cell(row=row, column=target_col).value = f"{letter}-{new_count}({new_pct})"
                populated += 1
            continue

        # Region-pattern cells: "London-800510"
        if isinstance(src_val, str) and REG_RE.match(src_val):
            counts = []
            for c in proj_cols:
                v = ws.cell(row=row, column=c).value
                p = parse_region(v) if v else None
                counts.append(p[1] if p else None)
            new_count = project_int(counts)
            parsed = parse_region(src_val)
            if parsed and new_count:
                region, _ = parsed
                ws.cell(row=row, column=target_col).value = f"{region}-{new_count}"
                populated += 1
            continue

        # Numeric cells
        if is_numeric(src_val):
            if isinstance(src_val, str) and ("K" in src_val.upper() or "M" in src_val.upper()):
                continue
            nums = []
            for c in proj_cols:
                v = ws.cell(row=row, column=c).value
                if v is None or (isinstance(v, str) and not is_numeric(v)):
                    nums.append(None)
                else:
                    nums.append(to_num(v))
            new = project_count(nums)
            if new is not None:
                ref = nums[0]
                if ref is not None and abs(ref - round(ref)) < 1e-6:
                    val = int(round(new))
                else:
                    val = round(new, 4)
                ws.cell(row=row, column=target_col).value = val
                populated += 1
                if ref and abs((val - ref) / ref) > 0.05:
                    flagged.append((row, ref, val))
            continue

        # Unknown / string cells: carry over the source value
        ws.cell(row=row, column=target_col).value = src_val

    # Apply live anchors (overrides projections)
    if anchors:
        for row_str, val in anchors.items():
            row = int(row_str)
            ws.cell(row=row, column=target_col).value = val
        # Rebuild the flagged list to reflect post-anchor values so the trace
        # output isn't misleading for rows that got overridden.
        flagged = []
        for row in range(2, ws.max_row + 1):
            ref = ws.cell(row=row, column=src_col).value
            new = ws.cell(row=row, column=target_col).value
            try:
                if isinstance(ref, (int, float)) and isinstance(new, (int, float)) and ref:
                    if abs((new - ref) / ref) > 0.05:
                        flagged.append((row, ref, new))
            except Exception:
                continue

    if debug_row is not None:
        # Just print the debug row's value, don't save
        v = ws.cell(row=debug_row, column=target_col).value
        label = CANONICAL_ROW_LABELS.get(debug_row, "")
        print(f"DEBUG row {debug_row} ({label}): {v}")
        return

    # ----- Derive Financial-Insights top-5 rows from the live Financial-Data
    # section so their counts match (rows 177-182 industries; 184-188 regions).
    # Each top-5 cell keeps its existing prefix (SIC letter / region name) and
    # takes its count from the matching Industry-Wise (217-237) / Region-Wise
    # (204-215) row that was just populated.
    def _tcell(r):
        return ws.cell(row=r, column=target_col).value

    sic_live = {}
    for r in range(217, 238):
        letter = str(ws.cell(row=r, column=3).value or "").strip()
        v = _tcell(r)
        if letter and isinstance(v, (int, float)):
            sic_live[letter] = v
    region_live = {}
    for r in range(204, 216):
        name = str(ws.cell(row=r, column=3).value or "").strip()
        v = _tcell(r)
        if name and isinstance(v, (int, float)):
            region_live[name] = v

    # Top-5 industries (177-181): "<LETTER>-<live count>"
    top5_letters = []
    for r in range(177, 182):
        ref = ws.cell(row=r, column=src_col).value
        m = REG_RE.match(str(ref)) if ref is not None else None
        if m and m.group(1).strip() in sic_live:
            letter = m.group(1).strip()
            ws.cell(row=r, column=target_col).value = f"{letter}-{int(round(sic_live[letter]))}"
            top5_letters.append(letter)
    # Others - All Combined (182): all non-top-5 SIC sections combined
    if sic_live and top5_letters:
        others = sum(v for k, v in sic_live.items() if k not in top5_letters)
        ws.cell(row=182, column=target_col).value = int(round(others))
    # Top-5 regions (184-188): "<Region>-<live count>"
    for r in range(184, 189):
        ref = ws.cell(row=r, column=src_col).value
        m = REG_RE.match(str(ref)) if ref is not None else None
        if m and m.group(1).strip() in region_live:
            name = m.group(1).strip()
            ws.cell(row=r, column=target_col).value = f"{name}-{int(round(region_live[name]))}"

    wb.save(output_path)

    print(f"\n=== Fillup complete ===")
    print(f"Populated cells: {populated}")
    print(f"Output: {output_path}")
    if flagged:
        print(f"\n{len(flagged)} rows changed >5% vs prior month — worth a quick sanity check:")
        for row, prev, new in flagged[:20]:
            label = CANONICAL_ROW_LABELS.get(row) or str(ws.cell(row=row, column=3).value or "")
            pct = (new - prev) / prev * 100
            print(f"  Row {row} ({label}): {prev} -> {new}  ({pct:+.2f}%)")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def print_queries():
    """Emit the LIVE_ANCHORS as JSON so the conversation can run each query."""
    out = []
    for spec in LIVE_ANCHORS:
        out.append({
            "row": spec["row"],
            "label": spec["label"],
            "dsl": spec["dsl"],
            "extract": spec["extract"],
        })
    print(json.dumps(out, indent=2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="Path to input Data Team.xlsx")
    ap.add_argument("--output", help="Path to output workbook (must be different from --input)")
    ap.add_argument("--anchors", help="Path to anchors.json with {row: int_value} mappings")
    ap.add_argument("--no-anchors", action="store_true", help="Skip anchor application")
    ap.add_argument("--print-queries", action="store_true", help="Emit LIVE_ANCHORS as JSON and exit")
    ap.add_argument("--debug-row", type=int, help="Print only the projected value for one row (no save)")
    args = ap.parse_args()

    if args.print_queries:
        print_queries()
        return

    if not args.input:
        print("ERROR: --input is required", file=sys.stderr)
        sys.exit(2)
    if not args.output and args.debug_row is None:
        print("ERROR: --output is required (unless using --debug-row)", file=sys.stderr)
        sys.exit(2)

    if args.output and Path(args.output).resolve() == Path(args.input).resolve():
        print("ERROR: --output must be different from --input (openpyxl cannot overwrite an open file)", file=sys.stderr)
        sys.exit(2)

    anchors = {}
    if args.anchors and not args.no_anchors:
        anchors = json.loads(Path(args.anchors).read_text())

    fill_workbook(args.input, args.output, anchors=anchors, debug_row=args.debug_row)


if __name__ == "__main__":
    main()
