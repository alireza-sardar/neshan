"""Conservative shared text, date, duration and money normalization."""

import hashlib
import re
from decimal import Decimal

import jdatetime

from travel_crawlers.domain import DateSpec, Duration, MoneyComponent

DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
JALALI_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def text_key(text):
    text = (text or "").translate(DIGITS).replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    return re.sub(r"\s+", " ", text).strip().casefold()


def stable_id(agency, kind, *parts):
    digest = hashlib.sha256("\x1f".join(str(p) for p in parts).encode()).hexdigest()[:28]
    return f"{agency}:{kind}:{digest}"


def parse_duration(text):
    normalized = text_key(text)
    days = re.search(r"(\d+)\s*روز", normalized)
    nights = re.search(r"(\d+)\s*شب", normalized)
    return Duration(days=int(days[1]) if days else None, nights=int(nights[1]) if nights else None,
                    original_text=text or None, flexible=True if "انتخابی" in normalized else None)


def parse_dates(text):
    """Return schedule type and source-derived starts/window boundaries.

    Missing years are never supplied. Repeated day lists remain explicit date
    options; month/season labels remain imprecise source expressions.
    """
    normalized = text_key(text)
    if not normalized:
        return "unknown", [DateSpec(original_text=text or None, value_status="unavailable")]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", normalized):
        return "fixed", [DateSpec(original_text=text, original_calendar="gregorian", iso_date=normalized,
                                  precision="day", year_known=True)]
    year_match = re.search(r"\b(1[34]\d{2})\b", normalized)
    year = int(year_match[1]) if year_match else None
    for month, name in enumerate(JALALI_MONTHS, 1):
        match = re.search(r"(?<!\w)" + name + r"(?!\w)", normalized)
        if not match:
            continue
        prefix = normalized[:match.start()]
        # Multiple month expressions need agency-specific interpretation; retain them.
        if any(other in normalized[match.end():] for other in JALALI_MONTHS if other != name):
            return "unknown", [DateSpec(original_text=text, original_calendar="jalali", original_year=year,
                                         year_known=year is not None, value_status="ambiguous")]
        days = [int(x) for x in re.findall(r"\b\d{1,2}\b", prefix)]
        if days and all(1 <= day <= 31 for day in days):
            dates = []
            for day in days:
                iso = None
                status = "observed"
                if year:
                    try:
                        iso = jdatetime.date(year, month, day).togregorian().isoformat()
                        status = "derived"
                    except ValueError:
                        status = "ambiguous"
                dates.append(DateSpec(original_text=text, original_calendar="jalali", original_year=year,
                                      original_month=month, original_day=day, iso_date=iso, precision="day",
                                      year_known=year is not None, value_status=status,
                                      conversion_method="jdatetime.togregorian" if iso else None))
            return ("window" if " تا " in normalized and len(dates) == 2 else "fixed"), dates
        return "window", [DateSpec(original_text=text, original_calendar="jalali", original_year=year,
                                   original_month=month, precision="month", year_known=year is not None)]
    if any(season in normalized for season in ("بهار", "تابستان", "پاییز", "زمستان")):
        return "window", [DateSpec(original_text=text, original_calendar="jalali", original_year=year,
                                   precision="season", year_known=year is not None)]
    if "انتخاب" in normalized or "روزانه" in normalized:
        return "user_selected", [DateSpec(original_text=text)]
    return "unknown", [DateSpec(original_text=text, value_status="ambiguous")]


def decimal_amount(value):
    value = str(value if value is not None else "").translate(DIGITS).strip()
    if re.fullmatch(r"\d{1,3}(?:[,٬]\d{3})+|\d+(?:\.\d+)?", value):
        return str(Decimal(value.replace(",", "").replace("٬", "")))
    return None


def money_component(id_, raw, *, source_ids, charge_basis="unknown", context_currency=None):
    unit = raw.get("unit") or raw.get("currency_or_unit") or None
    amount = decimal_amount(raw.get("amount_decimal") if raw.get("amount_decimal") is not None else raw.get("amount_text"))
    currency = {"تومان": "IRR", "toman": "IRR", "ریال": "IRR", "IRR": "IRR", "یورو": "EUR", "EUR": "EUR",
                "USD": "USD", "دلار": "USD", "AED": "AED", "درهم": "AED", "TRY": "TRY"}.get(unit)
    # A source-specific context can supply a currency, but never a generic guess.
    currency = currency or context_currency
    factor = "10" if unit in ("تومان", "toman") else None
    if amount is not None and factor:
        amount = format(Decimal(amount) * Decimal(factor), "f")
    original = str(raw.get("amount_text") or raw.get("text") or "")
    unavailable = text_key(original) in ("na", "n/a", "ناموجود", "عدم موجودی")
    status = "known" if amount is not None and currency else "unavailable" if unavailable else "ambiguous" if amount is not None else "unpriced"
    return MoneyComponent(id=id_, amount_decimal=amount, currency_code=currency,
                          original_amount_text=original or None, original_unit=unit,
                          canonical_unit_factor=factor, amount_status=status,
                          component_type="package", charge_basis=charge_basis, mandatory=True,
                          included_in_displayed_total=False, source_ids=source_ids)
