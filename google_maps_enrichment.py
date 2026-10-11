"""Public UI enrichment with checkpoints after each collection snapshot.

No internal RPC replay, account-state export, or image downloads. DOM text is
retained alongside structured facts when a public value has no stable schema.
"""

from __future__ import annotations

import json
import re
import time
from urllib.parse import parse_qs, urlsplit

from google_maps_fields import (
    image_key,
    merge_photos,
    merge_review,
    normalize_review_cards,
    public_url,
)

PARSER_VERSION = 3
READINESS_VERSION = 1
RESOURCE_KINDS = ("about", "menu", "photos", "reviews")


def expanded_policy(previous, current):
    if not previous or previous.get("parser") != current["parser"]:
        return True
    if current.get("pages", 0) > previous.get("pages", 0):
        return True
    old, new = previous.get("limit", 0), current.get("limit", 0)
    return bool(old and (new == 0 or new > old))


def clean_link(url):
    url = public_url(url)
    if not url:
        return None
    parts = urlsplit(url)
    if parts.hostname in ("www.google.com", "google.com") and parts.path == "/url":
        return clean_link(
            (
                parse_qs(parts.query).get("q")
                or parse_qs(parts.query).get("url")
                or [None]
            )[0]
        )
    # Public links to the business only; Google navigation/account links are
    # represented by the canonical place map_url instead.
    return (
        url
        if parts.hostname not in ("accounts.google.com", "www.google.com", "google.com")
        else None
    )


async def overview_fields(page):
    rows = await page.locator("button[data-item-id],a[data-item-id]").evaluate_all("""xs=>xs.map(x=>({
        id:x.getAttribute('data-item-id'),label:x.getAttribute('aria-label'),
        text:x.innerText,href:x.getAttribute('href')}))""")
    fields, links = {}, []
    labels = []
    for row in rows:
        identity = row["id"] or ""
        if identity == "oloc":
            fields["plus_code_label"] = row["label"] or row["text"]
            match = re.search(
                r"[23456789CFGHJMPQRVWX]{2,8}\+[23456789CFGHJMPQRVWX]{2,3}",
                fields["plus_code_label"] or "",
            )
            fields["plus_code"] = match.group(0) if match else None
        if identity in ("address", "oloc", "authority", "menu") or identity.startswith(
            "phone:"
        ):
            labels.append({"kind": identity, "label": row["label"] or row["text"]})
        if any(
            term in identity
            for term in ("authority", "menu", "reservation", "order", "booking")
        ):
            url = clean_link(row.get("href"))
            if url:
                links.append(
                    {"kind": identity, "label": row["label"] or row["text"], "url": url}
                )
    fields["public_contact_labels"] = labels
    fields["business_links"] = links
    return fields


def collection(kind, count, reason, pages, *, expected=None):
    complete = reason in ("expected_total", "no_reviews")
    return {
        "collections": {
            kind: {
                "status": "pending"
                if reason in ("action_budget", "collecting")
                else "complete"
                if complete
                else "unavailable"
                if reason == "tab_missing"
                else "collected"
                if kind in ("about", "menu")
                else "limited",
                "complete": complete,
                "stop_reason": reason,
                "count": count,
                "expected_total": expected,
                "snapshots": pages,
                "observed_at": time.time(),
                "parser_version": PARSER_VERSION,
                "readiness_version": READINESS_VERSION,
                "retryable": reason in ("no_rendered_items", "scroll_target_missing"),
            }
        }
    }


