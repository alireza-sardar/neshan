"""Bounded real-data Alibaba checks in an owned parked operator-Chrome context."""
import argparse
import asyncio
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote,urlsplit

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path.home()/'.claude/tools'))
from playwright.async_api import async_playwright
from cdp_small_window import small_page
from neshan_transport import BrowserLane
from travel_crawlers.core.browser import validate_cdp_url

CDP=validate_cdp_url('http://127.0.0.1:9339')


async def run(url,out):
    parsed=urlsplit(url)
    if parsed.scheme!='http' or parsed.hostname not in {'localhost','127.0.0.1'} or parsed.port is None:
        raise ValueError('Use a separate loopback preview')
    out.mkdir(parents=True,exist_ok=True,mode=0o700)
    started,cpu=time.monotonic(),time.process_time()
    lane=BrowserLane(Path.home()/'.local/state/neshan-cdp',CDP)
    shots=[];statuses=[];observations=[]
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.connect_over_cdp(CDP)
            existing=[page for context in browser.contexts for page in context.pages]
            context,page=await small_page(browser,viewport={'width':390,'height':844})
            try:
                page.set_default_timeout(20000)
                def response_seen(response):
                    path=urlsplit(response.url).path
                    if path.startswith('/api/tours/'):statuses.append({'path':path,'status':response.status})
                page.on('response',response_seen)

                async def visit(state,theme):
                    await page.emulate_media(color_scheme=theme)
                    await page.goto('about:blank')
                    await page.goto(url+'/#tours?state='+quote(json.dumps(state)),wait_until='domcontentloaded',timeout=30000)
                    await page.locator('.unified-card').first.wait_for(timeout=30000)
                    await page.evaluate('mode => document.documentElement.dataset.uiTheme=mode',theme)
                    assert await page.locator('html').get_attribute('data-ui-theme')==theme
                    visible_text=await page.locator('body').inner_text()
                    assert not re.search(r'[۰-۹٠-٩]\s*·|·\s*[۰-۹٠-٩]',visible_text), 'ambiguous middle-dot beside a Persian digit'
                    assert not re.search(r'—\s*—',visible_text), 'duplicate em-dash separator'
                    for title in await page.locator('.unified-card .offer-title').all_text_contents():
                        assert not re.search(r'—\s*—',title), title
                        assert not re.search(r'[۰-۹٠-٩]\s*·|·\s*[۰-۹٠-٩]',title), title
                    await assert_document_width()

                async def shot(name,locator=None):
                    await assert_document_width()
                    if locator is not None:
                        await locator.scroll_into_view_if_needed()
                    target=out/(name+'.png')
                    await page.screenshot(path=str(target))
                    shots.append(target.name)

                async def assert_document_width():
                    widths=await page.evaluate("""() => ({
                      inner:innerWidth,rootScroll:document.documentElement.scrollWidth,
                      rootClient:document.documentElement.clientWidth,
                      bodyScroll:document.body.scrollWidth,bodyClient:document.body.clientWidth})""")
                    assert widths['rootScroll']==widths['rootClient'],widths
                    assert widths['bodyScroll']<=widths['bodyClient'],widths
                    return widths

                async def assert_dialog_scroll_owner():
                    owners=await page.evaluate("""() => [...document.querySelectorAll('#tour-dialog, #tour-dialog *')]
                      .filter(node => { const style=getComputedStyle(node); return node.scrollHeight>node.clientHeight+1 &&
                        ['auto','scroll'].includes(style.overflowY); })
                      .map(node => node.id || node.className || node.tagName)""")
                    assert owners==['tour-dialog'],owners

                for theme in ('light','dark'):
                    await visit({'agency_ids':['alibaba']},theme)
                    count=await page.locator('#u-count').inner_text()
                    assert 'پیشنهاد از ۱ آژانس' in count,count
                    assert await page.locator('#u-agency-chips').get_by_role('button',name='علی‌بابا').count()==1
                    await shot('alibaba-default-390-'+theme)

                    await visit({'agency_ids':['alibaba'],'origin_city_id':'place:ifn','destination_ids':['place:kih'],'match_mode':'strict'},theme)
                    package=page.locator('.unified-card').filter(has_text='۳ شب').first
                    package_text=await package.inner_text()
                    assert ('علی‌بابا' in package_text and 'کیش' in package_text and
                        re.search(r'[۱-۹][۰-۹]*\s+تاریخ',package_text) and
                        re.search(r'[۱-۹][۰-۹]*\s+هتل',package_text) and
                        'گزینه مطابق فیلتر شما' not in package_text and '۰ ستاره' not in package_text),package_text
                    hotel_count=int(''.join('0123456789'['۰۱۲۳۴۵۶۷۸۹'.index(c)] if c in '۰۱۲۳۴۵۶۷۸۹' else c for c in re.search(r'([۱-۹][۰-۹]*)\s+هتل',package_text).group(1)))
                    assert hotel_count>=70,hotel_count
                    await shot('isfahan-kish-card-390-'+theme,package)
                    await package.locator('.card-open').click()
                    await page.locator('#tour-detail .detail-summary').wait_for()
                    package_title=await page.locator('#tour-detail-title').inner_text()
                    package_detail=await page.locator('#tour-detail').inner_text()
                    assert '(ترکیه)' not in package_title,package_title
                    assert 'personPrice' not in package_detail,package_detail
                    assert 'قیمت لحظه‌ای هر نفر (جستجوی ۲ بزرگسال) — قابل تغییر' in package_detail,package_detail
                    assert 'قیمت قطعی هر نفر' not in package_detail,package_detail
                    await page.locator('#tour-detail .option-browser').wait_for()
                    await page.locator('#tour-detail .option-date').first.wait_for(timeout=30000)
                    await page.locator('#tour-detail .option-hotel').first.wait_for(timeout=30000)
                    await assert_dialog_scroll_owner()
                    layout=await page.evaluate("""() => { const d=document.querySelector('#tour-dialog'); return {
                      viewport:innerWidth, pageWidth:document.documentElement.scrollWidth,
                      dialogWidth:d.getBoundingClientRect().width, dialogScrollWidth:d.scrollWidth,
                      locked:document.documentElement.classList.contains('tour-dialog-open') && getComputedStyle(document.body).overflow==='hidden'} }""")
                    assert layout['pageWidth']<=layout['viewport'] and layout['dialogWidth']<=layout['viewport'] and layout['dialogScrollWidth']<=layout['dialogWidth']+1,layout
                    assert layout['locked'],layout
                    hotel_text=' '.join(await page.locator('#tour-detail .option-hotel').all_text_contents())
                    assert '، RO' not in hotel_text and ' ۰ ستاره' not in hotel_text,hotel_text
                    transport=page.locator('#tour-detail .detail-section').filter(has_text='رفت و برگشت')
                    if await transport.count():
                        assert (await transport.inner_text()).strip()!='رفت و برگشت'
                    assert 'قیمت فقط برای جستجوی ۲ بزرگسال اعلام شده' in await page.locator('#tour-detail .party-calculator').inner_text()
                    assert await page.locator('#tour-detail .cached-confirmation').count()==1
                    assert await page.locator('#tour-detail a',has_text='مشاهده و رزرو در سایت آژانس').count()>=1
                    date_options=await page.locator('#tour-detail .option-date').count()
                    hotel_options=await page.locator('#tour-detail .option-hotel').count()
                    assert date_options>=2 and 1<=hotel_options<=20,(date_options,hotel_options)
                    assert await page.locator('#tour-detail .option-more').is_visible()
                    await shot('option-date-strip-390-'+theme)
                    await shot('option-hotel-list-390-'+theme)
                    next_date=page.locator('#tour-detail .option-date').nth(1)
                    next_date_text=await next_date.inner_text()
                    await next_date.click()
                    await page.wait_for_function("text => [...document.querySelectorAll('#tour-detail .option-date')].some(x => x.getAttribute('aria-selected') === 'true' && x.textContent === text)",arg=next_date_text)
                    assert 1<=await page.locator('#tour-detail .option-hotel').count()<=20
                    await shot('option-date-changed-390-'+theme)
                    await page.locator('#tour-detail .option-direction').click()
                    await page.locator('#tour-detail .option-skeleton').wait_for(state='hidden',timeout=30000)
                    assert await page.locator('#tour-detail .option-direction').get_attribute('aria-pressed')=='true'
                    await shot('option-hotel-first-390-'+theme)
                    await page.locator('#tour-detail .option-hotel').first.click()
                    await page.locator('#tour-detail .option-date').first.wait_for(timeout=30000)
                    await page.locator('#tour-detail .option-date').first.click()
                    await page.locator('#tour-detail .option-sticky').wait_for()
                    await page.locator('#tour-detail .option-skeleton').wait_for(state='hidden',timeout=30000)
                    await page.locator('#tour-detail .option-sticky').scroll_into_view_if_needed()
                    await shot('option-offer-summary-390-'+theme)
                    await page.locator('#tour-close').click()

                    await visit({'agency_ids':['alibaba'],'query':'روسیه'},theme)
                    group=page.locator('.unified-card').first
                    group_text=await group.inner_text()
                    assert 'روسیه' in group_text,group_text
                    await shot('group-card-390-'+theme,group)
                    await group.locator('.card-open').click()
                    await page.locator('#tour-detail .detail-summary').wait_for()
                    detail_text=await page.locator('#tour-detail').inner_text()
                    assert 'مورمانسک' in detail_text and 'دلار' in detail_text
                    assert 'قیمت قطعی هر نفر' not in detail_text,detail_text
                    await page.locator('#tour-detail .option-browser').wait_for()
                    await page.locator('#tour-detail .option-hotel').first.wait_for(timeout=30000)
                    options=await page.locator('#tour-detail .option-hotel').all_text_contents()
                    assert len(options)>=1,options
                    mixed=[item for item in options if 'تومان' in item and 'دلار' in item]
                    assert mixed and all(item.index('تومان')<item.index('دلار') for item in mixed),mixed
                    summary=(await page.locator('#tour-detail .summary-price').inner_text()).strip()
                    assert not summary.endswith('·'),summary
                    await shot('group-detail-390-'+theme)
                    await page.locator('#tour-close').click()

                    await visit({'agency_ids':['alibaba'],'query':'ویتنام'},theme)
                    vietnam=page.locator('.unified-card').filter(has_text='ویتنام').first
                    await vietnam.locator('.card-open').click()
                    await page.locator('#tour-detail .option-browser').wait_for()
                    target_date=page.locator('#tour-detail .option-date').filter(has_text='۳ آبان').first
                    if await target_date.count():await target_date.click()
                    calculator=page.locator('#tour-detail .party-calculator')
                    await calculator.wait_for(timeout=30000)
                    await calculator.get_by_text('بزرگسال در اتاق دوتخته',exact=True).wait_for()
                    api_before=len(statuses)
                    for label in ('بزرگسال در اتاق دوتخته','بزرگسال در اتاق سینگل',
                            'کودک با تخت (۶ تا ۱۲ سال)','کودک بدون تخت (۲ تا ۶ سال)','نوزاد'):
                        row=calculator.locator('.party-row').filter(has_text=label).first
                        await row.locator('.party-plus').click()
                    total=await calculator.locator('.party-total').inner_text()
                    assert '۶۴۵٬۰۰۰٬۰۰۰ تومان' in total,total
                    assert '۷٬۸۴۰ دلار' in total,total
                    assert len(statuses)==api_before,'party steppers made an API request'
                    await calculator.locator('summary').click()
                    breakdown=await calculator.locator('.party-breakdown p').all_text_contents()
                    assert all('دلار' not in item or 'تومان' not in item or item.index('تومان')<item.index('دلار')
                        for item in breakdown),breakdown
                    await calculator.scroll_into_view_if_needed()
                    await assert_dialog_scroll_owner()
                    await shot('vietnam-party-calculator-390-'+theme)
                    observations.append({'theme':theme,'vietnam_total':total,'party_interaction_api_requests':0})
                    await page.locator('#tour-close').click()

                    await visit({'agency_ids':['alibaba'],'query':'قلعه رودخان'},theme)
                    added=page.locator('.unified-card').filter(has_text='قلعه رودخان').first
                    added_text=await added.inner_text()
                    assert 'علی‌بابا' in added_text and 'مرداب سراوان' in added_text,added_text
                    await shot('group-null-position-390-'+theme,added)

                    await visit({'agency_ids':['alibaba'],'query':'سافاری رامسر'},theme)
                    recovered=page.locator('.unified-card').filter(has_text='سافاری رامسر').first
                    recovered_text=await recovered.inner_text()
                    assert 'تهران' in recovered_text and 'رامسر' in recovered_text,recovered_text
                    await shot('group-recovered-origin-390-'+theme,recovered)

                    await visit({'agency_ids':['alibaba']},theme)
                    await page.locator('#u-destination').fill('استانبول')
                    option=page.locator('#u-place-list [role=option]').filter(has_text='استانبول').first
                    await option.wait_for()
                    assert 'ترکیه' in await option.inner_text()
                    await shot('places-istanbul-390-'+theme)
                    await option.click()
                    await page.locator('#unified-form button[type=submit]').click()
                    await page.locator('.unified-card').first.wait_for()
                    assert 'استانبول' in await page.locator('.unified-card').first.inner_text()
                    await page.locator('#u-sort').select_option('price_asc')
                    await page.wait_for_function("() => window.UnifiedToursCore.fromHash(location.hash).sort==='price_asc'")
                    await page.locator('#u-advanced-open').click()
                    await page.locator('#u-filters').wait_for()
                    await shot('filters-390-'+theme)
                    await page.locator('[data-close=u-filters]').click()

                    await visit({},theme)
                    tahagasht=page.locator('.unified-card').filter(has_text='طاهاگشت').first
                    if await tahagasht.count():
                        await shot('tahagasht-shared-card-390-'+theme,tahagasht)
                    labels=await page.locator('.unified-card .offer-top>span:first-child').all_text_contents()
                    default_counts=dict(Counter(labels))
                    assert 'علی‌بابا' in default_counts and len(default_counts)>=3,default_counts
                    await shot('mixed-agencies-390-'+theme)
                    await visit({'query':'استانبول'},theme)
                    istanbul=page.locator('.unified-card').filter(has_text='علی‌بابا').first
                    await shot('alibaba-istanbul-card-390-'+theme,istanbul)
                    istanbul_labels=await page.locator('.unified-card .offer-top>span:first-child').all_text_contents()
                    istanbul_counts=dict(Counter(istanbul_labels))
                    assert 'علی‌بابا' in istanbul_counts and len(istanbul_counts)>=2,istanbul_counts
                    await shot('istanbul-top20-390-'+theme)
                    observations.append({'theme':theme,'alibaba_count':count,
                        'default_top20':default_counts,'istanbul_top20':istanbul_counts})

                await page.set_viewport_size({'width':320,'height':844})
                await visit({'agency_ids':['alibaba'],'origin_city_id':'place:ifn','destination_ids':['place:kih'],'match_mode':'strict'},'light')
                narrow=page.locator('.unified-card').filter(has_text='۳ شب').first
                await shot('isfahan-kish-card-320-light',narrow)
                await narrow.locator('.card-open').click()
                await page.locator('#tour-detail .option-date').first.wait_for(timeout=30000)
                await page.locator('#tour-detail .option-hotel').first.wait_for(timeout=30000)
                assert await page.evaluate("""() => document.documentElement.scrollWidth<=innerWidth &&
                  document.querySelector('#tour-dialog').scrollWidth<=document.querySelector('#tour-dialog').getBoundingClientRect().width+1 &&
                  document.documentElement.classList.contains('tour-dialog-open')""")
                await shot('option-hotel-list-320-light')

                for theme in ('light','dark'):
                    await page.set_viewport_size({'width':320,'height':844})
                    await visit({'agency_ids':['alibaba'],'query':'ویتنام'},theme)
                    vietnam=page.locator('.unified-card').filter(has_text='ویتنام').first
                    await vietnam.locator('.card-open').click()
                    await page.locator('#tour-detail .option-browser').wait_for()
                    target_date=page.locator('#tour-detail .option-date').filter(has_text='۳ آبان').first
                    if await target_date.count():await target_date.click()
                    calculator=page.locator('#tour-detail .party-calculator')
                    await calculator.wait_for(timeout=30000)
                    await calculator.get_by_text('بزرگسال در اتاق دوتخته',exact=True).wait_for()
                    for label in ('بزرگسال در اتاق دوتخته','بزرگسال در اتاق سینگل',
                            'کودک با تخت (۶ تا ۱۲ سال)','کودک بدون تخت (۲ تا ۶ سال)','نوزاد'):
                        await calculator.locator('.party-row').filter(has_text=label).first.locator('.party-plus').click()
                    total=await calculator.locator('.party-total').inner_text()
                    assert '۶۴۵٬۰۰۰٬۰۰۰ تومان' in total and '۷٬۸۴۰ دلار' in total,total
                    await calculator.scroll_into_view_if_needed()
                    await assert_dialog_scroll_owner()
                    await shot('vietnam-party-calculator-320-'+theme)
                    await page.locator('#tour-close').click()

                assert statuses and all(item['status']==200 for item in statuses),statuses
                assert not any(item['path'].endswith('/quote') for item in statuses),statuses
                return {'passed':True,'url':url,'screenshots':shots,'observations':observations,
                    'api_responses':len(statuses),'api_errors':0,
                    'operator_tabs_preserved':all(not item.is_closed() for item in existing),
                    'elapsed_seconds':round(time.monotonic()-started,2),
                    'python_cpu_seconds':round(time.process_time()-cpu,2),
                    'python_peak_rss_kib':int(next(line for line in Path('/proc/self/status').read_text().splitlines()
                        if line.startswith('VmHWM:')).split()[1])}
            finally:
                await context.close()
    finally:
        lane.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default='http://127.0.0.1:8797')
    parser.add_argument('--out',type=Path,default=Path('var/health/alibaba-front'))
    args=parser.parse_args()
    result=asyncio.run(run(args.url,args.out))
    (args.out/'ui.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))
