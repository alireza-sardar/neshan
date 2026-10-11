from travel_crawlers.models import AgencySpec, CommandSpec

from .config import ORIGIN, SLUG

MODULE = "travel_crawlers.agencies.hipersia.cli"
AGENCY = AgencySpec(slug=SLUG, name="Hipersia / های‌پرشیا", origin=ORIGIN,
    crawler_factory="travel_crawlers.agencies.hipersia.provider:HipersiaCrawler",
    commands={
        "crawl": CommandSpec("Resume bounded public tour collection", MODULE + ":main", ("crawl",)),
        "status": CommandSpec("Read private archive status", MODULE + ":main", ("status",)),
        "verify": CommandSpec("Verify immutable source checksums", MODULE + ":main", ("verify",)),
        "normalize": CommandSpec("Import archived tours into the common catalog", MODULE + ":normalize_main"),
    })