async def review_snapshot(page):
    cards = await page.locator("div[data-review-id]").evaluate_all(r"""xs=>xs.map(x=>{
        const txt=s=>x.querySelector(s)?.innerText || null;
        const profile=x.querySelector('button[data-href*="/maps/contrib/"],a[href*="/maps/contrib/"]');
        const label=x.querySelector('.kvMYJc[aria-label]')?.getAttribute('aria-label') || null;
        const rating=label?.match(/[0-5٠-٥۰-۵](?:[.,][0-9٠-٩۰-۹])?/);
        const number=rating ? Number(rating[0].replace(/[٠-٩۰-۹]/g,c=>String(c.charCodeAt(0)-(c<='٩'?1632:1776))).replace(',','.')) : null;
        const buttons=[...x.querySelectorAll('button')];
        const owner=x.querySelector('.CDe7pd');
        return {review_id:x.getAttribute('data-review-id'),
            author_name:txt('.d4r55') || txt('.al6Kxe')?.split('\n')[0] || null,
            author_profile_url:profile?.getAttribute('data-href') || profile?.getAttribute('href') || null,
            author_avatar_url:x.querySelector('img.NBa7we,.WEBjve img,.al6Kxe img')?.src || null,
            author_statistics_label:txt('.RfnDt'), rating:number,rating_label:label,
            text:txt('.wiI7pd'), translation_label:x.innerText.split('\n').find(line=>/Translated by Google|ترجمه.*Google/.test(line)) || null, relative_date:txt('.rsqaWe'),
            language:x.querySelector('.wiI7pd[lang],.wiI7pd [lang]')?.getAttribute('lang') || null,
            date_label:x.querySelector('.rsqaWe')?.getAttribute('title') || txt('.rsqaWe'),
            published_at:x.querySelector('time[datetime]')?.getAttribute('datetime') || null,
            text_truncated:buttons.some(b=>/^(More|بیشتر)$/.test(b.innerText.trim())),
            like_label:buttons.find(b=>/like|پسند/i.test(b.getAttribute('aria-label')||''))?.getAttribute('aria-label') || null,
            owner_response:owner ? {rendered_text:owner.innerText} : null,
            photo_urls:[...x.querySelectorAll('button[style*="googleusercontent"],img[src*="googleusercontent"]')]
                .filter(i=>!i.closest('.al6Kxe,.WEBjve,.NBa7we')).map(i=>i.src || i.style.backgroundImage.match(/url\(["']?([^"')]+)/)?.[1]).filter(Boolean),
            rendered_text:x.innerText.slice(0,50000)};
    })""")
    reviews = normalize_review_cards(cards)
    for review in reviews:
        review["review_parser_version"] = PARSER_VERSION
        link = review.get("author_profile_url")
        review["author_profile_url"] = (
            link.split("?")[0]
            if isinstance(link, str)
            and re.fullmatch(
                r"https://www.google.com/maps/contrib/\d+(?:[/?].*)?", link
            )
            else None
        )
        review["author_avatar_url"] = public_url(review.get("author_avatar_url"))
        review["photo_urls"] = [u for u in review["photo_urls"] if public_url(u)]
        if not review.get("translation_label"):
            review["original_text"] = review.get("text")
            review["original_language"] = review.get("language")
        else:
            review["translated_text"] = review.get("text")
            review["translated_language"] = review.get("language")
        review["detailed_ratings"] = {
            label.lower(): float(rating)
            for label, rating in re.findall(
                r"(Food|Service|Atmosphere):\s*([0-5](?:\.\d)?)",
                review["rendered_text"],
            )
        }
        statistics = review.get("author_statistics_label") or ""
        review["author_is_local_guide"] = (
            bool(re.search(r"Local Guide|راهنمای محلی", statistics))
            if statistics
            else None
        )
    return reviews


async def scroll_collection(reader, locator, budget, *, step=False, target=None):
    async def scroll():
        await locator.last.evaluate(
            """(x,options)=>{
            let p=x.parentElement;
            while(p && (p.scrollHeight<=p.clientHeight+20 || !/(auto|scroll)/.test(getComputedStyle(p).overflowY))) p=p.parentElement;
            if(p) {p.scrollTop=options.target!==null ? options.target : options.step ? p.scrollTop+Math.max(200,p.clientHeight*.85) : p.scrollHeight; p.dispatchEvent(new Event('scroll'));}
        }""",
            {"step": step, "target": target},
        )
        await reader.page.wait_for_timeout(1800)

    await reader.act(scroll, budget)


