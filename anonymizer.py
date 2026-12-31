# anonymizer.py
import re
import os
import yaml

# ---------------------------------------------------------------------------
# Load entity dictionary from YAML (prefer real org_entities.yaml)
# ---------------------------------------------------------------------------
ENTITIES_PATH = "org_entities.yaml"
EXAMPLE_PATH = "org_entities.example.yaml"

REPLACEMENTS: dict[str, str] = {}
FIRST_NAMES: list[str] = []


def _load_entities():
    global REPLACEMENTS, FIRST_NAMES
    # Seed the built-in reference mapping first so reference datasets keep
    # their real surnames mapped to role identifiers even without a real
    # org_entities.yaml. Any YAML file then layers its entries on top.
    _load_defaults()
    path = ENTITIES_PATH if os.path.exists(ENTITIES_PATH) else EXAMPLE_PATH
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        for section in ("companies", "systems", "vendors", "personnel", "sites"):
            for old, new in (data.get(section, {}) or {}).items():
                REPLACEMENTS[old] = new
        FIRST_NAMES = []
        for old in (data.get("personnel", {}) or {}).keys():
            fn = old.split()[0] if old else ""
            if fn:
                FIRST_NAMES.append(fn)
        # Merge default first names that may not be in YAML
        _default_names = [
            "Инна", "Елена", "Мария", "Наталья", "Вероника", "Давид",
            "Андрей", "Михаил", "Илья", "Владислав", "Роман",
            "Евгений", "Александр"
        ]
        for name in _default_names:
            if name not in FIRST_NAMES:
                FIRST_NAMES.append(name)


def _load_defaults():
    global REPLACEMENTS, FIRST_NAMES
    REPLACEMENTS.update({
        "Медси": "Enterprise Healthcare Network",
        "МЕДСИ": "Enterprise Healthcare Network",
        "Медиалог": "Core Clinical HIS",
        "Лапорт": "Core Clinical LIS",
        "assyst": "Enterprise ITSM System",
        "Axios": "Enterprise ITSM System",
        "Цитрикс": "VDI Platform",
        "Citrix": "VDI Platform",
        "Иевлев": "Incident Coordinator",
        "Соколова": "L1 Service Desk Agent A",
        "Исанина": "L1 Service Desk Agent B",
        "Лазукова": "L1 Service Desk Agent C",
        "Буриева": "L1 Service Desk Agent D",
        "Бурцева": "L1 Service Desk Agent E",
        "Ерикова": "L1 Service Desk Agent F",
        "Даллакян": "L2 Application Support (HIS)",
        "Зубарев": "L2 Application Support (HIS)",
        "Егоров": "Network Engineer",
        "Журавлёв": "L2 Application Support (HIS)",
        "Жук": "L2 Application Support (HIS)",
        "Путилин": "L2 Application Support (HIS)",
        "Шук": "L2 Application Support (HIS)",
        "Башкев": "L2 Application Support (HIS)",
        "Жуков": "L2 Application Support (HIS)",
        "Малышкин": "InfoSec Team",
        # Codes / systems
        "КБ2": "Clinical Branch #2",
        "КДЦ": "Diagnostic Center",
        "МИС": "Core Clinical HIS",
        # Cities
        "Пермь": "Regional Site #3",
        "Мичуринск": "Regional Site #4",
        "Рязань": "Regional Queue (Fallback Bucket)",
        "Санкт-Петербург": "Regional Site #5",
        "Солянка": "Clinic Site #1",
        "Нижний Новгород": "Clinic Site #2",
        "Ошарская": "Clinic Site #2",
    })
    FIRST_NAMES.clear()
    FIRST_NAMES.extend([
        "Инна", "Елена", "Мария", "Наталья", "Вероника", "Давид",
        "Андрей", "Михаил", "Илья", "Владислав", "Роман",
        "Евгений", "Александр"
    ])



# Load at import time
_load_entities()

# ---------------------------------------------------------------------------
# Universal PII detectors
# ---------------------------------------------------------------------------
IP_PATTERN = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
HOSTNAME_PATTERN = re.compile(r'\b(SRV-[A-Za-z0-9_-]+|VS_[A-Za-z0-9_]+)\b')
CISCO_TYPO = re.compile(r'Cisco\s*10[\$5]:', re.IGNORECASE)

