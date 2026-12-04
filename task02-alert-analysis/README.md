# Task 02: Analyze Synthetic Alerts (Fictional, Synthetic Data)

**All data here is synthetic.** The lab, assets and alerts are fictional. No real systems, accounts, credentials or personal data were used.

## Goal
Group the synthetic alerts **by time and asset** and produce the **Alert analysis**, with validation evidence.

## Starting point from Task 01
The same three fictional assets from Task 01 (Authorized Lab Inventory) are used, with the same scope rule.

| Asset | Name | In scope |
|---|---|---|
| LAB-01 | Lab Workstation 01 | yes |
| LAB-02 | Lab Server 02 | yes |
| LAB-03 | Lab Gateway 03 | yes |

Asset names and the scope rule are copied into the script from the Task 01 README; the script does not read Task 01's `asset-inventory.csv`. Anything else (for example LAB-99) is out of scope and reported, not counted. The per-asset totals below (9 / 7 / 8) match the Task 01 inventory, which is used as a cross-check in test T01.

## Files
| File | Role |
|---|---|
| `practice-data.csv` | Original input (24 alerts, 6 fields). Never modified. |
| `data-dictionary.csv` | Field meanings (supplied). |
| `build_alert_analysis.py` | Groups the alerts and runs all validation cases. |
| `alert-analysis.csv` | **Main output: the Alert analysis.** One row per (4-hour window, asset) group. |
| `validation-template.csv` | The supplied template, now filled in (T01-T07: expected, observed, PASS/FAIL, evidence path). `validation-results.csv` is an identical copy. |
| `evidence/T01.txt` to `evidence/T07.txt` | Raw output of each test. |
| `exceptions.csv` | Exception report produced by test T03 (rows rejected from the test input, not from the real data). |

## Workflow (original to output)
`practice-data.csv` (original) -> `build_alert_analysis.py` -> `alert-analysis.csv`

To reproduce: put `practice-data.csv` next to the script and run `python3 build_alert_analysis.py`. Python 3 standard library only. Exit code 0 means all tests passed.

## Grouping method
1. Read the file and check the header is exactly `alert_id,timestamp,asset,event,severity,source`, otherwise the script stops.
2. Validate each row; rejected rows go to the exception list and are never counted or silently fixed.
3. Put each valid alert into a fixed **4-hour UTC window** aligned to the clock (00-04, 04-08, 08-12, 12-16, 16-20, 20-24), then group by (window, asset).
4. Write one row per group.

## Output columns (`alert-analysis.csv`)
`window_start, window_end, asset_id, asset_name, alert_count, high, medium, low, max_severity, event_types, sources, alert_ids`

Windows include the start time and exclude the end time (an alert at 12:00:00 belongs to the 12-16 window). Combinations with no alerts are not listed.

## Result on the real input
24 alerts, 0 exceptions, 16 groups. Every window holds 4 alerts (the data is one alert per hour).

| Asset | Alerts | High | Medium | Low |
|---|---|---|---|---|
| LAB-01 | 9 | 3 | 2 | 4 |
| LAB-02 | 7 | 2 | 1 | 4 |
| LAB-03 | 8 | 1 | 7 | 0 |

