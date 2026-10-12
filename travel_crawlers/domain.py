"""Version 1 of the shared tour contract. JSON schemas are generated from these models.

Agency data that has not been interpreted belongs in extra_attributes and raw
observations. Nullable fields mean unknown, never an inferred negative fact.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SCHEMA_VERSION = "1.0"
Availability = Literal["available", "limited", "sold_out", "on_request", "unknown", "expired"]
ValueStatus = Literal["observed", "derived", "inferred", "ambiguous", "conflicting", "unavailable"]
PriceKind = Literal["exact", "from", "range", "indicative", "quote_required", "unavailable", "unknown"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True, allow_inf_nan=False)


class Entity(Model):
    id: str = Field(min_length=1)
    agency_id: str = Field(min_length=1)
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    source_ids: list[str] = Field(default_factory=list)
    first_seen_at: str | None = None
    last_seen_at: str | None = None
    observed_at: str | None = None
    record_version: int = Field(default=1, ge=1)
    extraction_version: str | None = None
    quality_flags: list[str] = Field(default_factory=list)
    extra_attributes: dict[str, Any] = Field(default_factory=dict)


class AgencyIdentity(Model):
    id: str
    slug: str
    name: str
    website_url: str
    names_by_language: dict[str, str] = Field(default_factory=dict)
    phones: list[str] = Field(default_factory=list)
    emails: list[str] = Field(default_factory=list)
    office_addresses: list[str] = Field(default_factory=list)
    contact_urls: list[str] = Field(default_factory=list)
    supplier_name: str | None = None
    operator_name: str | None = None


class CrawlerCapabilities(Model):
    search_filters: dict[str, str | bool] = Field(default_factory=dict)
    fixed_departures: bool = False
    date_windows: bool = False
    dynamic_quotes: bool = False
    hotel_options: bool = False
    room_rates: bool = False
    traveler_rates: bool = False
    transport_details: bool = False
    availability: bool = False
    discounts: bool = False
    cancellation_rules: bool = False
    refresh_supported: bool = False


class Location(Model):
    id: str | None = None
    name: str | None = None
    names_by_language: dict[str, str] = Field(default_factory=dict)
    aliases: list[str] = Field(default_factory=list)
    country_code: str | None = None
    country_name: str | None = None
    region: str | None = None
    city: str | None = None
    district: str | None = None
    address: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    timezone: str | None = None
    location_type: str | None = None
    code: str | None = None
    code_system: str | None = None
    terminal_name: str | None = None
    terminal_type: str | None = None
    external_ids: dict[str, str] = Field(default_factory=dict)
    match_method: str | None = None
    match_confidence: float | None = Field(default=None, ge=0, le=1)


class DateSpec(Model):
    original_text: str | None = None
    original_calendar: Literal["jalali", "gregorian", "unknown"] = "unknown"
    original_year: int | None = None
    original_month: int | None = Field(default=None, ge=1, le=12)
    original_day: int | None = Field(default=None, ge=1, le=31)
    iso_date: str | None = None
    precision: Literal["day", "month", "season", "year", "unknown"] = "unknown"
    year_known: bool = False
    conversion_method: str | None = None
    value_status: ValueStatus = "observed"

    @model_validator(mode="after")
    def validate_date(self):
        if self.iso_date:
            date.fromisoformat(self.iso_date)
            if not self.year_known or self.precision != "day":
                raise ValueError("An ISO date requires an explicit year and day precision")
        return self


class Duration(Model):
    days: int | None = Field(default=None, ge=1)
    nights: int | None = Field(default=None, ge=0)
    day_options: list[int] = Field(default_factory=list)
    night_options: list[int] = Field(default_factory=list)
    original_text: str | None = None
    flexible: bool | None = None


class Service(Model):
    id: str | None = None
    type: str = "other"
    description: str
    inclusion_status: Literal["included", "excluded", "optional", "unknown"] = "unknown"
    applies_to: list[str] = Field(default_factory=list)
    conditions: str | None = None
    price_reference: str | None = None


class ItineraryItem(Model):
    sequence: int = Field(ge=0)
    day_number: int | None = Field(default=None, ge=1)
    date: DateSpec | None = None
    location: Location | None = None
    title: str | None = None
    description: str | None = None
    activities: list[str] = Field(default_factory=list)
    meals: list[str] = Field(default_factory=list)
    accommodation_reference: str | None = None
    transport_reference: str | None = None
    included: bool | None = None
    optional_costs: list[str] = Field(default_factory=list)


class TourProduct(Entity):
    source_tour_id: str | None = None
    canonical_url: str | None = None
    source_urls: list[str] = Field(default_factory=list)
    title: str
    titles_by_language: dict[str, str] = Field(default_factory=dict)
    summary: str | None = None
    description: str | None = None
    language: str | None = None
    tour_type: str | None = None
    themes: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    travel_style: str | None = None
    origin_options: list[Location] = Field(default_factory=list)
    destination_stops: list[Location] = Field(default_factory=list)
    route_order_known: bool | None = None
    return_destination: Location | None = None
    duration: Duration = Field(default_factory=Duration)
    group_or_private: Literal["group", "private", "unknown"] = "unknown"
    guided: bool | None = None
    guide_languages: list[str] = Field(default_factory=list)
    group_size_min: int | None = Field(default=None, ge=1)
    group_size_max: int | None = Field(default=None, ge=1)
    age_requirements: str | None = None
    accessibility: dict[str, bool | None] = Field(default_factory=dict)
    physical_difficulty: str | None = None
    audience_tags: list[str] = Field(default_factory=list)
    services: list[Service] = Field(default_factory=list)
    itinerary: list[ItineraryItem] = Field(default_factory=list)
    images: list[dict[str, Any]] = Field(default_factory=list)
    documents: list[dict[str, Any]] = Field(default_factory=list)
    publication_status: Literal["listed", "archived", "removed", "unknown"] = "unknown"
    listing_visibility: Literal["visible", "excluded", "mixed", "unlisted", "unknown"] = "unknown"
    currently_offered: bool | None = None
    listing_checked_at: str | None = None
    current_listing_urls: list[str] = Field(default_factory=list)
    source_updated_at: str | None = None


class TourVariant(Entity):
    tour_id: str
    name: str | None = None
    duration: Duration = Field(default_factory=Duration)
    service_tier: str | None = None
    route_override: list[Location] = Field(default_factory=list)
    origin_options: list[Location] = Field(default_factory=list)
    departure_ids: list[str] = Field(default_factory=list)
    accommodation_option_ids: list[str] = Field(default_factory=list)
    transport_option_ids: list[str] = Field(default_factory=list)
    compatibility_rules: list[str] = Field(default_factory=list)
    configuration_status: str = "unknown"


class DepartureOption(Entity):
    tour_id: str
    variant_id: str | None = None
    source_departure_id: str | None = None
    schedule_type: Literal["fixed", "window", "recurring", "on_request", "user_selected", "unknown"] = "unknown"
    start: DateSpec | None = None
    end: DateSpec | None = None
    start_datetime: str | None = None
    end_datetime: str | None = None
    timezone: str | None = None
    start_window: list[DateSpec] = Field(default_factory=list)
    end_window: list[DateSpec] = Field(default_factory=list)
    allowed_weekdays: list[int] = Field(default_factory=list)
    excluded_dates: list[str] = Field(default_factory=list)
    recurrence_rule: str | None = None
    date_selection_required: bool | None = None
    duration: Duration = Field(default_factory=Duration)
    end_date_derivation: str | None = None
    booking_deadline: str | None = None
    minimum_notice_days: int | None = Field(default=None, ge=0)
    availability_status: Availability = "unknown"
    remaining_capacity: int | None = Field(default=None, ge=0)
    capacity_unit: str | None = None
    minimum_participants: int | None = Field(default=None, ge=1)
    maximum_participants: int | None = Field(default=None, ge=1)
    departure_conditions: str | None = None

    @model_validator(mode="after")
    def validate_pair(self):
        if self.start and self.end and self.start.iso_date and self.end.iso_date and self.end.iso_date < self.start.iso_date:
            raise ValueError("Departure end precedes start")
        return self


class Hotel(Entity):
    source_hotel_id: str | None = None
    name: str
    names_by_language: dict[str, str] = Field(default_factory=dict)
    aliases: list[str] = Field(default_factory=list)
    location: Location | None = None
    website_url: str | None = None
    images: list[dict[str, Any]] = Field(default_factory=list)
    description: str | None = None
    property_type: str | None = None
    star_rating: float | None = Field(default=None, ge=0, le=5)
    star_rating_source: str | None = None
    guest_rating: float | None = None
    guest_rating_scale: float | None = Field(default=None, gt=0)
    review_count: int | None = Field(default=None, ge=0)
    amenities: dict[str, bool | None] = Field(default_factory=dict)
    accessibility_features: dict[str, bool | None] = Field(default_factory=dict)
    children_policy: str | None = None
    check_in_time: str | None = None
    check_out_time: str | None = None


class RoomOption(Model):
    id: str
    name: str | None = None
    room_type: str | None = None
    occupancy_min: int | None = Field(default=None, ge=1)
    occupancy_max: int | None = Field(default=None, ge=1)
    adult_capacity: int | None = Field(default=None, ge=0)
    child_capacity: int | None = Field(default=None, ge=0)
    bed_configuration: str | None = None
    extra_bed_available: bool | None = None
    view: str | None = None
    room_features: list[str] = Field(default_factory=list)


class StayItem(Model):
    hotel_id: str
    destination_stop_id: str | None = None
    check_in: DateSpec | None = None
    check_out: DateSpec | None = None
    nights: int | None = Field(default=None, ge=0)
    room_options: list[RoomOption] = Field(default_factory=list)
    meal_plan: str | None = None
    meal_plan_description: str | None = None
    meals: dict[str, bool | None] = Field(default_factory=dict)
    included_services: list[Service] = Field(default_factory=list)


class AccommodationOption(Entity):
    tour_id: str
    stay_items: list[StayItem] = Field(default_factory=list)
    selection_mode: Literal["fixed", "choice", "category", "unknown"] = "unknown"
    substitution_policy: str | None = None


class TransportSegment(Model):
    id: str
    sequence: int = Field(ge=0)
    direction: Literal["outbound", "inbound", "transfer", "other", "unknown"] = "unknown"
    mode: Literal["flight", "train", "bus", "car", "ferry", "cruise", "walking", "other", "unknown"] = "unknown"
    origin: Location | None = None
    destination: Location | None = None
    departure_datetime: str | None = None
    arrival_datetime: str | None = None
    duration_minutes: int | None = Field(default=None, ge=0)
    operator: str | None = None
    marketing_carrier: str | None = None
    operating_carrier: str | None = None
    service_number: str | None = None
    vehicle_type: str | None = None
    travel_class: str | None = None
    baggage_allowance: dict[str, Any] = Field(default_factory=dict)
    stopovers: list[Location] = Field(default_factory=list)
    transfer_details: str | None = None
    original_text: str | None = None


class TransportOption(Entity):
    tour_id: str
    name: str | None = None
    segments: list[TransportSegment] = Field(default_factory=list)
    included_in_package: bool | None = None
    selection_required: bool | None = None
    change_conditions: str | None = None


class MoneyComponent(Model):
    id: str
    component_type: str = "other"
    amount_decimal: str | None = None
    amount_min: str | None = None
    amount_max: str | None = None
    currency_code: str | None = None
    original_amount_text: str | None = None
    original_unit: str | None = None
    canonical_unit_factor: str | None = None
    charge_basis: Literal["per_person", "per_room", "per_booking", "per_group", "per_night", "per_segment", "unknown"] = "unknown"
    quantity: int | None = Field(default=None, ge=0)
    mandatory: bool | None = None
    included_in_displayed_total: bool | None = None
    amount_status: Literal["known", "unpriced", "unavailable", "not_applicable", "ambiguous"] = "unpriced"
    tax_status: str = "unknown"
    payable_to: str | None = None
    conditions: str | None = None
    source_ids: list[str] = Field(default_factory=list)

    @field_validator("amount_decimal", "amount_min", "amount_max", "canonical_unit_factor")
    @classmethod
    def decimal_string(cls, value):
        if value is not None and not re.fullmatch(r"-?\d+(?:\.\d+)?", value):
            raise ValueError("Money must be an exact decimal string")
        return value

    @model_validator(mode="after")
    def check_amount(self):
        if self.amount_status == "known" and (self.amount_decimal is None or not self.currency_code):
            raise ValueError("Known amounts require an amount and currency")
        if self.amount_decimal is not None and Decimal(self.amount_decimal) < 0 and self.component_type != "discount":
            raise ValueError("Negative amounts are only valid for discount components")
        return self


class PriceLine(Model):
    id: str
    offer_id: str
    traveler_category: Literal["adult", "child", "infant", "senior", "student", "other", "unspecified"] = "unspecified"
    age_min: float | None = Field(default=None, ge=0)
    age_max: float | None = Field(default=None, ge=0)
    age_min_inclusive: bool | None = None
    age_max_inclusive: bool | None = None
    age_reference_date: str | None = None
    bed_requirement: Literal["with_bed", "without_bed", "extra_bed", "unknown"] = "unknown"
    room_occupancy: int | None = Field(default=None, ge=1)
    sharing_requirement: str | None = None
    charge_basis: Literal["per_person", "per_room", "per_booking", "per_group", "per_night", "per_segment", "unknown"] = "unknown"
    quantity_constraints: dict[str, Any] = Field(default_factory=dict)
    components: list[MoneyComponent] = Field(default_factory=list)
    discount_ids: list[str] = Field(default_factory=list)
    original_label: str | None = None
    source_ids: list[str] = Field(default_factory=list)
    quality_flags: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_age(self):
        if self.age_min is not None and self.age_max is not None and self.age_max < self.age_min:
            raise ValueError("Age range is reversed")
        return self


class Discount(Model):
    id: str
    name: str | None = None
    type: Literal["fixed", "percentage", "other", "unknown"] = "unknown"
    amount: MoneyComponent | None = None
    percentage: float | None = Field(default=None, ge=0, le=100)
    eligible_travelers: list[str] = Field(default_factory=list)
    eligible_departures: list[str] = Field(default_factory=list)
    minimum_party_size: int | None = Field(default=None, ge=1)
    valid_from: str | None = None
    valid_until: str | None = None
    conditions: str | None = None
    stackable: bool | None = None
    already_applied: bool | None = None


class PaymentPolicy(Model):
    deposit_amount: MoneyComponent | None = None
    deposit_percentage: float | None = Field(default=None, ge=0, le=100)
    payment_deadline: str | None = None
    installments: list[dict[str, Any]] = Field(default_factory=list)
    accepted_payment_methods: list[str] = Field(default_factory=list)
    settlement_currency: str | None = None
    original_text: str | None = None


class Policies(Model):
    cancellation_rules: list[dict[str, Any]] = Field(default_factory=list)
    refundability: Literal["refundable", "non_refundable", "conditional", "unknown"] = "unknown"
    change_rules: list[dict[str, Any]] = Field(default_factory=list)
    no_show_rules: str | None = None
    visa_requirements: str | None = None
    required_documents: list[str] = Field(default_factory=list)
    passport_validity_months: int | None = Field(default=None, ge=0)
    nationality_restrictions: str | None = None
    insurance_details: str | None = None
    special_conditions: str | None = None
    original_text: str | None = None


class Offer(Entity):
    tour_id: str
    variant_id: str | None = None
    source_offer_id: str | None = None
    departure_scope: Literal["specified", "all", "unknown"] = "unknown"
    departure_ids: list[str] = Field(default_factory=list)
    origin: Location | None = None
    accommodation_option_id: str | None = None
    transport_option_id: str | None = None
    compatibility_rules: list[str] = Field(default_factory=list)
    price_kind: PriceKind = "unknown"
    price_completeness: Literal["complete", "partial", "unknown"] = "unknown"
    price_lines: list[PriceLine] = Field(default_factory=list)
    price_components: list[MoneyComponent] = Field(default_factory=list)
    advertised_price_text: str | None = None
    availability_status: Availability = "unknown"
    capacity: int | None = Field(default=None, ge=0)
    availability_checked_at: str | None = None
    valid_from: str | None = None
    valid_until: str | None = None
    price_observed_at: str | None = None
    price_confirmed_at: str | None = None
    booking_url: str | None = None
    booking_method: str | None = None
    requires_confirmation: bool = True
    services: list[Service] = Field(default_factory=list)
    pricing_conditions: str | None = None
    payment_policy: PaymentPolicy = Field(default_factory=PaymentPolicy)
    policies: Policies = Field(default_factory=Policies)
    discounts: list[Discount] = Field(default_factory=list)


class SourceObservation(Model):
    id: str
    agency_id: str
    source_url: str
    observed_at: str
    source_type: Literal["detail_page", "category_card", "api", "document", "archive"]
    snapshot_id: str | None = None
    content_hash: str
    archive_path: str | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)


class Evidence(Model):
    id: str
    entity_id: str
    field_path: str
    source_id: str
    selector: str | None = None
    json_path: str | None = None
    table_cell: str | None = None
    raw_value: Any = None
    raw_text: str | None = None
    extraction_method: str
    value_status: ValueStatus = "observed"
    derivation: str | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    observed_at: str


class NormalizedTourBundle(Model):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    agency: AgencyIdentity
    product: TourProduct
    variants: list[TourVariant] = Field(default_factory=list)
    departures: list[DepartureOption] = Field(default_factory=list)
    hotels: list[Hotel] = Field(default_factory=list)
    accommodation_options: list[AccommodationOption] = Field(default_factory=list)
    transport_options: list[TransportOption] = Field(default_factory=list)
    offers: list[Offer] = Field(default_factory=list)
    sources: list[SourceObservation] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_references(self):
        groups = [self.variants, self.departures, self.hotels, self.accommodation_options,
                  self.transport_options, self.offers, self.sources, self.evidence]
        all_ids = [self.product.id, *[x.id for group in groups for x in group],
                   *[p.id for o in self.offers for p in o.price_lines],
                   *[c.id for o in self.offers for p in o.price_lines for c in p.components],
                   *[c.id for o in self.offers for c in o.price_components],
                   *[s.id for t in self.transport_options for s in t.segments],
                   *[d.id for o in self.offers for d in o.discounts]]
        if len(all_ids) != len(set(all_ids)):
            raise ValueError("Duplicate entity identifiers in tour bundle")
        ids = set(all_ids)
        source_ids = {s.id for s in self.sources}
        hotels = {x.id for x in self.hotels}
        variants = {x.id for x in self.variants}
        departures = {x.id for x in self.departures}
        accommodation = {x.id for x in self.accommodation_options}
        transport = {x.id for x in self.transport_options}
        for entity in [self.product, *self.variants, *self.departures, *self.hotels,
                       *self.accommodation_options, *self.transport_options, *self.offers]:
            if entity.agency_id != self.agency.id or not set(entity.source_ids) <= source_ids:
                raise ValueError("Agency or source reference mismatch")
            if hasattr(entity, "tour_id") and entity.tour_id != self.product.id:
                raise ValueError("Entity belongs to another tour")
        for option in self.accommodation_options:
            if any(stay.hotel_id not in hotels for stay in option.stay_items):
                raise ValueError("Accommodation references an unknown hotel")
        for variant in self.variants:
            if not (set(variant.departure_ids) <= departures and set(variant.accommodation_option_ids) <= accommodation
                    and set(variant.transport_option_ids) <= transport):
                raise ValueError("Variant references unknown choices")
        for departure in self.departures:
            if departure.variant_id and departure.variant_id not in variants:
                raise ValueError("Departure references an unknown variant")
        for offer in self.offers:
            if ((offer.variant_id and offer.variant_id not in variants) or not set(offer.departure_ids) <= departures
                    or (offer.accommodation_option_id and offer.accommodation_option_id not in accommodation)
                    or (offer.transport_option_id and offer.transport_option_id not in transport)):
                raise ValueError("Offer references an unknown choice")
            for line in offer.price_lines:
                if line.offer_id != offer.id or not set(line.source_ids) <= source_ids:
                    raise ValueError("Price line belongs to another offer or source")
                if any(not set(c.source_ids) <= source_ids for c in line.components):
                    raise ValueError("Price component references an unknown source")
                if not set(line.discount_ids) <= {d.id for d in offer.discounts}:
                    raise ValueError("Price line references an unknown discount")
            if any(not set(c.source_ids) <= source_ids for c in offer.price_components):
                raise ValueError("Offer component references an unknown source")
        if any(s.agency_id != self.agency.id for s in self.sources):
            raise ValueError("Source belongs to another agency")
        for e in self.evidence:
            if e.entity_id not in ids or e.source_id not in source_ids:
                raise ValueError("Evidence references unknown entities or sources")
        return self


class TourReference(Model):
    id: str
    agency_id: str
    source_url: str
    source_kind: str
    source_key: str


class RawTourObservation(Model):
    reference: TourReference
    observed_at: str
    payload: dict[str, Any]


class CrawlScope(Model):
    archive_only: bool = True
    include_unlisted: bool = True
    include_excluded: bool = True
    urls: list[str] = Field(default_factory=list)


class CrawlBudget(Model):
    max_tours: int = Field(default=0, ge=0)
    max_seeds: int = Field(default=0, ge=0)
    workers: int = Field(default=2, ge=1, le=4)
    delay: float = Field(default=0.8, ge=0.5)


class CrawlEvent(Model):
    kind: Literal["started", "saved", "skipped", "failed", "finished"]
    run_id: str
    agency_id: str
    tour_id: str | None = None
    discovered: int = 0
    saved: int = 0
    skipped: int = 0
    failed: int = 0
    error: str | None = None
    coverage: dict[str, Any] = Field(default_factory=dict)


class Traveler(Model):
    id: str
    category: Literal["adult", "child", "infant", "senior", "student", "other"]
    age: float | None = Field(default=None, ge=0, le=130)
    price_line_id: str | None = None
    bed_requirement: Literal["with_bed", "without_bed", "extra_bed", "unknown"] = "unknown"


class Party(Model):
    travelers: list[Traveler] = Field(min_length=1)
    room_occupancy: int | None = Field(default=None, ge=1)
    rooms: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode="after")
    def unique_travelers(self):
        if len({t.id for t in self.travelers}) != len(self.travelers):
            raise ValueError("Traveler IDs must be unique")
        return self


class QuoteRequest(Model):
    agency_id: str
    tour_id: str
    variant_id: str | None = None
    origin: Location | None = None
    start_date: str | None = None
    end_date: str | None = None
    nights: int | None = Field(default=None, ge=0)
    party: Party
    accommodation_option_id: str | None = None
    transport_option_id: str | None = None
    nationality: str | None = None
    residency: str | None = None
    requested_currency: str | None = None

    @field_validator("start_date", "end_date")
    @classmethod
    def iso_date(cls, value):
        if value:
            date.fromisoformat(value)
        return value

    @model_validator(mode="after")
    def date_order(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("Quote end date precedes its start date")
        if any(t.category in ("child", "infant") and t.age is None for t in self.party.travelers):
            raise ValueError("Exact child/infant ages are required for a quote request")
        return self


class QuoteResult(Model):
    schema_version: Literal["1.0"] = SCHEMA_VERSION
    quote_id: str | None = None
    request_id: str | None = None
    request_fingerprint: str | None = None
    request: QuoteRequest | None = None
    status: Literal["unsupported", "success", "partial", "unavailable", "failed"]
    offers: list[Offer] = Field(default_factory=list)
    complete_total: dict[str, str] | None = None
    currency_components: dict[str, str] = Field(default_factory=dict)
    availability: Availability = "unknown"
    observed_at: str | None = None
    expires_at: str | None = None
    requires_confirmation: bool = True
    source_ids: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class TourFilters(Model):
    query: str | None = None
    agency_id: str | None = None
    origin: str | None = None
    destination: str | None = None
    nights: int | None = Field(default=None, ge=0)
    start_date: str | None = None
    hotel_stars_min: float | None = Field(default=None, ge=0, le=5)
    meal_plan: str | None = None
    transport_mode: str | None = None
    include_excluded: bool = False
    include_expired: bool = False
    limit: int = Field(default=25, ge=1, le=500)
    offset: int = Field(default=0, ge=0)

    @field_validator("start_date")
    @classmethod
    def filter_date(cls, value):
        if value:
            date.fromisoformat(value)
        return value


class CompareRequest(Model):
    offer_ids: list[str] = Field(min_length=1, max_length=100)
    party: Party
    include_expired: bool = False


def schema_document():
    """An interoperable JSON Schema for the canonical bundle and query contract."""
    return {"schema_version": SCHEMA_VERSION,
            "tour_bundle": NormalizedTourBundle.model_json_schema(),
            "quote_request": QuoteRequest.model_json_schema(),
            "quote_result": QuoteResult.model_json_schema(),
            "compare_request": CompareRequest.model_json_schema(),
            "search_filters": TourFilters.model_json_schema()}