# Regex for Russian full names
FIO_CYRILLIC = re.compile(
    r'\b[А-ЯЁ][а-яё]+\s+[А-ЯЁ][а-яё]+(?:\s+[А-ЯЁ][а-яё]+)?\b'
)
FIO_LATIN = re.compile(
    r'\b[A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?\b'
)

# Email pattern
EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')

# Phone pattern (Russian: +7, 8, etc.)
PHONE_PATTERN = re.compile(
    r'(?:\+7|8)\s*[\(]?\d{3}[\)]?\s*\d{3}[-]?\d{2}[-]?\d{2}'
)

# Known city names
CITIES: set[str] = {
    "Москва", "Санкт-Петербург", "Казань", "Новосибирск",
    "Екатеринбург", "Нижний Новгород", "Самара", "Омск",
    "Челябинск", "Ростов-на-Дону", "Уфа", "Волгоград",
    "Пермь", "Красноярск", "Воронеж", "Саратов",
    "Краснодар", "Тольятти", "Ижевск", "Барнаул",
    "Ульяновск", "Иркутск", "Хабаровск", "Ярославль",
    "Тюмень", "Владивосток", "Махачкала", "Томск",
    "Оренбург", "Кемерово", "Рязань", "Астрахань",
    "Пенза", "Липецк", "Тула", "Киров",
    "Солянка", "Мичуринск",
}

# Sensitive codes/systems to detect in gate mode
SENSITIVE_CODES = re.compile(
    r'\b(КБ2|КДЦ|МИС|Цитрикс)\b', re.IGNORECASE
)


PII_DETECTORS = [
    ("IP address", IP_PATTERN),
    ("Hostname (SRV-/VS_)", HOSTNAME_PATTERN),
    ("Cisco typo", CISCO_TYPO),
    ("Email", EMAIL_PATTERN),
    ("Phone number", PHONE_PATTERN),
    ("Sensitive code (КБ2|КДЦ|МИС|Цитрикс)", SENSITIVE_CODES),
]


def anonymize_text(text):
    if not text:
        return text or ""
    result = str(text)

    # 1. Dictionary replacements (case-insensitive via re.sub)
    for old, new in REPLACEMENTS.items():
        result = re.sub(re.escape(old), new, result, flags=re.IGNORECASE)

    # 2. Strip first names before roles
    for fn in FIRST_NAMES:
        result = re.sub(
            rf'\b{re.escape(fn)}\s+(?=L1|L2|Incident|Network|InfoSec)',
            '', result, flags=re.IGNORECASE
        )

    # 3. Cisco typo
    result = CISCO_TYPO.sub('Cisco IOS:', result)

    # 4. IP addresses
    result = IP_PATTERN.sub("Subnet A", result)

    # 5. Hostnames (SRV-*, VS_*)
    result = HOSTNAME_PATTERN.sub("VDI Farm Node", result)

    # 6. City fragments with OCR suffixes (case-insensitive regex)
    result = re.sub(r'\bПерм\w*', 'Regional Site #3', result, flags=re.IGNORECASE)
    result = re.sub(r'\bМичурин\w*', 'Regional Site #4', result, flags=re.IGNORECASE)
    result = re.sub(r'\bСанкт-Пет\w*', 'Regional Site #5', result, flags=re.IGNORECASE)
    result = re.sub(r'\bРязан\w*', 'Regional Queue (Fallback Bucket)', result, flags=re.IGNORECASE)

    # 7. Erase standalone first names (leave role identifiers intact)
    for fn in FIRST_NAMES:
        # Match standalone first name not followed by a role already
        result = re.sub(
            rf'\b{re.escape(fn)}\b(?!\s+(?:L1|L2|Incident|Network|InfoSec|Enterprise|Core|VDI|Regional|Clinic|Diagnostic|Clinical))',
            '', result, flags=re.IGNORECASE
        )
        # Also match inflected forms (genitive/accusative: Вероники, Веронику, etc.)
        # Cover common Russian name inflections: +и, +у, +е, +ой, +a
        stem = fn[:-1] if len(fn) > 2 else fn
        if fn.endswith('а') or fn.endswith('я'):
            for suffix in ['и', 'у', 'е', 'ой', 'ою', 'ы', 'ю']:
                form = stem + suffix
                result = re.sub(
                    rf'\b{re.escape(form)}\b(?!\s+(?:L1|L2|Incident|Network|InfoSec|Enterprise|Core|VDI|Regional|Clinic|Diagnostic|Clinical))',
                    '', result, flags=re.IGNORECASE
                )

    return result