| Window (UTC, MM-DD HH) | Asset | Alerts | High | Medium | Low | Event types |
|---|---|---|---|---|---|---|
| 01-01 08-12 | LAB-01 | 1 | 0 | 1 | 0 | health_check |
| 01-01 08-12 | LAB-02 | 1 | 0 | 1 | 0 | login_failed |
| 01-01 08-12 | LAB-03 | 2 | 0 | 2 | 0 | health_check; policy_denied |
| 01-01 12-16 | LAB-01 | 1 | 0 | 0 | 1 | health_check |
| 01-01 12-16 | LAB-02 | 1 | 0 | 0 | 1 | policy_denied |
| 01-01 12-16 | LAB-03 | 2 | 0 | 2 | 0 | health_check; login_failed |
| 01-01 16-20 | LAB-01 | 2 | 1 | 0 | 1 | health_check |
| 01-01 16-20 | LAB-02 | 1 | 0 | 0 | 1 | health_check |
| 01-01 16-20 | LAB-03 | 1 | 0 | 1 | 0 | login_failed |
| 01-01 20-00 | LAB-01 | 1 | 1 | 0 | 0 | login_failed |
| 01-01 20-00 | LAB-02 | 3 | 1 | 0 | 2 | login_failed; policy_denied |
| 01-02 00-04 | LAB-01 | 2 | 0 | 1 | 1 | health_check; login_failed |
| 01-02 00-04 | LAB-03 | 2 | 1 | 1 | 0 | login_failed; policy_denied |
| 01-02 04-08 | LAB-01 | 2 | 1 | 0 | 1 | health_check; policy_denied |
| 01-02 04-08 | LAB-02 | 1 | 1 | 0 | 0 | policy_denied |
| 01-02 04-08 | LAB-03 | 1 | 0 | 1 | 0 | health_check |

### Findings
- **Largest group:** LAB-02, 2026-01-01 20-24 UTC, 3 alerts (ALERT-0013 and ALERT-0015 `policy_denied` low, then ALERT-0016 `login_failed` high at 23:00).
- **Six high alerts**, each in a different group: LAB-01 16-20 (ALERT-0011), LAB-01 20-24 (ALERT-0014, `login_failed`), LAB-02 20-24 (ALERT-0016, `login_failed`), LAB-03 00-04 (ALERT-0018, `policy_denied`), LAB-01 04-08 (ALERT-0023), LAB-02 04-08 (ALERT-0024, `policy_denied`).
- **By asset:** LAB-01 is mostly `health_check` (6 of 9), LAB-02 mostly `policy_denied` (4 of 7), LAB-03 is mostly medium severity (7 of 8).
- These are descriptive counts on a small synthetic sample. They do not show a real attack.

## Input assumptions and rules
- Header must be exactly `alert_id,timestamp,asset,event,severity,source`.
- `alert_id` is kept as text. `timestamp` must be ISO 8601 UTC in the form `YYYY-MM-DDTHH:MM:SSZ`.
- Allowed severities: low, medium, high (low < medium < high for `max_severity`).
- A row is rejected (listed in the exceptions, not counted) if a field is empty, the `alert_id` is duplicated (the second row is flagged), the asset is outside scope, the severity is invalid, or the timestamp is not valid. Missing values are never replaced silently.

## Validation cases
| ID | Case | Expected | Observed | Result |
|---|---|---|---|---|
| T01 | Normal input | 24 alerts, 16 groups, 4 per window, per asset 9 / 7 / 8, 0 exceptions, largest group LAB-02 20-24 with 3 | Same | PASS |
| T02 | Empty input (header only) | 0 groups, 0 exceptions, no crash | Same | PASS |
| T03 | Constraint violation (out-of-scope asset, blank asset) | Both flagged, valid row counted | Same | PASS |
| T04 | Duplicate alert_id | Second row flagged | Same | PASS |
| T05 | Invalid severity (critical) | Row flagged, not counted | Same | PASS |
| T06 | Invalid timestamp | Row flagged, not counted | Same | PASS |
| T07 | Window boundary (11:59:59 vs 12:00:00) and asset split | 3 groups: 08-12 LAB-01 (2), 08-12 LAB-02 (1), 12-16 LAB-01 (1) | Same | PASS |

The expected values were written into the script before running it. Evidence for each case is in `evidence/`.

## Limitations
- Fixed 4-hour windows can split related alerts across a window edge (for example ALERT-0011 at 18:00 and ALERT-0014 at 21:00 on LAB-01 fall in different windows). A sliding window would handle this better.
- The window size is a choice made for hourly data, set by `WINDOW_HOURS` in the script.
- Test inputs T02 to T07 are small synthetic strings built inside the script.
- Only UTC timestamps in the exact format above are accepted.
- The analysis counts and groups alerts only. It does not correlate across assets or score risk.
