"""Publish only reviewed place IDs and country codes for the Tours picker."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "travel_crawlers/core/search_places.json"
TARGET = ROOT / "telegram_web/assets/unified-tours-place-countries.json"


def main():
    places = json.loads(SOURCE.read_text(encoding="utf-8"))
    countries = {
        place["id"]: place["country_code"]
        for place in places
        if place.get("country_code")
    }
    TARGET.write_text(json.dumps(countries, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(countries)} reviewed place-country assignments -> {TARGET.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