def detect_residual_pii(text: str, strict: bool = True) -> list[str]:
    """Return list of PII category names still found in text after anonymisation.
    If strict=False, skip FIO and city detection (for TICKET events)."""
    found: list[str] = []
    if not text:
        return found
    for label, pattern in PII_DETECTORS:
        if pattern.search(text):
            found.append(label)

    if not strict:
        return found

    # Skip-words: known anonymised roles, technical terms
    SKIP_WORDS = {
        "L1", "L2", "Incident", "Network", "InfoSec",
        "Enterprise", "Core", "VDI", "Clinic", "Farm", "Node",
        "Subnet", "Queue", "Bucket", "Site", "Service", "Desk",
        "Agent", "Coordinator", "Team", "Application", "Support",
        "HIS", "LIS", "ITSM", "Platform", "Zabbix", "Cisco",
        "Windows", "Linux", "ICMP", "MSSQL", "SQL", "Server",
        "Latch", "Blocked", "Lock", "Wait", "Time", "Disk",
        "Memory", "CPU", "SNMP", "VDI", "Farm", "Node",
        "StoreMed", "SmartMed", "Regional", "Clinical", "Branch",
        "Diagnostic", "Center",
    }

    # Cyrillic FIO — only flag if looks like real name
    cyr = FIO_CYRILLIC.findall(text)
    for match in cyr:
        words = match.split()
        # Skip if any word is known technical/anonymised
        if any(w in SKIP_WORDS for w in words):
            continue
        if match in REPLACEMENTS.values():
            continue
        # Skip OCR garbage: words should be plausible names (capitalised)
        # Accept only if first word is surname-like (ends with ов/ев/ин/ова/ева/ина/ая/ий etc)
        if len(words) >= 2:
            last = words[0]
            plausible = (
                last.endswith(("ов", "ев", "ёв", "ин", "ын", "ова", "ева", "ёва",
                               "ина", "ына", "ая", "яя", "ий", "ый", "ой", "ко",
                               "их", "ых", "ук", "юк"))
                or last.endswith(("овна", "евна", "ична", "овна", "овне", "евне"))
            )
            # Also accept if both words are Cyrillic-only with capital first letter
            all_cyr = all(
                bool(re.match(r'^[А-ЯЁ][а-яё]+$', w))
                for w in words
            )
            if not (plausible or all_cyr):
                continue

        found.append(f"Cyrillic name: {match}")

    # Latin FIO
    lat = FIO_LATIN.findall(text)
    for match in lat:
        words = match.split()
        if any(w in SKIP_WORDS for w in words):
            continue
        if match in REPLACEMENTS.values():
            continue
        # Skip technical patterns
        if any(w[0].islower() for w in words if w):
            continue
        found.append(f"Latin name: {match}")

    # City check
    for city in CITIES:
        if re.search(rf'\b{re.escape(city)}\b', text, re.IGNORECASE):
            if city not in REPLACEMENTS.values():
                found.append(f"City name: {city}")
                break

    return found



def auto_gate_check(incident_data: dict) -> None:
    """Run all PII detectors on an incident's events.
    Raises ValueError if residual PII found.
    TICKET events are excluded from FIO checks (they contain customer names by design).
    """
    violations: list[str] = []
    events = incident_data.get("events", [])
    for i, ev in enumerate(events):
        raw = ev.get("raw_text", "") or ""
        actor = ev.get("actor", "") or ""
        combined = raw + " " + actor
        etype = ev.get("type", "")
        # For CHAT events, strict checks; TICKET events: only IP/hostname
        found = detect_residual_pii(combined, strict=(etype != "TICKET"))
        if found:
            violations.append(
                f"  event[{i}] ({etype}): {', '.join(found)}"
            )

    if violations:
        raise ValueError(
            "PII auto-gate FAILED — residual PII detected after anonymisation:\n"
            + "\n".join(violations[:10])
            + ("\n  ..." if len(violations) > 10 else "")
        )
