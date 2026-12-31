# parser.py
import re
import json
import os
from anonymizer import anonymize_text

ZABBIX_TIME = re.compile(r'Problem started at\s+(([01]?\d|2[0-3]):[0-5]\d:[0-5]\d)\s+on\s+(\d{4}\.\d{2}\.\d{2})')
ZABBIX_RESOLVED = re.compile(r'Problem resolved at\s+(([01]?\d|2[0-3]):[0-5]\d:[0-5]\d)\s+on\s+(\d{4}\.\d{2}\.\d{2})')
ZABBIX_HOST = re.compile(r'Host:\s*([A-Za-z0-9_.-]+)')
ZABBIX_NAME = re.compile(r'Problem name:\s*([^\n]+)')

SERVICE_PATTERN = re.compile(
    r'\b(ICMP|MSSQL|SQL Server|CPU|Memory|Disk|vServer|Zabbix agent|Locks Lock Wait Time|connected users|Blocked|Latch|SNMP|Cisco|Windows|Linux)\b',
    re.IGNORECASE
)

ANY_DATE = re.compile(r'\b(\d{2}\.\d{2}\.\d{2,4})\b')
DATE_STRIP = re.compile(r'\b\d{2}\.\d{2}\.\d{2,4}\b')
ANY_TIME = re.compile(r'\b(([01]?\d|2[0-3])[:.;]([0-5]\d)(?:[:.;]([0-5]\d))?)\b')
TICKET_ID = re.compile(r'\b(\d{6,7})\b')
CHAT_LINE = re.compile(r'(?P<name>[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+)\s+(?P<time>([01]?\d|2[0-3]):[0-5]\d)')

INCIDENT_OPEN_PATTERN = re.compile(r'[О0]ТКРЫТА\s+АВАРИ', re.IGNORECASE | re.DOTALL)
INCIDENT_DATETIME = re.compile(
    r'Дата\s+и\s+Время\s+возникновения:\s*(\d{2}\.\d{2}\.\d{4})\s+(\d{1,2}:\d{2})',
    re.IGNORECASE
)
WORK_PATTERN = re.compile(r'(откат|обновлен|раскат|сетевик|планов\w*\s+работ|переключен)', re.IGNORECASE)
INFOSEC_PATTERN = re.compile(r'(информационной\s+безопасности|ИБ|InfoSec)', re.IGNORECASE)

def _norm_date(d):
    if not d:
        return None
    parts = re.split(r'[.\-]', d)
    if len(parts) == 3:
        if len(parts[0]) == 4:
            return f"{parts[0]}-{parts[1]}-{parts[2]}"
        y = parts[2] if len(parts[2]) == 4 else "20" + parts[2]
        return f"{y}-{parts[1]}-{parts[0]}"
    return d

def _first_date(line):
    m = ANY_DATE.search(line)
    return _norm_date(m.group(1)) if m else None

def _first_time(line):
    cleaned = DATE_STRIP.sub(' ', line)
    m = ANY_TIME.search(cleaned)
    if not m:
        return None
    hh = m.group(2).zfill(2)
    mm = m.group(3).zfill(2)
    ss = m.group(4).zfill(2) if m.group(4) else None
    return f"{hh}:{mm}:{ss}" if ss else f"{hh}:{mm}"

def _extract_service(text):
    m = SERVICE_PATTERN.search(text)
    return m.group(0) if m else None

def _extract_table_host(line):
    m = ZABBIX_HOST.search(line)
    if m:
        return anonymize_text(m.group(1))
    m_prefix = re.search(r'Zabbix\s+([A-Za-z0-9_.$-]{3,25}):', line, re.IGNORECASE)
    if m_prefix:
        return anonymize_text(m_prefix.group(1).strip())
    return None

def _parse_zabbix_mail(text, default_date=None):
    events = []
    for m in ZABBIX_TIME.finditer(text):
        chunk = text[max(0, m.start() - 50):min(len(text), m.end() + 400)]
        host_m = ZABBIX_HOST.search(chunk)
        name_m = ZABBIX_NAME.search(chunk)
        raw = name_m.group(1) if name_m else chunk.strip()
        events.append({
            "time": m.group(1),
            "date": _norm_date(m.group(3)) or default_date,
            "type": "ALERT",
            "host": anonymize_text(host_m.group(1)) if host_m else None,
            "service": _extract_service(raw),
            "status": "PROBLEM",
            "actor": None,
            "ticket": None,
            "raw_text": anonymize_text(raw)[:300]
        })
    for m in ZABBIX_RESOLVED.finditer(text):
        chunk = text[max(0, m.start() - 50):min(len(text), m.end() + 200)]
        host_m = ZABBIX_HOST.search(chunk)
        events.append({
            "time": m.group(1),
            "date": _norm_date(m.group(3)) or default_date,
            "type": "ALERT",
            "host": anonymize_text(host_m.group(1)) if host_m else None,
            "service": _extract_service(chunk),
            "status": "RESOLVED",
            "actor": None,
            "ticket": None,
            "raw_text": anonymize_text(chunk.strip())[:300]
        })
    return events

