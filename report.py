# report.py
import json
import os
import sys
from analyzer import analyze_incident
from probability_grid import generate_probability_grid_report
from auditor import audit_incident


def _fmt_hours(minutes):
    if not isinstance(minutes, (int, float)):
        return "N/A"
    return f"{minutes} min ({round(minutes / 60.0, 1)} hrs)"


def _is_useful_incident_open(event):
    """INCIDENT_OPEN часто содержит OCR-мусор. Берём только те, где есть маркер аварии."""
    text = (event.get("raw_text") or "").upper()
    markers = ("АВАРИЯ", "INCIDENT", "СИСТЕМА:", "МАСШТАБ:")
    return any(m in text for m in markers)


def _chat_quotes(events, limit=8):
    chat = []
    for e in events:
        etype = e.get("type")
        if etype not in ("CHAT", "WORK", "INCIDENT_OPEN"):
            continue
        if not (e.get("raw_text") or "").strip():
            continue
        if etype == "INCIDENT_OPEN" and not _is_useful_incident_open(e):
            continue
        chat.append(e)

    chat.sort(key=lambda e: (e.get("date") or "", e.get("time") or ""))

    if len(chat) <= limit:
        selected = chat
    else:
        selected = chat[:4] + chat[-4:]

    quotes = []
    for e in selected:
        actor = e.get("actor") or "System"
        t = e.get("time") or "??:??"
        text = " ".join((e.get("raw_text") or "").split())[:180]
        quotes.append(f'  - `[{t}]` **{actor}** (`{e.get("type")}`): "{text}"')
    return quotes


def _cascade_ascii(result):
    ev = result.get("evidence", [])
    patterns = result.get("detected_patterns", [])
    lines = ["```text", "CASCADE DIAGRAM", ""]
    lines.append("  [Monitoring]")
    no_rec = [e for e in ev if e.get("pattern") == "NO_RECOVERY_ALERT"]
    lines.append(f"    NO_RECOVERY_ALERT: {len(no_rec)} services")
    lines.append("         |")
    lines.append("         v")

    if "BLIND_WORK" in patterns:
        bw = [e for e in ev if e.get("pattern") == "BLIND_WORK"]
        lines.append("  [Operations]")
        if bw:
            lines.append(
                f"    BLIND_WORK: {len(bw)} event(s), active alerts: {bw[0].get('active_alerts_at_time')}"
            )
        else:
            lines.append("    BLIND_WORK: detected (details missing)")
        lines.append("         |")
        lines.append("         v")

    lines.append("  [Support]")
    rd = [e for e in ev if e.get("pattern") == "RESOURCE_DEFICIT"]
    lines.append(f"    RESOURCE_DEFICIT: {len(rd)} event(s)")
    lines.append("         |")
    lines.append("         v")
    lines.append(
        f"  Recurrence risk: {result.get('risk_assessment', {}).get('posterior_percent')}%"
    )
    lines.append("```")
    return "\n".join(lines)


