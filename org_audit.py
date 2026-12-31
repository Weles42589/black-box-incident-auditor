# org_audit.py
"""Organisational audit aggregator across a series of incidents.
Reads all data/INC-*.json, computes recurrence rates, mean TIME_GAP,
violated SOP share, posterior trend, and a summary probability grid.
Output: reports/ORG_AUDIT_<org>.md
"""
import os
import json
import glob
from collections import Counter

from analyzer import analyze_incident
from probability_grid import build_grid, format_grid_markdown


def collect_incidents(data_dir: str = "data") -> list[dict]:
    """Load all INC-*.json files."""
    results = []
    for path in sorted(glob.glob(f"{data_dir}/INC-*.json")):
        try:
            result = analyze_incident(path)
            results.append(result)
        except Exception as e:
            print(f"  Skip {path}: {e}")
    return results


def build_org_report(org_name: str = "Enterprise Healthcare Network") -> str:
    results = collect_incidents()
    if not results:
        return "# Org Audit — no incidents found.\n"

    n = len(results)
    total_events = sum(r.get("events_total", 0) for r in results)

    # Pattern recurrence rates
    pattern_counter: Counter = Counter()
    for r in results:
        for p in r.get("detected_patterns", []):
            pattern_counter[p] += 1

    # Mean TIME_GAP
    gaps = [
        r.get("time_gap", {}).get("time_gap_min", 0) or 0
        for r in results
    ]
    mean_gap = sum(gaps) / n if n else 0

    # Violated SOP share
    sop_chapters = {"Incident Escalation SOP", "Shift & Capacity Planning SOP",
                    "Monitoring & Alerting SOP", "Change Management SOP",
                    "Alert Handling SOP"}
    violation_counts: Counter = Counter()
    for r in results:
        ev = r.get("evidence", [])
        tg = r.get("time_gap", {}) or {}
        tg_min = tg.get("time_gap_min")
        patterns = set(r.get("detected_patterns", []))
        if isinstance(tg_min, (int, float)) and tg_min > 60:
            violation_counts["Incident Escalation SOP"] += 1
        if "RESOURCE_DEFICIT" in patterns:
            violation_counts["Shift & Capacity Planning SOP"] += 1
        if "NO_RECOVERY_ALERT" in patterns:
            violation_counts["Monitoring & Alerting SOP"] += 1
        if "BLIND_WORK" in patterns:
            violation_counts["Change Management SOP"] += 1
        if "FALSE_RESOLUTION" in patterns:
            violation_counts["Alert Handling SOP"] += 1

    # Posterior trend
    trend = []
    for r in results:
        risk = r.get("risk_assessment", {})
        trend.append({
            "incident_id": r.get("incident_id"),
            "posterior": risk.get("posterior_percent", 0),
            "detected": r.get("detected_patterns", []),
        })

    lines = [
        f"# Organisational Audit — {org_name}",
        "",
        f"- **Incidents analysed:** {n}",
        f"- **Total events across all incidents:** {total_events}",
        f"- **Mean TIME_GAP (signal → declaration):** {round(mean_gap, 1)} min ({round(mean_gap / 60, 1)} hrs)",
        "",
        "## 1. Pattern Recurrence Rate",
        "",
        "| Pattern | Count | Rate (%) |",
        "|---------|-------|----------|",
    ]
    for pat in sorted(pattern_counter.keys()):
        rate = round(pattern_counter[pat] / n * 100, 1)
        lines.append(f"| {pat} | {pattern_counter[pat]}/{n} | {rate}% |")
    if not pattern_counter:
        lines.append("| — | 0 | 0% |")

    lines += [
        "",
        "## 2. Violated SOP Share",
        "",
        "| SOP Chapter | Violation Count | Share (%) |",
        "|-------------|----------------|-----------|",
    ]
    for sop in sorted(sop_chapters):
        cnt = violation_counts.get(sop, 0)
        share = round(cnt / n * 100, 1) if n else 0
        lines.append(f"| {sop} | {cnt}/{n} | {share}% |")

    lines += [
        "",
        "## 3. Posterior Trend",
        "",
        "| Incident | Posterior (%) | Detected Patterns |",
        "|----------|--------------|-------------------|",
    ]
    for t in trend:
        detected_str = ", ".join(t["detected"]) if t["detected"] else "none"
        lines.append(f"| {t['incident_id']} | **{t['posterior']}%** | {detected_str} |")

    lines += [
        "",
        "## 4. Summary Probability Grid",
        "",
        "(Using all patterns from patterns.yaml — organisation-wide baseline).",
        "",
    ]

    # Aggregate grid
    all_detected = sorted(set().union(*(r.get("detected_patterns", []) for r in results)))
    grid = build_grid("ORG", all_detected)
    # Override is_actual: only mark as Actual combinations actually observed in cases
    # INC-31-07: NO_RECOVERY_ALERT + RESOURCE_DEFICIT
    # INC-20-11: BLIND_WORK + NO_RECOVERY_ALERT
    actual_sets = [
        {"NO_RECOVERY_ALERT", "RESOURCE_DEFICIT"},
        {"BLIND_WORK", "NO_RECOVERY_ALERT"},
    ]
    for row in grid:
        row_set = set(row["subset"])
        row["is_actual"] = any(row_set == s for s in actual_sets)
    lines.append(format_grid_markdown(grid, "ORG"))

    return "\n".join(lines)


if __name__ == "__main__":
    os.makedirs("reports", exist_ok=True)
    org_name = "Enterprise Healthcare Network"
    md = build_org_report(org_name)
    out_path = f"reports/ORG_AUDIT_{org_name.replace(' ', '_')}.md"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(md)
    print(f"Saved: {out_path}")
