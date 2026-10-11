"""Availability comes from the main listing after native origin/pagination controls."""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from playwright.async_api import async_playwright

from travel_crawlers.agencies.tahagasht.availability import (
    availability_basis,
    offered_card,
    published_schedule,
)
from travel_crawlers.agencies.tahagasht.store import Store
from travel_crawlers.agencies.tahagasht.tours import (
    SCHEMA,
    expand,
    reconcile_offers,
)


class ListingTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.temp.name) / "archive.sqlite3")
        self.store.db.executescript(SCHEMA)
        for slug in ["inboard-tours", "portugal-tour"]:
            self.store.db.execute("INSERT INTO tour_category_seeds(url) VALUES(?)", ("https://www.tahagasht.com/tours/" + slug,))
        self.store.db.commit()
        self.pw = await async_playwright().start()
        self.browser = await self.pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                                                    args=["--disable-dev-shm-usage"])
        self.page = await self.browser.new_page()

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()
        self.store.close()
        self.temp.cleanup()

    async def test_all_origins_more_and_disabled_cards(self):
        def card(key, origin, disabled=False):
            return f'''<div class="tourPackageItem" data-pkg-source="{origin}">
              <div class="packageInfoList"><h3 class="customTitle">{key}</h3></div>
              <button class="online-book-btn" data-bs-target="#tourSearchModal"
                data-origin-code="{origin}" data-dest-code="KIH" {'disabled' if disabled else ''}>خرید آنلاین</button></div>'''
        await self.page.set_content('''<style>.d-none{display:none}</style><div class="block_tours2">
          <section class="tim-section newTours"><div id="filter-sidebar"><input type="checkbox" name="upcomingTours"></div><button id="apply-filters">اعمال</button><button class="js-source-city-btn" data-code="THR">THR</button>
          <button class="js-source-city-btn" data-code="TBZ">TBZ</button><div id="tour-list-container">'''
          + card("first", "THR") + card("more", "THR") + card("tabriz", "TBZ") + card("closed", "TBZ", True)
          + '''</div><button id="show-more-btn">نمایش بیشتر</button></section></div>'''
          + card("recommendation-outside-list", "THR") + '''<script>
            window.showMore=false;let origin='THR';
            document.querySelector('#apply-filters').onclick=async()=>{await fetch('https://www.tahagasht.com/inc/blocks/tours2_filter_handler.php',{method:'POST',body:'upcomingTours=on'});};
            window.updateTourPackagesVisibility=()=>{
              let n=0;
              document.querySelectorAll('#tour-list-container .tourPackageItem').forEach(e=>{
                const matches=e.dataset.pkgSource===origin;
                e.classList.toggle('d-none',!matches);
                e.style.display=matches&&(showMore||n++===0)?'block':'none';
              });
              document.querySelector('#show-more-btn').style.display=showMore?'none':'block';
            };
            document.querySelectorAll('.js-source-city-btn').forEach(b=>b.onclick=()=>{
              origin=b.dataset.code;showMore=false;updateTourPackagesVisibility();});
            document.querySelector('#show-more-btn').onclick=()=>{showMore=true;updateTourPackagesVisibility();};
            updateTourPackagesVisibility();</script>''')
        await self.page.route("**/tours2_filter_handler.php", lambda route: route.fulfill(status=200,body='<div class="tourPackageItem">verified</div>'))
        _, state, cards, actions, _ = await expand(self.page, "https://www.tahagasht.com/tours/inboard-tours", self.store, 10)
        self.assertEqual(len(cards), 4)
        self.assertEqual({c["title"] for c in cards if c["offered_now"]}, {"first", "more", "tabriz"})
        self.assertEqual(state["origin_codes_checked"], ["THR", "TBZ"])
        self.assertEqual(len(actions), 6)
        self.assertTrue(all(c["native_filter_checked"] for c in cards))

    async def test_same_city_code_keeps_distinct_departure_airport_options(self):
        await self.page.set_content('''<div class="block_tours2"><section class="tim-section newTours">
          <div id="filter-sidebar"><input type="checkbox" name="upcomingTours"></div>
          <button class="js-source-city-btn" data-code="SYZ" data-text="all-airports">همه</button>
          <button class="js-source-city-btn" data-code="SYZ" data-text="airport">فرودگاه</button>
          <button id="apply-filters">اعمال</button><div id="tour-list-container"></div></section></div>
          <script>window.selections=[];let selected='';
          document.querySelectorAll('.js-source-city-btn').forEach(b=>b.onclick=()=>{selected=b.dataset.text;selections.push(selected);});
          document.querySelector('#apply-filters').onclick=async()=>{
            const r=await fetch('https://www.tahagasht.com/inc/blocks/tours2_filter_handler.php',{method:'POST',body:'upcomingTours=on&selected_source_text='+selected});
            document.querySelector('#tour-list-container').innerHTML=await r.text();};</script>''')
        await self.page.route("**/tours2_filter_handler.php",lambda route: route.fulfill(status=200,body='<div class="alert">نتیجه ای یافت نشد</div>'))
        _,state,cards,_,_=await expand(self.page,"https://www.tahagasht.com/tours/inboard-tours",self.store,10)
        self.assertEqual(await self.page.evaluate('selections'),["all-airports","airport","all-airports","airport"])
        self.assertEqual([o["source_text"] for o in state["origin_options_checked"]],["all-airports","airport"])
        self.assertEqual(cards,[])

    async def test_upcoming_submission_replaces_old_cards_and_empty_is_success(self):
        html = '''<div class="block_tours2"><section class="tim-section newTours">
          <div id="filter-sidebar"><input type="checkbox" name="upcomingTours"></div>
          <button id="apply-filters">اعمال</button><div id="tour-list-container">
          <div class="tourPackageItem"><h3 class="customTitle">Expired card</h3>
          <a href="https://www.tahagasht.com/tours/item/old">مشاهده</a></div></div></section></div>
          <script>document.querySelector('#apply-filters').onclick=async()=>{
            const response=await fetch('https://www.tahagasht.com/inc/blocks/tours2_filter_handler.php',
            {method:'POST',body:'upcomingTours='+ (document.querySelector('[name=upcomingTours]').checked?'on':'')});
            document.querySelector('#tour-list-container').innerHTML=await response.text();};</script>'''
        await self.page.set_content(html)
        await self.page.route("**/tours2_filter_handler.php", lambda route: route.fulfill(status=200,body='<div class="alert">نتیجه ای یافت نشد</div>'))
        _, state, cards, actions, _ = await expand(self.page,"https://www.tahagasht.com/tours/inboard-tours",self.store,10)
        self.assertEqual(len(cards),1)
        self.assertFalse(cards[0]["offered_now"])
        self.assertEqual(state["offered_cards"],0)
        self.assertEqual(actions[0]["button"],"upcomingTours")
        await self.page.set_content(html)
        await self.page.unroute("**/tours2_filter_handler.php")
        await self.page.route("**/tours2_filter_handler.php",lambda route: route.fulfill(status=200,body='Unexpected error'))
        with self.assertRaisesRegex(RuntimeError,"verified successful response"):
            await expand(self.page,"https://www.tahagasht.com/tours/inboard-tours",self.store,10)

    async def test_empty_native_filter_does_not_erase_future_published_cards(self):
        await self.page.set_content('''<div class="block_tours2"><section class="tim-section newTours">
          <div id="filter-sidebar"><input type="checkbox" name="upcomingTours"></div>
          <button id="apply-filters">اعمال</button><div id="tour-list-container">
          <div class="tourPackageItem"><h3 class="customTitle">Future China</h3>
          <span class="packageTagItem">20 آبان، 4 و 18 آذر</span><span class="packageTagItem">پاییز 1406</span>
          <a href="https://www.tahagasht.com/tours/item/future">مشاهده</a></div></div></section></div>
          <script>document.querySelector('#apply-filters').onclick=async()=>{
            const r=await fetch('https://www.tahagasht.com/inc/blocks/tours2_filter_handler.php',
              {method:'POST',body:'upcomingTours=on'});
            document.querySelector('#tour-list-container').innerHTML=await r.text();};</script>''')
        await self.page.route("**/tours2_filter_handler.php", lambda route: route.fulfill(status=200,body='<div class="alert">نتیجه ای یافت نشد</div>'))
        _, state, cards, _, _ = await expand(self.page,"https://www.tahagasht.com/tours/inboard-tours",self.store,10)
        self.assertEqual(state["offered_cards"],1)
        self.assertEqual(cards[0]["availability_basis"],"published_future_departure")
        self.assertFalse(cards[0]["upcoming_filter_applied"])
        self.assertTrue(cards[0]["native_filter_checked"])

    async def test_empty_listing_requires_explicit_response_and_modal_is_not_offer(self):
        await self.page.set_content('<div class="block_tours2"><div class="alert">با عرض پوزش نتیجه ای یافت نشد</div>'
                                    '<div id="tourSearchModal"><button class="online-book-btn">جستجو</button></div></div>')
        _, _, cards, _, _ = await expand(self.page, "https://www.tahagasht.com/tours/portugal-tour", self.store, 10)
        self.assertEqual(cards, [])
        await self.page.set_content('<div class="block_tours2"><div id="tourSearchModal">Loading</div></div>')
        with self.assertRaisesRegex(RuntimeError, "No recognized listing"):
            await expand(self.page, "https://www.tahagasht.com/tours/portugal-tour", self.store, 10)

    async def test_sold_out_reconciliation_preserves_observation_time(self):
        url = "https://www.tahagasht.com/tours/inboard-tours"
        at = "2026-10-11T07:00:00+00:00"
        card = {"title": "Closed", "visible": True, "offered_now": True, "tags": ["تکمیل ظرفیت"],
                "links": [{"url": "https://www.tahagasht.com/tours/item/closed", "enabled": True}]}
        db = self.store.db
        db.execute("UPDATE tour_category_seeds SET status='complete',observed_at=?,evidence_json=? WHERE url=?",
                   (at, '{"mode":"published_availability_v4","after":{}}', url))
        db.execute("INSERT INTO tour_listing_catalog(item_key,latest_data_json) VALUES('closed',?)", (json.dumps(card),))
        db.execute("INSERT INTO tour_category_items VALUES(?,0,'closed',0,1,?)", (url, json.dumps(card)))
        db.commit()
        self.assertEqual(reconcile_offers(self.store), 1)
        saved = db.execute("SELECT excluded_by_page,data_json FROM tour_category_items").fetchone()
        self.assertEqual(saved[0], 1)
        self.assertFalse(json.loads(saved[1])["offered_now"])
        seed = db.execute("SELECT observed_at,eligible_count FROM tour_category_seeds WHERE url=?", (url,)).fetchone()
        self.assertEqual(tuple(seed), (at, 0))


