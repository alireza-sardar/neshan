"""Generate a self-contained HTML audit and machine-readable coverage report."""

import argparse
import gzip
import html
import json
import os
import re
import sqlite3
from collections import Counter
from pathlib import Path

from travel_crawlers.core.serialization import jsdump

from .config import DEFAULT_DB
from .scope import normalize_url
from .store import Store


def escaped(value):
    return html.escape(str(value if value is not None else "—"))


def table(headers, rows):
    return '<div class="table-wrap"><table><thead><tr>' + ''.join('<th>' + escaped(h) + '</th>' for h in headers) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join('<td>' + escaped(c) + '</td>' for c in row) + '</tr>' for row in rows) + '</tbody></table></div>'


def build(db_path):
    db = sqlite3.connect(db_path.resolve().as_uri() + '?mode=ro', uri=True)
    store = Store.__new__(Store)
    store.path, store.db = db_path, db
    report = store.report()
    meta = dict(db.execute('SELECT key,value FROM meta'))
    tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'page_search_%' ORDER BY name")]
    report['table_counts'] = {name: db.execute('SELECT COUNT(*) FROM "' + name + '"').fetchone()[0] for name in tables}
    report['integrity'] = {'sqlite': db.execute('PRAGMA integrity_check').fetchone()[0],
                           'foreign_key_violations': len(db.execute('PRAGMA foreign_key_check').fetchall())}
    report['canonical_urls'] = db.execute('SELECT COUNT(DISTINCT canonical_url) FROM pages').fetchone()[0]
    report['distinct_content_bodies'] = db.execute('SELECT COUNT(DISTINCT content_sha256) FROM pages').fetchone()[0]
    report['unfinished_urls'] = db.execute("SELECT COUNT(*) FROM frontier WHERE status IN ('pending','running')").fetchone()[0]
    report['failed_urls'] = db.execute("SELECT url,http_status,error,attempts FROM frontier WHERE status='failed'").fetchall()
    report['not_found_urls'] = db.execute("SELECT url,http_status FROM frontier WHERE status='not_found'").fetchall()
    report['blocked_urls'] = db.execute("SELECT url,http_status,error FROM frontier WHERE status='blocked'").fetchall()
    report['sitemap_urls'] = int(meta.get('sitemap_urls_observed', 0))
    report['wordpress_inventory'] = dict(db.execute('SELECT kind,COUNT(*) FROM wordpress_entities GROUP BY kind')) if 'wordpress_entities' in tables else {}
    media_references=set()
    if 'wordpress_entities' in tables:
        for (raw,) in db.execute("SELECT data_json FROM wordpress_entities WHERE kind IN ('posts','pages')"):
            entity=json.loads(raw)
            if entity.get('featured_media'):
                media_references.add(entity['featured_media'])
            media_references.update(int(id_) for id_ in re.findall(r'wp-image-(\d+)',entity.get('content',{}).get('rendered','')))
    media_saved={row[0] for row in db.execute("SELECT wordpress_id FROM wordpress_entities WHERE kind='media'")} if 'wordpress_entities' in tables else set()
    report['wordpress_media_missing_ids']=sorted(media_references-media_saved)
    inventory=dict(db.execute('SELECT url,status FROM frontier'))
    wp_coverage=Counter((kind,'metadata_only' if kind=='media' else inventory.get(normalize_url(url),'not_in_frontier'))
        for kind,url in db.execute('SELECT kind,canonical_url FROM wordpress_entities')) if 'wordpress_entities' in tables else Counter()
    report['wordpress_coverage'] = [(kind,status,count) for (kind,status),count in sorted(wp_coverage.items())]
    report['verification'] = json.loads(meta.get('verification','{}'))
    report['normalization_pending'] = db.execute('''SELECT COUNT(*) FROM pages p
      JOIN page_versions v ON v.id=(SELECT id FROM page_versions WHERE url=p.url ORDER BY observed_at DESC,id DESC LIMIT 1)
      LEFT JOIN entity_extractions e ON e.page_url=p.url
      WHERE e.html_sha256 IS NULL OR e.html_sha256!=v.sha256 OR e.version!=5''').fetchone()[0] if 'entity_extractions' in tables else report['counts']['pages']
    report['dated_search_examples'] = [dict(zip(('kind','observed_at','parameters','result_url','observations'),
        (kind,at,json.loads(params),url,json.loads(observations)))) for kind,at,params,url,observations in
        db.execute('SELECT kind,observed_at,parameters_json,result_url,observations_json FROM dated_search_examples')] if 'dated_search_examples' in tables else []
    report['observed_api_routes'] = db.execute('SELECT COUNT(*) FROM api_endpoints WHERE observed_count>0').fetchone()[0]
    report['crawl_state'] = 'in_progress' if report['unfinished_urls'] else 'finished_with_failures' if report['failed_urls'] else 'finished'
    if 'tour_category_seeds' in tables:
        category_statuses=dict(db.execute('SELECT status,COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 GROUP BY status'))
        report['tour_categories']={
            'seeds':db.execute('SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1').fetchone()[0],
            'statuses':category_statuses,
            'categories_with_items':db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 AND status='complete' AND card_count>0").fetchone()[0],
            'categories_without_items':db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE in_current_sitemap=1 AND status='complete' AND card_count=0").fetchone()[0],
            'unique_listings':db.execute('SELECT COUNT(DISTINCT item_key) FROM tour_category_items').fetchone()[0],
            'unique_eligible_listings':db.execute('SELECT COUNT(DISTINCT item_key) FROM tour_category_items WHERE excluded_by_page=0').fetchone()[0],
            'card_rows':db.execute('SELECT COUNT(*) FROM tour_category_items').fetchone()[0],
            'eligible_card_rows':db.execute('SELECT COUNT(*) FROM tour_category_items WHERE excluded_by_page=0').fetchone()[0],
            'clicks':db.execute('SELECT COUNT(*) FROM tour_category_expansions').fetchone()[0],
            'show_more_requests':db.execute('SELECT COALESCE(SUM(json_array_length(requests_json)),0) FROM tour_category_expansions').fetchone()[0],
            'unexpanded_categories':db.execute("SELECT COUNT(*) FROM tour_category_seeds WHERE status='complete' AND visible_count!=eligible_count").fetchone()[0],
        }
        if category_statuses.get('pending',0)+category_statuses.get('running',0):
            report['crawl_state']='in_progress'
        elif category_statuses.get('failed',0):
            report['crawl_state']='finished_with_failures'
    templates = json.loads(meta.get('rendered_audit', '{}'))
    api = db.execute('SELECT path,names_json,classification,source,observed_count FROM api_endpoints ORDER BY observed_count DESC,path').fetchall()
    observed = db.execute('''SELECT method,url,status,request_json,COUNT(*) FROM network_observations
      GROUP BY method,url,status,request_json ORDER BY url,method''').fetchall()
    api_fields = db.execute('SELECT endpoint,field_path,value_type FROM api_field_observations WHERE endpoint NOT LIKE "%/wp-json%" ORDER BY endpoint,field_path').fetchall() if 'api_field_observations' in tables else []
    model_notes = {
        'pages': 'Latest public page, canonical URL, title, description, text, timestamp and DOM profile.',
        'page_versions': 'Versioned compressed sanitized HTML and structured snapshots; decompression with Python gzip.',
        'frontier': 'Persistent URL inventory, source, parent, priority, HTTP status, attempts and retry state.',
        'headings': 'Heading order, level, selector and page region.',
        'sections': 'CMS blocks, article/tour regions and their text.',
        'content_tables': 'Table captions, selectors and column headers.',
        'table_rows': 'Cell text, links, colspan and rowspan; includes source print/PDF markup when present.',
        'tour_packages': 'Listing cards, itinerary, destination link and original text.',
        'tour_offer_details': 'Listing duration, departure, airline icons, accommodation, tags and original price components.',
        'tour_details': 'Package title, itinerary, labeled facts, inclusions, conditions and PDF references.',
        'tour_prices': 'Room/traveler price labels; separate currency and airfare components. Unknown numeric amounts remain null.',
        'tour_hotels': 'Accommodation names, description, images and map/reference links.',
        'tour_hotel_attributes': 'Original package-hotel IDs, stars, meals, city, room-service and unrounded price attributes.',
        'tour_flight_segments': 'Package flight tabs, route text, dates/times, airline image references and source labels.',
        'articles': 'Primary magazine body, WordPress ID, author schema, dates, compressed body HTML and metadata.',
        'wordpress_entities': 'Full anonymous public REST records: posts/pages/categories/tags and referenced media; content, taxonomies, SEO, captions, dimensions, image sizes and source URLs.',
        'contact_points': 'Public telephone/email links; consultation forms are not submitted.',
        'forms': 'Form and control definitions; allowlisted public search/filter defaults are retained. Private input values are removed.',
        'structured_data': 'Original JSON-LD and microdata, with sensitive fields redacted.',
        'network_observations': 'First-party XHR/fetch requests and sanitized response bodies from actual browser interactions.',
        'api_endpoints': 'Endpoints observed in the browser or declared by JavaScript/REST index; sources are distinguished.',
        'rest_route_schemas': 'Public WordPress REST route definitions and declared HTTP methods; private operations are not exercised.',
        'api_field_observations': 'Observed JSON field paths and value types.',
        'reference_items': 'Airport/city records returned by public browser lookup flows.',
        'rendered_snapshots': 'Rendered DOM samples for 21 representative routes plus two dated result pages.',
        'dated_search_examples': 'Search parameters, timestamps and observed result-panel text for two public dated examples.',
        'dated_flight_offers': 'All 15 offers across incremental poll chunks, source observation, supplier data, fare amount/currency and full original public JSON.',
        'dated_flight_segments': 'Departure/arrival airports and times, airline, flight number, duration, stops and original segment JSON.',
        'dated_hotel_offers': 'All 2,039 hotel records from the dated API response: IDs, names, addresses, stars, coordinates, pictures, room titles, prices/currency and full public JSON.',
        'tour_category_seeds': 'Every /tours/category URL advertised by the sitemap; HTTP, retry state, DOM/eligible/visible counts, expansion proof and completion reason.',
        'tour_listing_catalog': 'Shared listing identities and dated-search definitions; detail URLs, origin/destination codes, tag IDs, airline codes and public modal parameters. Original card variants remain in tour_category_items.',
        'tour_category_items': 'Category-to-listing relationships with source order and original data. d-none exclusions are explicit; use excluded_by_page=0 for the default category listing.',
        'tour_category_expansions': 'Native show-more actions, before/after DOM counts and requests actually started during the action.',
        'tour_category_responses': 'Sanitized response evidence during expansion windows, including explicitly omitted private bodies. Some early captures contain unrelated background responses.',
        'assets': 'Referenced first-party JavaScript and sitemap source bodies, compressed and hashed.',
        'links': 'Internal/external page edges with link text and region.',
        'images': 'Image source URLs, alternate text and declared dimensions; binary originals are not downloaded.',
        'faqs': 'Questions and answers, including collapsed content.',
        'page_scripts': 'Script references by page.',
        'events': 'Timestamped failures and upstream retry evidence.',
        'entity_extractions': 'Version and HTML checksum used for incremental derived models.',
        'page_search': 'SQLite FTS5 full-text search index over page title and content.',
    }
    stats = report['table_counts']
    cards = ''.join('<div class="card"><strong>' + escaped(v) + '</strong><span>' + escaped(k) + '</span></div>' for k,v in [
        ('Saved public pages',stats.get('pages',0)),('Canonical URLs',report['canonical_urls']),
        ('Pending/running URLs',report['unfinished_urls']),('HTTP 404/410',len(report['not_found_urls'])),
        ('Observed API routes',report['observed_api_routes']),('Declared REST routes',stats.get('rest_route_schemas',0)),
        ('Magazine catalog records',stats.get('wordpress_entities',0)),('Normalized tour packages',stats.get('tour_details',0))])
    template_rows = [(t.get('name'),t.get('status'),t.get('elements'),t.get('tables'),t.get('faqs'),t.get('url',t.get('route'))) for t in templates.get('templates',[])]
    html_doc = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Tahagasht — CDP crawl audit</title>
    <style>body{font:16px/1.65 system-ui,sans-serif;color:#193043;background:#f3f6f9;margin:0}main{max-width:1200px;margin:auto;padding:36px 22px}h1{font-size:34px;margin:0}h2{margin-top:42px;font-size:25px}h3{margin-top:28px}p{max-width:95ch}.muted{color:#547086}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px;margin:24px 0}.card{background:#fff;border:1px solid #dae4ed;border-radius:12px;padding:18px}.card strong{font-size:29px;display:block}.card span{color:#547086;font-size:14px}.note{padding:16px;background:#e4f0ff;border-left:4px solid #1977bf;border-radius:4px}.table-wrap{overflow:auto;background:white;border:1px solid #dae4ed;border-radius:8px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:12px;text-align:left;vertical-align:top;border-bottom:1px solid #e3eaf0;overflow-wrap:anywhere}th{background:#e8eef5;position:sticky;top:0}td:first-child{font-family:ui-monospace,monospace}pre{overflow:auto;background:#172b3c;color:#eef7ff;padding:18px;border-radius:10px;font-size:13px}code{font-family:ui-monospace,monospace}summary{cursor:pointer;font-weight:600;padding:12px 0}input{padding:12px;border:1px solid #adbfcf;border-radius:8px;width:min(500px,85%);margin:12px 0}a{color:#086cad}li{margin:8px 0}footer{border-top:1px solid #dae4ed;margin-top:40px;padding-top:20px}</style><main>'''
    html_doc += '<h1>Tahagasht: content and API audit</h1><p class="muted">Attached operator Chrome · CDP port 9339 · Snapshot ' + escaped(report['observed_at']) + '</p>'
    html_doc += '<p class="note">Crawl state: <strong>' + escaped(report['crawl_state']) + '</strong>. Coverage is the discovered, allowed public URL inventory. Booking availability depends on dates and traveler parameters and is not a finite page inventory.</p><div class="cards">' + cards + '</div>'
    html_doc += '<h2>1. Site architecture and discovery</h2><p>The main travel site uses server-rendered HTML with AngularJS 1.7.5, React 18.2.0 and jQuery 3.6.1 components. The magazine under <code>/weblog/</code> is a separate WordPress system with a public REST index and sitemap. Its HTML reports WordPress 7.1.2; this is a source claim, not a server version test.</p>'
    html_doc += '<p>The main sitemap advertised ' + escaped(report['sitemap_urls']) + ' URLs. Discovery also follows public page links, rendered-template links, magazine sitemaps and the paginated public WordPress catalog.</p>'
    html_doc += table(['Page family','Saved pages'],report['counts']['page_types'].items())
    html_doc += '<h3>Magazine catalog</h3>' + table(['Entity','Published catalog records'],report['wordpress_inventory'].items())
    html_doc += table(['Entity','Archive status','Records'],report['wordpress_coverage'])
    html_doc += '<p>Referenced media metadata was returned for ' + str(len(media_saved)) + ' of ' + str(len(media_references)) + ' IDs. Unavailable referenced IDs: ' + escaped(report['wordpress_media_missing_ids']) + '. Original image binaries are represented by URLs and image-size metadata.</p>'
    if report.get('tour_categories'):
        cat=report['tour_categories']
        html_doc += '<h3>Sitemap tour categories and show-more completeness</h3>' + table(['Measure','Value'],cat.items())
        html_doc += '<p>All tour category URLs from the advertised sitemap are separate seeds. Each available seed is opened in attached Chrome, its native show-more controls are exercised, and completion requires every eligible card to be visible. Currently these controls reveal preloaded DOM cards without fetching additional pages. Cards hidden with d-none are retained with explicit exclusion flags. The catalog also stores the public route, airline and travel-tag settings of cards that open dated search dialogs.</p>'
        html_doc += table(['Seed state','Categories'],cat['statuses'].items())
    html_doc += '<h2>2. DOM templates verified in Chrome</h2>' + table(['Template','HTTP','DOM elements','Tables','FAQs','Route'],template_rows)
    html_doc += '<p>Selectors with semantic value include <code>.tourPackageItem .packageInfoList</code> for listing cards; <code>#tourCaptureRoot</code> for package details; <code>.tourInfoCon</code> for labeled facts; <code>.priceItem</code> for room prices; <code>.pi-content</code> for hotels; <code>.faql-item</code> for FAQs; and <code>#post.post-parent</code> for this magazine&#39;s article bodies (with <code>.asys-main</code> for pages containing tabs). The <code>.toursItem</code> class also names a consultation sidebar and must not be treated as the package root.</p>'
    html_doc += '<h2>3. Observed browser requests</h2><p>Airport autocomplete (تهران), hotel-city autocomplete (Istanbul), and public tour filtering (اسپانیا) were exercised. Browser navigation also loaded configuration, predefined lookup lists and UI templates. Account-related responses are omitted. Methods below are evidence from browser traffic.</p>'
    html_doc += table(['Method','URL','HTTP','Request body (redacted)','Observations'],observed)
    html_doc += '<p>The inspected public APIs returned ordinary JSON or HTML over HTTPS. No custom application-layer encryption was observed in these public flows. This does not establish the behavior of untested private or booking APIs. Predefined lookup requests use a JSON string with <code>application/x-www-form-urlencoded</code> content type; reproducing them as ordinary form fields would change the request.</p>'
    html_doc += '<h3>Dated search examples</h3>' + table(['Type','Observed at (UTC)','Parameters','Result route'],[(x['kind'],x['observed_at'],jsdump(x['parameters']),x['result_url']) for x in report['dated_search_examples']])
    html_doc += '<p>The 18 October 2026 IKA–IST flight search yielded 15 offers. The workflow calls <code>/api/rest/airlowfaresearchasync</code>, then polls <code>/api/rest/airlowfaresearchasyncresult</code> until transactionStatus=End. Chunks contained 10, 0 and 5 offers; sequence numbers restart across chunks and suppliers. Fare currencies are IRR while the UI displays toman. The browser also updates its public flight-price calendar automatically during search.</p>'
    html_doc += '<p>The Istanbul hotel example covers 18–21 October 2026, one room and one adult. <code>/api/rest/hotelsearch</code> returned 2,039 records while the captured default panel reported 94. This discrepancy is retained as evidence; the panel count is not used as the API total. Result scripts declare suggestion filters and pagination. The exact cause of this particular count difference was not established. Full JSON and normalized records are stored, including extreme source prices without silently correcting them. These observations are dated search results, not guaranteed availability.</p>'
    html_doc += '<details><summary>Observed public JSON fields</summary>' + table(['Endpoint','Field path','Type'],api_fields) + '</details>'
    html_doc += '<h3>Endpoint inventory</h3><p>Search this table. An observed count of zero means the endpoint was declared in source or the REST index; it was not verified by executing that operation. Classifications for unobserved endpoints are inferred from names.</p><input id="api-filter" aria-label="Filter API endpoints" placeholder="Filter by path, name or classification">'
    html_doc += '<div id="api-table">' + table(['Path','Names','Inferred classification','Discovery source','Observed calls'],[(p,', '.join(json.loads(n)),c,s,count) for p,n,c,s,count in api]) + '</div>'
    html_doc += '<h2>4. Structured database</h2>' + table(['Table','Rows','Contents'],[(t,stats[t],model_notes.get(t,'')) for t in tables])
    html_doc += '<h2>5. Data quality and coverage limits</h2><ul><li>Historical tours and expired seasons remain online. Availability is unknown unless checked for a specific dated search.</li><li>Prices may combine currency amounts and unspecified airfare; these components are kept separately. A package hotel&#39;s raw data-price-two-bed value was 339026504 while its displayed value was 339,030,000; both source representations are retained.</li><li>Aliases and duplicate content are preserved with canonical URLs and content hashes. This snapshot has ' + escaped(report['distinct_content_bodies']) + ' distinct content bodies.</li><li>Zero coordinates in predefined airport/city lists are retained as source data; they are not reliable location coordinates.</li><li>Main-site robots exclusions are honored for bulk discovery, including account, internal web_api, result/reservation routes and PDF files. API traffic naturally generated by public UI is observed separately.</li><li>Reservations, payments, logins, subscriptions and contact/consultation forms are not submitted. External booking systems are recorded as links.</li><li>Images, PDFs and other binary downloads are represented by references. This is a structured content archive, not a binary mirror of every asset.</li><li>The HAR stores first-party metadata and permitted text bodies. Cookies, authorization headers and private response bodies are excluded; unavailable timings are marked unknown.</li></ul>'
    html_doc += '<details><summary>Missing sitemap/discovered URLs (' + str(len(report['not_found_urls'])) + ')</summary>' + table(['URL','HTTP'],report['not_found_urls']) + '</details>'
    html_doc += '<details><summary>Unresolved crawl failures (' + str(len(report['failed_urls'])) + ')</summary>' + table(['URL','HTTP','Error','Attempts'],report['failed_urls']) + '</details>'
    html_doc += '<details><summary>Unavailable directories (' + str(len(report['blocked_urls'])) + ')</summary>' + table(['URL','HTTP','Reason'],report['blocked_urls']) + '</details>'
    html_doc += '<h3>Integrity checks</h3>' + table(['Check','Result'],report['verification'].items())
    html_doc += '<p>Pages awaiting normalization against their latest archived HTML: ' + str(report['normalization_pending']) + '.</p>'
    html_doc += '<h2>6. Reproduce and query</h2><p>Run from the project directory while your Chrome is listening on port 9339. Completed URLs are retained when resuming. Enrichment and reports use existing archive data.</p>'
    html_doc += '<pre>' + escaped('''# Finish/resume public discovery
.venv/bin/travel-crawl tahagasht crawl --workers 4 --delay 0.6
# Crawl tour categories from the sitemap and exhaust native show-more controls
.venv/bin/travel-crawl tahagasht tours --workers 4 --delay 0.8
# Revisit categories already completed in an earlier run
.venv/bin/travel-crawl tahagasht tours --refresh --workers 4 --delay 0.8
# Recheck rendered templates / API evidence
.venv/bin/travel-crawl tahagasht audit
.venv/bin/travel-crawl tahagasht discover
# Refresh full anonymous magazine records and referenced media metadata
.venv/bin/travel-crawl tahagasht wordpress
# Import evidence after the crawl process releases its writer lock
.venv/bin/travel-crawl tahagasht audit --import-only
# Normalize newly saved pages without requesting them again
.venv/bin/travel-crawl tahagasht entities
.venv/bin/travel-crawl tahagasht search-entities
# Validate archive checksums, database relations and search index
.venv/bin/travel-crawl tahagasht verify
# Refresh this report
.venv/bin/travel-crawl tahagasht report
''') + '</pre>'
    html_doc += '<pre>' + escaped('''SELECT url,title FROM page_search WHERE page_search MATCH 'استانبول' LIMIT 20;
SELECT page_url,title,itinerary,info_json,inclusions_json FROM tour_details;
SELECT page_url,traveler_room_label,components_json FROM tour_prices;
SELECT canonical_url,name,data_json FROM wordpress_entities WHERE kind='posts';
SELECT path,observed_count FROM api_endpoints WHERE observed_count>0;
SELECT name,address,stars,final_amount_decimal,currency FROM dated_hotel_offers;
SELECT i.seed_url,c.title,c.kind,c.item_url,c.search_config_json
FROM tour_category_items i JOIN tour_listing_catalog c ON c.item_key=i.item_key
WHERE i.excluded_by_page=0 ORDER BY i.seed_url,i.ordinal;
SELECT url,http_status,error FROM frontier WHERE status='failed';
''') + '</pre>'
    html_doc += '<p><a href="tahagasht.sqlite3">SQLite database</a> · <a href="schema.sql">Database schema</a> · <a href="tour-categories.json.gz">Tour category/card export</a> · <a href="audit/complete-network.har.json.gz">Combined sanitized network capture</a> · <a href="audit-report.json">Machine-readable report</a></p>'
    html_doc += '<footer>SQLite integrity: ' + escaped(report['integrity']['sqlite']) + '; foreign-key violations: ' + str(report['integrity']['foreign_key_violations']) + '. Generated from local crawl evidence; no user credentials are included.</footer></main><script>document.getElementById("api-filter").addEventListener("input",e=>{const q=e.target.value.toLowerCase();document.querySelectorAll("#api-table tbody tr").forEach(r=>r.hidden=!r.textContent.toLowerCase().includes(q))})</script></html>'
    db.close()
    return report, html_doc


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',type=Path,default=DEFAULT_DB)
    args=parser.parse_args(argv)
    report, html_doc=build(args.db)
    for name,content in [('audit-report.json',jsdump(report)),('audit-report.html',html_doc)]:
        path=args.db.parent/name
        path.write_text(content)
        os.chmod(path,0o600)
    db=sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True)
    schema='\n\n'.join(sql+';' for (sql,) in db.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'page_search_%' ORDER BY CASE type WHEN 'table' THEN 0 WHEN 'index' THEN 1 ELSE 2 END,name"))
    path=args.db.parent/'schema.sql';path.write_text(schema);os.chmod(path,0o600)
    if report.get('tour_categories'):
        db.row_factory=sqlite3.Row
        categories=[]
        for row in db.execute('SELECT url,status,http_status,title,category_id,card_count,eligible_count,visible_count,click_count,completion_reason,observed_at,error FROM tour_category_seeds WHERE in_current_sitemap=1 ORDER BY rowid').fetchall():
            category=dict(row)
            category['items']=[{'item_key':key,**json.loads(raw)} for key,raw in db.execute('SELECT item_key,data_json FROM tour_category_items WHERE seed_url=? ORDER BY ordinal',(row['url'],))]
            categories.append(category)
        path=args.db.parent/'tour-categories.json.gz'
        path.write_bytes(gzip.compress(jsdump({'summary':report['tour_categories'],'categories':categories}).encode(),compresslevel=6));os.chmod(path,0o600)
    db.close()
    print(jsdump({'state':report['crawl_state'],'pages':report['table_counts']['pages'],'pending':report['unfinished_urls'],'report':str(args.db.parent/'audit-report.html'),'integrity':report['integrity']}))


if __name__=='__main__':
    main()
