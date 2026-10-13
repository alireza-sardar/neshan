'use strict';
const $ = id => document.getElementById(id);
const tg = window.Telegram?.WebApp;
const number = n => new Intl.NumberFormat('fa-IR', {maximumFractionDigits: 1}).format(n);
const terminal = new Set(['done', 'partial', 'failed', 'interrupted', 'stopped']);
let csrf = '', authenticated = false, nextAt = 0, clockOffset = 0, jobId = '', current = null;
let socket = null, pollTimer = null, visible = 20, pending = false, meta = null;
let lastRevision = '', activeSort = 'reputation';
let searchCount = 0, searchLimit = 5, savedMode = false, stopping = false;
let savedLoadedRevision = '', savedLoading = false;
let restoringMaps = false;

function updateQuota(data) {
  if (Number.isInteger(data?.search_count)) searchCount = data.search_count;
  if (Number.isInteger(data?.search_limit)) searchLimit = data.search_limit;
}

function setText(element, value) {
  const text=String(value ?? '');element.replaceChildren();
  if(['BDI','OPTION'].includes(element.tagName)) { element.textContent=text;return element; }
  // Keep source text literal; isolate Latin phrases and numeric expressions only.
  const word="[A-Za-z][A-Za-z0-9]*(?:[’'._/\\-][A-Za-z0-9]+)*", numeric="[+\\-−]?[0-9۰-۹٠-٩]+(?:[.,٬٫:/+\\-][0-9۰-۹٠-٩]+)*[%٪]?";
  const phrase=word+"(?:[ \\t]+(?:"+word+"|"+numeric+"))*";
  const address="[A-Za-z][A-Za-z0-9+.-]*://[^\\s<>]+|[A-Za-z0-9._%+\\-]+@[A-Za-z0-9.\\-]+\\.[A-Za-z]{2,}";
  const runs=new RegExp(address+"|"+phrase+"|"+numeric+"[ \\t]+"+phrase+"|"+numeric,'g');
  let position=0;
  for(const match of text.matchAll(runs)) {
    element.append(document.createTextNode(text.slice(position,match.index)));
    const run=document.createElement('bdi');run.dir='ltr';run.className='bidi-run';run.textContent=match[0];element.append(run);
    position=match.index+match[0].length;
  }
  element.append(document.createTextNode(text.slice(position)));return element;
}
function elem(tag, text, className) { const e = document.createElement(tag); if (text != null) setText(e,text); if (className) e.className = className; return e; }
function alertMessage(text) { $('alert').textContent = text; $('alert').hidden = !text; }
function safeUrl(value, protocols = ['https:', 'http:']) {
  try { const u = new URL(value); return protocols.includes(u.protocol) && !u.username && !u.password ? u.href : null; } catch { return null; }
}
function actionLink(label, url, className = '', phone = false) {
  const valid = phone ? /^\+?[0-9() .-]{4,30}$/.test(String(url)) ? 'tel:' + String(url).replace(/[^+0-9]/g, '') : null : safeUrl(url);
  if (!valid) return null;
  const a = elem('a', label, className); a.href = valid;
  if (!phone) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
  return a;
}
async function api(path, options = {}) {
  const r = await fetch(path, {credentials: 'same-origin', ...options, headers: {...(options.body ? {'Content-Type': 'application/json', 'X-CSRF-Token': csrf} : {}), ...options.headers}});
  const d = await r.json();
  if (!r.ok) { const e = new Error(d.message || 'ارتباط برقرار نشد. لطفاً دوباره تلاش کنید.'); e.status = r.status; e.data = d; throw e; }
  return d;
}
function countdown() {
  const remaining = Math.max(0, Math.ceil(nextAt - (Date.now() / 1000 + clockOffset)));
  const busy = restoringMaps || pending || current && !terminal.has(current.status);
  const exhausted = searchCount >= searchLimit;
  $('submit').disabled = !authenticated || Boolean(busy) || remaining > 0 || exhausted;
  $('submit').firstElementChild.textContent = restoringMaps ? 'در حال بازیابی جست‌وجوی قبلی…' : busy ? 'در حال یافتن مکان‌ها' : exhausted ? 'سقف جست‌وجو تکمیل شد' : remaining > 0 ? 'منتظر نوبت بعدی' : 'جست‌وجوی مکان';
  const quota = authenticated ? `${number(Math.max(0, searchLimit - searchCount))} از ${number(searchLimit)} جست‌وجو باقی مانده` : `حداکثر ${number(searchLimit)} جست‌وجو برای هر کاربر`;
  $('quota').textContent = exhausted ? '۵ نوبت جست‌وجوی شما استفاده شده است.\nنتایج ثبت‌شده همچنان در دسترس هستند.' : quota + '\n' + (remaining ? `نوبت بعدی تا ${number(Math.floor(remaining / 60))}:${String(remaining % 60).padStart(2, '0').replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d])} دیگر` : 'هر ۱۰ دقیقه یک نوبت');
  for (const b of document.querySelectorAll('#saved-search-options button')) b.disabled = !authenticated || Boolean(busy);
  if (current) {
    const seconds = Math.max(0, Math.floor((terminal.has(current.status) ? current.updated_at : Date.now() / 1000 + clockOffset) - current.created_at));
    $('elapsed').textContent = `${number(Math.floor(seconds / 60))}:${String(seconds % 60).padStart(2,'0').replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d])}`;
  }
}
function stopUpdates() { if (socket) { socket.onclose = null; socket.close(); socket = null; } clearTimeout(pollTimer); }
function startPolling() {
  $('live-status').textContent = 'به‌روزرسانی خودکار';
  async function poll() {
    try { await refreshJob(); } catch (e) {
      if (e.status === 401) { alertMessage('نشست شما پایان یافته است. برنامه را دوباره از تلگرام باز کنید.'); return; }
      $('live-status').textContent = 'در حال اتصال دوباره…';
    }
    if (current && !terminal.has(current.status)) pollTimer = setTimeout(poll, 4000);
  }
  pollTimer = setTimeout(poll, 1000);
}
function connectStream() {
  stopUpdates();
  if (!jobId || savedMode || current && terminal.has(current.status)) return;
  try {
    socket = new WebSocket(`${location.protocol === 'https:' ? 'wss:' : 'ws:'}//${location.host}/api/jobs/${encodeURIComponent(jobId)}/stream`);
    socket.onmessage = event => { try { updateView(JSON.parse(event.data)); if (current && !terminal.has(current.status)) $('live-status').textContent = 'به‌روزرسانی زنده'; } catch { startPolling(); } };
    socket.onclose = () => { socket = null; if (!current || !terminal.has(current.status)) startPolling(); };
    socket.onerror = () => socket?.close();
  } catch { startPolling(); }
}
async function refreshJob(options = {}) {
  if (!jobId) return;
  updateView(await api(`/api/${savedMode ? 'saved-searches' : 'jobs'}/${encodeURIComponent(jobId)}?ranking=${activeSort}`, options), true);
}
function updateView(view, sorted = false) {
  if (view.id !== jobId) return;
  // A delayed Stop HTTP response must not replace the final streamed snapshot.
  if (current?.id === view.id && (view.updated_at < current.updated_at || terminal.has(current.status) && !terminal.has(view.status))) return;
  current = view;
  updateQuota(view);
  if (Number.isFinite(view.next_at)) nextAt = view.next_at;
  clockOffset = view.server_time - Date.now() / 1000;
  const done = terminal.has(view.status), p = view.progress || {}, result = view.result;
  $('progress').hidden = false; $('progress').classList.toggle('finished', done);
  $('progress-heading').textContent = view.saved_search ? 'نتایج ذخیره‌شده' : done ? view.status === 'done' ? 'نتایج جست‌وجو آماده است' : 'نتایج موجود ذخیره شده‌اند' : view.status === 'queued' ? 'جست‌وجو در صف انجام است' : 'جست‌وجوی شما در حال انجام است';
  $('progress-message').textContent = view.status === 'queued' ? `نوبت ${number(view.queue_position)} در صف؛ جست‌وجوها به ترتیب انجام می‌شوند.` : view.message;
  $('found-count').textContent = number(result?.count || p.locations || 0);
  $('stop-search').hidden = done || !meta?.stop_enabled;
  $('stop-search').disabled = stopping || Boolean(p.stop_requested);
  $('stop-search').textContent = stopping || p.stop_requested ? 'در حال توقف…' : 'توقف جست‌وجو';
  for (const phase of ['queue','discovery','enrichment','done']) {
    const e = $('step-' + phase); e.className = '';
    if (done) e.className = 'finished';
    else if (phase === 'queue' && view.status !== 'queued') e.className = 'finished';
    else if (phase === 'queue' && view.status === 'queued' || phase === p.phase) e.className = 'active';
  }
  if (done) {
    stopUpdates(); $('live-status').textContent = view.saved_search ? 'فهرست ذخیره‌شده' : 'پایان این نوبت';
    if (!view.saved_search && savedLoadedRevision !== `${view.id}:${view.updated_at}`) {
      savedLoadedRevision = `${view.id}:${view.updated_at}`; loadSavedSearches().catch(()=>{});
    }
    $('progress-note').hidden = view.status === 'done';
    $('progress-note').textContent = view.status === 'done' ? '' : 'نتایج جمع‌آوری‌شده حفظ شده‌اند.';
    tg?.disableClosingConfirmation?.();
  } else {
    $('progress-note').hidden = false;
    $('progress-note').textContent = 'حداکثر زمان جست‌وجو ۱۵ دقیقه است. اگر ۵ دقیقه مکان جدیدی پیدا نشود، جست‌وجو پایان می‌یابد. نتایج تدریجی نمایش داده می‌شوند؛ بستن برنامه جست‌وجو را متوقف نمی‌کند.';
  }
  $('results').hidden = !result && !done;
  const city = meta?.cities.find(c=>c.id === view.city);
  $('results-context').textContent = `${view.query} · ${city?.name || view.city}${view.saved_search ? ' · ذخیره‌شده در ' + new Date(view.saved_at * 1000).toLocaleDateString('fa-IR') : ''}`;
  $('result-count').textContent = number(result?.count || 0);
  $('empty').hidden = !done || Boolean(result?.count);
  if (!result?.count && done && view.status !== 'done') {
    $('empty').querySelector('h3').textContent = 'این نوبت نتیجه‌ای ثبت نشد';
    $('empty').querySelector('p').textContent = 'سرویس یا منبع موقتاً در دسترس نبود. در نوبت بعدی دوباره تلاش کنید.';
  }
  const c = result?.coverage;
  $('coverage').hidden = !c || !done;
  if (c && done) $('coverage').textContent = `نتایج این نوبت محدود هستند و فهرست جامع همه مکان‌ها نیستند.${c.pending_tiles ? ` ${number(c.pending_tiles)} بخش جست‌وجو باقی مانده است.` : ''}${result?.enrichment?.limited_collections || result?.enrichment?.pending_jobs ? ' بخشی از جزئیات، نظرات یا رسانه‌ها نیز محدود مانده است.' : ''} ارتباط هر مکان با عبارت جست‌وجو را بررسی کنید.`;
  const revision = `${view.updated_at}:${result?.count || 0}:${activeSort}`;
  if (revision !== lastRevision) {
    if (activeSort !== 'reputation' && !sorted && result) { refreshJob().catch(()=>renderCards()); }
    else { lastRevision = revision; renderCards(); }
  }
  countdown();
}
function listSection(parent, heading, values) {
  if (!values?.length) return;
  parent.append(elem('div', heading, 'detail-heading'));
  const ul = elem('ul', null, 'detail-list');
  for (const value of values.slice(0, 30)) ul.append(elem('li', typeof value === 'string' ? value : JSON.stringify(value)));
  parent.append(ul);
}
function flattenFacts(value, prefix = '', output = []) {
  if (output.length >= 30 || value == null) return output;
  if (Array.isArray(value)) for (const v of value.slice(0,20)) flattenFacts(v,prefix,output);
  else if (typeof value === 'object') {
    if (value.label || value.name || value.title) {
      const label = value.label || value.name || value.title;
      output.push(`${prefix}${label}${value.available === false ? ' · موجود نیست' : ''}`);
      if (value.items) flattenFacts(value.items, '', output);
    } else for (const [k,v] of Object.entries(value).slice(0,20)) if (!/id|source|observed|raw|index|key/.test(k)) flattenFacts(v, '', output);
  } else output.push(prefix + String(value));
  return output;
}
function card(place, index) {
  const article = elem('article', null, 'place'); article.dataset.id = place.id;
  const top = elem('div', null, 'place-top'), titles = elem('div');
  top.append(elem('span', number(index+1), 'place-index'));
  titles.append(elem('h3', place.title || place.local_title || 'مکان بدون عنوان'));
  const categories = place.categories || [];
  titles.append(elem('div', categories.map(c=>typeof c==='string'?c:c.label||c.name||'').filter(Boolean).join(' · ') || place.type_title || 'دسته‌بندی ثبت نشده', 'category'));
  top.append(titles); article.append(top);
  const rating = elem('div', null, 'rating');
  const count = place.vote_count ?? place.ranking?.rating_count;
  if (place.rating != null) rating.append(elem('span','★','star'),elem('b',number(place.rating)),elem('small',count != null ? `از ${number(count)} رأی` : 'تعداد رأی نامشخص'));
  else rating.append(elem('small','امتیاز عمومی ثبت نشده'));
  article.append(rating, elem('p',place.address || place.local_address || 'نشانی در داده موجود نیست','place-address'));
  const badges=elem('div',null,'badges');
  if (place.status_text || place.open_state_label) badges.append(elem('span',place.status_text || place.open_state_label,'badge'));
  if (place.query_relevance?.status !== 'direct_evidence') badges.append(elem('span','ارتباط با عبارت نیاز به بررسی دارد','badge review'));
  if (place.ranking?.distance_km != null) badges.append(elem('span',`${number(place.ranking.distance_km)} کیلومتر از مرکز شهر`,'badge'));
  if (place.ranking?.adjusted_rating != null) badges.append(elem('span',`امتیاز تعدیل‌شده ${number(place.ranking.adjusted_rating)}`,'badge'));
  article.append(badges);
  const actions=elem('div',null,'card-actions');
  for (const a of [actionLink('باز کردن نقشه ↗',place.map_url,'map'),actionLink('تماس',place.phone||place.phones?.[0],'',true),actionLink('وب‌سایت ↗',place.website)]) if(a) actions.append(a);
  article.append(actions);
  const details = elem('details'); details.append(elem('summary','جزئیات، ساعت کار و نظرات'));
  const content = elem('div'); details.append(content);
  details.addEventListener('toggle',()=>{
    if(!details.open || details.dataset.loaded) return;
    details.dataset.loaded='1';
    const days={Monday:'دوشنبه',Tuesday:'سه‌شنبه',Wednesday:'چهارشنبه',Thursday:'پنج‌شنبه',Friday:'جمعه',Saturday:'شنبه',Sunday:'یکشنبه'};
    listSection(content,'ساعات کار',place.opening_hours?.map(h=>`${days[h.day]||h.day||''} · ${(h.hours||[]).join('، ')}`));
    listSection(content,'خدمات و امکانات',flattenFacts(place.attributes || place.services || place.about));
    if (place.price_range || place.price_level) listSection(content,'قیمت منتشرشده',[place.price_range || place.price_level]);
    if(place.menu_items?.length)listSection(content,'موارد منو',place.menu_items.map(item=>item.name).filter(Boolean));
    const reviews=place.reviews||[];
    if(reviews.length){ content.append(elem('div',`${number(reviews.length)} رأی یا نظر دریافت‌شده${reviews.length>10?' · نمایش ۱۰ مورد اول':''}`,'detail-heading'));
      for (const review of reviews.slice(0,10)){
        const r=elem('div',null,'review-card');
        r.append(elem('div',`${review.author_name||review.author?.name||'کاربر گوگل'}${review.rating != null?' · '+number(review.rating)+' ★':''}`,'review-author'));
        const original=review.original_text||review.text||review.translated_text||review.rendered_text;
        r.append(elem('p',original||'این مورد فقط امتیاز دارد و متن نظر موجود نیست.'));
        const owner=review.owner_response?.text||review.owner_response;
        if(owner)r.append(elem('p','پاسخ مالک: '+(typeof owner==='string'?owner:JSON.stringify(owner)),'owner'));
        content.append(r);
      }
    }
    const photos=place.photos||[];
    if(photos.length){content.append(elem('div','رسانه‌های عمومی','detail-heading'));const links=elem('div',null,'photo-links');
      photos.slice(0,6).forEach((p,i)=>{const a=actionLink(`رسانه ${number(i+1)} ↗`,p.url||p.image_url);if(a)links.append(a);});content.append(links);
    }
    if(Array.isArray(place.popular_times)&&place.popular_times.length){
      const dayNames={1:'دوشنبه',2:'سه‌شنبه',3:'چهارشنبه',4:'پنج‌شنبه',5:'جمعه',6:'شنبه',7:'یکشنبه'};
      const peaks=place.popular_times.map(day=>{
        const valid=(day.slots||[]).filter(slot=>Number.isFinite(slot.relative_busyness)&&slot.relative_busyness>0);
        if(!valid.length)return null;
        const peak=valid.reduce((a,b)=>a.relative_busyness>=b.relative_busyness?a:b);
        return `${dayNames[day.day_number]||'روز'} · اوج نسبی ساعت ${number(peak.hour)} (${number(peak.relative_busyness)} از ۱۰۰)`;
      }).filter(Boolean);
      listSection(content,'ساعت اوج شلوغی در هر روز',peaks);
      content.append(elem('p','این شاخص نسبت به اوج هفتگی همان مکان است؛ تعداد مشتری یا فروش را نشان نمی‌دهد.','quiet'));
    }
    if(place.latitude!=null&&place.longitude!=null){const coord=new Intl.NumberFormat('fa-IR',{maximumFractionDigits:6});listSection(content,'مختصات',[`${coord.format(place.latitude)}، ${coord.format(place.longitude)}`]);}
    const collections=Object.values(place.collections||{});
    if(collections.some(c=>c.status==='limited'||c.status==='pending'))content.append(elem('p','بخشی از جزئیات یا نظرات این مکان هنوز محدود یا تکمیل‌نشده است.','quiet'));
    if(!place.opening_hours?.length&&!reviews.length&&!photos.length)content.append(elem('p','جزئیات بیشتر هنوز دریافت نشده یا در منبع منتشر نشده است.','quiet'));
  });
  article.append(details);return article;
}
function renderCards() {
  const filter=$('filter').value.trim().toLocaleLowerCase();
  const places=(current?.result?.locations||[]).filter(p=>`${p.title||''} ${p.address||''} ${(p.categories||[]).join(' ')}`.toLocaleLowerCase().includes(filter));
  const opened=new Set(Array.from($('cards').querySelectorAll('article')).filter(a=>a.querySelector('details')?.open).map(a=>a.dataset.id));
  const fragment=document.createDocumentFragment();
  places.slice(0,visible).forEach((p,i)=>{const c=card(p,i);if(opened.has(p.id))c.querySelector('details').open=true;fragment.append(c);});
  $('cards').replaceChildren(fragment);$('more').hidden=places.length<=visible;
  if(filter&&!places.length)$('cards').append(elem('p','در نتایج موجود موردی با این فیلتر پیدا نشد.','quiet'));
}
$('search-form').addEventListener('submit',async event=>{
  event.preventDefault();if(!authenticated||pending||restoringMaps)return;
  alertMessage('');pending=true;countdown();
  try{
    const data=await api('/api/search',{method:'POST',body:JSON.stringify({city:document.querySelector('input[name=city]:checked').value,query:$('query').value.trim()})});
    stopUpdates();savedMode=false;stopping=false;jobId=data.job_id;nextAt=data.next_at;updateQuota(data);visible=20;lastRevision='';$('filter').value='';current=null;
    await refreshJob();connectStream();tg?.enableClosingConfirmation?.();tg?.HapticFeedback?.notificationOccurred('success');
    $('progress').scrollIntoView({behavior:'smooth',block:'nearest'});
  }catch(e){alertMessage(e.message);updateQuota(e.data);if(e.data?.next_at)nextAt=e.data.next_at;if(e.data?.job_id){savedMode=false;jobId=e.data.job_id;await refreshJob();connectStream();}}
  finally{pending=false;countdown();}
});
$('stop-search').addEventListener('click', async()=>{
  if (!jobId || savedMode || stopping || terminal.has(current?.status)) return;
  const id = jobId; stopping = true; $('stop-search').disabled = true;
  $('stop-search').textContent = 'در حال توقف…'; alertMessage('');
  try { updateView(await api(`/api/jobs/${encodeURIComponent(id)}/stop`, {method:'POST', body:'{}'})); }
  catch(e) { alertMessage(e.message); }
  finally { stopping = false; if (id === jobId && current) updateView(current); }
});
async function loadSavedSearches() {
  if (!authenticated || !meta?.saved_searches_enabled || savedLoading) return;
  savedLoading = true;
  try {
    const data = await api('/api/saved-searches');
    const options = $('saved-search-options'); options.replaceChildren();
    for (const item of data.searches || []) {
      const city = meta.cities.find(c=>c.id === item.city)?.name || item.city;
      const b = elem('button', `${item.query} · ${city} · ${number(item.count)} نتیجه`, 'saved-search-option');
      b.type = 'button'; b.title = 'مشاهدهٔ نتایج ذخیره‌شده؛ بدون شروع جست‌وجوی تازه';
      b.addEventListener('click', async()=>{
        if (pending || current && !terminal.has(current.status)) return;
        pending = true; countdown(); alertMessage('');
        try {
          const view = await api(`/api/saved-searches/${encodeURIComponent(item.id)}?ranking=${activeSort}`);
          stopUpdates(); savedMode = true; jobId = item.id; lastRevision = ''; visible = 20;
          $('query').value = item.query; $('filter').value = '';
          const selected = document.querySelector(`input[name="city"][value="${item.city}"]`); if(selected)selected.checked=true;
          updateView(view, true); $('results').scrollIntoView({behavior:'smooth',block:'start'});
        } catch(e) { alertMessage(e.message); }
        finally { pending=false; countdown(); }
      });
      options.append(b);
    }
    $('saved-searches').hidden = !options.childElementCount; countdown();
  } finally { savedLoading=false; }
}
$('other-city').addEventListener('click',()=>{$('other-panel').hidden=!$('other-panel').hidden;if(!$('other-panel').hidden)$('other-input').focus();});
document.querySelectorAll('[data-query]').forEach(b=>b.addEventListener('click',()=>{$('query').value=b.dataset.query;$('query').focus();}));
$('filter').addEventListener('input',()=>{visible=20;renderCards();});
$('more').addEventListener('click',()=>{visible+=20;renderCards();});
$('sort').addEventListener('change',async()=>{activeSort=$('sort').value;visible=20;lastRevision='';
  $('ranking-note').textContent=activeSort==='visibility'?'مرتب‌سازی بر اساس تعداد رأی عمومی؛ تعداد رأی به معنی تعداد مشتری یا فروش نیست.':activeSort==='nearby'?'ترکیب امتیاز تعدیل‌شده و فاصله مستقیم از مرکز تقریبی شهر؛ زمان سفر یا مسافت مسیر نیست.':activeSort==='title'?'مرتب‌سازی الفبایی بر اساس عنوان مکان.':'رتبه‌بندی محصول بر اساس امتیاز و تعداد رأی عمومی گوگل است؛ ارزیابی قطعی کیفیت نیست.';
  try{await refreshJob();}catch(e){alertMessage(e.message);}
});
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&jobId){refreshJob().then(connectStream).catch(()=>{});}});
async function boot(){
  const shell=window.MiniAppBoot,attempt=shell?.state;if(attempt&&attempt.status!=='pending')return;
  const currentAttempt=()=>!shell||shell.current(attempt.id),options={signal:attempt?.signal};
  authenticated=false;csrf='';alertMessage('');tg?.ready?.();tg?.expand?.();shell?.theme();
  let me=null,toursV2Enabled=false;
  try{
    shell?.mark('meta-start');meta=await api('/api/meta',options);if(!currentAttempt())return;shell?.mark('meta-end');updateQuota(meta);$('bot-link').href=`https://t.me/${meta.bot_username}`;
    shell?.stage('login',attempt.id);
    if(tg?.initData){shell?.mark('session-start');await api('/api/session',{...options,method:'POST',body:JSON.stringify({init_data:tg.initData})});if(!currentAttempt())return;shell?.mark('session-end');}
    shell?.mark('me-start');try{me=await api('/api/me',options);}catch(e){if(e.status!==401||tg?.initData)throw e;}if(!currentAttempt())return;shell?.mark('me-end');
    if(me){csrf=me.csrf;nextAt=me.next_at;updateQuota(me);clockOffset=me.server_time-Date.now()/1000;authenticated=true;toursV2Enabled=me.features?.tours_v2_enabled===true;}restoringMaps=Boolean(me?.last_job_id);
    $('guest').hidden=authenticated;countdown();shell?.mapReady(attempt.id);shell?.stage('tours',attempt.id);shell?.mark('auth-ready');
    document.dispatchEvent(new CustomEvent('miniapp-ready', {detail:{authenticated,toursEnabled:Boolean(meta?.tours_enabled),toursV2Enabled,csrf,bootAttempt:attempt?.id}}));
    if(me){loadSavedSearches().catch(()=>{});if(me.last_job_id)restoreMaps(me.last_job_id,attempt);}
  }catch(e){if(!currentAttempt())return;alertMessage(e.message);shell?.fail(e.message,attempt.id);}
}
async function restoreMaps(id,attempt){
  jobId=id;window.MiniAppBoot?.mark('maps-restore-start');
  try{await refreshJob({signal:attempt?.signal});if(attempt?.signal.aborted||jobId!==id)return;if(current?.id===id){$('query').value=current.query;const selected=document.querySelector(`input[name="city"][value="${current.city}"]`);if(selected)selected.checked=true;}connectStream();window.MiniAppBoot?.mark('maps-restore-end');}
  catch(e){if(!attempt?.signal.aborted)alertMessage('بازیابی جست‌وجوی قبلی انجام نشد. '+e.message);}
  finally{if(!attempt||window.MiniAppBoot?.state.id===attempt.id){restoringMaps=false;countdown();}}
}
window.MiniAppBoot?.registerRetry(boot);tg?.onEvent?.('themeChanged',()=>window.MiniAppBoot?.theme());
setInterval(countdown,1000);boot();
