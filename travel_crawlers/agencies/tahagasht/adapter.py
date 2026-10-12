"""Register Tahagasht as one agency implementation in the travel crawler system."""

from travel_crawlers.models import AgencySpec, CommandSpec

from .config import ORIGIN, SLUG


def _tahagasht_command(module, description, *prefix_args):
    return CommandSpec(description, f"travel_crawlers.agencies.tahagasht.{module}:main", prefix_args)


AGENCY = AgencySpec(
        slug=SLUG,
        name="Tahagasht / طاهاگشت",
        origin=ORIGIN,
        crawler_factory="travel_crawlers.agencies.tahagasht.provider:TahagashtCrawler",
        name_fa="طاهاگشت",
        tours_enabled=True,
        search_adapter="travel_crawlers.agencies.tahagasht.search_facts",
        display_order=0,
        commands={
            "normalize": _tahagasht_command("provider", "Import archived tours into the shared, validated catalog"),
            "crawl": _tahagasht_command("crawl", "Resume the public sitemap and linked-page inventory", "crawl"),
            "status": _tahagasht_command("crawl", "Read inventory status without changing the database", "report"),
            "tours": _tahagasht_command("tours", "Crawl every tour category and exhaust show-more controls"),
            "audit": _tahagasht_command("audit", "Capture rendered templates and sanitized network evidence, or import it"),
            "discover": _tahagasht_command("discover", "Capture public filters, magazine sitemaps and REST catalog"),
            "wordpress": _tahagasht_command("wordpress", "Capture all public magazine fields and referenced media metadata"),
            "entities": _tahagasht_command("entities", "Normalize archived tour and article pages"),
            "search-audit": _tahagasht_command("search_audit", "Run the two explicit dated flight/hotel search examples"),
            "search-entities": _tahagasht_command("search_entities", "Normalize captured dated search responses"),
            "verify": _tahagasht_command("verify", "Check and finalize the saved archive"),
            "report": _tahagasht_command("report", "Build HTML, schema and category exports from the saved archive"),
        },
    )


