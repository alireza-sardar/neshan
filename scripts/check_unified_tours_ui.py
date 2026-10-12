"""Short scoped visual review using one owned tab in the existing operator Chrome."""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.async_api import async_playwright

from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url

CDP = validate_cdp_url('http://127.0.0.1:9339')
URL = 'http://127.0.0.1:8790/?preview=1#tours'
OUT = Path('var/health/unified-tours-ui')


def contrast(first, second):
    def luminance(value):
        value = value.lstrip('#')
        if len(value) == 3:
            value = ''.join(c * 2 for c in value)
        rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgb = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
        return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2]
    a, b = sorted((luminance(first), luminance(second)), reverse=True)
    return round((a + .05) / (b + .05), 2)


async def main():
    OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
    start, cpu = time.monotonic(), time.process_time()
    lane = BrowserLane(Path.home() / '.local/state/neshan-cdp', CDP)
    navs = 0
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.connect_over_cdp(CDP)
            context = browser.contexts[0]
            existing = set(context.pages)
            page = await context.new_page()
            try:
                async def force_theme(mode):
                    await page.emulate_media(color_scheme=mode)
                    await page.evaluate('(mode) => window.__setUnifiedPreviewTheme(mode)', mode)
                    actual = await page.locator('html').get_attribute('data-ui-theme')
                    assert actual == mode, (mode, actual)

                async def visit(url=URL):
                    nonlocal navs
                    await page.goto(url, wait_until='domcontentloaded', timeout=30000)
                    navs += 1
                    await page.locator('.unified-card').first.wait_for(timeout=30000)
                    await page.wait_for_timeout(350)

                await visit()
                observations = []
                for width in (320,390,1280):
                    await page.set_viewport_size({'width':width,'height':850})
                    for theme in ('light','dark'):
                        await force_theme(theme)
                        await page.evaluate('window.scrollTo(0,0)')
                        await page.screenshot(path=str(OUT/f'default-{width}-{theme}.png'))
                        value=await page.evaluate('''() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,
                          bg:getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(),
                          surface:getComputedStyle(document.documentElement).getPropertyValue('--surface').trim(),
                          text:getComputedStyle(document.documentElement).getPropertyValue('--text').trim(),
                          muted:getComputedStyle(document.documentElement).getPropertyValue('--muted').trim(),
                          accent:getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
                          bodyFont:getComputedStyle(document.querySelector('.unified-card')).fontSize,
                          inputFont:getComputedStyle(document.querySelector('#u-destination')).fontSize,
                          cardCount:document.querySelectorAll('.unified-card').length,
                          minButtonHeight:Math.min(...Array.from(document.querySelectorAll('#tours-view button'))
                            .filter(e=>e.getClientRects().length&&!e.disabled).map(e=>e.getBoundingClientRect().height))})''')
                        value.update(theme=theme,viewport=width)
                        value['contrast'] = {pair: contrast(value[a], value[b]) for pair, a, b in (
                            ('text/surface', 'text', 'surface'), ('muted/surface', 'muted', 'surface'),
                            ('accent/surface', 'accent', 'surface'))}
                        observations.append(value)
                        assert value['scrollWidth'] <= width
                        assert value['minButtonHeight'] >= 44
                        assert min(value['contrast'].values()) >= 4.5
                        assert await page.locator('html').get_attribute('data-ui-theme') == theme
                        if width == 390:
                            cta = await page.locator('.unified-submit').bounding_box()
                            assert cta and cta['y'] + cta['height'] <= 844, cta
                await page.set_viewport_size({'width':390,'height':600})
                await force_theme('light')
                await page.evaluate("() => window.scrollTo(0, window.scrollY + document.querySelector('#u-results').getBoundingClientRect().top - 80)")
                await page.wait_for_timeout(180)
                compact = await page.locator('#u-compact-bar').bounding_box()
                assert compact and compact['height'] <= 56 and compact['y'] >= 0
                await page.screenshot(path=str(OUT/'results-390-light.png'))
                cinema = page.locator('.unified-card').filter(has=page.locator('.offer-title',has_text='شب سینما')).first
                assert 'تاریخ دیگر' in await cinema.inner_text()
                await cinema.locator('.card-open').click()
                picker = page.locator('#tour-detail .detail-picker select')
                assert await picker.locator('option').count() >= 2
                await picker.select_option(index=1)
                await page.locator('#tour-detail .detail-summary').wait_for()
                await page.screenshot(path=str(OUT/'detail-grouped-dates-390-light.png'))
                await page.locator('#tour-close').click()
                await page.set_viewport_size({'width':1280,'height':850})
                await force_theme('light')
                for _ in range(8):
                    if await page.locator('.unified-card .offer-top').filter(has_text='طاهاگشت').count():
                        break
                    if await page.locator('#u-more').is_visible():
                        await page.locator('#u-more').evaluate('(button) => button.click()')
                    await page.wait_for_timeout(350)
                assert await page.locator('.unified-card .offer-top').filter(has_text='طاهاگشت').count()
                await page.screenshot(path=str(OUT/'mixed-agencies-1280-light.png'),full_page=True)
                await page.set_viewport_size({'width':390,'height':600})
                await force_theme('light')
                await page.locator('.unified-card .offer-top').filter(has_text='طاهاگشت').first.evaluate(
                    "(e) => { const previous=e.closest('.unified-card').previousElementSibling; window.scrollTo(0, window.scrollY + (previous||e).getBoundingClientRect().top - 64); }")
                await page.wait_for_timeout(150)
                await page.screenshot(path=str(OUT/'mixed-agencies-390-light.png'))
                for theme in ('light','dark'):
                    await force_theme(theme)
                    await page.locator('#u-advanced-open').click()
                    await page.screenshot(path=str(OUT/f'filters-390-{theme}.png'))
                    await page.locator('[data-close="u-filters"]').click()
                await force_theme('light')
                await page.locator('#u-date-open').click()
                await page.screenshot(path=str(OUT/'calendar-390-light.png'))
                days = page.locator('#u-cal-grid .calendar-day')
                start_iso = await days.nth(4).get_attribute('data-iso')
                end_iso = await days.nth(7).get_attribute('data-iso')
                await days.nth(4).click()
                await days.nth(7).click()
                await page.locator('#u-cal-apply').click()
                assert await page.locator('#u-date-from').input_value() == start_iso
                assert await page.locator('#u-date-to').input_value() == end_iso
                assert '۱۴۰۵' in await page.locator('#u-date-note').inner_text()
                await page.locator('#u-date-open').click()
                await page.locator('#u-cal-clear').click()
                await page.locator('#u-agency-chips button').filter(has_text='طاهاگشت').click()
                await page.locator('#u-kind-chips button').filter(has_text='پکیج').click()
                await page.locator('.unified-card').first.wait_for()
                await page.locator('.unified-card').first.scroll_into_view_if_needed()
                await page.screenshot(path=str(OUT/'tahagasht-filter-390-light.png'))
                await page.locator('.card-open').first.click()
                await page.locator('#tour-dialog').wait_for(state='visible')
                await page.screenshot(path=str(OUT/'detail-offers-390-light.png'))
                await page.locator('#tour-close').click()
                await page.locator('#u-kind-chips button').filter(has_text='پکیج').click()
                await page.locator('#u-agency-chips button').filter(has_text='طاهاگشت').click()
                await page.locator('#u-agency-chips button').filter(has_text='دالاهو').click()
                await page.locator('#u-origin').select_option(index=1)
                await page.locator('#unified-form button[type=submit]').click()
                await page.locator('.match-unknown').first.wait_for(timeout=15000)
                unknown_card=page.locator('.match-unknown').first.locator('xpath=ancestor::article[1]')
                await unknown_card.scroll_into_view_if_needed()
                await page.wait_for_timeout(250)
                await unknown_card.screenshot(path=str(OUT/'unknown-card-390-light.png'))
                for mode in ('empty','warning','stale','network_error'):
                    await page.goto('http://127.0.0.1:8790/?preview=1&demo='+mode+'#tours',wait_until='domcontentloaded')
                    navs += 1
                    await force_theme('light')
                    target='#u-empty' if mode=='empty' else '#u-error' if mode=='network_error' else '#u-warning'
                    await page.locator(target).wait_for(state='visible')
                    if mode=='empty':
                        await page.locator('#u-kind-chips button').filter(has_text='پکیج').click()
                        await page.locator('#u-empty').wait_for(state='visible')
                    await page.locator(target).evaluate("e=>e.scrollIntoView({block:'center'})")
                    await page.screenshot(path=str(OUT/f'{mode}-390-light.png'))
                await page.goto('http://127.0.0.1:8790/?preview=1&demo=catalog_changed#tours',wait_until='domcontentloaded')
                navs += 1
                await force_theme('light')
                await page.locator('.unified-card').first.wait_for()
                if not await page.locator('#u-error').is_visible() and await page.locator('#u-more').is_visible():
                    await page.locator('#u-more').evaluate('(button) => button.click()')
                await page.locator('#u-error').wait_for(state='visible')
                await page.locator('#u-error').evaluate("e=>e.scrollIntoView({block:'center'})")
                await page.screenshot(path=str(OUT/'catalog-changed-390-light.png'))
                print(json.dumps({'observations':observations,'navigations':navs,'elapsed_seconds':round(time.monotonic()-start,3),
                    'cpu_seconds':round(time.process_time()-cpu,3),
                    'vmhwm':next(x.strip() for x in Path('/proc/self/status').read_text().splitlines() if x.startswith('VmHWM')),
                    'preexisting_tab_count':len(existing),
                    'preexisting_tabs_remaining':sum(not p.is_closed() for p in existing),
                    'operator_tabs_preserved':all(not p.is_closed() for p in existing)},ensure_ascii=False))
            finally:
                await page.close()
    finally:
        lane.close()


if __name__ == '__main__':
    asyncio.run(main())
