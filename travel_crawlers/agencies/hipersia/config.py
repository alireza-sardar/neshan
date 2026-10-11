from travel_crawlers.core.paths import agency_data_dir
from travel_crawlers.domain import AgencyIdentity

SLUG = "hipersia"
ORIGIN = "https://www.hipersia.com"
SEEDS = [f"{ORIGIN}/servicelist?menuId={menu}" for menu in (5, 7)]
IDENTITY = AgencyIdentity(id=SLUG, slug=SLUG, name="های‌پرشیا", website_url=ORIGIN,
                          names_by_language={"fa": "های‌پرشیا", "en": "Hipersia"})


def default_archive():
    return agency_data_dir(SLUG) / "archive.sqlite3"