async def scroll_position(locator):
    if not await locator.count():
        return 0
    return await locator.last.evaluate("""x=>{
        let p=x.parentElement;
        while(p && (p.scrollHeight<=p.clientHeight+20 || !/(auto|scroll)/.test(getComputedStyle(p).overflowY))) p=p.parentElement;
        return p?.scrollTop || 0;
    }""")


async def ready_collection(reader, kind, budget, *, attempts=3):
    """Initialize a lazy public list even when its first card does not exist."""
    page = reader.page
    snapshot = review_snapshot if kind == "reviews" else photo_snapshot
    batch = await snapshot(page)
    if kind == "photos" and reader.photos:
        return list(reader.photos.values()), False
    if batch:
        return batch, False
    await page.wait_for_timeout(1200)
    batch = await snapshot(page)
    for _ in range(attempts):
        if batch:
            break
        if not budget.remaining:
            return batch, True

        async def reveal():
            # Gallery dialogs and the public main panel only. Do not touch the
            # map, operator controls or unrelated page-wide scrollers.
            root = (
                page.locator('[role="dialog"]').last
                if kind == "photos" and await page.locator('[role="dialog"]').count()
                else page.locator('[role="main"]').first
            )
            if await root.count():
                await root.evaluate("""x=>{
                    const p=[x,...x.querySelectorAll('*')].find(y=>
                        y.clientHeight>100 && y.scrollHeight>y.clientHeight+20 &&
                        /(auto|scroll)/.test(getComputedStyle(y).overflowY));
                    if(p) {p.scrollTop+=Math.max(200,p.clientHeight*.85);
                        p.dispatchEvent(new Event('scroll'));}
                }""")
            await page.wait_for_timeout(1800)

        await reader.act(reveal, budget)
        batch = await snapshot(page)
        if kind == "photos" and reader.photos:
            return list(reader.photos.values()), False
    return batch, not batch and not budget.remaining


