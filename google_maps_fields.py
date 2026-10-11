"""Validate and normalize the public place arrays observed in Google Maps UI.

Indices are private web contracts. Shape checks fail closed on protocol drift.
No request tokens, list membership, account state or raw payloads are exported.
"""

from __future__ import annotations

import json
import math
import re
from functools import wraps
from urllib.parse import quote, urlsplit


class GoogleMapsError(RuntimeError):
    def __init__(self, message, *, status=None, retry_at=None):
        super().__init__(message)
        self.status, self.retry_at = status, retry_at


def normalize_hours_interval(interval):
    """Repair explicit display clocks without guessing a sparse zero-hour array."""
    result = dict(interval)
    label = str(interval.get("label") or "")
    text = label.translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    )
    text = text.replace("\u200c", " ").strip().casefold()
    if re.fullmatch(
        r"open 24 hours|24 hours|۲۴ ساعته|24 ساعته|شبانه روزی|باز 24 ساعت", text
    ):
        result.update(state="open_24_hours", closes_day_offset=None)
        return result
    if re.fullmatch(r"closed|تعطیل|بسته", text):
        result.update(state="closed", closes_day_offset=None)
        return result

    def display_clock(value):
        value = value.strip()
        match = re.fullmatch(
            r"(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.|قبل از ظهر|بعد از ظهر|ق\.ظ\.?|ب\.ظ\.?)?",
            value,
        )
        if not match:
            return None
        hour, minute, period = int(match[1]), int(match[2] or 0), match[3]
        if minute >= 60 or hour > 24 or hour == 24 and minute:
            return None
        if period:
            if not 1 <= hour <= 12:
                return None
            hour = hour % 12 + (
                12 if period in ("pm", "p.m.", "بعد از ظهر", "ب.ظ", "ب.ظ.") else 0
            )
        return f"{hour:02d}:{minute:02d}"

    parts = re.split(r"\s*(?:[–—−-]|\sتا\s)\s*", text)
    parsed = [display_clock(p) for p in parts] if len(parts) == 2 else []
    # A shared suffix (e.g. 10–12 PM) does not unambiguously specify the first
    # clock. Only use display fallback when both endpoints use the same format.
    periods = [bool(re.search(r"am|pm|a\.m\.|p\.m\.|ظهر|[قب]\.ظ", p)) for p in parts]
    if len(parsed) == 2 and all(parsed) and periods[0] == periods[1]:
        repaired = False
        for key, value in zip(("opens", "closes"), parsed):
            if result.get(key) is None:
                result[key] = value
                repaired = True
        if repaired:
            result["clock_fallback"] = "display_label"
    result["state"] = (
        "scheduled" if result.get("opens") and result.get("closes") else "unknown"
    )
    opens, closes = result.get("opens"), result.get("closes")
    result["closes_day_offset"] = (
        int(closes == "24:00" or closes < opens) if opens and closes else None
    )
    return result


def normalize_hours(days):
    return [
        {
            **day,
            "intervals": [
                normalize_hours_interval(i) for i in day.get("intervals", [])
            ],
        }
        for day in days
    ]


def query_relevance(query, place):
    """Explain candidate matches without treating Google's category as verification."""

    def normalized(text):
        text = str(text or "").casefold().translate(str.maketrans("يك", "یک"))
        return re.sub(r"[\W_]+", " ", text).strip()

    query = normalized(query)
    board_terms = (
        "بردگیم",
        "برد گیم",
        "boardgame",
        "board game",
        "بازی رومیزی",
        "بازی فکری",
    )
    terms = board_terms if query in board_terms else (query,)
    fields = {
        "title": place.get("title"),
        "categories": " ".join(
            place.get("categories") or [place.get("category") or ""]
        ),
        "description": place.get("description"),
        "about_text": place.get("about_text"),
        "reviews": " ".join(
            str(r.get("original_text") or r.get("text") or "")
            for r in place.get("reviews", [])
        ),
    }
    evidence = [
        {"field": field, "term": term}
        for field, value in fields.items()
        for term in terms
        if term and term in normalized(value)
    ]
    mixed_terms = (
        "گیم نت",
        "گیمنت",
        "game net",
        "gamenet",
        "بیلیارد",
        "billiard",
        "video game",
        "video arcade",
    )
    mixed = (
        [term for term in mixed_terms if term in normalized(fields["title"])]
        if query in board_terms
        else []
    )
    score = min(
        100,
        sum(
            {
                "title": 45,
                "categories": 20,
                "description": 25,
                "about_text": 15,
                "reviews": 15,
            }[field]
            for field in {e["field"] for e in evidence}
        ),
    )
    return {
        "status": "mixed_evidence"
        if mixed
        else "direct_evidence"
        if evidence
        else "source_search_match_only",
        "score": score,
        "score_is_probability": False,
        "verified": False,
        "needs_review": True,
        "evidence": evidence,
        "mixed_use_title_terms": mixed,
        "reason": "Source search/category matches are candidates; individual business relevance has not been verified.",
    }


