# analyzer.py
import json
import sys
import os
import yaml
from datetime import datetime
from bayes import compute_posterior
from anonymizer import anonymize_text


def _load_patterns_config():
    path = "patterns.yaml"
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        patterns = data.get("patterns", [])
        return {p["name"]: p for p in patterns}
    # Fallback to config.py
    try:
        from config import RISK_CONFIG, DETECTION_THRESHOLDS
        return {"_legacy": True, "risk": RISK_CONFIG, "thresholds": DETECTION_THRESHOLDS}
    except ImportError:
        return {}


PATTERNS_CFG = _load_patterns_config()


def _get_cfg(name: str, key: str, default=None):
    """Get a config value from patterns.yaml or fallback to config.py."""
    if "_legacy" not in PATTERNS_CFG:
        p = PATTERNS_CFG.get(name, {})
        conf = p.get("config", {})
        if key in conf:
            return conf[key]
        # Fallback to config.py for thresholds
        try:
            from config import DETECTION_THRESHOLDS
            threshold_map = {
                "max_duration_sec": "false_resolution_max_duration_sec",
                "relapse_window_min": "relapse_window_min",
                "min_active_agents": "min_active_agents",
                "threshold": "threshold",
                "ratio": "ratio",
            }
            if key in threshold_map:
                return DETECTION_THRESHOLDS.get(threshold_map[key], default)
        except ImportError:
            pass
        return default
    else:
        # Legacy fallback
        try:
            thresh = PATTERNS_CFG.get("thresholds", {})
            risk = PATTERNS_CFG.get("risk", {})
            tmap = {
                "max_duration_sec": thresh.get("false_resolution_max_duration_sec", 300),
                "relapse_window_min": thresh.get("relapse_window_min", 240),
                "min_active_agents": thresh.get("min_active_agents", 2),
            }
            return tmap.get(key, risk.get("likelihood_ratios", {}).get(name, 1.0))
        except Exception:
            return default


def _get_lr_map():
    """Build {pattern_name: lr} from patterns.yaml."""
    lr_map = {}
    if "_legacy" not in PATTERNS_CFG:
        for name, cfg in PATTERNS_CFG.items():
            lr_map[name] = float(cfg.get("lr", 1.0))
    else:
        try:
            from config import RISK_CONFIG
            lr_map = RISK_CONFIG.get("likelihood_ratios", {})
        except ImportError:
            pass
    return lr_map


