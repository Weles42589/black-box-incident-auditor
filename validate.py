# validate.py
import json
import sys
from jsonschema import validate, ValidationError

SCHEMA_PATH = "canonical_schema.json"


def load_schema():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_incident(path: str) -> dict:
    """Validate a canonical incident JSON against the schema.
    Returns the loaded data if valid.
    Raises ValueError with a readable message if invalid.
    """
    schema = load_schema()
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    try:
        validate(instance=data, schema=schema)
    except ValidationError as e:
        raise ValueError(
            f"Schema validation failed for {path}:\n"
            f"  Path: {'/'.join(str(p) for p in e.absolute_path)}\n"
            f"  Message: {e.message}"
        ) from e

    # Additional sanity checks
    events = data.get("events", [])
    for i, ev in enumerate(events):
        if not ev.get("raw_text"):
            raise ValueError(f"{path}: event[{i}] has empty raw_text")
        if ev.get("type") not in ("ALERT", "CHAT", "TICKET", "WORK", "INCIDENT_OPEN"):
            raise ValueError(f"{path}: event[{i}] has unknown type: {ev.get('type')}")

    return data


if __name__ == "__main__":
    paths = sys.argv[1:] if len(sys.argv) > 1 else [
        "data/INC-31-07.json",
        "data/INC-20-11.json",
    ]
    for p in paths:
        try:
            validate_incident(p)
            print(f"OK: {p}")
        except ValueError as e:
            print(f"FAIL: {e}")
            sys.exit(1)
