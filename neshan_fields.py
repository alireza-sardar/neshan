"""Normalize public place content without conflating search and detail types."""

from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlsplit


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    parser = _Text()
    parser.feed(value)
    return unescape("".join(parser.parts)).strip() or None


def vote_count(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if not isinstance(value, str):
        return None
    value = value.translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    )
    match = re.search(r"\d[\d,٬]*", value)
    return int(match[0].replace(",", "").replace("٬", "")) if match else None


def canonical(value: str) -> str:
    return " ".join(
        value.translate(str.maketrans({"ي": "ی", "ك": "ک", "\u200c": " "})).split()
    )


def search_extras(item: dict) -> dict:
    images = item.get("images") or {}
    urls = images.get("urls", []) if isinstance(images, dict) else []
    if not isinstance(urls, list):
        urls = []
    rating = item.get("rateStars") or {}
    if not isinstance(rating, dict):
        rating = {}
    status = item.get("status") or {}
    flags = []
    title = canonical(str(item.get("title") or ""))
    # Narrow hints, not a classifier: preserve the source record for review.
    if item.get("type") == "pharmacy" and any(
        term in title for term in ("بالانس", "تصفیه خانه آب", "سد باطله")
    ):
        flags.append("source_category_title_conflict")
    return {
        "image_urls": [
            url
            for url in urls
            if isinstance(url, str) and urlsplit(url).scheme in {"http", "https"}
        ],
        "status_text": plain(status.get("description"))
        if isinstance(status, dict)
        else None,
        "is_ad": item.get("isAd") if type(item.get("isAd")) is bool else None,
        "publish_status": item.get("publishStatus"),
        "rating_vote_count": vote_count(rating.get("vote")),
        "quality_flags": flags,
    }


def objects(value, field):
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(x, dict) for x in value):
        raise ValueError("unexpected " + field + " response structure")
    return value


def detail_fields(data: Any, expected_id: str) -> dict:
    if not isinstance(data, dict) or data.get("hashId") != expected_id:
        raise ValueError(
            "place detail identity or shape did not match the requested place"
        )
    brief = data.get("briefContent")
    if not isinstance(brief, dict):
        raise ValueError("place details did not contain briefContent")
    expanded = data.get("expandedContent") or {}
    if not isinstance(expanded, dict):
        raise ValueError("unexpected expandedContent response")
    actions = list(objects(brief.get("actions"), "actions"))
    hours = []
    for tab in objects(expanded.get("tabs"), "tabs"):
        for container in objects(tab.get("containers"), "containers"):
            for item in objects(container.get("items"), "items"):
                if not isinstance(item, dict):
                    continue
                actions.append(item)
                if item.get("type") == "work_hour":
                    hours.extend(
                        {
                            "day": plain(day.get("displayName")),
                            "hours": plain(day.get("workHour")),
                        }
                        for day in objects(item.get("days"), "work hours")
                        if isinstance(day, dict)
                    )
    phones, websites = [], []
    for action in actions:
        uri = action.get("action", "")
        if not isinstance(uri, str):
            continue
        if uri.startswith("tel:"):
            phone = uri[4:].lstrip("/").strip()
            if phone and phone not in phones:
                phones.append(phone)
        elif urlsplit(uri).scheme in {"http", "https"}:
            # Only actual website actions, not claim/edit links.
            if canonical(plain(action.get("title")) or "").lower() in {
                "وب سایت",
                "وبسایت",
                "website",
            } or "website" in str(action.get("icon") or action.get("customIcon") or ""):
                if uri not in websites:
                    websites.append(uri)
    rating = data.get("rateStars") or {}
    if not isinstance(rating, dict):
        raise ValueError("unexpected detail rating response")
    return {
        "detail_title": plain(brief.get("title")),
        "full_address": plain(brief.get("address")),
        "detail_type_title": plain(brief.get("layerTitle")),
        "phone": phones[0] if phones else None,
        "phones": phones,
        "website": websites[0] if websites else None,
        "websites": websites,
        "rating": rating.get("rate"),
        "rating_votes": rating.get("votes"),
        "rating_vote_count": vote_count(rating.get("votes")),
        "status_text": plain(brief.get("descriptiveWorkHour")),
        "today_hours": plain(brief.get("exactWorkHour")),
        "weekly_hours": hours,
        "verification_icon_url": brief.get("verifyIconUrl"),
    }


def resource_fields(kind: str, data: Any) -> dict:
    if kind == "breadcrumbs":
        if not isinstance(data, dict) or not isinstance(
            data.get("itemListElement"), list
        ):
            raise ValueError("unexpected breadcrumb response")
        return {
            "city_slug": data.get("parent"),
            "category_slug": data.get("layer"),
            "breadcrumbs": [
                {"name": x.get("name"), "url": x.get("item")}
                for x in objects(data["itemListElement"], "breadcrumbs")
            ],
        }
    if kind == "photos":
        if not isinstance(data, dict) or not isinstance(data.get("photos"), list):
            raise ValueError("unexpected photos response")
        photos = []
        for record in objects(data["photos"], "photos"):
            x = record.get("data", record)
            if not isinstance(x, dict):
                raise ValueError("unexpected photo data response")
            photos.append(
                {
                    key: x.get(key)
                    for key in (
                        "url",
                        "thumbnailUrl",
                        "caption",
                        "date",
                        "timeDifference",
                        "size",
                    )
                }
            )
        return {"photos": photos}
    if kind == "reviews":
        if not isinstance(data, list) or any(not isinstance(x, dict) for x in data):
            raise ValueError("unexpected reviews response")
        return {
            "reviews": [
                {
                    **{
                        key: x.get(key)
                        for key in ("rate", "date", "comment", "reply", "likeCount")
                    },
                    "author_name": (x.get("author") or {}).get("name"),
                    "share_url": (x.get("share") or {}).get("url"),
                }
                for x in data
            ]
        }
    if kind == "related_categories":
        if not isinstance(data, list) or any(not isinstance(x, dict) for x in data):
            raise ValueError("unexpected related categories response")
        return {
            "related_categories": [
                {"slug": x.get("slug"), "title": x.get("title"), "url": x.get("link")}
                for x in data
            ]
        }
    if kind == "branches":
        if not isinstance(data, dict) or not isinstance(data.get("branch_list"), list):
            raise ValueError("unexpected branches response")
        return {"branches": data["branch_list"]}
    if kind == "similar":
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise ValueError("unexpected similar places response")
        return {"similar_places": data["items"]}
    raise ValueError("unknown enrichment resource")
