"""Print public enrichment shapes/selectors without tokens or operator state."""

import asyncio
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright

from google_maps_browser import ActionBudget, GoogleMapsBrowser
from google_maps_fields import (
    GoogleMapsError,
    at,
    decode_payload,
    decode_rpc_payloads,
    photo_records,
    public_url,
)
from neshan_transport import BrowserLane, RateController


async def main():
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", "http://127.0.0.1:9339")
    rate = RateController(
        Path("var/audit/google-fields-rate.sqlite3"), 3, provider="Google Maps"
    )
    async with async_playwright() as pw:
        browser = await pw.chromium.connect_over_cdp("http://127.0.0.1:9339")
        page = await browser.contexts[0].new_page()
        reader = GoogleMapsBrowser(page, rate)
        budget = ActionBudget(10)
        tasks = []

        async def capture(response):
            p = urlsplit(response.url)
            if response.request.resource_type not in (
                "xhr",
                "fetch",
            ) or p.path not in (
                "/maps/_/MapsWizUi/data/batchexecute",
                "/maps/photometa/v1",
            ):
                return
            count = None
            if response.status == 200:
                try:
                    body = await response.text()
                    if "batchexecute" in p.path:
                        count = [
                            (method, len(list(photo_records(data))))
                            for method, data in decode_rpc_payloads(body)
                        ]
                    else:
                        count = len(list(photo_records(decode_payload(body))))
                except GoogleMapsError as exc:
                    count = str(exc)
            print("PUBLIC_ENDPOINT", p.path, response.status, count)

        page.on(
            "response",
            lambda response: tasks.append(asyncio.create_task(capture(response))),
        )
        try:
            row = await reader.details(
                {
                    "cid": "1803331381372282564",
                    "feature_id": "0x3f8e014c8401f1d5:0x1906b8563f0266c4",
                },
                budget,
            )
            record = reader.detail_records[row["id"]][0]

            def photos(value):
                if not isinstance(value, list):
                    return
                if isinstance(at(value, 0), str) and public_url(at(value, 6, 0)):
                    yield value
                    return
                for child in value:
                    yield from photos(child)

            def safe(value):
                if isinstance(value, str):
                    return (
                        "PROFILE"
                        if "/maps/contrib/" in value
                        else "URL"
                        if value.startswith(("http", "//"))
                        else "TEXT"
                        if len(value) > 20
                        else "STRING"
                    )
                if isinstance(value, list):
                    return [safe(v) for v in value]
                if isinstance(value, dict):
                    return "OBJECT"
                return value

            for index in (37, 171):
                photo = next(photos(record[index]), None)
                if photo:
                    print(
                        "PHOTO_SHAPE",
                        index,
                        len(photo),
                        json.dumps(
                            {i: safe(v) for i, v in enumerate(photo) if v is not None},
                            ensure_ascii=False,
                        )[:6000],
                    )
            await reader.act(
                lambda: page.get_by_role("button", name="See photos").first.click(),
                budget,
            )
            await page.wait_for_timeout(1500)
            for _ in range(3):
                print(
                    "GALLERY",
                    await page.locator("[data-photo-index]").evaluate_all(
                        """xs=>({count:xs.length,first:xs[0]?.getAttribute('data-photo-index'),last:xs.at(-1)?.getAttribute('data-photo-index')})"""
                    ),
                )
                await reader.act(
                    lambda: page.locator("[data-photo-index]").last.evaluate(
                        """x=>{let p=x.parentElement;while(p&&p.scrollHeight<=p.clientHeight+20)p=p.parentElement;if(p)p.scrollTop=p.scrollHeight;}"""
                    ),
                    budget,
                )
                await page.wait_for_timeout(1500)
            await reader.details(row, budget)
            await reader.act(
                lambda: page.get_by_role(
                    "tab", name="Reviews for Mah O Mehr Restaurant"
                ).click(),
                budget,
            )
            await page.wait_for_timeout(1500)
            print(
                "REVIEW_CONTROLS",
                await page.locator("div[data-review-id]").first.evaluate(
                    """x=>({classes:[...x.querySelectorAll('div,span')].filter(y=>y.innerText?.includes('Translated by')&&y.innerText.length<200).map(y=>({cls:y.className,text:y.innerText})),buttons:[...x.querySelectorAll('button')].map(b=>({text:b.innerText,label:b.getAttribute('aria-label'),cls:b.className})),originals:[...x.querySelectorAll('[lang]')].map(y=>({lang:y.lang,text:y.textContent?.slice(0,150)}))})"""
                ),
            )
            for _ in range(2):
                await reader.act(
                    lambda: page.locator("div[data-review-id]").last.evaluate(
                        """x=>{let p=x.parentElement;while(p&&p.scrollHeight<=p.clientHeight+20)p=p.parentElement;if(p)p.scrollTop=p.scrollHeight;}"""
                    ),
                    ActionBudget(1),
                )
                await page.wait_for_timeout(1500)
            print(
                "TRANSLATION_CONTROLS",
                await page.locator("div[data-review-id]").evaluate_all(
                    """xs=>xs.filter(x=>x.innerText.includes('Translated by Google')).slice(0,2).map(x=>({controls:[...x.querySelectorAll('button,[role=button],a,span[tabindex]')].map(b=>({tag:b.tagName,text:b.innerText,label:b.getAttribute('aria-label'),cls:b.className}))}))"""
                ),
            )
        finally:
            await asyncio.gather(*tasks, return_exceptions=True)
            await reader.close()
            await page.close()
            await browser.close()
            lane.close()
            rate.close()


if __name__ == "__main__":
    asyncio.run(main())
