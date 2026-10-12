## Context

`_places` currently prefers `region_id` over `country_code`. The reviewed registry has 36 foreign non-country places across 12 country codes: 19 cities and 17 regions. Seventeen cities have an English `region_id` label, including Istanbul, Dubai and Paris. Every one of those 12 country codes currently has a Persian country record. The v2 endpoint needs a display parent, not a new geographic inference.

## Goals / Non-Goals

**Goals:** Return the evidenced Persian country label for every foreign place; return null if it cannot be established; retain domestic region hierarchy.

**Non-Goals:** Edit gazetteer facts, destination ancestry, matching, offer projection, or crawler collection.

## Decisions

- Foreign means `country_code` is present and differs from `IR`. Resolve `place:<lowercase country_code>` and accept it only if it is a country with a `name_fa` containing Persian/Arabic script. Do not use a foreign `region_id` for the displayed parent. A missing or Latin-only country record yields null.
- Iranian places continue to prefer reviewed region and fall back to the Iranian country record. Countryless places return null because their country context is unknown. Country records do not become their own parent.
- Keep this lookup in the request formatter. The indexed offer facts and projection version do not change, so no catalog rebuild is needed. Lookup is O(1) per returned place against the loaded registry; endpoint result limits and SQL bounds remain unchanged.
- Audit all 36 foreign non-country registry records, verify the parent on the actual v2 places response for Istanbul and representative other cities, and retain a test that detects future Latin or self-English parents.

## Risks / Trade-offs

- A future foreign country may have no Persian registry label; showing null is deliberate until reviewed data is added.
- This hides specific foreign region names from `parent_name_fa`; that field is a single UI context label. The underlying region and exact place identity are unchanged.

## Migration Plan

Ship the backend code and tests together. The current catalog projection is compatible and needs no rebuild. The controller owns deployment and service restart; this change does neither.
