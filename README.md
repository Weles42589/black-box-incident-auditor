# Black Box Incident Auditor

**Post-Mortem & Human-Factor Audit Pipeline for IT Incidents**

Black Box Auditor is a **pipeline**, not a script. It ingests raw incident data
(OCR screenshots, Zabbix alerts, chat logs), normalises them into a canonical
JSON schema, anonymises all PII, applies Bayesian pattern detection, computes
a probability grid with sensitivity analysis, and optionally runs an LLM-based
human-factor audit — all in one command.

---

## Pipeline Architecture

```
sources  →  adapters  →  canonical JSON  →  anonymizer + auto-gate
                                              ↓
                                         analyzer (patterns + Bayesian)
                                              ↓
                                   probability_grid  ← →  LLM auditor
                                              ↓
                                    reports + org_audit
```

## Black Box Thinking

When an incident occurs, we cannot see inside the "black box" of human
decision-making in real time. We reconstruct it from traces — alerts, chats,
ticket logs. This pipeline turns those traces into testable hypotheses about
**what broke and why nobody caught it sooner**.

### Bayesian Framework

```
O_prior = P_prior / (1 − P_prior)
O_posterior = O_prior × ∏ LR_i
P_posterior = O_posterior / (1 + O_posterior)
```

All LRs have explicit justifications in `patterns.yaml`.

### Game Theory

The auditor detects **pass-the-buck equilibrium**: when agents optimise for
ticket deflection rather than incident escalation, the Nash equilibrium of
individual rationality leads to collective failure.

---

## Quickstart

```bash
pip install -r requirements.txt
# python main.py              # OCR → data/INC-*.json
python report.py            # AUDIT_<id>.md
python probability_grid.py  # PROB_GRID_<id>.md
python org_audit.py         # ORG_AUDIT_<org>.md
make validate               # run all tests
```



---

## Repository Structure

```
├── main.py                  # Entry point: OCR → canonical JSON
├── parser.py                # Text parsing (Zabbix, chat, tickets)
├── anonymizer.py            # PII scrubbing + auto-gate
├── analyzer.py              # Pattern detectors + Bayesian inference
├── bayes.py                 # Bayesian utilities
├── probability_grid.py      # 2^n subset enumeration + sensitivity
├── auditor.py               # LLM human-factor audit
├── report.py                # Markdown report generator
├── org_audit.py             # Cross-incident aggregator
├── validate.py              # JSON Schema validator
│
├── adapters/
│   └── ocr_adapter.py       # OCR isolation layer (Tesseract)
│
├── canonical_schema.json    # JSON Schema for canonical events
├── patterns.yaml            # Detector configs + LR justifications
├── priors.yaml              # Bayesian priors by system
├── org_entities.example.yaml # Example anonymization dictionary
│
├── tests/
│   └── test_pipeline.py     # Acceptance tests
│
├── data/
│   ├── INC-31-07.json
│   └── INC-20-11.json
│
├── reports/
│   ├── AUDIT_INC-*.md
│   ├── PROB_GRID_INC-*.md
│   └── ORG_AUDIT_*.md
│
├── Makefile
├── requirements.txt
├── .gitignore
└── README.md
```

## Method vs. Case

This repository demonstrates the **method** — the pipeline architecture and
analytical framework. The two included anonymised incident datasets serve as
reference cases for validation (`posterior = 36.4%` and `41.1%`).

To apply this to your organisation:
1. Copy `org_entities.example.yaml` → `org_entities.yaml` with your real entities
2. Place your `.docx`/`.pptx` screenshots in the root directory
3. Add cases to `CASES` in `main.py`
4. Run `python main.py && python report.py && make validate`

## Anonymization Disclaimer

All reference datasets (`data/INC-*.json`) have been processed through the
anonymizer. Company names, personnel surnames, and site names are replaced with
role-based identifiers. IP addresses → "Subnet A", hostnames → "VDI Farm Node".
The `org_entities.example.yaml` contains fictional examples only.

## LLM Auditor

Supports any OpenAI-compatible API (tested with Qwen):

```bash
export AUDITOR_BASE_URL="https://your-endpoint/v1"
export AUDITOR_API_KEY="your-key"
export AUDITOR_MODEL="qwen-turbo"
```

When unavailable, falls back to deterministic keyword-based analysis.

## Roadmap

- NER-based PII detection (spaCy/Natasha)
- Real-time incident scoring via API
- Integration with Jira/ServiceNow ITSM
- Causal graph (Bayesian network) for root cause inference
- Interactive HTML dashboards
