import json, unittest
from datetime import datetime, timezone
from pathlib import Path
from travel_crawlers.domain import RawTourObservation, TourReference
from travel_crawlers.agencies.eligasht.normalize import normalize
from travel_crawlers.agencies.eligasht.provider import EligashtCrawler

ROOT=Path(__file__).parent/'fixtures'/'eligasht'/'search-result.json'
class EligashtTests(unittest.TestCase):
 def test_positive_room_and_flights_become_one_owned_offer(self):
  d=json.loads(ROOT.read_text()); ref=TourReference(id='eligasht:x',agency_id='eligasht',source_url='https://www.eligasht.com/tours/istanbul',source_kind='api_search',source_key='x')
  b=normalize(RawTourObservation(reference=ref,observed_at=datetime.now(timezone.utc).isoformat(),payload=d))
  self.assertTrue(b.product.currently_offered);self.assertEqual(len(b.offers),1);self.assertEqual(b.offers[0].price_lines[0].components[0].amount_decimal,'100000000')
  self.assertEqual(b.offers[0].accommodation_option_id,b.accommodation_options[0].id)
 def test_offline_refresh_does_not_open_network(self):
  import asyncio,tempfile
  async def run():
   with tempfile.TemporaryDirectory() as td:
    c=EligashtCrawler(db=Path(td)/'a.sqlite3')
    await c.refresh(__import__('travel_crawlers.domain',fromlist=['CrawlScope']).CrawlScope(archive_only=True),__import__('travel_crawlers.domain',fromlist=['CrawlBudget']).CrawlBudget())
    self.assertEqual(c.client.requests,0);await c.aclose()
  asyncio.run(run())