async def collect_resource(reader, kind, location, budget, *, pages, limit, save):
    # The caller's save callback commits each snapshot before another UI action.
    # A validated active place can serve several tabs without another details
    # navigation. Fake/read-only readers can retain the original interface.
    reused = False
    if hasattr(reader, "resource_details"):
        row, reused = await reader.resource_details(location, budget)
    else:
        row = await reader.details(location, budget)
    if not reused:
        save(row)
    reader.phase = kind
    reader.resource_target = location
    reader.photos = {}
    page = reader.page
    tab_names = {
        "about": r"^About|درباره",
        "menu": r"^Menu|منو",
        "reviews": r"^Reviews(?: for |$)|نظرات|مرور",
    }
    selector = (
        page.get_by_role(
            "button", name=re.compile(r"^See photos|مشاهده.*عکس|عکس.*مشاهده")
        )
        if kind == "photos"
        else page.get_by_role("tab", name=re.compile(tab_names[kind]))
    )
    if not await selector.count():
        patch = collection(
            kind,
            0,
            "no_reviews"
            if kind == "reviews" and row.get("rating_vote_count") == 0
            else "tab_missing",
            0,
        )
        save(patch)
        return patch
    if not budget.remaining:
        patch = collection(kind, 0, "action_budget", 0)
        save(patch)
        return patch

    async def open_tab():
        await selector.first.click()
        await page.wait_for_timeout(1500)

    await reader.act(open_tab, budget)
    if kind in ("about", "menu"):
        main = page.locator('[role="main"]').first
        text = (await main.inner_text())[:100000] if await main.count() else None
        patch = {
            kind + "_text": text,
            **collection(kind, 1 if text else 0, "visible_panel", 1),
        }
        patch.update(await overview_fields(page))
        # Keep Overview separately; this panel has its own public text snapshot.
        save(patch)
        return patch

    prior = location.get("reviews" if kind == "reviews" else "photos", [])
    items = {
        (p["review_id"] if kind == "reviews" else image_key(p["url"])): p
        for p in prior
        if isinstance(p, dict) and p.get("review_id" if kind == "reviews" else "url")
    }
    field = "reviews" if kind == "reviews" else "photos"
    expected = row.get("rating_vote_count") if kind == "reviews" else None
    previous_collection = location.get("collections", {}).get(kind, {})
    frontier = (
        previous_collection.get("scroll_top", 0)
        if previous_collection.get("parser_version") == PARSER_VERSION
        else 0
    )
    if kind == "reviews" and any(
        r.get("review_parser_version") != PARSER_VERSION
        or r.get("text_truncated")
        or r.get("translation_label")
        and not r.get("original_text")
        for r in prior
    ):
        frontier = 0
    reason, stalled, previous_count, previous_position, snapshots = (
        "page_limit",
        0,
        0,
        None,
        0,
    )
    for number in range(pages):
        readiness_cutoff = False
        if number == 0:
            _, readiness_cutoff = await ready_collection(reader, kind, budget)
        if kind == "reviews":
            initial = await review_snapshot(page)
            for review in initial:
                if not budget.remaining:
                    break
                identity = review["review_id"]
                container = page.locator(
                    "div[data-review-id="
                    + json.dumps(identity, ensure_ascii=False)
                    + "]"
                ).first
                button = (
                    container.locator("button")
                    .filter(has_text=re.compile(r"^(More|بیشتر)$"))
                    .first
                )
                cached = items.get(identity, {})
                if (
                    cached.get("review_parser_version") == PARSER_VERSION
                    and cached.get("text_truncated") is False
                ):
                    continue
                if await button.count() and await button.is_visible():

                    async def expand(button=button):
                        await button.click(timeout=3000)
                        await page.wait_for_timeout(100)

                    await reader.act(expand, budget)
            batch = await review_snapshot(page)
            current = {r["review_id"]: r for r in batch}
            for identity, item in current.items():
                if not budget.remaining:
                    break
                container = page.locator(
                    "div[data-review-id="
                    + json.dumps(identity, ensure_ascii=False)
                    + "]"
                ).first
                button = (
                    container.locator("button")
                    .filter(
                        has_text=re.compile(r"See original|مشاهده.*اصلی|نمایش.*اصلی")
                    )
                    .first
                )
                cached = items.get(identity, {})
                if (
                    cached.get("original_text")
                    and not cached.get("original_text_truncated")
                    or not await button.count()
                    or not await button.is_visible()
                ):
                    continue
                label = await button.inner_text()

                async def original(button=button):
                    await button.click(timeout=3000)
                    await page.wait_for_timeout(100)

                await reader.act(original, budget)
                more_original = container.locator("button").filter(
                    has_text=re.compile(r"^(More|بیشتر)$")
                )
                if await more_original.count() and budget.remaining:

                    async def expand_original(button=more_original.first):
                        await button.click(timeout=3000)

                    await reader.act(expand_original, budget)
                text = container.locator(".wiI7pd").first
                if await text.count():
                    item["original_text"] = await text.inner_text()
                    item["original_language"] = await text.get_attribute("lang")
                    item["original_language_label"] = label
                    item["original_rendered_text"] = (await container.inner_text())[
                        :50000
                    ]
                    item["original_text_truncated"] = (
                        await more_original.first.is_visible()
                        if await more_original.count()
                        else False
                    )
                    save({"reviews": [merge_review(items.get(identity, {}), item)]})
            for item in batch:
                items[item["review_id"]] = merge_review(
                    items.get(item["review_id"], {}), item
                )
            scroll_target = page.locator("div[data-review-id]")
        else:
            batch = await photo_snapshot(page)
            # Gallery thumbnails can lack photo IDs; URL identity de-duplicates
            # resized images from the detail payload and subsequent UI snapshots.
            for item in batch:
                key = image_key(item["url"])
                items[key] = {
                    **items.get(key, {}),
                    **{k: v for k, v in item.items() if v is not None},
                }
            for key, photo in reader.photos.items():
                items[key] = {
                    **items.get(key, {}),
                    **{k: v for k, v in photo.items() if v is not None},
                }
            items = {
                (p.get("photo_id") or image_key(p["url"])): p
                for p in merge_photos(list(items.values()))
            }
            scroll_target = page.locator("[data-photo-index]")
        snapshots = number + 1
        position = await scroll_position(scroll_target)
        stalled = (
            stalled + 1
            if len(items) == previous_count and position == previous_position
            else 0
        )
        previous_count = len(items)
        previous_position = position
        if readiness_cutoff or (
            kind == "reviews"
            and any(
                r.get("text_truncated")
                or r.get("translation_label")
                and not r.get("original_text")
                for r in items.values()
            )
            and not budget.remaining
        ):
            reason = "action_budget"
        elif (
            expected is not None
            and len(items) >= expected
            and all(
                r.get("review_parser_version") == PARSER_VERSION
                and not r.get("text_truncated")
                and not r.get("original_text_truncated")
                and (not r.get("translation_label") or r.get("original_text"))
                for r in items.values()
            )
        ):
            reason = "expected_total"
        elif limit and len(items) >= limit:
            reason = "item_limit"
        elif not batch and not (kind == "photos" and reader.photos):
            reason = "no_rendered_items"
        elif stalled >= 3:
            reason = "stalled_list"
        elif not budget.remaining:
            reason = "action_budget"
        elif number + 1 >= pages:
            reason = "page_limit"
        else:
            reason = "collecting"
        values = list(items.values())[: limit or None]
        patch = {
            field: values,
            **collection(kind, len(values), reason, snapshots, expected=expected),
        }
        patch["collections"][kind]["scroll_top"] = max(frontier, position)
        if kind == "reviews":
            truncated = any(r.get("text_truncated") for r in values)
            info = patch["collections"][kind]
            info.update(
                id_coverage_complete=expected is not None and len(values) >= expected,
                text_complete=not truncated and bool(values or expected == 0),
                text_completeness_scope="collected_reviews_only",
                original_texts_collected=sum(
                    bool(r.get("original_text")) for r in values
                ),
                translated_texts_collected=sum(
                    bool(r.get("translated_text")) for r in values
                ),
            )
            if reason == "expected_total" and truncated:
                info.update(
                    complete=False, status="limited", stop_reason="unexpanded_comments"
                )
            patch.update(
                reviews_collected=len(values),
                review_collection_complete=reason == "expected_total" and not truncated,
            )
        else:
            patch["image_urls"] = [p["url"] for p in values]
        save(patch)
        if reason != "collecting":
            return patch
        if not await scroll_target.count():
            patch.update(
                collection(
                    kind,
                    len(values),
                    "scroll_target_missing",
                    snapshots,
                    expected=expected,
                )
            )
            save(patch)
            return patch
        await scroll_collection(
            reader,
            scroll_target,
            budget,
            # A validated gallery RPC supplies every photo in its loaded batch.
            # Without it, advance overlapping viewports to avoid skipping lazy
            # thumbnails whose URLs only appear near the viewport.
            step=kind == "photos" and not reader.photos,
            target=frontier if position < frontier - 5 else None,
        )
    return patch


async def photo_snapshot(page):
    # Only gallery media/backgrounds. Global images include the signed-in
    # operator avatar and map tiles, which must never enter place data.
    cards = await page.locator(
        '[data-photo-index] [style*="googleusercontent"]'
    ).evaluate_all(r"""xs=>xs.filter(x=>
        x.offsetParent!==null).map(x=>({
            url:x.style.backgroundImage.match(/url\(["']?([^"')]+)/)?.[1] || null,
            label:x.getAttribute('aria-label') || x.parentElement?.getAttribute('aria-label') || null,
            media_type:/video|ویدیو/i.test(x.closest('[data-photo-index]')?.getAttribute('aria-label')||'') ? 'video' : 'image',
            duration_label:x.closest('[data-photo-index]')?.innerText?.trim() || null
        })).filter(x=>x.url)""")
    return [
        c
        for c in cards
        if public_url(c["url"])
        and urlsplit(c["url"]).hostname.endswith(".googleusercontent.com")
    ]
