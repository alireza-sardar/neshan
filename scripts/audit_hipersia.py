"""Observe scoped tour DOM/traffic using the existing Chrome/CDP lane.

Outputs only public semantic facts and sanitized fragments. Never launch or close Chrome.
"""

import argparse
import asyncio
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from playwright.async_api import async_playwright

from neshan_transport import BrowserLane
from travel_crawlers.core.browser import DEFAULT_CDP_URL, validate_cdp_url
from travel_crawlers.core.serialization import utc, write_private
from travel_crawlers.agencies.hipersia.config import ORIGIN, SEEDS
from travel_crawlers.agencies.hipersia.extract import parse_detail, parse_listing


async def audit(args):
    args.output.mkdir(parents=True, exist_ok=True)
    lane = BrowserLane(Path.home() / ".local/state/neshan-cdp", args.cdp_url)
    report = {"observed_at": utc(), "scope": ("missing detail and controlled empty/drift native DOM" if args.errors_only
              else "two native tour lists and eight representative details"),
              "traffic": [], "lists": [], "details": [], "limitations": ["No booking, quote or authenticated flow audited"]}
    try:
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp(args.cdp_url)
            context = browser.contexts[0]
            originals = list(context.pages)
            page = await context.new_page()
            await page.set_viewport_size({"width": 1280, "height": 900})

            def response(res):
                parsed = urlsplit(res.url)
                if parsed.hostname not in ("hipersia.com", "www.hipersia.com"):
                    return
                if res.request.resource_type not in ("document", "xhr", "fetch"):
                    return
                report["traffic"].append({"method": res.request.method, "path": parsed.path,
                    "query": {k: v for k, v in parse_qsl(parsed.query) if k in ("menuId", "cf_2400", "page")},
                    "status": res.status, "resource_type": res.request.resource_type})

            page.on("response", response)
            try:
                if not args.errors_only:
                    await page.goto(ORIGIN, wait_until="domcontentloaded")
                    tab = page.locator('button.lastServicesTabBtn[menuid="5"]')
                    await tab.evaluate("e => e.click()")
                    await page.wait_for_timeout(1500)
                for seed in (() if args.errors_only else SEEDS):
                    await page.goto(seed, wait_until="domcontentloaded")
                    facts = await page.evaluate("""() => ({title:document.querySelector('h1').innerText,
                        cards:[...document.querySelectorAll('article.col-12.h-100')].map(e=>({
                          title:e.querySelector('h2 a').innerText,url:e.querySelector('h2 a').href,
                          subtitle:e.querySelector('h3')?.innerText||''})),
                        totals:[...document.querySelectorAll('section')].filter(e=>e.children.length===0&&e.innerText.includes('رکورد یافت شد')).map(e=>e.innerText),
                        form:[...document.querySelectorAll('#servicesSearchForm input')].map(e=>({name:e.name,value:e.value})),
                        paging:[...document.querySelectorAll('a')].filter(e=>new URL(e.href).searchParams.has('page')).map(e=>e.href)})""")
                    extracted, fragment = parse_listing(await page.content(), seed)
                    menu = dict(parse_qsl(urlsplit(seed).query))["menuId"]
                    write_private(args.output / f"listing-{menu}.html", fragment)
                    report["lists"].append({"url": seed, "dom": facts, "parsed": extracted})
                for sid in (() if args.errors_only else ("90907", "109102", "92431", "111689", "119012", "92388", "90944", "90945")):
                    await page.goto(ORIGIN + "/service/" + sid, wait_until="domcontentloaded")
                    facts = await page.evaluate("""() => {const root=document.querySelector('#serviceContent').cloneNode(true);
                        root.querySelectorAll('script,style,form,input,button,iframe,#pointsDetails').forEach(e=>e.remove());
                        root.querySelectorAll('table').forEach(e=>{if(/شماره حساب|شماره کارت|شماره شبا/.test(e.innerText))e.remove()});
                        return {title:root.querySelector('h1').innerText,
                          rows:[...root.querySelectorAll('tr.servicePriceRow')].map(e=>[...e.querySelectorAll('td')].map(c=>c.innerText.trim())),
                          sections:[...root.querySelectorAll('section.mt-5')].filter(e=>[...e.children].some(c=>['P','UL','OL'].includes(c.tagName))).map(e=>e.innerText),
                          authored:[...root.querySelectorAll('section.mt-5')].filter(e=>[...e.children].some(c=>['P','UL','OL'].includes(c.tagName))).map((e,i)=>({
                            ordinal:i,published_id:e.id||null,
                            hotel_blocks:[...e.querySelectorAll('li,p')].filter(b=>/شب اقامت در/.test(b.innerText)&&!b.querySelector('li,p')).map(b=>b.innerText)})),
                          price_tables:[...root.querySelectorAll('table')].filter(t=>t.querySelector('tr.servicePriceRow')).map((t,i)=>({
                            ordinal:i,published_id:t.id||null,container_id:t.parentElement.id||null,
                            headers:[...t.rows].filter(r=>!r.classList.contains('servicePriceRow')).map(r=>[...r.cells].map(c=>({text:c.innerText.trim(),rowspan:c.rowSpan,colspan:c.colSpan}))),
                            rows:[...t.rows].filter(r=>r.classList.contains('servicePriceRow')).map((r,j)=>({ordinal:j,published_id:r.id||null,
                              cells:[...r.cells].map(c=>({text:c.innerText.trim(),rowspan:c.rowSpan,colspan:c.colSpan}))}))})),
                          text:root.innerText};} """)
                    extracted, fragment = parse_detail(await page.content(), sid)
                    write_private(args.output / f"detail-{sid}.html", fragment)
                    report["details"].append({"service_id": sid, "dom": facts, "parsed": extracted})
                if args.check_errors or args.errors_only:
                    report["states"] = []
                    result = await page.goto(ORIGIN + "/service/999999999", wait_until="domcontentloaded")
                    rejected = False
                    try:
                        parse_detail(await page.content(), "999999999")
                    except ValueError:
                        rejected = True
                    report["states"].append({"kind": "live_missing_detail", "status": result.status,
                        "service_content_present": await page.locator('#serviceContent').count() > 0,
                        "parser_rejected": rejected})
                    await page.goto(SEEDS[0], wait_until="domcontentloaded")
                    # Controlled DOM mutation tests real native structure, not actual empty inventory.
                    await page.evaluate("""() => {
                        document.querySelectorAll('article.col-12.h-100').forEach(e=>e.remove());
                        const count=[...document.querySelectorAll('section')].find(e=>e.children.length===0&&e.innerText.includes('رکورد یافت شد'));
                        count.textContent='0 رکورد یافت شد.';
                    }""")
                    facts, _ = parse_listing(await page.content(), SEEDS[0])
                    report["states"].append({"kind": "synthetic_empty_native_dom", "total": facts['total'],
                        "cards": len(facts['cards']), "dom_cards": await page.locator('article.col-12.h-100').count()})
                    await page.evaluate("""() => {const e=document.createElement('article');e.className='col-12 h-100';
                        e.innerHTML='<h2>unrecognized candidate</h2>';document.body.append(e);} """)
                    rejected = False
                    try:
                        parse_listing(await page.content(), SEEDS[0])
                    except ValueError:
                        rejected = True
                    report["states"].append({"kind": "synthetic_schema_drift_native_dom", "parser_rejected": rejected})
                    report["limitations"].append("Native lists were nonempty; empty/drift states use controlled DOM mutation, not source inventory")
                report["operator_tabs_preserved"] = all(old in context.pages for old in originals)
            finally:
                page.remove_listener("response", response)
                await page.close()
    finally:
        lane.close()
        write_private(args.output / "audit.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cdp-url", type=validate_cdp_url, default=DEFAULT_CDP_URL)
    parser.add_argument("--output", type=Path, default=Path("var/hipersia-audit"))
    parser.add_argument("--check-errors", action="store_true", help="Also inspect a missing detail and controlled empty/drift DOM")
    parser.add_argument("--errors-only", action="store_true", help="Only inspect missing-detail and controlled DOM states")
    args = parser.parse_args()
    report = asyncio.run(audit(args))
    print({"lists": len(report["lists"]), "details": len(report["details"]),
           "operator_tabs_preserved": report["operator_tabs_preserved"], "output": str(args.output)})


if __name__ == "__main__":
    main()