def build_report(json_path: str) -> str:
    with open(json_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
    events = raw_data.get("events", [])
    result = analyze_incident(json_path)

    meta = result.get("metadata", {})
    patterns = result.get("detected_patterns", [])
    tg = result.get("time_gap", {}) or {}
    ev = result.get("evidence", [])
    risk = result.get("risk_assessment", {})

    lines = [
        f"# Incident Audit Report — {result.get('incident_id')}",
        "",
        f"- **Company:** {meta.get('company')}",
        f"- **System:** {meta.get('system')}",
        f"- **Scale:** {meta.get('scale')}",
        f"- **Total events analyzed:** {result.get('events_total')}",
        f"- **Detected patterns:** `{', '.join(patterns) if patterns else 'NONE'}`",
        "",
        "## 1. Timeline",
        f"- **First signal (ALERT/Event):** `{tg.get('first_signal_time', 'N/A')}`",
        f"- **Incident declared:** `{tg.get('incident_open_time', 'N/A')}`",
        f"- **Unaccounted time (TIME_GAP):** {_fmt_hours(tg.get('time_gap_min'))}",
        "",
        "## 2. Violated Procedures",
    ]

    violations = []
    tg_min = (tg or {}).get("time_gap_min")
    if isinstance(tg_min, (int, float)) and tg_min > 60:
        violations.append(
            f"- **Incident Escalation SOP:** `VIOLATED` — unmitigated blind window of "
            f"{_fmt_hours(tg_min)} before formal declaration."
        )
    if "RESOURCE_DEFICIT" in patterns:
        rd = next((e for e in ev if e.get("pattern") == "RESOURCE_DEFICIT"), None)
        if rd:
            violations.append(
                f"- **Shift & Capacity Planning SOP:** `VIOLATED` — "
                f"{rd.get('active_support_agents')} agents handling "
                f"{rd.get('tickets_count')} incoming tickets."
            )
        else:
            violations.append(
                "- **Shift & Capacity Planning SOP:** `VIOLATED` — resource deficit detected "
                "(details missing in evidence)."
            )
    if "NO_RECOVERY_ALERT" in patterns:
        no_rec = [e for e in ev if e.get("pattern") == "NO_RECOVERY_ALERT"]
        violations.append(
            f"- **Monitoring & Alerting SOP:** `DEFECTIVE` — {len(no_rec)} services "
            f"without recovery triggers."
        )
    if "BLIND_WORK" in patterns:
        bw = [e for e in ev if e.get("pattern") == "BLIND_WORK"]
        if bw:
            violations.append(
                f"- **Change Management SOP:** `VIOLATED` — {len(bw)} work event(s) "
                f"performed while {bw[0].get('active_alerts_at_time')} PROBLEM alerts were active."
            )
        else:
            violations.append(
                "- **Change Management SOP:** `VIOLATED` — blind work detected (details missing)."
            )
    if "FALSE_RESOLUTION" in patterns:
        fr = [e for e in ev if e.get("pattern") == "FALSE_RESOLUTION"]
        violations.append(
            f"- **Alert Handling SOP:** `VIOLATED` — {len(fr)} alert(s) closed prematurely "
            f"and re-opened."
        )
    lines.extend(violations if violations else ["- No procedural violations detected by rules."])
    lines.append("")

    lines.append("## 3. Monitoring Defects")
    no_rec = [e for e in ev if e.get("pattern") == "NO_RECOVERY_ALERT"]
    if no_rec:
        lines.append(
            f"- **{len(no_rec)} services** had `PROBLEM` alerts without a `RESOLVED` event:"
        )
        for item in no_rec:
            lines.append(
                f"  - `{item.get('service')}` (host: `{item.get('host')}`, "
                f"first seen `{item.get('problem_time')}`)"
            )
    else:
        lines.append("- No monitoring defects detected.")
    lines.append("")

    lines.append("## 4. Communication / Toxicity")
    rd_list = [e for e in ev if e.get("pattern") == "RESOURCE_DEFICIT"]
    for e in rd_list:
        lines.append(f"- **Resource deficit:** {e.get('raw') or 'detected'}")
    quotes = _chat_quotes(events)
    if quotes:
        lines.append("- **Anonymized chat excerpts:**")
        lines.extend(quotes)
        lines.append(
            "- **Game-theory note:** Pass-the-buck equilibrium — participants optimize "
            "for ticket deflection rather than incident escalation."
        )
    else:
        lines.append("- No chat excerpts available.")
    lines.append("")

    # Run auditor (opt-in LLM layer, deterministic fallback)
    chat_events = [e for e in events if e.get("type") in ("CHAT", "WORK", "INCIDENT_OPEN")]
    try:
        audit_result = audit_incident(
            result.get("incident_id", "UNKNOWN"),
            chat_events,
            ev
        )
        lines.append("### 4a. Human-Factor Audit (LLM + Deterministic Fallback)")
        lines.append("")
        lines.append(f"- **Toxicity Score:** `{audit_result.get('toxicity_score', 'N/A')}`")
        lines.append(f"- **Gaslighting Score:** `{audit_result.get('gaslighting_score', 'N/A')}`")
        lines.append(f"- **Pass-the-Buck Score:** `{audit_result.get('pass_the_buck_score', 'N/A')}`")
        lines.append("")
        lines.append(f"- **Management Verdict:** {audit_result.get('management_verdict', 'N/A')}")
        lines.append(f"- **Maturity Assessment:** {audit_result.get('maturity_assessment', 'N/A')}")
        lines.append("")
        toxic_quotes = audit_result.get("toxic_quotes", [])
        if toxic_quotes:
            lines.append("- **Flagged Quotes:**")
            for q in toxic_quotes[:8]:
                label = q.get("label", "toxicity")
                lines.append(
                    f"  - `[{q.get('time','?')}]` **{q.get('actor','?')}** "
                    f"({label}): \"{q.get('quote','')}\""
                )
            lines.append("")
    except Exception as e:
        print(f"  [report] Auditor skipped: {e}")
        lines.append("### 4a. Human-Factor Audit: unavailable (see console)")
        lines.append("")


    lines.append("## 5. Recurrence Probability (Bayesian Assessment)")
    lines.append(f"- **Prior probability:** `{risk.get('prior_percent')}%`")
    lines.append(f"- **Posterior probability:** **`{risk.get('posterior_percent')}%`**")
    lr = risk.get("applied_likelihood_ratios", {})
    if lr:
        lines.append("- **Applied likelihood ratios:**")
        for k, v in lr.items():
            lines.append(f"  - `{k}`: `×{v}`")
    else:
        lines.append("- **Applied likelihood ratios:** none")
    lines.append(f"- **Capped:** `{risk.get('capped')}`")
    lines.append("")
    lines.append(_cascade_ascii(result))
    lines.append("")
    lines.append("## 6. Probability Grid")
    lines.append("")
    lines.append("Full probability grid and sensitivity analysis: "
                 f"see `reports/PROB_GRID_{result.get('incident_id')}.md`")
    lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    os.makedirs("reports", exist_ok=True)
    targets = sys.argv[1:] if len(sys.argv) > 1 else [
        "data/INC-31-07.json",
        "data/INC-20-11.json",
    ]
    for path in targets:
        if not os.path.exists(path):
            print(f"Missing: {path}")
            continue
        md = build_report(path)
        base = os.path.splitext(os.path.basename(path))[0]
        out_path = f"reports/AUDIT_{base}.md"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"Saved: {out_path}")