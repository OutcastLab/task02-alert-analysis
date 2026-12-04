#!/usr/bin/env python3
"""Task 02: Analyze synthetic alerts - group alerts by time window and asset.

ALL DATA IS SYNTHETIC (fictional practice case). Python 3 standard library only.

Workflow: practice-data.csv (original, never modified)
          -> build_alert_analysis.py -> alert-analysis.csv
Also runs the validation cases and writes evidence/T0x.txt, exceptions.csv,
validation-template.csv (filled in) and validation-results.csv (identical copy).

Run:  python3 build_alert_analysis.py     (exit code 0 = all tests passed)
"""
import csv
import io
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ---- documented assumptions / rules -------------------------------------
HEADER = ["alert_id", "timestamp", "asset", "event", "severity", "source"]
# Scope and names carried over from Task 01 (Authorized Lab Inventory).
ASSETS = {
    "LAB-01": "Lab Workstation 01",
    "LAB-02": "Lab Server 02",
    "LAB-03": "Lab Gateway 03",
}
RANK = {"low": 1, "medium": 2, "high": 3}
WINDOW_HOURS = 4                      # fixed clock-aligned buckets, UTC
TS_FORMAT = "%Y-%m-%dT%H:%M:%SZ"      # ISO 8601 UTC, e.g. 2026-01-01T08:00:00Z
OUT_COLUMNS = ["window_start", "window_end", "asset_id", "asset_name",
               "alert_count", "high", "medium", "low", "max_severity",
               "event_types", "sources", "alert_ids"]
EXC_COLUMNS = ["line_number", "alert_id", "raw_row", "reasons"]


def read_file(path):
    with open(path, newline="", encoding="utf-8") as f:
        return f.read()


def write_file(path, text):
    with open(path, "w", newline="", encoding="utf-8") as f:
        f.write(text)


def iso(dt):
    return dt.strftime(TS_FORMAT)


def parse_csv(text):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or rows[0] != HEADER:
        raise ValueError("header must be exactly: " + ",".join(HEADER))
    return rows[1:]


def validate(data_rows):
    """Return (valid, exceptions). Nothing is fixed or replaced silently."""
    seen, valid, exceptions = set(), [], []
    for line_no, row in enumerate(data_rows, start=2):
        if row == []:                       # blank line
            continue
        raw = ",".join(row)
        if len(row) != len(HEADER):
            exceptions.append({"line_number": line_no, "alert_id": row[0] if row else "",
                               "raw_row": raw, "reasons": "wrong_field_count"})
            continue
        rec = dict(zip(HEADER, row))
        reasons = []
        empty = [k for k, v in rec.items() if v.strip() == ""]
        if empty:
            reasons.append("empty_field:" + "|".join(empty))
        if rec["alert_id"] and rec["alert_id"] in seen:
            reasons.append("duplicate_alert_id")
        if rec["asset"].strip() and rec["asset"] not in ASSETS:
            reasons.append("asset_out_of_scope")
        if rec["severity"].strip() and rec["severity"] not in RANK:
            reasons.append("invalid_severity")
        ts = None
        if rec["timestamp"].strip():
            try:
                ts = datetime.strptime(rec["timestamp"], TS_FORMAT)
            except ValueError:
                reasons.append("invalid_timestamp")
        if rec["alert_id"]:
            seen.add(rec["alert_id"])
        if reasons:
            exceptions.append({"line_number": line_no, "alert_id": rec["alert_id"],
                               "raw_row": raw, "reasons": ";".join(reasons)})
        else:
            valid.append((rec, ts))
    return valid, exceptions


