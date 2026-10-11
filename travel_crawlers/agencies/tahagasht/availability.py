"""Positive published-offer indicators shared by collection and normalization."""

import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

import jdatetime

from travel_crawlers.domain import DateSpec
from travel_crawlers.normalization import JALALI_MONTHS, text_key

from .scope import normalize_url


def offered_card(card):
    """A published, reachable offer; this is not a live capacity claim."""
    if not card.get('title') or not card.get('visible'):
        return False
    closed = r'تکمیل ظرفیت|ظرفیت تکمیل|اتمام ظرفیت|ناموجود|sold\s*out|unavailable'
    if any(re.search(closed, tag, re.IGNORECASE) for tag in card.get('tags', [])):
        return False
    for link in card.get('links', []):
        url = normalize_url(link.get('url'))
        if (link.get('enabled') and url and urlsplit(url).path.startswith('/tours/item/')
                and not re.search(closed, link.get('text', ''), re.IGNORECASE)):
            return True
    for control in card.get('controls', []):
        attrs = control.get('attributes', {})
        if (control.get('enabled') and 'online-book-btn' in attrs.get('class', '').split()
                and attrs.get('data-origin-code') and attrs.get('data-dest-code')
                and not re.search(closed, control.get('text', ''), re.IGNORECASE)):
            return True
    return False



AVAILABILITY_MODE = "published_availability_v4"


def published_schedule(card):
    """Read dates from actual card tags; never supply an unstated year."""
    original = " | ".join(card.get("tags", []))
    text = text_key(original)
    years = set(re.findall(r"\b(1[34]\d{2})\b", text))
    if len(years) != 1:
        return "unknown", []
    year = int(next(iter(years)))
    months = list(re.finditer(r"(?<!\w)(" + "|".join(JALALI_MONTHS) + r")(?!\w)", text))
    specs = []
    previous = 0
    is_range = False
    for match in months:
        prefix = text[previous:match.start()]
        days = re.search(r"((?:\d{1,2}\s*(?:،|,|و|تا)\s*)*\d{1,2})\s*$", prefix)
        previous = match.end()
        if not days:
            continue
        month = JALALI_MONTHS.index(match[1]) + 1
        is_range |= " تا " in days[1]
        for value in re.findall(r"\b\d{1,2}\b", days[1]):
            day = int(value)
            try:
                iso = jdatetime.date(year, month, day).togregorian().isoformat()
            except ValueError:
                return "unknown", []
            specs.append(DateSpec(original_text=original, original_calendar="jalali", original_year=year,
                original_month=month, original_day=day, iso_date=iso, precision="day", year_known=True,
                value_status="derived", conversion_method="jdatetime.togregorian; year from card tags"))
    if specs:
        return ("window" if is_range and len(specs) == 2 else "fixed"), specs
    # A dated month/season is a published window, not an exact departure day.
    seasons = {"بهار": (1, 3), "تابستان": (4, 6), "پاییز": (7, 9), "زمستان": (10, 12)}
    spans = [span for name, span in seasons.items() if name in text]
    if months:
        nums = [JALALI_MONTHS.index(m[1]) + 1 for m in months]
        span = (min(nums), max(nums))
    elif len(spans) == 1:
        span = spans[0]
    else:
        return "unknown", []
    start = jdatetime.date(year, span[0], 1)
    following = jdatetime.date(year + 1, 1, 1) if span[1] == 12 else jdatetime.date(year, span[1] + 1, 1)
    end = following - timedelta(days=1)
    return "window", [DateSpec(original_text=original, original_calendar="jalali", original_year=year,
        iso_date=d.togregorian().isoformat(), precision="day", year_known=True, value_status="derived",
        conversion_method="published month/season window boundary; not an exact departure") for d in (start, end)]


def availability_basis(card, today=None):
    """Require a reachable main-list card plus positive availability evidence."""
    if not offered_card(card):
        return None
    today = today or datetime.now(timezone.utc).date()
    schedule, dates = published_schedule(card)
    # Explicit past departure days override broad season and native filters.
    if schedule == "fixed" and dates and all(date.fromisoformat(d.iso_date) < today for d in dates):
        return None
    if card.get("upcoming_filter_applied") is True:
        return "native_upcoming_filter"
    for control in card.get("controls", []):
        attrs = control.get("attributes", {})
        if (control.get("enabled") and "online-book-btn" in attrs.get("class", "").split()
                and attrs.get("data-tour-package-search") == "1"
                and attrs.get("data-origin-code") and attrs.get("data-dest-code")):
            return "flexible_date_search"
    if any("تور انفرادی" in text_key(tag) for tag in card.get("tags", [])):
        return "individual_package"
    if dates and any(date.fromisoformat(d.iso_date) >= today for d in dates):
        return "published_future_departure" if schedule == "fixed" else "published_current_or_future_window"
    return None
