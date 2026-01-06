import json
import csv
from typing import Any, Dict, List, Tuple, Optional

INPUT_JSON = "get_city_data.json"
OUTPUT_CSV = "city_lat_long.csv"

def to_float(x: Any) -> Optional[float]:
    """Convert input to float if possible; return None if not."""
    try:
        if x is None:
            return None
        return float(x)
    except (TypeError, ValueError):
        return None

def extract_city_lat_long(payload: Dict[str, Any]) -> Tuple[List[List[Any]], List[str]]:
    errors: List[str] = []
    rows: List[List[Any]] = []

    # Validate wrapper flags (optional but useful)
    if payload.get("IsSuccess") is False:
        errors.append("Top-level IsSuccess is false.")
    if payload.get("IsVerified") is False:
        errors.append("Top-level IsVerified is false.")

    data = payload.get("data")
    if not isinstance(data, dict):
        return [], errors + ["Missing or invalid 'data' object."]

    area_data = data.get("areaData")
    if not isinstance(area_data, list):
        return [], errors + ["Missing or invalid 'data.areaData' (expected list)."]

    for i, block in enumerate(area_data):
        if not isinstance(block, dict):
            errors.append(f"areaData[{i}] is not an object; skipped.")
            continue

        areas = block.get("areas")
        if not isinstance(areas, list):
            errors.append(f"areaData[{i}].areas missing or not a list; skipped.")
            continue

        for j, area in enumerate(areas):
            if not isinstance(area, dict):
                errors.append(f"areaData[{i}].areas[{j}] is not an object; skipped.")
                continue

            name = area.get("name")
            lat = to_float(area.get("lat"))
            lon = to_float(area.get("long"))

            if not isinstance(name, str) or not name.strip():
                errors.append(f"Missing/invalid name at areaData[{i}].areas[{j}]; skipped.")
                continue

            if lat is None or lon is None:
                errors.append(f"Missing/invalid lat/long for name='{name}' at areaData[{i}].areas[{j}]; skipped.")
                continue

            # Optional: basic range checks
            if not (-90 <= lat <= 90) or not (-180 <= lon <= 180):
                errors.append(f"Out-of-range lat/long for name='{name}' (lat={lat}, lon={lon}); skipped.")
                continue

            rows.append([name.strip(), lat, lon])

    # Optional: de-dupe exact duplicates while keeping order
    seen = set()
    deduped = []
    for r in rows:
        key = (r[0], r[1], r[2])
        if key not in seen:
            seen.add(key)
            deduped.append(r)

    return deduped, errors

def main():
    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        payload = json.load(f)

    rows, errors = extract_city_lat_long(payload)

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "Lat", "Long"])
        writer.writerows(rows)

    print(f"✅ Wrote {len(rows)} rows to {OUTPUT_CSV}")

    # Print a few warnings (don’t spam)
    if errors:
        print(f"⚠️ Warnings/Skipped rows: {len(errors)} (showing up to 10)")
        for e in errors[:10]:
            print(" -", e)

if __name__ == "__main__":
    main()