def group(valid):
    """Group valid alerts by (4-hour UTC window, asset)."""
    buckets = {}
    for rec, ts in valid:
        start = ts.replace(hour=ts.hour - ts.hour % WINDOW_HOURS, minute=0, second=0, microsecond=0)
        buckets.setdefault((start, rec["asset"]), []).append(rec)
    out = []
    for (start, asset), recs in sorted(buckets.items()):
        sev = [r["severity"] for r in recs]
        out.append({
            "window_start": iso(start),
            "window_end": iso(start + timedelta(hours=WINDOW_HOURS)),
            "asset_id": asset,
            "asset_name": ASSETS[asset],
            "alert_count": len(recs),
            "high": sev.count("high"),
            "medium": sev.count("medium"),
            "low": sev.count("low"),
            "max_severity": max(sev, key=RANK.get),
            "event_types": "; ".join(sorted({r["event"] for r in recs})),
            "sources": "; ".join(sorted({r["source"] for r in recs})),
            "alert_ids": "; ".join(r["alert_id"] for r in recs),
        })
    return out


def run_analysis(text):
    valid, exceptions = validate(parse_csv(text))
    return group(valid), exceptions, len(valid)


def to_csv_text(rows, columns):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


# ---- validation cases -----------------------------------------------------
def mk(*rows):
    return ",".join(HEADER) + "\n" + "".join(r + "\n" for r in rows)


def summary(groups):
    return [(g["window_start"], g["asset_id"], g["alert_count"]) for g in groups]


def case(tid, name, expected, observed, detail):
    return {"id": tid, "case": name, "expected": str(expected), "observed": str(observed),
            "passed": expected == observed, "detail": detail}


def run_tests(real_text):
    results, t03_exceptions = [], []

    # T01 normal input (real file). Expected values fixed BEFORE running:
    # hourly data -> 4 alerts per 4h window x 6 windows; per-asset totals match Task 01.
    groups, exc, _ = run_analysis(real_text)
    per_window = {}
    for g in groups:
        per_window[g["window_start"]] = per_window.get(g["window_start"], 0) + g["alert_count"]
    top = sorted(groups, key=lambda g: (-g["alert_count"], g["window_start"], g["asset_id"]))[0]
    obs = {"total": sum(g["alert_count"] for g in groups), "groups": len(groups),
           "per_asset": {a: sum(g["alert_count"] for g in groups if g["asset_id"] == a) for a in ASSETS},
           "window_totals": [per_window[k] for k in sorted(per_window)],
           "exceptions": len(exc),
           "largest_group": (top["window_start"], top["asset_id"], top["alert_count"])}
    exp = {"total": 24, "groups": 16, "per_asset": {"LAB-01": 9, "LAB-02": 7, "LAB-03": 8},
           "window_totals": [4, 4, 4, 4, 4, 4], "exceptions": 0,
           "largest_group": ("2026-01-01T20:00:00Z", "LAB-02", 3)}
    results.append(case("T01", "Normal input (practice-data.csv, 24 records)", exp, obs,
                        to_csv_text(groups, OUT_COLUMNS)))

    # T02 empty input (header only)
    groups, exc, _ = run_analysis(mk())
    results.append(case("T02", "Empty input (header only)", ([], 0), (groups, len(exc)),
                        "0 groups, 0 exceptions, no crash"))

    # T03 constraint violation: out-of-scope asset + blank asset + one valid row
    text = mk("SYN-T03-01,2026-01-01T08:00:00Z,LAB-01,health_check,low,lab-endpoint",
              "SYN-T03-02,2026-01-01T09:00:00Z,LAB-99,health_check,low,lab-endpoint",
              "SYN-T03-03,2026-01-01T10:00:00Z,,health_check,low,lab-endpoint")
    groups, exc, _ = run_analysis(text)
    t03_exceptions = exc
    results.append(case("T03", "Constraint violation (out-of-scope asset LAB-99, blank asset)",
                        ([("2026-01-01T08:00:00Z", "LAB-01", 1)],
                         [("SYN-T03-02", "asset_out_of_scope"), ("SYN-T03-03", "empty_field:asset")]),
                        (summary(groups), [(e["alert_id"], e["reasons"]) for e in exc]),
                        to_csv_text(exc, EXC_COLUMNS)))

    # T04 duplicate alert_id -> second occurrence flagged
    text = mk("SYN-T04-01,2026-01-01T08:00:00Z,LAB-01,login_failed,high,lab-gateway",
              "SYN-T04-01,2026-01-01T08:30:00Z,LAB-01,login_failed,high,lab-gateway")
    groups, exc, _ = run_analysis(text)
    results.append(case("T04", "Duplicate alert_id (second row flagged)",
                        ([("2026-01-01T08:00:00Z", "LAB-01", 1)], [(3, "duplicate_alert_id")]),
                        (summary(groups), [(e["line_number"], e["reasons"]) for e in exc]),
                        to_csv_text(exc, EXC_COLUMNS)))

    # T05 invalid severity
    groups, exc, _ = run_analysis(mk("SYN-T05-01,2026-01-01T08:00:00Z,LAB-02,policy_denied,critical,lab-service"))
    results.append(case("T05", "Invalid severity (critical), not counted",
                        ([], [("SYN-T05-01", "invalid_severity")]),
                        (summary(groups), [(e["alert_id"], e["reasons"]) for e in exc]),
                        to_csv_text(exc, EXC_COLUMNS)))

    # T06 invalid timestamp
    groups, exc, _ = run_analysis(mk("SYN-T06-01,2026-01-01 08:00,LAB-03,health_check,low,lab-endpoint"))
    results.append(case("T06", "Invalid timestamp (not ISO 8601 UTC), not counted",
                        ([], [("SYN-T06-01", "invalid_timestamp")]),
                        (summary(groups), [(e["alert_id"], e["reasons"]) for e in exc]),
                        to_csv_text(exc, EXC_COLUMNS)))

    # T07 window boundaries: 11:59:59 stays in 08-12, 12:00:00 starts 12-16; other asset = other group
    text = mk("SYN-T07-01,2026-01-01T08:00:00Z,LAB-01,health_check,low,lab-endpoint",
              "SYN-T07-02,2026-01-01T11:59:59Z,LAB-01,login_failed,high,lab-gateway",
              "SYN-T07-03,2026-01-01T12:00:00Z,LAB-01,health_check,medium,lab-service",
              "SYN-T07-04,2026-01-01T09:00:00Z,LAB-02,policy_denied,low,lab-service")
    groups, exc, _ = run_analysis(text)
    results.append(case("T07", "Window boundary (11:59:59 vs 12:00:00) and asset split",
                        [("2026-01-01T08:00:00Z", "LAB-01", 2), ("2026-01-01T08:00:00Z", "LAB-02", 1),
                         ("2026-01-01T12:00:00Z", "LAB-01", 1)],
                        summary(groups), to_csv_text(groups, OUT_COLUMNS)))
    return results, t03_exceptions


