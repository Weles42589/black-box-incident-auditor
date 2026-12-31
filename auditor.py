# auditor.py
"""LLM-based auditor layer for human-factor analysis."""
import os
import json
import re

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


def _get_client():
    base_url = os.environ.get("AUDITOR_BASE_URL", os.environ.get("OPENAI_BASE_URL", ""))
    api_key = os.environ.get("AUDITOR_API_KEY", os.environ.get("OPENAI_API_KEY", "sk-no-key"))
    if not base_url or OpenAI is None:
        return None
    return OpenAI(base_url=base_url, api_key=api_key)


def build_prompt(incident_id: str, chat_events: list[dict],
                 evidence: list[dict]) -> str:
    chat_text = "\n".join(
        f"[{e.get('time','??:??')}] {e.get('actor','?')}: "
        f"{(e.get('raw_text','') or '')[:200]}"
        for e in chat_events[:20]
    )
    evidence_text = json.dumps(evidence, ensure_ascii=False, indent=2)
    return f"""You are a post-mortem auditor for IT incidents in a healthcare network.

Incident: {incident_id}

CHAT EXCERPTS:
{chat_text}

DETERMINISTIC EVIDENCE:
{evidence_text}

Analyse for:
1. Toxicity (hostile/dismissive language)
2. Gaslighting (denying observable facts)
3. Pass-the-buck (responsibility deflection)

Return JSON with: toxicity_score (0-1), gaslighting_score (0-1), pass_the_buck_score (0-1), toxic_quotes: [{{time, actor, quote, label}}], management_verdict, maturity_assessment. Be specific. Cite exact quotes."""



def call_auditor(prompt: str):
    client = _get_client()
    if client is None:
        return None
    try:
        resp = client.chat.completions.create(
            model=os.environ.get("AUDITOR_MODEL", "qwen-turbo"),
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=2000,
        )
        raw = resp.choices[0].message.content
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', raw)
        text = json_match.group(1).strip() if json_match else raw.strip()
        result = json.loads(text)
        for field in ["toxicity_score", "gaslighting_score", "pass_the_buck_score",
                      "toxic_quotes", "management_verdict", "maturity_assessment"]:
            if field not in result:
                raise ValueError(f"Missing field: {field}")
        return result
    except Exception as e:
        print(f"  [auditor] LLM call failed: {e}")
        return None


def deterministic_fallback(chat_events: list[dict], evidence: list[dict]) -> dict:
    tox_count = gas_count = buck_count = 0
    quotes: list[dict] = []
    toxic_words = ["не надо доказывать", "не права", "не вижу смысла",
                   "бросать трубку", "сказки", "не верите", "помочь",
                   "не понял", "не ожидала"]
    gaslight_words = ["не права", "нет активных", "не было", "не вижу смысла"]
    buck_words = ["кидайте на", "не к нам", "возвращает",
                  "сами разбираться", "рязань кидайте"]

    for e in chat_events:
        text = (e.get("raw_text") or "").lower()
        actor = e.get("actor", "?")
        t = e.get("time", "??:??")
        for w in toxic_words:
            if w.lower() in text:
                tox_count += 1
                quotes.append({"time": t, "actor": actor, "quote": w, "label": "toxicity"})
                break
        for w in gaslight_words:
            if w.lower() in text:
                gas_count += 1
                quotes.append({"time": t, "actor": actor, "quote": w, "label": "gaslighting"})
                break
        for w in buck_words:
            if w.lower() in text:
                buck_count += 1
                quotes.append({"time": t, "actor": actor, "quote": w, "label": "pass_the_buck"})
                break

    total = len(chat_events) or 1
    has_rd = any(e.get("pattern") == "RESOURCE_DEFICIT" for e in evidence)
    has_bw = any(e.get("pattern") == "BLIND_WORK" for e in evidence)

    verdict = "Communication breakdown: "
    if tox_count: verdict += f"toxicity in {tox_count} msg(s); "
    if gas_count: verdict += f"gaslighting in {gas_count} msg(s); "
    if buck_count: verdict += f"pass-the-buck in {buck_count} msg(s); "
    if has_rd: verdict += "resource deficit amplified deflection."
    if not any([tox_count, gas_count, buck_count, has_rd]):
        verdict += "no major red flags."

    maturity = "Reactive culture: "
    if has_bw and has_rd: maturity += "changes during alerts + skeleton crew = systemic."
    elif has_bw: maturity += "blind work during crisis normalised."
    elif has_rd: maturity += "chronic understaffing."
    else: maturity += "no systemic issues detected."

    return {
        "toxicity_score": round(min(tox_count / total, 1.0), 2),
        "gaslighting_score": round(min(gas_count / total, 1.0), 2),
        "pass_the_buck_score": round(min(buck_count / total, 1.0), 2),
        "toxic_quotes": quotes[:10],
        "management_verdict": verdict,
        "maturity_assessment": maturity,
    }


def audit_incident(incident_id: str, chat_events: list[dict],
                   evidence: list[dict]) -> dict:
    prompt = build_prompt(incident_id, chat_events, evidence)
    llm_result = call_auditor(prompt)
    if llm_result is not None:
        return llm_result
    print("  [auditor] Falling back to deterministic analysis.")
    return deterministic_fallback(chat_events, evidence)
