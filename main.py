# main.py
import sys
from adapters.ocr_adapter import run_ocr_for_incident

CASES = {
    "INC-31-07": {
        "date": "2026-07-31",
        "files": ["Презентация Microsoft PowerPoint.pptx", "скрины ассиста.docx", "Список позора.docx"]
    },
    "INC-20-11": {
        "date": "2026-11-20",
        "files": ["20.11чаты.docx", "Скрины20.11 хорошие+авария.docx"]
    }
}


def main():
    for incident_id, cfg in CASES.items():
        print(f"\n========== {incident_id} ==========")
        out_path = run_ocr_for_incident(incident_id, cfg["date"], cfg["files"])
        print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