def _parse_dt(date_str, time_str):
    if not date_str or not time_str or time_str.startswith("00:00"):
        return None
    t = time_str if len(time_str) == 8 else time_str + ":00"
    try:
        return datetime.strptime(f"{date_str} {t}", "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None

def _key(ev):
    return (ev.get("host") or "unknown", ev.get("service") or "unknown")

def calculate_bayesian_risk(detected_patterns, config=None):
    """Calculate posterior using bayes.py module."""
    lr_map = _get_lr_map()
    # Use default prior (15%) for backward compat with reference values
    return compute_posterior(detected_patterns, lr_map, prior=0.15)

def _sorted_alerts(events):
    return sorted(
        [e for e in events if e.get("type") == "ALERT"],
        key=lambda e: (e.get("date") or "", e.get("time") or "")
    )

def find_false_resolutions(events):
    max_dur = _get_cfg("FALSE_RESOLUTION", "max_duration_sec", 300)
    relapse_min = _get_cfg("FALSE_RESOLUTION", "relapse_window_min", 240)
    alerts = _sorted_alerts(events)
    evidence = []
    open_problems = {}

    for ev in alerts:
        k = _key(ev)
        if ev.get("status") == "PROBLEM":
            open_problems[k] = ev
        elif ev.get("status") == "RESOLVED" and k in open_problems:
            prob = open_problems.pop(k)
            t0 = _parse_dt(prob.get("date"), prob.get("time"))
            t1 = _parse_dt(ev.get("date"), ev.get("time"))
            if not t0 or not t1:
                continue
            dur = (t1 - t0).total_seconds()
            if dur > max_dur:
                continue
            relapse = None
            for nxt in alerts:
                if nxt is ev or nxt is prob or nxt.get("status") != "PROBLEM":
                    continue
                if _key(nxt) != k:
                    continue
                t2 = _parse_dt(nxt.get("date"), nxt.get("time"))
                if t2 and 0 < (t2 - t1).total_seconds() <= relapse_min * 60:
                    relapse = nxt
                    break
            evidence.append({
                "pattern": "FALSE_RESOLUTION",
                "host": k[0],
                "service": k[1],
                "problem_time": prob.get("time"),
                "resolved_time": ev.get("time"),
                "closed_in_sec": int(dur),
                "relapse_time": relapse.get("time") if relapse else None,
                "raw": (prob.get("raw_text") or "")[:150]
            })
    return evidence

def find_blind_works(events):
    alerts = _sorted_alerts(events)
    problems = [a for a in alerts if a.get("status") == "PROBLEM"]
    works = [e for e in events if e.get("type") == "WORK"]
    evidence = []
    for w in works:
        if not problems:
            continue
        t_work = _parse_dt(w.get("date"), w.get("time"))
        is_infosec_work = (
            w.get("service") == "InfoSec"
            or "откат" in (w.get("raw_text") or "").lower()
            or "обновлен" in (w.get("raw_text") or "").lower()
        )
        if t_work:
            active = [
                a for a in problems
                if _parse_dt(a.get("date"), a.get("time"))
                and _parse_dt(a.get("date"), a.get("time")) <= t_work
            ]
        elif is_infosec_work:
            active = problems
        else:
            active = []
        if active:
            evidence.append({
                "pattern": "BLIND_WORK",
                "work_time": w.get("time") or "post-incident_note",
                "raw_work": (w.get("raw_text") or "")[:150],
                "active_alerts_at_time": len(active),
                "sample_active_alert": (active[0].get("raw_text") or "")[:150]
            })
    return evidence

def find_no_recovery(events):
    alerts = _sorted_alerts(events)
    open_problems = {}
    for ev in alerts:
        if ev.get("time") == "00:00" or not ev.get("time"):
            continue
        k = _key(ev)
        if k[0] == "unknown" and k[1] == "unknown":
            continue
        if ev.get("status") == "PROBLEM":
            open_problems[k] = ev
        elif ev.get("status") == "RESOLVED":
            open_problems.pop(k, None)

    by_service = {}
    for k, ev in open_problems.items():
        svc = k[1] if k[1] != "unknown" else k[0]
        if svc not in by_service:
            by_service[svc] = ev
    return [{
        "pattern": "NO_RECOVERY_ALERT",
        "host": ev.get("host") or "unknown",
        "service": svc,
        "problem_time": ev.get("time"),
        "raw": (ev.get("raw_text") or "")[:150]
    } for svc, ev in by_service.items()]

def find_resource_deficit(events):
    chat = [e for e in events if e.get("type") in ("CHAT", "WORK") and e.get("actor")]
    tickets = [e for e in events if e.get("type") == "TICKET"]
    if not chat:
        return []
    ratio = _get_cfg("RESOURCE_DEFICIT", "ratio", 10)
    min_agents = _get_cfg("RESOURCE_DEFICIT", "min_active_agents", 2)

    def _is_support(actor):
        # Resolve the actor through the anonymizer so that first-line
        # "L1"/coordinator staff are recognised even when the stored actor
        # names still carry un-anonymised surnames.
        role = anonymize_text(actor) or ""
        return "L1" in role or "Coordinator" in role

    l1 = {e["actor"] for e in chat if _is_support(e["actor"])}
    actors = l1 if l1 else {e["actor"] for e in chat}
    if len(actors) < min_agents or (len(tickets) / len(actors)) > ratio:
        return [{
            "pattern": "RESOURCE_DEFICIT",
            "active_support_agents": len(actors),
            "tickets_count": len(tickets),
            "actors": sorted(actors),
            "raw": f"Only {len(actors)} support agents active during {len(tickets)} incoming tickets."
        }]
    return []

def find_time_gap(events):
    signals = [e for e in events if _parse_dt(e.get("date"), e.get("time")) is not None]
    if not signals:
        return {}
    signals.sort(key=lambda e: _parse_dt(e.get("date"), e.get("time")))
    opens = [e for e in signals if e.get("type") == "INCIDENT_OPEN"]
    if not opens:
        return {}
    first_ev = signals[0]
    open_ev = opens[0]
    t_first = _parse_dt(first_ev.get("date"), first_ev.get("time"))
    t_open = _parse_dt(open_ev.get("date"), open_ev.get("time"))
    gap_min = (t_open - t_first).total_seconds() / 60.0
    return {
        "first_signal_time": first_ev.get("time"),
        "incident_open_time": open_ev.get("time"),
        "time_gap_min": round(gap_min, 1)
    }

def analyze_incident(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    events = data.get("events", [])

    evidence = []
    evidence.extend(find_false_resolutions(events))
    evidence.extend(find_blind_works(events))
    evidence.extend(find_no_recovery(events))
    evidence.extend(find_resource_deficit(events))

    detected = sorted(set(e["pattern"] for e in evidence))
    risk = calculate_bayesian_risk(detected)
    gap = find_time_gap(events)

    return {
        "incident_id": data.get("incident_id"),
        "metadata": data.get("metadata"),
        "events_total": len(events),
        "detected_patterns": detected,
        "risk_assessment": risk,
        "time_gap": gap,
        "evidence": evidence
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python analyzer.py data/INC-31-07.json")
        sys.exit(1)
    print(json.dumps(analyze_incident(sys.argv[1]), ensure_ascii=False, indent=2))