def main():
    src = HERE / "practice-data.csv"
    if not src.exists():
        print("ERROR: practice-data.csv not found next to the script")
        return 2
    real_text = read_file(src)
    groups, exceptions, n_valid = run_analysis(real_text)
    write_file(HERE / "alert-analysis.csv", to_csv_text(groups, OUT_COLUMNS))
    print(f"Real input: {n_valid} valid, {len(exceptions)} exceptions -> {len(groups)} groups "
          f"-> alert-analysis.csv")

    results, t03_exc = run_tests(real_text)
    write_file(HERE / "exceptions.csv", to_csv_text(t03_exc, EXC_COLUMNS))
    (HERE / "evidence").mkdir(exist_ok=True)
    rows = []
    for r in results:
        verdict = "PASS" if r["passed"] else "FAIL"
        write_file(HERE / "evidence" / f"{r['id']}.txt",
                   f"Test: {r['id']}\nCase: {r['case']}\nExpected: {r['expected']}\n"
                   f"Observed: {r['observed']}\nResult: {verdict}\n--- raw output ---\n{r['detail']}\n")
        rows.append({"test_id": r["id"], "test_case": r["case"], "expected": r["expected"],
                     "observed": r["observed"], "pass_fail": verdict, "evidence": f"evidence/{r['id']}.txt"})
        print(r["id"], verdict, "-", r["case"])
    text = to_csv_text(rows, ["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
    write_file(HERE / "validation-template.csv", text)
    write_file(HERE / "validation-results.csv", text)
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
