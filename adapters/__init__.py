# adapters/ocr_adapter.py
"""OCR adapter: extracts text from docx/pptx screenshots, parses events,
and outputs canonical JSON.  This module isolates all OCR dependencies
(tesseract, Pillow) so the core pipeline (analyzer, report) never imports them.
"""

import re
import os
import io
import json
import zipfile
from typing import Optional

from PIL import Image, ImageOps
import pytesseract

# --- Tesseract path (macOS Homebrew default) ---
pytesseract.pytesseract.tesseract_cmd = r'/opt/homebrew/bin/tesseract'

# --- Re-import parser internals (kept here for backward compat) ---
from parser import (
    parse_text,
    ZABBIX_TIME, ZABBIX_RESOLVED, ZABBIX_HOST, ZABBIX_NAME,
    SERVICE_PATTERN, ANY_DATE, DATE_STRIP, ANY_TIME,
    TICKET_ID, CHAT_LINE, INCIDENT_OPEN_PATTERN, INCIDENT_DATETIME,
    WORK_PATTERN, INFOSEC_PATTERN,
)
from anonymizer import anonymize_text


def extract_images_text(file_path: str) -> str:
    """Extract OCR text from all images embedded in a .docx/.pptx file."""
    all_text: list[str] = []
    is_chat = any(w in file_path.lower() for w in ["список позора", "чат", "chat"])
    with zipfile.ZipFile(file_path, 'r') as z:
        for item in z.namelist():
            if item.startswith(('word/media/', 'ppt/media/')) and item.lower().endswith(('.png', '.jpg', '.jpeg')):
                img = Image.open(io.BytesIO(z.read(item)))
                w, h = img.size
                small = w < 1200 or h < 800
                if is_chat or small:
                    processed = img
                else:
                    cropped = img.crop((w * 0.12, h * 0.12, w * 0.98, h * 0.92))
                    processed = cropped.resize((cropped.width * 2, cropped.height * 2), Image.LANCZOS)
                processed = ImageOps.grayscale(processed)
                processed = ImageOps.autocontrast(processed)
                text = pytesseract.image_to_string(processed, lang='rus+eng', config='--psm 6')
                if text.strip():
                    all_text.append(text)
    return "\n".join(all_text)


def run_ocr_for_incident(incident_id: str, date: str, files: list[str],
                         exclude_files: Optional[list[str]] = None) -> str:
    """Run OCR for one incident case. Returns path to the generated canonical JSON."""
    ex = exclude_files or ["Сат позора.docx"]
    all_events: list[dict] = []

    for fname in files:
        if not os.path.exists(fname) or fname in ex:
            continue
        print(f"  [OCR] Processing: {fname}")
        raw_text = extract_images_text(fname)
        print(f"  [OCR]   {len(raw_text)} chars extracted")
        events = parse_text(raw_text, date=date)
        print(f"  [OCR]   {len(events)} events parsed")
        all_events.extend(events)

    all_events.sort(key=lambda e: e.get("time") or "99:99:99")

    # Normalise to canonical: add ts / source, keep backward-compatible keys
    for ev in all_events:
        # ts = date + 'T' + time (best effort)
        d = ev.get("date", "") or ""
        t = ev.get("time", "") or ""
        if d and t:
            t_full = t if len(t) == 8 else (t + ":00" if len(t) == 5 else t)
            ev["ts"] = f"{d}T{t_full}"
        else:
            ev["ts"] = f"{d}T{t}" if d else t
        # source tag
        if ev.get("type") in ("ALERT",):
            ev["source"] = "zabbix_mail"
        elif ev.get("type") in ("CHAT", "INCIDENT_OPEN", "WORK"):
            ev["source"] = "chat"
        elif ev.get("type") == "TICKET":
            ev["source"] = "ticket_log"
        else:
            ev["source"] = "unknown"

    # Build canonical payload
    metadata = {
        "company": "Enterprise Healthcare Network",
        "system": "Core Clinical HIS / LIS",
        "scale": "130+ clinics"
    }

    payload = {
        "incident_id": incident_id,
        "metadata": metadata,
        "events": all_events
    }

    os.makedirs("data", exist_ok=True)
    out_path = f"data/{incident_id}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return out_path