class ActionTests(unittest.TestCase):
    def test_published_dates_flexible_options_and_closed_cards(self):
        card = {"title": "تور چین", "visible": True, "tags": ["20 آبان، 4 و 18 آذر", "پاییز 1405"],
                "links": [{"url": "https://www.tahagasht.com/tours/item/china", "enabled": True}]}
        today = date(2026, 10, 11)
        schedule, starts = published_schedule(card)
        self.assertEqual(schedule,"fixed")
        self.assertEqual([(d.original_month,d.original_day) for d in starts],[(8,20),(9,4),(9,18)])
        self.assertEqual(availability_basis(card,today),"published_future_departure")
        self.assertIsNone(availability_basis({**card,"tags":["3 و 17 مهر","پاییز 1405"]},today))
        self.assertIsNone(availability_basis({**card,"tags":["20 آبان"]},today))
        self.assertIsNone(availability_basis({**card,"tags":card["tags"]+["تکمیل ظرفیت"]},today))
        self.assertEqual(availability_basis({**card,"tags":["سه شنبه","ویژه پاییز 1405"]},today),"published_current_or_future_window")
        self.assertIsNone(availability_basis({**card,"tags":["تابستان 1405"]},today))
        self.assertEqual(availability_basis({**card,"tags":["تور انفرادی","تابستان 1405"]},today),"individual_package")
        search = {"title":"کیش","visible":True,"controls":[{"enabled":True,"attributes":{
            "class":"online-book-btn","data-origin-code":"THR","data-dest-code":"KIH","data-tour-package-search":"1"}}]}
        self.assertEqual(availability_basis(search,today),"flexible_date_search")
        self.assertIsNone(availability_basis({**search,"controls":[{**search["controls"][0],"enabled":False}]},today))

    def test_links_must_be_enabled_primary_site_packages(self):
        card = {"title": "تور", "visible": True, "links": [{"url": "https://www.tahagasht.com/tours/item/current",
                                                            "text": "مشاهده پکیج", "enabled": True}]}
        self.assertTrue(offered_card(card))
        for changes in [{"enabled": False}, {"text": "تکمیل ظرفیت"}, {"url": "https://example.com/tours/item/old"},
                        {"url": "https://www.tahagasht.com/tours/portugal-tour"}]:
            self.assertFalse(offered_card({**card, "links": [{**card["links"][0], **changes}]}))
        self.assertFalse(offered_card({**card, "visible": False}))
        self.assertFalse(offered_card({**card, "title": ""}))
        self.assertFalse(offered_card({**card, "tags": ["تکمیل ظرفیت"]}))


if __name__ == "__main__":
    unittest.main()