def _parse_lines(text, default_date=None):
    events = []

    if INCIDENT_OPEN_PATTERN.search(text):
        m = INCIDENT_DATETIME.search(text)
        if m:
            d = _norm_date(m.group(1))
            t = m.group(2).zfill(5)
        else:
            d = _first_date(text) or default_date
            t = _first_time(text) or "00:00"
        comment_m = re.search(r'(коллеги[^\n]{0,300}|откат[^\n]{0,300}|информационной\s+безопасности[^\n]{0,300})', text, re.IGNORECASE)
        events.append({
            "time": t, "date": d, "type": "INCIDENT_OPEN",
            "host": None, "service": None, "status": None,
            "actor": None, "ticket": None,
            "comment": anonymize_text(comment_m.group(1))[:300] if comment_m else None,
            "raw_text": anonymize_text(text[:300])
        })

    lines = text.splitlines()
    for i, raw_line in enumerate(lines):
        line = raw_line.strip()
        if len(line) < 8:
            continue
        next_line = lines[i + 1].strip() if i + 1 < len(lines) else ""
        t = _first_time(line) or _first_time(next_line)
        d = _first_date(line) or _first_date(next_line) or default_date

        has_zabbix = "zabbix" in line.lower()
        tid = TICKET_ID.search(line)
        if not has_zabbix and not tid:
            continue

        if has_zabbix:
            low = line.lower()
            status = "RESOLVED" if any(w in low for w in ["решено", "resolved", "восстановлен", "закрыт", " ok"]) else "PROBLEM"
            events.append({
                "time": t or "00:00", "date": d, "type": "ALERT",
                "host": _extract_table_host(line),
                "service": _extract_service(line),
                "status": status,
                "actor": None,
                "ticket": tid.group(1) if tid else None,
                "raw_text": anonymize_text(line)[:300]
            })
        elif tid:
            events.append({
                "time": t or "00:00", "date": d, "type": "TICKET",
                "host": None,
                "service": _extract_service(line),
                "status": "UNKNOWN",
                "actor": None,
                "ticket": tid.group(1),
                "raw_text": anonymize_text(line)[:300]
            })
    return events

def _parse_chat(text, default_date=None):
    events = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = CHAT_LINE.search(line)
        if not m:
            continue
        body = []
        for j in range(i + 1, min(i + 12, len(lines))):
            if CHAT_LINE.search(lines[j]):
                break
            body.append(lines[j])
        raw = (line + " " + " ".join(body)).strip()

        if INCIDENT_OPEN_PATTERN.search(raw):
            ev_type = "INCIDENT_OPEN"
        elif WORK_PATTERN.search(raw) and INFOSEC_PATTERN.search(raw):
            ev_type = "WORK"
        elif WORK_PATTERN.search(raw):
            ev_type = "WORK"
        else:
            ev_type = "CHAT"

        events.append({
            "time": m.group("time").zfill(5),
            "date": _first_date(raw) or default_date,
            "type": ev_type,
            "host": None,
            "service": "InfoSec" if ev_type == "WORK" and INFOSEC_PATTERN.search(raw) else None,
            "status": None,
            "actor": anonymize_text(m.group("name")),
            "ticket": None,
            "raw_text": anonymize_text(raw)[:300]
        })
    return events

def parse_text(text, date=None):
    if len(ZABBIX_TIME.findall(text)) >= 2 or len(ZABBIX_RESOLVED.findall(text)) >= 1:
        raw_events = _parse_zabbix_mail(text, date)
    elif len(CHAT_LINE.findall(text)) >= 2:
        raw_events = _parse_chat(text, date)
    else:
        raw_events = _parse_lines(text, date)

    if not any(e.get("type") == "INCIDENT_OPEN" for e in raw_events):
        m_open = re.search(r'[О0]ТКРЫТА\s+АВАРИ\w*', text, re.IGNORECASE)
        if m_open:
            context = text[max(0, m_open.start() - 120):min(len(text), m_open.end() + 300)]
            m_dt = INCIDENT_DATETIME.search(context)
            if m_dt:
                d = _norm_date(m_dt.group(1))
                t_open = m_dt.group(2).zfill(5)
            else:
                d = _first_date(context) or date
                t_open = _first_time(context) or "00:00"
            raw_events.append({
                "time": t_open,
                "date": d,
                "type": "INCIDENT_OPEN",
                "host": None, "service": None, "status": None,
                "actor": "Incident Coordinator",
                "ticket": None,
                "raw_text": anonymize_text(context.replace("\n", " "))[:300]
            })

    if WORK_PATTERN.search(text) and INFOSEC_PATTERN.search(text):
        if not any(e.get("type") == "WORK" and e.get("service") == "InfoSec" for e in raw_events):
            lines_all = text.splitlines()
            work_line = ""
            work_idx = 0
            for idx, ln in enumerate(lines_all):
                if WORK_PATTERN.search(ln):
                    work_line = ln.strip()
                    work_idx = idx
                    break
            t_work = None
            d_work = None
            for k in range(work_idx, max(-1, work_idx - 4), -1):
                ln = lines_all[k].strip()
                t_work = t_work or _first_time(ln)
                d_work = d_work or _first_date(ln)
                if t_work:
                    break
            raw_events.append({
                "time": t_work or "00:00",
                "date": d_work or date,
                "type": "WORK",
                "host": None, "service": "InfoSec",
                "status": None,
                "actor": "InfoSec Team",
                "ticket": None,
                "raw_text": anonymize_text(work_line or text[:200])[:300]
            })

    seen = set()
    unique = []
    for ev in raw_events:
        key = (ev["time"], ev["type"], ev["host"], ev["service"], ev["raw_text"][:60])
        if key not in seen:
            seen.add(key)
            unique.append(ev)
    return unique

def save_to_json(events, output_path, incident_id, metadata):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    payload = {"incident_id": incident_id, "metadata": metadata, "events": events}
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
