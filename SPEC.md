# SPEC.md — Black Box Incident Auditor

Technical specification of all modules. Version 1.0.

---

## 1. canonical_schema.json

JSON Schema (draft-07) for the canonical incident event format.

**Required fields:** `incident_id`, `metadata`, `events`
**Event required fields:** `type`, `raw_text`
**Event types:** `ALERT`, `CHAT`, `TICKET`, `WORK`, `INCIDENT_OPEN`, `UNKNOWN`

---

## 2. validate.py

- `validate_incident(path: str) -> dict` — validates JSON against schema via `jsonschema`.
- Raises `ValueError` with human-readable path and message on failure.
- CLI: `python validate.py [data/INC-*.json ...]`

---

## 3. adapters/ocr_adapter.py

Isolates all OCR dependencies (Tesseract, Pillow). Core modules never import this.

- `extract_images_text(file_path: str) -> str` — OCR from .docx/.pptx ZIP archives.
- `run_ocr_for_incident(incident_id, date, files, exclude_files) -> str` — full pipeline,
  returns path to generated canonical JSON.

**OCR config:** `--psm 6`, `lang=rus+eng`, autocontrast, grayscale, 2× upscale,
crop 12–98% for large images.

---

## 4. parser.py

Parses raw OCR text into structured events. Entry point: `parse_text(text, date) -> list[dict]`.

**Parsers:**
- `_parse_zabbix_mail` — matched by `ZABBIX_TIME`/`ZABBIX_RESOLVED` regex count ≥ 2.
- `_parse_chat` — matched by `CHAT_LINE` count ≥ 2.
- `_parse_lines` — fallback for table-format Zabbix data.

**Deduplication:** by `(time, type, host, service, raw_text[:60])`.

---

## 5. anonymizer.py

- Loads replacements from `org_entities.yaml` (or `org_entities.example.yaml` as fallback).
- Applies `re.IGNORECASE` substitutions for all dictionary entries.
- Universal detectors: IPv4, hostnames (SRV-/VS_), Cisco typo, Cyrillic/Latin FIO, city names.
- `anonymize_text(text) -> str` — main anonymization function.
- `auto_gate_check(incident_data) -> None` — raises `ValueError` if residual PII found.
  TICKET events skip FIO checks (customer names by design).

---

## 6. patterns.yaml

Defines detectors, thresholds, and likelihood ratios:

| Pattern | LR | Key Threshold |
|---------|-----|---------------|
| NO_RECOVERY_ALERT | 1.8 | — |
| BLIND_WORK | 2.2 | `threshold: 10` active alerts |
| RESOURCE_DEFICIT | 1.8 | `ratio: 10` tickets/agent |
| FALSE_RESOLUTION | 2.5 | `max_duration_sec: 300` |

---

## 7. priors.yaml

```yaml
default:
  prior: 0.15
  justification: "ITIL healthcare baseline"
by_system:
  "Core Clinical HIS / LIS":
    prior: 0.18
max_risk_cap: 0.92
```

---

## 8. bayes.py

Bayesian probability utilities:

- `prior_to_odds(prior) -> float`
- `apply_lr(odds, lr) -> float`
- `odds_to_prob(odds) -> float`
- `cap_probability(p, max_cap) -> (float, bool)`
- `get_prior(system_name=None) -> float`
- `compute_posterior(detected_patterns, pattern_lrs, prior, system) -> dict`

---

## 9. analyzer.py

Entry point: `analyze_incident(json_path) -> dict`

**Returns:**
```python
{
    "incident_id": str,
    "metadata": dict,
    "events_total": int,
    "detected_patterns": [str],
    "risk_assessment": {
        "prior_percent": float,
        "posterior_percent": float,
        "applied_likelihood_ratios": {str: float},
        "capped": bool
    },
    "time_gap": {"first_signal_time", "incident_open_time", "time_gap_min"},
    "evidence": [{pattern, ...}]
}
```

**Detectors:** `find_false_resolutions`, `find_blind_works`, `find_no_recovery`,
`find_resource_deficit`, `find_time_gap`.

**Reference posteriors:** INC-31-07 = 36.4%, INC-20-11 = 41.1% (prior = 15%).

---

## 10. probability_grid.py

- `build_grid(incident_id, detected, prior, system) -> list[dict]` — 2^n subset enumeration.
- `build_sensitivity_grid(...)` — posterior at LR ±20%.
- `generate_probability_grid_report(json_path) -> str` — Markdown report.

**Columns:** Rank, Pattern Subset, Prior (%), LR Product, Posterior (%), Capped, Actual.

---

## 11. auditor.py

- OpenAI-compatible client (base_url, api_key from environment).
- `build_prompt(incident_id, chat_events, evidence) -> str`
- `call_auditor(prompt) -> dict | None`
- `deterministic_fallback(chat_events, evidence) -> dict` — keyword-based fallback.
- `audit_incident(incident_id, chat_events, evidence) -> dict`

**Output schema:** `{toxicity_score, gaslighting_score, pass_the_buck_score,
toxic_quotes: [{time, actor, quote, label}], management_verdict, maturity_assessment}`

---

## 12. report.py

- `build_report(json_path) -> str` — generates Markdown with 6 sections:
  1. Timeline (TIME_GAP)
  2. Violated Procedures (SOP analysis)
  3. Monitoring Defects
  4. Communication / Toxicity + Human-Factor Audit (section 4a)
  5. Recurrence Probability (Bayesian)
  6. Probability Grid (cross-reference)

---

## 13. org_audit.py

- `collect_incidents(data_dir) -> list[dict]`
- `build_org_report(org_name) -> str` — sections:
  1. Pattern Recurrence Rate
  2. Violated SOP Share
  3. Posterior Trend
  4. Summary Probability Grid

---

## 14. Tests (tests/test_pipeline.py)

13 acceptance tests:
- Schema validation (2)
- PII leak rate = 0 (2)
- Posterior matches reference (2)
- Pattern detection precision/recall (2)
- Bayes utilities (5)

Run: `make validate` or `pytest tests/ -v`

---

## 15. Environment Variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `AUDITOR_BASE_URL` | LLM API endpoint | (none, disables LLM) |
| `AUDITOR_API_KEY` | LLM API key | `sk-no-key` |
| `AUDITOR_MODEL` | Model name | `qwen-turbo` |
