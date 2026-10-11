"""Offline global country/region resolution and polygon filtering for Google Maps."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
from dataclasses import asdict
from functools import lru_cache
from importlib.resources import files

from neshan_regions import normalize_name
from neshan_search import Bounds, CountryMask


def name_key(value):
    return normalize_name(
        re.sub(
            r"^(?:state|region|department|territory)\s+(?:of\s+)?|\s+(?:state|region|province)$",
            "",
            value.strip(),
            flags=re.IGNORECASE,
        )
    )


@lru_cache(maxsize=2)
def _data(kind):
    raw = files("neshan_data").joinpath("global-" + kind + ".geojson.gz").read_bytes()
    data = json.loads(gzip.decompress(raw))
    data["catalog_sha256"] = hashlib.sha256(raw).hexdigest()
    index, aliases = {}, {}
    for feature in data["features"]:
        p = feature["properties"]
        index[p["code"]] = feature
        keys = p["aliases"] + [
            p["code"],
            p["name_en"],
            p.get("name_fa"),
            p.get("iso_a2"),
            p.get("iso_a3"),
        ]
        for alias in keys:
            if alias:
                key = (p.get("country_code"), name_key(alias))
                aliases.setdefault(key, set()).add(p["code"])
    return data, index, aliases


def _input(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 150:
        raise ValueError(
            label + " must be a nonempty name or code (at most 150 characters)"
        )
    return value.strip()


def _metadata(feature, *, boundary=False):
    p = feature["properties"]
    result = {k: v for k, v in p.items() if k not in ("aliases", "focus_points")}
    if boundary:
        result["boundary_sha256"] = hashlib.sha256(
            json.dumps(
                feature["geometry"], sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()
    return result


def resolve_country(value):
    value = _input(value, "country")
    _, index, aliases = _data("countries")
    if value.upper() in index:
        return _metadata(index[value.upper()], boundary=True)
    official_codes = [
        f
        for f in index.values()
        if value.upper()
        in (f["properties"].get("iso_a2"), f["properties"].get("iso_a3"))
    ]
    if len(official_codes) > 1:
        official_codes = [
            f
            for f in official_codes
            if f["properties"]["code"] == f["properties"].get("iso_a3")
        ]
    if len(official_codes) == 1:
        return _metadata(official_codes[0], boundary=True)
    codes = aliases.get((None, name_key(value)), set())
    if not codes:
        raise ValueError("unknown country; use --list-countries or GET /countries")
    if len(codes) != 1:
        raise ValueError("ambiguous country name; supply a country code")
    return _metadata(index[next(iter(codes))], boundary=True)


def resolve_region(country, value):
    value = _input(value, "region")
    country = resolve_country(country)
    _, index, aliases = _data("regions")
    feature = index.get(value.upper())
    if feature and feature["properties"]["country_code"] == country["code"]:
        return _metadata(feature, boundary=True)
    codes = aliases.get((country["code"], name_key(value)), set())
    if not codes:
        raise ValueError(
            "unknown region for "
            + country["name_en"]
            + "; use --list-regions --country or GET /regions?country=..."
        )
    # A group with one member has the same public name; prefer the supplied
    # higher-level group. Explicit subdivision codes still select the unit.
    if len(codes) > 1:
        groups = {
            c for c in codes if index[c]["properties"]["kind"] == "regional_group"
        }
        if len(groups) == 1:
            codes = groups
    if len(codes) != 1:
        raise ValueError(
            "ambiguous region name in " + country["name_en"] + "; supply its code"
        )
    return _metadata(index[next(iter(codes))], boundary=True)


def list_regions(country="Iran", kind="main"):
    if kind not in ("main", "all", "admin1", "regional_group"):
        raise ValueError("kind must be main, all, admin1, or regional_group")
    c = resolve_country(country)
    features = [
        f
        for f in _data("regions")[0]["features"]
        if f["properties"]["country_code"] == c["code"]
    ]
    if kind == "main":
        kind = (
            "regional_group"
            if any(f["properties"]["kind"] == "regional_group" for f in features)
            else "admin1"
        )
    return sorted(
        [
            _metadata(f)
            for f in features
            if kind == "all" or f["properties"]["kind"] == kind
        ],
        key=lambda r: (r["name_en"].casefold(), r["code"]),
    )


def list_countries():
    counts = {}
    for f in _data("regions")[0]["features"]:
        p = f["properties"]
        key = (p["country_code"], p["kind"])
        counts[key] = counts.get(key, 0) + 1
    return sorted(
        [
            {
                **_metadata(f),
                "region_count": counts.get(
                    (f["properties"]["code"], "regional_group"), 0
                )
                or counts.get((f["properties"]["code"], "admin1"), 0),
                "admin1_count": counts.get((f["properties"]["code"], "admin1"), 0),
                "regional_group_count": counts.get(
                    (f["properties"]["code"], "regional_group"), 0
                ),
                "regions_available": bool(
                    counts.get((f["properties"]["code"], "admin1"), 0)
                    or counts.get((f["properties"]["code"], "regional_group"), 0)
                ),
            }
            for f in _data("countries")[0]["features"]
        ],
        key=lambda c: c["name_en"].casefold(),
    )


class GeographicMask(CountryMask):
    def __init__(self, geometry):
        super().__init__(geometry=geometry)
        # Country/island bounding boxes avoid scanning every coastline vertex
        # for every location or tile. Natural Earth splits at the antimeridian.
        self.parts = []
        for polygon in self.polygons:
            points = polygon[0]
            box = Bounds(
                min(p[0] for p in points),
                min(p[1] for p in points),
                max(p[0] for p in points),
                max(p[1] for p in points),
            )
            self.parts.append((box, polygon))

    def contains(self, longitude, latitude):
        return any(
            box.contains(longitude, latitude)
            and self._in_ring(longitude, latitude, polygon[0])
            and not any(self._in_ring(longitude, latitude, h) for h in polygon[1:])
            for box, polygon in self.parts
        )

    def intersects(self, bounds):
        for box, polygon in self.parts:
            if (
                box.east < bounds.west
                or box.west > bounds.east
                or box.north < bounds.south
                or box.south > bounds.north
            ):
                continue
            # Reuse the proven rectangle/edge algorithm on this component.
            component = CountryMask.__new__(CountryMask)
            component.polygons = [polygon]
            if component.intersects(bounds):
                return True
        return False


class GlobalCountryMask(GeographicMask):
    def __init__(self, country):
        self.country = resolve_country(country)
        feature = _data("countries")[1][self.country["code"]]
        super().__init__(feature["geometry"])
        self.focus_points = [
            p for p in feature["properties"]["focus_points"] if self.contains(*p)
        ]


class GlobalRegionMask(GeographicMask):
    def __init__(self, country, region):
        self.country = resolve_country(country)
        self.country_filter = country_mask(self.country["code"])
        self.region = resolve_region(country, region)
        feature = _data("regions")[1][self.region["code"]]
        super().__init__(feature["geometry"])
        self.focus_points = [
            p
            for p in _data("countries")[1][self.country["code"]]["properties"][
                "focus_points"
            ]
            if self.contains(*p)
        ]

    def contains(self, longitude, latitude):
        return self.country_filter.contains(longitude, latitude) and super().contains(
            longitude, latitude
        )

    def intersects(self, bounds):
        return self.country_filter.intersects(bounds) and super().intersects(bounds)


@lru_cache(maxsize=258)
def country_mask(code):
    return GlobalCountryMask(code)


class WorldMask:
    bounds = Bounds(-180, -90, 180, 90)
    country = None
    region = None

    def __init__(self):
        self.countries = [country_mask(c["code"]) for c in list_countries()]

    def contains(self, x, y):
        return any(c.bounds.contains(x, y) and c.contains(x, y) for c in self.countries)

    def intersects(self, bounds):
        return any(c.intersects(bounds) for c in self.countries)


def global_area(country, region=None, bounds=None, *, world=False):
    if world:
        if country is not None or region is not None:
            raise ValueError("world scope cannot be combined with a country or region")
        mask = WorldMask()
    else:
        mask = (
            GlobalRegionMask(country, region)
            if region is not None
            else GlobalCountryMask(country)
        )
    if bounds is None:
        bounds = mask.bounds
    else:
        west, south = (
            max(bounds.west, mask.bounds.west),
            max(bounds.south, mask.bounds.south),
        )
        east, north = (
            min(bounds.east, mask.bounds.east),
            min(bounds.north, mask.bounds.north),
        )
        if west >= east or south >= north:
            raise ValueError("bbox does not overlap the selected area")
        bounds = Bounds(west, south, east, north)
        if not mask.intersects(bounds):
            raise ValueError("bbox does not overlap the selected polygon")
    geography = {
        "mode": "world" if world else "region" if region is not None else "country",
        "country": getattr(mask, "country", None),
        "region": getattr(mask, "region", None),
        "boundary_revision": _data("countries")[0]["source"]["revision"],
        "boundary_catalog_sha256": _data("countries")[0]["catalog_sha256"],
    }
    if world:
        # Every catalog area receives its own root, including tiny territories.
        # Nonintersecting regions are excluded before their baselines are built.
        geography["seed_bounds"] = []
        for area in mask.countries:
            if area.intersects(bounds):
                b = area.bounds
                if max(b.west, bounds.west) >= min(b.east, bounds.east) or max(
                    b.south, bounds.south
                ) >= min(b.north, bounds.north):
                    continue
                clipped = Bounds(
                    max(b.west, bounds.west),
                    max(b.south, bounds.south),
                    min(b.east, bounds.east),
                    min(b.north, bounds.north),
                )
                geography["seed_bounds"].append(asdict(clipped))
    else:
        geography["focus_points"] = mask.focus_points
    return mask, bounds, geography
