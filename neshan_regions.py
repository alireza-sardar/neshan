"""Resolve bilingual province names and apply bundled administrative boundaries."""

from __future__ import annotations

from functools import lru_cache
import hashlib
from importlib.resources import files
import json
import re
import unicodedata

from neshan_search import Bounds, CountryMask


def normalize_name(value: str) -> str:
    text = unicodedata.normalize("NFKD", value.casefold())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.translate(
        str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "\u200c": " "})
    ).strip()
    # Match with/without province prefixes, punctuation, spacing, and diacritics.
    text = re.sub(r"^(?:province\s+(?:of\s+)?|ostan\s+|استان\s*)", "", text)
    text = re.sub(r"\s+province$", "", text)
    return "".join(c for c in text if c.isalnum())


@lru_cache(maxsize=1)
def _data():
    data = json.loads(
        files("neshan_data")
        .joinpath("iran-provinces.geojson")
        .read_text(encoding="utf-8")
    )
    index = {}
    for feature in data["features"]:
        props = feature["properties"]
        for alias in [
            props["slug"],
            props["name_en"],
            props["name_fa"],
            *props["aliases"],
        ]:
            key = normalize_name(alias)
            if key in index and index[key]["properties"]["slug"] != props["slug"]:
                raise RuntimeError("ambiguous province alias in bundled data")
            index[key] = feature
    return data, index


def resolve_province(value: str) -> dict:
    if not isinstance(value, str) or not value.strip() or len(value) > 150:
        raise ValueError("province must be a nonempty English or Persian province name")
    feature = _data()[1].get(normalize_name(value))
    if feature is None:
        raise ValueError(
            "unknown province; use --list-provinces or GET /provinces for supported names"
        )
    # The cached feature is private. Callers receive canonical metadata, not mutable geometry.
    props = feature["properties"]
    geometry_hash = hashlib.sha256(
        json.dumps(feature["geometry"], sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return {
        "slug": props["slug"],
        "name_en": props["name_en"],
        "name_fa": props["name_fa"],
        "boundary_sha256": geometry_hash,
    }


def list_provinces() -> list[dict]:
    return [
        {k: f["properties"][k] for k in ("slug", "name_en", "name_fa")}
        for f in _data()[0]["features"]
    ]


class ProvinceMask(CountryMask):
    """Approximate province polygon from Natural Earth's public-domain 1:10m data."""

    def __init__(self, name: str):
        self.region = resolve_province(name)
        feature = _data()[1][normalize_name(self.region["slug"])]
        super().__init__(geometry=feature["geometry"])


def province_area(province: str, scope: str, bounds: Bounds | None):
    if scope != "iran":
        raise ValueError(
            "province uses the default iran scope; omit map/bounds scope and use an optional bbox for a smaller area"
        )
    mask = ProvinceMask(province)
    if bounds is None:
        return mask, mask.bounds
    west = max(bounds.west, mask.bounds.west)
    south = max(bounds.south, mask.bounds.south)
    east = min(bounds.east, mask.bounds.east)
    north = min(bounds.north, mask.bounds.north)
    if west >= east or south >= north:
        raise ValueError("bbox does not overlap the selected province")
    clipped = Bounds(west, south, east, north)
    if not mask.intersects(clipped):
        raise ValueError("bbox does not overlap the selected province polygon")
    return mask, clipped