def at(value, *path, default=None):
    try:
        for key in path:
            value = value[key]
        return value
    except (IndexError, KeyError, TypeError):
        return default


def validated_record(parser):
    """Keep optional-field drift inside the protocol error boundary."""

    @wraps(parser)
    def parse(*args, **kwargs):
        try:
            row = parser(*args, **kwargs)

            def finite(value):
                if isinstance(value, float) and not math.isfinite(value):
                    return None
                if isinstance(value, dict):
                    return {k: finite(v) for k, v in value.items()}
                if isinstance(value, list):
                    return [finite(v) for v in value]
                return value

            return finite(row)
        except (TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise GoogleMapsError("Google Maps optional place fields changed") from exc

    return parse


def decode_payload(text):
    """Handle XSSI JSON and the tch JSON wrapper with its trailing comment."""
    if not isinstance(text, str) or len(text) > 5_000_000:
        raise GoogleMapsError("Google Maps response exceeded the payload limit")
    text = text.strip()
    if text.startswith('{"c"'):
        try:
            wrapper, _ = json.JSONDecoder().raw_decode(text)
            text = wrapper["d"]
            if not isinstance(text, str):
                raise TypeError("invalid continuation body")
        except (ValueError, KeyError, TypeError) as exc:
            raise GoogleMapsError("Google Maps continuation wrapper changed") from exc
    if text.startswith(")]}'"):
        text = text.partition("\n")[2]
    try:
        data = json.loads(text)
    except (ValueError, TypeError) as exc:
        raise GoogleMapsError("Google Maps response format changed") from exc
    if not isinstance(data, list):
        raise GoogleMapsError("Google Maps returned an unexpected payload")
    return data


def decode_rpc_payloads(text):
    """Read observed length-framed batchexecute responses; never replay RPCs."""
    if not isinstance(text, str) or len(text) > 5_000_000:
        raise GoogleMapsError("Google Maps RPC exceeded the payload limit")
    text = text.partition("\n")[2] if text.startswith(")]}'") else text
    decoder = json.JSONDecoder()
    remaining = text.lstrip()
    decoded = []
    while remaining:
        if remaining[0].isdigit():
            size, _, remaining = remaining.partition("\n")
            if not size.isdigit():
                raise GoogleMapsError("Google Maps RPC framing changed")
            remaining = remaining.lstrip()
            continue
        try:
            frame, offset = decoder.raw_decode(remaining)
        except ValueError as exc:
            raise GoogleMapsError("Google Maps RPC framing changed") from exc
        remaining = remaining[offset:].lstrip()
        if not isinstance(frame, list):
            continue
        for entry in frame:
            if at(entry, 0) == "wrb.fr" and isinstance(at(entry, 2), str):
                try:
                    value = json.loads(entry[2])
                except ValueError:
                    continue
                if isinstance(value, list):
                    decoded.append((at(entry, 1), value))
    return decoded


def is_place(value):
    if not isinstance(value, list) or len(value) <= 78:
        return False
    coords = at(value, 9)
    return (
        isinstance(at(value, 11), str)
        and bool(value[11].strip())
        and isinstance(at(value, 10), str)
        and re.fullmatch(r"0x[0-9a-f]+:0x[0-9a-f]+", value[10]) is not None
        and isinstance(coords, list)
        and len(coords) >= 4
        and all(type(v) in (int, float) and math.isfinite(v) for v in coords[2:4])
        and -90 <= coords[2] <= 90
        and -180 <= coords[3] <= 180
    )


def search_places(data):
    # The observed primary results list is index 64. Do not recursively accept
    # recommendations nested in a detail record as query results.
    entries = at(data, 64)
    if not isinstance(entries, list):
        raise GoogleMapsError("Google Maps primary search list changed")
    result = [at(entry, 1) for entry in entries if is_place(at(entry, 1))]
    if entries and not result:
        raise GoogleMapsError("Google Maps place record shape changed")
    return result


def public_url(value):
    if (
        not isinstance(value, str)
        or len(value) > 4096
        or any(ord(c) < 32 for c in value)
    ):
        return None
    try:
        p = urlsplit(value)
        if (
            p.scheme not in ("http", "https")
            or not p.hostname
            or p.username
            or p.password
        ):
            return None
        _ = p.port
    except ValueError:
        return None
    return value


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


@validated_record
def normalize_place(record, *, full=False):
    if not is_place(record):
        raise GoogleMapsError("Google Maps place record shape changed")
    place_id = at(record, 78)
    if not isinstance(place_id, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{10,200}", place_id
    ):
        place_id = None
    feature_id = record[10]
    key = feature_id  # Also present in DOM links when the place ID is omitted.
    cid = str(int(feature_id.split(":")[1], 16))
    categories = [x for x in (at(record, 13) or []) if isinstance(x, str)]
    types = [
        x[0]
        for x in (at(record, 76) or [])
        if isinstance(x, list) and isinstance(at(x, 0), str)
    ]
    phones = [
        x[0]
        for x in (at(record, 178) or [])
        if isinstance(x, list) and isinstance(at(x, 0), str)
    ]
    rating, votes = at(record, 4, 7), at(record, 4, 8)
    rating = (
        rating
        if type(rating) in (int, float) and math.isfinite(rating) and 0 <= rating <= 5
        else None
    )
    votes = votes if type(votes) is int and votes >= 0 else None
    hours = []
    for day in at(record, 203, 0, default=[]) or []:
        if isinstance(at(day, 0), str):
            intervals = [x[0] for x in (at(day, 3) or []) if isinstance(at(x, 0), str)]
            date = at(day, 2)
            date_text = None
            if (
                isinstance(date, list)
                and len(date) == 3
                and all(type(x) is int for x in date)
            ):
                import datetime

                try:
                    date_text = datetime.date(*date).isoformat()
                except ValueError:
                    pass
            hours.append({"day": day[0], "date": date_text, "hours": intervals})
    images = []
    for index in (37, 51, 72):
        for photo in photo_records(at(record, index)):
            url = photo["url"]
            if url not in images:
                images.append(url)
    row = {
        "id": key,
        "place_id": place_id,
        "feature_id": feature_id,
        "cid": cid,
        "title": record[11].strip(),
        "local_title": at(record, 101),
        "latitude": record[9][2],
        "longitude": record[9][3],
        "address": at(record, 39),
        "local_address": at(record, 149),
        "category": categories[0] if categories else None,
        "categories": categories,
        "type": types[0] if types else None,
        "types": types,
        "rating": rating,
        "rating_vote_count": votes,
        "phone": phones[0] if phones else None,
        "phones": phones,
        "website": public_url(at(record, 7, 0)),
        "timezone": at(record, 30),
        "country_code": at(record, 243) or at(record, 183, 1, 6),
        "status_text": at(record, 203, 1, 4, 0),
        "opening_hours": hours,
        "image_urls": images,
        "map_url": (
            "https://www.google.com/maps/search/?api=1&query="
            + quote(record[11])
            + "&query_place_id="
            + quote(place_id)
        )
        if place_id
        else "https://www.google.com/maps?cid=" + cid,
    }
    if full:
        attributes = []
        groups = (at(record, 100, 1) or []) + (at(record, 100, 5) or [])
        seen_attributes = set()
        for group in groups:
            for item in at(group, 2, default=[]) or []:
                if (
                    isinstance(at(item, 0), str)
                    and isinstance(at(item, 1), str)
                    and item[0] not in seen_attributes
                ):
                    seen_attributes.add(item[0])
                    available = at(item, 2, 2, 0)
                    attributes.append(
                        {
                            "group": at(group, 1),
                            "group_id": at(group, 0),
                            "id": item[0],
                            "label": item[1],
                            "available": bool(available)
                            if type(available) is int and available in (0, 1)
                            else None,
                            "display_label": at(item, 2, 1, 0, 1),
                            "description": at(item, 2, 2, 3),
                        }
                    )
        popular = []
        for day in at(record, 84, 0, default=[]) or []:
            slots = [
                {"hour": at(s, 0), "relative_busyness": at(s, 1), "label": at(s, 2)}
                for s in (at(day, 1) or [])
                if isinstance(s, list)
            ]
            if slots:
                popular.append({"day_number": at(day, 0), "slots": slots})
        row.update(attributes=attributes, popular_times=popular)
        row.update(rich_fields(record))
    return row


def image_key(url):
    """Identity across Google's resized versions; preserve the supplied URL."""
    return re.sub(r"=(?:w\d|s\d|h\d).*$", "", url)


def merge_photos(values):
    """Photo IDs survive changes to Google's opaque/resized image URLs."""
    rows, by_id, by_url = [], {}, {}
    for photo in values:
        if not isinstance(photo, dict) or not public_url(photo.get("url")):
            continue
        pid, url = photo.get("photo_id"), image_key(photo["url"])
        index = by_id.get(pid) if pid else None
        candidate = by_url.get(url)
        if (
            index is not None
            and candidate is not None
            and candidate != index
            and not rows[candidate].get("photo_id")
        ):
            # A later RPC can identify an earlier DOM-only URL as an existing
            # photo. Coalesce the aliases, including all previous URL variants.
            alias = rows[candidate]
            rows[index] = {
                **alias,
                **rows[index],
                "url_variants": list(
                    dict.fromkeys(
                        alias.get("url_variants", [])
                        + rows[index].get("url_variants", [])
                    )
                ),
            }
            rows[candidate] = None
            by_url = {k: index if v == candidate else v for k, v in by_url.items()}
        if index is None and url in by_url:
            candidate = by_url[url]
            if (
                not pid
                or not rows[candidate].get("photo_id")
                or rows[candidate].get("photo_id") == pid
            ):
                index = candidate
        if index is None:
            index = len(rows)
            rows.append({})
        old = rows[index]
        if "uploaded_date" in photo:
            photo = {**photo, "photo_date": photo["uploaded_date"]}
            photo.pop("uploaded_date", None)
        variants = list(
            dict.fromkeys(
                old.get("url_variants", [])
                + ([old["url"]] if old.get("url") else [])
                + photo.get("url_variants", [])
                + [photo["url"]]
            )
        )
        rows[index] = {
            **old,
            **{k: v for k, v in photo.items() if v is not None},
            "url_variants": variants,
        }
        if pid:
            by_id[pid] = index
        for variant in variants:
            if public_url(variant):
                by_url[image_key(variant)] = index
    fields = (
        "photo_id",
        "place_cid",
        "url",
        "width",
        "height",
        "display_label",
        "label",
        "media_type",
        "photo_date",
        "author_name",
        "author_profile_url",
        "author_avatar_url",
        "duration_label",
    )
    return [{**dict.fromkeys(fields), **row} for row in rows if row is not None]


def photo_records(value):
    """Only recognize observed photo records, never arbitrary image/account arrays."""
    if not isinstance(value, list):
        return
    url = public_url(at(value, 6, 0))
    if (
        isinstance(at(value, 0), str)
        and url
        and urlsplit(url).hostname.endswith(".googleusercontent.com")
    ):
        dimensions = at(value, 6, 2)
        metadata = next(
            (at(value, i) for i in (21, 19) if at(value, i, 1, 1) == value[0]), None
        )
        row = {
            "photo_id": value[0],
            "url": url,
            "display_label": at(value, 6, 1)
            if isinstance(at(value, 6, 1), str)
            else None,
            "width": at(dimensions, 0),
            "height": at(dimensions, 1),
            "place_cid": at(value, 29, 1)
            if isinstance(at(value, 29, 1), str) and at(value, 29, 1).isdigit()
            else None,
            "media_type": "video"
            if at(metadata, 2, 1) == 4
            else "image"
            if at(metadata, 2, 1) == 3
            else None,
        }

        # Public attribution contains a Maps contributor link. Account/avatar
        # arrays elsewhere in initialization state are never searched.
        def attribution(node):
            if not isinstance(node, list):
                return None
            link = at(node, 1)
            if isinstance(link, str) and re.match(
                r"https://www.google.com/maps/contrib/\d+", link
            ):
                return {
                    "author_name": at(node, 0, 0),
                    "author_profile_url": link.split("?")[0],
                    "author_avatar_url": public_url(at(node, 2)),
                }
            for child in node:
                found = attribution(child)
                if found:
                    return found
            return None

        row.update(attribution(at(metadata, 4)) or {})
        date = at(metadata, 6, 8)
        if (
            isinstance(date, list)
            and len(date) >= 3
            and all(type(x) is int for x in date[:3])
        ):
            import datetime

            try:
                row["photo_date"] = datetime.date(*date[:3]).isoformat()
            except ValueError:
                pass
        yield row
        return
    for child in value:
        yield from photo_records(child)


def rich_fields(record):
    """Whitelisted public detail facts; unknown indices remain unexported."""
    buckets = []
    for b in at(record, 4, 9, 0, default=[]) or []:
        if isinstance(at(b, 0, 1), str):
            buckets.append(
                {
                    "label": at(b, 0, 1),
                    "description": at(b, 0, 2),
                    "code": at(b, 0, 0),
                    "report_count": at(b, 1, 0),
                    "share": at(b, 1, 1),
                }
            )
    phones = []
    for p in at(record, 178, default=[]) or []:
        if isinstance(at(p, 0), str):
            variants = [
                v[0] for v in at(p, 1, default=[]) or [] if isinstance(at(v, 0), str)
            ]
            phones.append(
                {"number": p[0], "display_variants": variants, "dial_number": at(p, 3)}
            )
    photos = {}
    for index in (37, 51, 72, 120, 171):
        for photo in photo_records(at(record, index)):
            photos[photo["photo_id"]] = photo
    photo_categories = []
    for c in at(record, 171, 0, default=[]) or []:
        if isinstance(at(c, 2), str):
            category_photos = list(photo_records(at(c, 3)))
            photo_categories.append(
                {"label": c[2], "photo_ids": [p["photo_id"] for p in category_photos]}
            )
    menu = []
    for collection in at(record, 120, 4, default=[]) or []:
        for item in at(collection, 1, default=[]) or []:
            if isinstance(at(item, 4), str):
                menu.append(
                    {"name": item[4], "photos": list(photo_records(at(item, 6)))}
                )
    topics = []
    for topic in at(record, 153, 0, default=[]) or []:
        if isinstance(at(topic, 1), str):
            topics.append({"label": topic[1], "mention_count": at(topic, 3, 4)})
    related = []
    group = at(record, 99, 0, 0)
    for entry in at(group, 1, default=[]) or []:
        feature = at(entry, 0)
        if not isinstance(feature, str) or not re.fullmatch(
            r"0x[0-9a-f]+:0x[0-9a-f]+", feature
        ):
            continue
        short = at(entry, 1)
        cid = str(int(feature.split(":")[1], 16))
        related.append(
            {
                "feature_id": feature,
                "cid": cid,
                "title": at(short, 11),
                "categories": at(short, 13) or [],
                "rating": at(short, 4, 7),
                "rating_vote_count": at(short, 4, 8),
                "latitude": at(short, 9, 2),
                "longitude": at(short, 9, 3),
                "map_url": "https://www.google.com/maps?cid=" + cid,
            }
        )
    address_forms = []
    for form in at(record, 183, 0, default=[]) or []:
        if type(at(form, 0)) is int:
            address_forms.append(
                {"format_code": form[0], "parts": list(strings(at(form, 1)))}
            )
    hours = []
    for day in at(record, 203, 0, default=[]) or []:
        intervals = []
        for interval in at(day, 3, default=[]) or []:

            def clock(parts):
                if (
                    isinstance(parts, list)
                    and parts
                    and type(parts[0]) is int
                    and 0 <= parts[0] <= 24
                ):
                    minute = parts[1] if len(parts) > 1 and type(parts[1]) is int else 0
                    return (
                        f"{parts[0]:02d}:{minute:02d}"
                        if 0 <= minute < 60 and (parts[0] < 24 or minute == 0)
                        else None
                    )
                return None

            intervals.append(
                normalize_hours_interval(
                    {
                        "label": at(interval, 0),
                        "opens": clock(at(interval, 1, 0)),
                        "closes": clock(at(interval, 1, 1)),
                    }
                )
            )
        if isinstance(at(day, 0), str):
            hours.append(
                {"day": day[0], "day_number": at(day, 1), "intervals": intervals}
            )
    graph_id = at(record, 89)
    return {
        "pricing": {
            "label": at(record, 4, 2),
            "description": at(record, 4, 10),
            "histogram": buckets,
            "report_count": sum(
                b["report_count"] for b in buckets if type(b["report_count"]) is int
            ),
        },
        "phone_details": phones,
        "address_parts": [
            x for x in at(record, 2, default=[]) or [] if isinstance(x, str)
        ],
        "address_components": {
            "district": at(record, 183, 1, 0),
            "street": at(record, 183, 1, 1),
            "city": at(record, 183, 1, 3),
            "country_code": at(record, 183, 1, 6),
        },
        "address_forms": address_forms,
        "opening_intervals": hours,
        "current_hours_label": at(record, 203, 1, 0),
        "open_state_label": at(record, 203, 1, 9, 0),
        "knowledge_graph_id": graph_id
        if isinstance(graph_id, str) and graph_id.startswith("/g/")
        else None,
        "photos": list(photos.values()),
        "photo_categories": photo_categories,
        "menu_items": menu,
        "review_topics": topics,
        "related_places_heading": at(group, 0),
        "related_places": related,
    }


def normalize_link(link):
    """Minimal DOM fallback when a result has a public feature-id map link."""
    url = public_url(link.get("href"))
    if not url:
        return None
    p = urlsplit(url)
    if p.hostname != "www.google.com" or not p.path.startswith(
        ("/maps/place/", "/maps/search/")
    ):
        return None
    match = re.search(
        r"!1s(0x[0-9a-f]+:0x[0-9a-f]+).*?!3d(-?[0-9.]+)!4d(-?[0-9.]+)", url
    )
    if not match:
        return None
    feature, lat, lng = match.groups()
    pid = re.search(r"!19s([A-Za-z0-9_-]+)", url)
    record = [None] * 79
    try:
        coords = [None, None, float(lat), float(lng)]
    except ValueError:
        return None
    record[9], record[10], record[11], record[78] = (
        coords,
        feature,
        link.get("label"),
        pid.group(1) if pid else None,
    )
    return normalize_place(record) if is_place(record) else None


def normalize_review_cards(cards):
    """Share buttons repeat review IDs; retain the actual content container."""
    reviews = {}
    for card in cards:
        if not isinstance(card, dict) or not isinstance(card.get("review_id"), str):
            continue
        score = sum(bool(card.get(k)) for k in ("author_name", "rating_label", "text"))
        if not score:
            continue
        old = reviews.get(card["review_id"], {})
        if score >= sum(
            bool(old.get(k)) for k in ("author_name", "rating_label", "text")
        ):
            reviews[card["review_id"]] = card
    return list(reviews.values())


def merge_review(old, new):
    """A collapsed re-render must not erase a previously expanded comment."""
    merged = {**old, **{k: v for k, v in new.items() if v is not None}}
    if "translation_label" in new:
        merged["translation_label"] = new["translation_label"]
    if old.get("text_truncated") is False and new.get("text_truncated"):
        for key in ("text", "rendered_text", "text_truncated", "detailed_ratings"):
            if key in old:
                merged[key] = old[key]
    if (
        old.get("original_text")
        and not old.get("original_text_truncated")
        and (new.get("original_text_truncated") or new.get("text_truncated"))
    ):
        merged["original_text"] = old["original_text"]
        merged["original_text_truncated"] = False
    return merged
