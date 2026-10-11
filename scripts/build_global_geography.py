"""Build pinned offline Natural Earth catalogs; Shapely is a build-only dependency."""

import gzip
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

from shapely.geometry import mapping, shape

REVISION = "ca96624a56bd078437bca8184e78163e5039ad19"
BASE = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{REVISION}/geojson/"
SOURCE = Path("var/geography-source")
OUTPUT = Path("neshan_data")
TOLERANCE = 0.003


def load(name):
    path = SOURCE / (name + ".geojson")
    if not path.exists():
        SOURCE.mkdir(parents=True, exist_ok=True)
        with urlopen(BASE + path.name, timeout=120) as response:
            path.write_bytes(response.read())
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def aliases(props):
    values = []
    for key, value in props.items():
        if isinstance(value, str) and (
            key.lower().startswith("name")
            or key
            in (
                "ADMIN",
                "FORMAL_EN",
                "ABBREV",
                "POSTAL",
                "abbrev",
                "postal",
                "gn_name",
                "gns_name",
            )
        ):
            values.extend(re.split(r"[|;]", value))
    return sorted({v.strip() for v in values if v.strip() and v != "-99"})


def geometry(value):
    # Topology preservation retains tiny territories, holes and island components.
    simplified = mapping(shape(value).simplify(TOLERANCE, preserve_topology=True))

    def rounded(value):
        if isinstance(value, (tuple, list)):
            return [rounded(v) for v in value]
        return round(value, 6)

    return {
        "type": simplified["type"],
        "coordinates": rounded(simplified["coordinates"]),
    }


def export(name, data):
    raw = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), sort_keys=True
    ).encode()
    (OUTPUT / name).write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    print(
        name,
        "features",
        len(data["features"]),
        "compressed_bytes",
        (OUTPUT / name).stat().st_size,
    )


def main():
    countries, c_hash = load("ne_10m_admin_0_countries")
    regions, r_hash = load("ne_10m_admin_1_states_provinces")
    places, p_hash = load("ne_10m_populated_places_simple")
    subunits, sub_hash = load("ne_10m_admin_0_map_subunits")
    points = defaultdict(list)
    for feature in places["features"]:
        p = feature["properties"]
        points[p["adm0_a3"]].append(
            (p["pop_max"] or 0, feature["geometry"]["coordinates"])
        )
    source = {
        "provider": "Natural Earth",
        "license": "public domain",
        "revision": REVISION,
        "simplification_degrees": TOLERANCE,
        "country_source_sha256": c_hash,
        "region_source_sha256": r_hash,
        "city_source_sha256": p_hash,
        "subunit_source_sha256": sub_hash,
    }
    known = set()
    c_features = []
    for feature in countries["features"]:
        p = feature["properties"]
        code = p["ADM0_A3"]
        known.add(code)
        a2 = p["ISO_A2_EH"] if p["ISO_A2_EH"] != "-99" else None
        a3 = p["ISO_A3_EH"] if p["ISO_A3_EH"] != "-99" else None
        extra = {
            "USA": ["US", "USA", "United States", "America", "ایالات متحده", "آمریکا"],
            "GBR": ["UK", "Britain", "Great Britain", "بریتانیا", "انگلستان"],
            "ARE": ["UAE", "امارات"],
            "KOR": ["South Korea"],
            "PRK": ["North Korea"],
        }.get(code, [])
        c_features.append(
            {
                "type": "Feature",
                "properties": {
                    "code": code,
                    "iso_a2": a2,
                    "iso_a3": a3,
                    "name_en": p["ADMIN"],
                    "name_fa": p.get("NAME_FA"),
                    "continent": p["CONTINENT"],
                    "aliases": sorted(set(aliases(p) + extra + [code])),
                    "focus_points": [
                        coord for _, coord in sorted(points[code], reverse=True)[:20]
                    ]
                    or [[p["LABEL_X"], p["LABEL_Y"]]],
                },
                "geometry": geometry(feature["geometry"]),
            }
        )
    r_features = []
    groups = defaultdict(list)
    for feature in regions["features"]:
        p = feature["properties"]
        assert p["adm0_a3"] in known
        if not p["name"]:
            continue  # Unnamed residual polygons are not invented as provinces.
        iso = p["iso_3166_2"]
        code = (
            iso
            if isinstance(iso, str) and re.fullmatch(r"[A-Z]{2}-[A-Z0-9]{1,4}", iso)
            else p["adm1_code"]
        )
        r_features.append(
            {
                "type": "Feature",
                "properties": {
                    "code": code,
                    "source_code": p["adm1_code"],
                    "country_code": p["adm0_a3"],
                    "name_en": p["name_en"] or p["name"],
                    "name_fa": p["name_fa"],
                    "name_local": p["name_local"],
                    "kind": "admin1",
                    "type_en": p["type_en"] or p["type"],
                    "parent_region": p["region"],
                    "aliases": sorted(set(aliases(p) + [code, p["adm1_code"]])),
                },
                "geometry": geometry(feature["geometry"]),
            }
        )
        if p["adm0_a3"] in ("FRA", "ESP", "ITA", "BEL") and p["region"]:
            groups[(p["adm0_a3"], p["region"])].append(feature["geometry"])
    # Offer the supplied higher-level regions as well as the source's finer
    # units (for example Île-de-France plus Paris). Keep their level explicit.
    from shapely.ops import unary_union

    for (country, name), shapes in sorted(groups.items()):
        code = country + "-GROUP-" + hashlib.sha256(name.encode()).hexdigest()[:10]
        r_features.append(
            {
                "type": "Feature",
                "properties": {
                    "code": code,
                    "source_code": None,
                    "country_code": country,
                    "name_en": name,
                    "name_fa": None,
                    "name_local": name,
                    "kind": "regional_group",
                    "type_en": "Region group",
                    "parent_region": None,
                    "aliases": [name, code],
                },
                "geometry": geometry(mapping(unary_union([shape(g) for g in shapes]))),
            }
        )
    for feature in subunits["features"]:
        p = feature["properties"]
        if p["ADM0_A3"] == "GBR" and p["SUBUNIT"] in (
            "England",
            "Scotland",
            "Wales",
            "Northern Ireland",
        ):
            code = {
                "England": "GB-ENG",
                "Scotland": "GB-SCT",
                "Wales": "GB-WLS",
                "Northern Ireland": "GB-NIR",
            }[p["SUBUNIT"]]
            r_features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "code": code,
                        "source_code": p["SU_A3"],
                        "country_code": "GBR",
                        "name_en": p["SUBUNIT"],
                        "name_fa": p.get("NAME_FA"),
                        "name_local": None,
                        "kind": "regional_group",
                        "type_en": "Constituent country",
                        "parent_region": None,
                        "aliases": sorted(set(aliases(p) + [code, p["SUBUNIT"]])),
                    },
                    "geometry": geometry(feature["geometry"]),
                }
            )
    codes = [f["properties"]["code"] for f in r_features]
    # Invalid/duplicate ISO codes fall back to Natural Earth's unique source ID.
    for feature in r_features:
        p = feature["properties"]
        if codes.count(p["code"]) > 1:
            p["code"] = p["source_code"]
    assert len({f["properties"]["code"] for f in r_features}) == len(r_features)
    export(
        "global-countries.geojson.gz",
        {"type": "FeatureCollection", "source": source, "features": c_features},
    )
    export(
        "global-regions.geojson.gz",
        {"type": "FeatureCollection", "source": source, "features": r_features},
    )


if __name__ == "__main__":
    main()
