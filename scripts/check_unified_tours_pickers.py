"""Inspect the worktree's real-data location pickers in one owned Chrome tab."""

import asyncio
import json
import time
from pathlib import Path

from playwright.async_api import async_playwright

from travel_crawlers.core.browser import validate_cdp_url


CDP = validate_cdp_url("http://127.0.0.1:9339")
URL = "http://127.0.0.1:8790/#tours"
OUT = Path("var/health/unified-tours-ui")


async def main():
    OUT.mkdir(parents=True, exist_ok=True, mode=0o700)
    started, cpu = time.monotonic(), time.process_time()
    async with async_playwright() as playwright:
        browser = await playwright.chromium.connect_over_cdp(CDP)
        context = browser.contexts[0]
        existing = set(context.pages)
        page = await context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        try:
            await page.set_viewport_size({"width": 390, "height": 850})
            await page.goto(URL, wait_until="domcontentloaded")
            await page.locator(".unified-card").first.wait_for(timeout=30000)
            destination = page.locator("#u-destination")
            for mode in ("light", "dark"):
                await page.emulate_media(color_scheme=mode)
                await page.locator(f"html[data-ui-theme='{mode}']").wait_for()
                await destination.click()
                await page.locator("#u-place-panel").wait_for(state="visible")
                assert await destination.get_attribute("aria-expanded") == "true"
                assert await page.locator("#u-place-list .place-group-title").all_inner_texts() == ["خارجی", "داخلی"]
                assert await page.locator("#u-place-list [role=option]").count() == 16
                popular_names = await page.locator("#u-place-list [role=option] strong").all_inner_texts()
                assert "استانبول" in popular_names and "Istanbul" not in popular_names, popular_names
                geometry = await page.evaluate("""() => {
                  const panel = document.querySelector('#u-place-panel');
                  const list = document.querySelector('#u-place-list');
                  const control = document.querySelector('#u-destination-field .picker-control');
                  const input = document.querySelector('#u-destination');
                  const toggle = document.querySelector('#u-destination-toggle');
                  return {panelHeight:panel.getBoundingClientRect().height,
                    listOverflow:getComputedStyle(list).overflowY,
                    listScrollHeight:list.scrollHeight,listHeight:list.clientHeight,
                    groupOverflows:[...list.querySelectorAll('.place-group')].map(x=>getComputedStyle(x).overflowY),
                    sticky:[...list.querySelectorAll('.place-group-title')].map(x=>getComputedStyle(x).position),
                    controlOutline:getComputedStyle(control).outlineWidth,
                    inputOutline:getComputedStyle(input).outlineWidth,
                    toggleOutlineStyle:getComputedStyle(toggle).outlineStyle,
                    toggleLabel:toggle.getAttribute('aria-label')};
                }""")
                assert geometry["panelHeight"] <= min(850 * .6, 420) + 1, geometry
                assert geometry["listOverflow"] == "auto" and geometry["listScrollHeight"] > geometry["listHeight"], geometry
                assert geometry["groupOverflows"] == ["visible", "visible"] and geometry["sticky"] == ["sticky", "sticky"], geometry
                assert geometry["controlOutline"] == "2px" and geometry["inputOutline"] == "0px" and geometry["toggleOutlineStyle"] == "none", geometry
                assert geometry["toggleLabel"], geometry
                assert await page.evaluate("""() => {
                  const list=document.querySelector('#u-place-list');
                  const edge=list.getBoundingClientRect().bottom;
                  return [...list.querySelectorAll('.place-option')].every(row => {
                    const rect=row.getBoundingClientRect();
                    return rect.top >= edge - 1 || rect.bottom <= edge + 1;
                  });
                }"""), "A suggestion row is clipped at the resting panel edge"
                heights = await page.locator("#u-place-list [role=option]").evaluate_all(
                    "nodes => nodes.map(node => node.getBoundingClientRect().height)"
                )
                assert min(heights) >= 44, heights
                assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                await page.screenshot(path=str(OUT / f"destination-open-390-{mode}.png"))
                await page.set_viewport_size({"width": 390, "height": 600})
                await page.wait_for_timeout(50)
                assert await page.evaluate("""() => {
                  const panel=document.querySelector('#u-place-panel');
                  const list=document.querySelector('#u-place-list');
                  const edge=list.getBoundingClientRect().bottom;
                  return panel.getBoundingClientRect().height <= 361 &&
                    [...list.querySelectorAll('.place-option')].every(row => {
                      const rect=row.getBoundingClientRect();
                      return rect.top >= edge - 1 || rect.bottom <= edge + 1;
                    });
                }"""), "A row is clipped at a shorter viewport height"
                await page.set_viewport_size({"width": 390, "height": 850})
                await page.wait_for_timeout(50)
                await page.locator("#u-place-list").evaluate("list => {list.scrollTop=list.scrollHeight;}")
                assert await page.evaluate("""() => {
                  const list=document.querySelector('#u-place-list').getBoundingClientRect();
                  const title=document.querySelectorAll('#u-place-list .place-group-title')[1].getBoundingClientRect();
                  return title.top >= list.top - 1 && title.bottom <= list.bottom;
                }"""), "The domestic heading is not visible after scrolling the single list"
                await destination.press("Escape")
                assert await page.locator("#u-place-panel").is_hidden()
                assert await destination.get_attribute("aria-expanded") == "false"

            await page.emulate_media(color_scheme="light")
            await page.locator("html[data-ui-theme='light']").wait_for()
            await destination.fill("استانبول")
            await page.locator("#u-place-list [role=option]").first.wait_for()
            await page.locator("#u-place-list [role=option]").first.get_by_text("ترکیه", exact=False).wait_for()
            assert "Istanbul" not in await page.locator("#u-place-list [role=option]").first.inner_text()
            await page.screenshot(path=str(OUT / "destination-typing-390-light.png"))
            await destination.press("ArrowDown")
            assert await destination.get_attribute("aria-activedescendant") == "u-destination-option-0"
            await destination.press("Enter")
            assert await page.locator("#u-destination-chip").is_visible()
            assert await page.locator("#u-destination-chip-name").inner_text() == "استانبول"
            assert await page.evaluate("UnifiedToursCore.fromHash(location.hash).destination_ids") == ["place:ist"]
            await page.reload(wait_until="domcontentloaded")
            await page.locator(".unified-card").first.wait_for(timeout=30000)
            assert await page.locator("#u-destination-chip-name").inner_text() == "استانبول"
            destination = page.locator("#u-destination")
            await page.locator("#u-destination-clear").click()
            assert await page.evaluate("UnifiedToursCore.fromHash(location.hash).destination_ids") == []
            await destination.fill("نامی‌که‌وجود‌ندارد")
            await page.locator("#u-place-list .place-empty").get_by_text("نتیجه‌ای پیدا نشد", exact=False).wait_for()
            await page.locator("#u-place-more").click()
            await page.locator("#u-places").wait_for(state="visible")
            assert await page.locator("#u-places-list .place-option").count() > 400
            assert await page.locator("#u-places-list .place-option:disabled").count() > 0
            await page.locator("#u-places-search").fill("مشهد")
            assert await page.locator("#u-places-list .place-option").count() >= 1
            await page.locator("#u-places-done").click()
            await destination.click()
            await page.locator(".unified-heading h1").click()
            assert await page.locator("#u-place-panel").is_hidden()

            origin = page.locator("#u-origin")
            await origin.click()
            assert await page.locator("#u-origin-panel").is_visible()
            assert await page.evaluate("""() => {
              const control=document.querySelector('#u-origin-field .picker-control');
              const input=document.querySelector('#u-origin');
              const toggle=document.querySelector('#u-origin-toggle');
              const list=document.querySelector('#u-origin-list');
              return getComputedStyle(control).outlineWidth==='2px' &&
                getComputedStyle(input).outlineStyle==='none' &&
                getComputedStyle(toggle).backgroundColor==='rgba(0, 0, 0, 0)' &&
                !!toggle.getAttribute('aria-label') && getComputedStyle(list).overflowY==='auto';
            }"""), "The origin picker differs from the destination field treatment"
            assert await page.locator("#u-origin-list [role=option]").first.get_by_text("تهران").count()
            await origin.press("ArrowDown")
            await origin.press("Enter")
            assert await page.locator("#u-origin-chip-name").inner_text() == "تهران"
            assert await page.evaluate("UnifiedToursCore.fromHash(location.hash).origin_city_id") == "place:thr"
            await page.locator("#u-origin-clear").click()
            await page.locator("#u-origin-more").click()
            await page.locator("#u-places-search").fill("تبریز")
            assert await page.locator("#u-places-list .place-option").count() >= 1
            await page.locator("#u-places-done").click()
            app_errors = [error for error in errors if error != "Could not establish connection. Receiving end does not exist."]
            assert not app_errors, app_errors
            print(json.dumps({
                "screenshots": ["destination-open-390-light.png", "destination-open-390-dark.png", "destination-typing-390-light.png"],
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "cpu_seconds": round(time.process_time() - cpu, 3),
                "vmhwm": next(line.strip() for line in Path("/proc/self/status").read_text().splitlines() if line.startswith("VmHWM")),
                "preexisting_tab_count": len(existing),
                "operator_tabs_preserved": all(not tab.is_closed() for tab in existing),
                "operator_extension_errors": len(errors) - len(app_errors),
            }, ensure_ascii=False))
        finally:
            await page.close()


if __name__ == "__main__":
    asyncio.run(main())
