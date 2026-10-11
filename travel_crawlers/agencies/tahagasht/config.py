"""Agency identity and archive paths. No browser or database is opened here."""

from travel_crawlers.core.paths import agency_data_dir

SLUG = "tahagasht"
ORIGIN = "https://www.tahagasht.com"
DEFAULT_DB = agency_data_dir(SLUG) / "tahagasht.sqlite3"
