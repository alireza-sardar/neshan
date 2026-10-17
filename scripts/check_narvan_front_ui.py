"""Bounded real-data mobile checks on the private Narvan preview, using owned CDP."""
import argparse
import asyncio
import json
import sys
import time
from pathlib import Path
from urllib.parse import quote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path.home()/'.claude/tools'))
from playwright.async_api import async_playwright
from cdp_small_window import small_page
from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url

CDP = validate_cdp_url('http://127.0.0.1:9339')


async def run(url, out):
    parsed = urlsplit(url)
    if parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.port is None:
        raise ValueError('Use a separate loopback preview')
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    start, cpu = time.monotonic(), time.process_time()
    lane = BrowserLane(Path.home()/'.local/state/neshan-cdp', CDP)
    shots, observations, statuses = [], [], []
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(CDP)
            existing = [p for c in browser.contexts for p in c.pages]
            context, page = await small_page(browser, viewport={'width':390,'height':844})
            try:
                page.set_default_timeout(15000)
                def response_seen(response):
                    p = urlsplit(response.url)
                    if p.path.startswith('/api/tours/'):
                        statuses.append(dict(path=p.path, status=response.status))
                page.on('response', response_seen)

                async def visit(state, theme):
                    await page.emulate_media(color_scheme=theme)
                    await page.goto(url+'/#tours?state='+quote(json.dumps(state)),
                                    wait_until='domcontentloaded', timeout=30000)
                    await page.locator('.unified-card').first.wait_for(timeout=30000)
                    # Force the palette explicitly for deterministic screenshots;
                    # real API, session and controller are unchanged.
                    await page.evaluate('theme => document.documentElement.dataset.uiTheme=theme', theme)
                    assert await page.locator('html').get_attribute('data-ui-theme') == theme
                    assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')

                async def shot(name, locator=None):
                    target = out/(name+'.png')
                    if locator is None:
                        await page.screenshot(path=str(target))
                    else:
                        await locator.screenshot(path=str(target))
                    shots.append(target.name)

                for theme in ('light','dark'):
                    await visit({'agency_ids':['narvan']}, theme)
                    assert '۲۶ پیشنهاد از ۱ آژانس' == await page.locator('#u-count').inner_text()
                    assert await page.locator('#u-agency-chips').get_by_role('button',name='نارون اکوتور').count() == 1
                    await shot('narvan-default-390-'+theme)
                    for name, query in [('domestic','خلخال'),('cart','کلاردشت'),('international','ژاپن')]:
                        await visit({'agency_ids':['narvan'],'query':query}, theme)
                        card = page.locator('.unified-card').first
                        match_labels = await card.locator('.match-known').all_text_contents()
                        assert '✓ نام تور' in match_labels and all('query' not in label for label in match_labels)
                        if name != 'cart':
                            text = await card.inner_text()
                            assert text.count('نیاز به تأیید ظرفیت') == 1
                            assert await card.locator('.availability').count() == 0
                        await shot(name+'-card-390-'+theme, card)
                        if name == 'domestic':
                            summary = await card.locator('.route-wrap bdi').all_text_contents()
                            assert summary[:2] == ['تهران','خلخال']
                            assert all(a!=b for a,b in zip(summary,summary[1:]))
                            await card.locator('.inline-expand').click()
                            full = await card.locator('.route-wrap bdi').all_text_contents()
                            assert full.count('خلخال') == 2
                            if theme=='light':
                                await shot('domestic-full-route-390-light', card)
                        await card.locator('.card-open').click()
                        await page.locator('#tour-detail .detail-summary').wait_for()
                        assert await page.locator('#tour-detail form').count() == 0
                        await shot(name+'-detail-390-'+theme)
                        await page.locator('#tour-close').click()
                        observations.append(dict(theme=theme,case=name,full_route=full if name=='domestic' else None))

                    await visit({'agency_ids':['narvan']}, theme)
                    await page.locator('#u-destination').fill('خلخال')
                    option = page.locator('#u-place-list [role=option]').filter(has_text='خلخال').first
                    await option.wait_for()
                    assert 'ایران' in await option.inner_text()
                    await shot('places-khalkhal-390-'+theme)
                    await option.click()
                    await page.locator('#unified-form button[type=submit]').click()
                    await page.wait_for_function("() => document.querySelector('#u-count')?.textContent==='۲ پیشنهاد از ۱ آژانس'")
                    await shot('destination-filter-390-'+theme, page.locator('.unified-card').first)
                    await page.locator('#u-sort').select_option('departure')
                    await page.wait_for_function("() => window.UnifiedToursCore.fromHash(location.hash).sort==='departure'")
                    await page.locator('#u-advanced-open').click()
                    await page.locator('#u-filters').wait_for()
                    await shot('filters-390-'+theme)
                    await page.locator('[data-close=u-filters]').click()
                    await visit({}, theme)
                    agency_labels = await page.locator('.unified-card .offer-top>span:first-child').all_text_contents()
                    assert len(set(agency_labels)) >= 2
                    await shot('mixed-agencies-390-'+theme, page.locator('.unified-card').first)
                    observations.append(dict(theme=theme,mixed_agencies=sorted(set(agency_labels))))
                assert all(r['status']==200 for r in statuses), statuses
                return dict(passed=True, url=url, shots=shots, observations=observations,
                            api_responses=len(statuses), api_errors=0,
                            operator_tabs_preserved=all(not p.is_closed() for p in existing),
                            elapsed_seconds=round(time.monotonic()-start,2),
                            python_cpu_seconds=round(time.process_time()-cpu,2),
                            python_peak_rss_kib=int(next(line for line in Path('/proc/self/status').read_text().splitlines()
                                                         if line.startswith('VmHWM:')).split()[1]))
            finally:
                await context.close()
    finally:
        lane.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8796')
    parser.add_argument('--out', type=Path, default=Path('var/health/narvan-front'))
    args = parser.parse_args()
    result = asyncio.run(run(args.url, args.out))
    (args.out/'ui.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(result, ensure_ascii=False))
