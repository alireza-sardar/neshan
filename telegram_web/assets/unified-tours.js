'use strict';
(() => {
  const $=id=>document.getElementById(id),C=window.UnifiedToursCore,A=window.UnifiedToursAdapter,tg=window.Telegram?.WebApp;
  const labels={package:'پکیج پرواز+هتل',group_tour:'تور گروهی',day_trip:'یک‌روزه',other:'سفر دیگر',
    flight:'هواپیما',train:'قطار',bus:'اتوبوس',car:'خودرو',walking:'پیاده',ferry:'کشتی',cruise:'کروز',
    BB:'صبحانه',HB:'نیم‌برد',FB:'فول‌برد',AI:'آل‌اینکلوسیو',RO:'بدون وعده',
    day_trip:'یک‌روزه',flexible:'مدت انتخابی',
    limited:'ظرفیت محدود',available:'قابل درخواست',sold_out:'تکمیل',unknown:'نیاز به تأیید',
    origin_city_id:'شهر مبدأ',origin_city:'شهر مبدأ',destination_ids:'مقصد',destination:'مقصد',date:'تاریخ',duration_buckets:'مدت سفر',duration:'مدت سفر',nights:'شب‌ها',
    trip_kinds:'نوع سفر',trip_kind:'نوع سفر',transport_modes:'حمل‌ونقل',transport:'حمل‌ونقل',meal_plans:'وعدهٔ غذایی',meal_plan:'وعدهٔ غذایی',stars_min:'ستارهٔ هتل',stars:'ستارهٔ هتل',price:'قیمت',availability:'ظرفیت'};
  labels['1_3_nights']='۱ تا ۳ شب';labels['4_7_nights']='۴ تا ۷ شب';labels['8_plus_nights']='۸ شب و بیشتر';
  const icons={flight:'M3 12l8 2 9 7 1-1-7-9 7-5-1-2-9 4-5-2-1 1 7 4-3 4 2 1 4-3z',
    bus:'M4 5a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v11h-2v2h-2v-2H8v2H6v-2H4V5zm3 0v6h10V5H7zm1 9a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm8 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    walking:'M13 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm-2 5l-3 4 2 2 2-2 1 3-4 7h2l4-6 2 2v4h2v-5l-4-4-1-3 3 2 3 1 1-2-4-1-4-3z',
    car:'M5 6h14l2 5v8h-2v-2H5v2H3v-8l2-5zm2 2l-1 3h12l-1-3H7zm0 5a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm10 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    train:'M6 2h12a2 2 0 0 1 2 2v13l-3 3h-2l2-3H7l2 3H7l-3-3V4a2 2 0 0 1 2-2zm1 3v6h10V5H7zm1 9a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm8 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    other:'M3 18h18v2H3zm2-3l5-5 4 3 5-7 2 1-6 9-5-3-4 4z'};
  let s=C.fromHash(location.hash),meta=null,facets=null,loaded=false,loading=false,nextCursor=null,serial=0;
  let searchAbort=null,placeTimer=null,selectedDestination=null,activeTab=false,priorScroll=0,detailOpen=false,warningDismissed=false;
  let lastResponse=null,lastCount=0;
  function contrast(a,b){const channel=c=>{c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4;};const light=v=>{const m=/^#([a-f0-9]{6})$/i.exec(v||'');if(!m)return null;const n=parseInt(m[1],16);return .2126*channel(n>>16)+.7152*channel((n>>8)&255)+.0722*channel(n&255);};const x=light(a),y=light(b);return x==null||y==null?0:(Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
  function applyTheme(){if(!tg?.initData)return;const root=document.documentElement;root.dataset.telegramDark=String(tg.colorScheme==='dark');root.dataset.telegramLight=String(tg.colorScheme==='light');const p=tg.themeParams||{};
    const bg=p.bg_color,surface=p.secondary_bg_color||p.bg_color,txt=p.text_color,link=p.link_color;
    if(bg&&surface&&txt&&contrast(txt,bg)>=4.5&&contrast(txt,surface)>=4.5){root.style.setProperty('--bg',bg);root.style.setProperty('--surface',surface);root.style.setProperty('--text',txt);if(link&&contrast(link,surface)>=4.5)root.style.setProperty('--accent',link);}
  }
  applyTheme();tg?.onEvent?.('themeChanged',applyTheme);
  function el(tag,text,className){const x=document.createElement(tag);if(text!=null)x.textContent=String(text);if(className)x.className=className;return x;}
  function safeLink(value){try{const u=new URL(value);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password?u.href:null;}catch{return null;}}
  function icon(mode){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.classList.add('transport-icon');const path=document.createElementNS('http://www.w3.org/2000/svg','path');path.setAttribute('d',icons[mode]||icons.other);svg.append(path);return svg;}
  function updateHash(){history.replaceState(null,'',location.pathname+location.search+C.hashState(s));}
  function showTab(tours){activeTab=tours;$('tours-view').hidden=!tours;$('map-view').hidden=tours;$('tours-tab').setAttribute('aria-selected',String(tours));$('map-tab').setAttribute('aria-selected',String(!tours));$('tours-tab').tabIndex=tours?0:-1;$('map-tab').tabIndex=tours?-1:0;if(tours&&loaded&&!lastResponse)load(false);}
  function setState(patch,refresh=true){s=C.state({...s,...patch});updateHash();renderSelections();if(refresh&&loaded)load(false);}
  function option(id,text){const x=el('option',text);x.value=id;return x;}
  function inputValue(id){return $(id).value.trim()||null;}
  function readHeader(){const from=inputValue('u-date-from'),to=inputValue('u-date-to');setState({origin_city_id:inputValue('u-origin'),date_from:from,date_to:to,include_on_request_dates:$('u-on-request').checked},false);}
  function titleFor(item){return labels[item]||item;}
  function chip(text,active,click,count){const b=el('button',text+(count!=null?' · '+C.num(count):''),'unified-chip'+(active?' selected':''));b.type='button';b.setAttribute('aria-pressed',String(active));b.addEventListener('click',click);return b;}
  function toggleArray(key,id){const values=new Set(s[key]);values.has(id)?values.delete(id):values.add(id);setState({[key]:[...values]});}
  function renderQuick(){const kinds=$('u-kind-chips');kinds.replaceChildren();for(const x of facets?.trip_kinds||[]){if(x.id==='other')continue;const b=chip(titleFor(x.id),s.trip_kinds.includes(x.id),()=>toggleArray('trip_kinds',x.id),x.count);if(!x.count&&!s.trip_kinds.includes(x.id)){b.disabled=true;b.title='با فیلترهای فعلی نتیجه‌ای ندارد';}kinds.append(b);}
    const agencies=$('u-agency-chips');agencies.replaceChildren();if((meta?.agencies||[]).length>8){agencies.append(chip('آژانس‌ها ('+C.num(meta.agencies.length)+')',s.agency_ids.length>0,()=>openSheet('u-agencies')));return;}
    for(const a of meta?.agencies||[])agencies.append(chip(a.name_fa,s.agency_ids.includes(a.id),()=>toggleArray('agency_ids',a.id),lastResponse?.agency_counts?.[a.id]??a.current_count));
  }
  function agencySheet(){const list=$('u-agency-list');list.replaceChildren();const q=$('u-agency-find').value.trim();for(const a of meta?.agencies||[]){if(q&&!a.name_fa.includes(q))continue;const label=el('label',null,'agency-option'),box=el('input');box.type='checkbox';box.checked=s.agency_ids.includes(a.id);box.addEventListener('change',()=>toggleArray('agency_ids',a.id));label.append(box,el('span',a.name_fa),el('small',C.num(lastResponse?.agency_counts?.[a.id]??a.current_count)));list.append(label);}}
  function activeNames(){const pairs=[];
    for(const id of s.agency_ids)pairs.push(['agency_ids',id,meta?.agencies.find(a=>a.id===id)?.name_fa||id]);
    for(const id of s.trip_kinds)pairs.push(['trip_kinds',id,titleFor(id)]);
    for(const id of s.destination_ids)pairs.push(['destination_ids',id,selectedDestination?.name_fa||facets?.destinations?.find(x=>x.id===id)?.name_fa||'مقصد']);
    if(s.origin_city_id)pairs.push(['origin_city_id',null,'مبدأ: '+($('u-origin').selectedOptions[0]?.textContent||'')]);
    if(s.date_from||s.date_to)pairs.push(['date',null,'تاریخ سفر']);
    for(const key of ['duration_buckets','transport_modes','meal_plans','availability'])for(const id of s[key])pairs.push([key,id,titleFor(id)]);
    for(const key of ['stars_min','nights_min','nights_max','price_min_irr','price_max_irr'])if(s[key]!=null)pairs.push([key,null,(labels[key]||key)+': '+C.digit(s[key])]);
    if(s.match_mode==='strict')pairs.push(['match_mode',null,'فقط کاملاً منطبق']);
    return pairs;
  }
  function removeFilter(key,id){if(key==='date'){setState({date_from:null,date_to:null});$('u-date-from').value='';$('u-date-to').value='';}
    else if(Array.isArray(s[key]))setState({[key]:s[key].filter(x=>x!==id)});
    else setState({[key]:key==='match_mode'?'relaxed':null});
    if(key==='destination_ids'){$('u-destination').value='';selectedDestination=null;}
    if(key==='origin_city_id')$('u-origin').value='';}
  function renderActive(){const holder=$('u-active');holder.replaceChildren();const pairs=activeNames();for(const [key,id,label] of pairs){const b=el('button',label+' ×','active-filter');b.type='button';b.setAttribute('aria-label','حذف فیلتر '+label);b.addEventListener('click',()=>removeFilter(key,id));holder.append(b);}$('u-clear-all').hidden=!pairs.length;$('u-filter-badge').textContent=C.num(pairs.filter(x=>!['agency_ids','trip_kinds','destination_ids','origin_city_id','date'].includes(x[0])).length);}
  function renderSelections(){renderQuick();renderActive();agencySheet();$('u-on-request').checked=s.include_on_request_dates;$('u-origin').value=s.origin_city_id||'';$('u-date-from').value=s.date_from||'';$('u-date-to').value=s.date_to||'';$('u-sort').value=s.sort;updateDateNote();}
  function updateDateNote(){const from=s.date_from,to=s.date_to;const f=value=>value?new Intl.DateTimeFormat('fa-IR-u-ca-persian',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}).format(new Date(value+'T12:00:00Z')):'';$('u-date-note').textContent=from||to?['از '+f(from),'تا '+f(to)].filter(x=>!x.endsWith(' ')).join(' · '):'تاریخ انتخابی به تقویم شمسی نمایش داده می‌شود.';}
  function facetGroup(title,key,values,selected,change){const group=el('fieldset',null,'facet-group');group.append(el('legend',title));const wrap=el('div',null,'facet-options');for(const x of values){const label=el('label',null,'facet-option'),box=el('input');box.type='checkbox';box.checked=selected(x);box.disabled=x.count===0&&!box.checked;box.addEventListener('change',()=>change(x.id,box.checked));label.append(box,el('span',titleFor(x.id)),el('small',x.count==null?'—':C.num(x.count)));if(box.disabled){label.title='با فیلترهای فعلی نتیجه‌ای ندارد';label.append(el('em','بدون نتیجه'));}else if(x.count==null)label.title='تعداد این گزینه در قرارداد فعلی ارائه نشده است';wrap.append(label);}group.append(wrap);return group;}
  function createLabeledInput(labelText,id,type,placeholder){const label=el('label',labelText,'facet-field');const input=el('input');input.id=id;input.type=type;if(placeholder)input.placeholder=placeholder;if(type==='text')input.inputMode='numeric';label.append(input);return label;}
  function renderAdvanced(){const root=$('u-facet-fields');root.replaceChildren();
    for(const [title,key,name] of [['مدت سفر','duration_buckets','duration_buckets'],['وسیلهٔ سفر','transport_modes','transport_modes'],['وعدهٔ غذایی','meal_plans','meal_plans'],['وضعیت ظرفیت','availability','availability']]){
      const choices=name==='availability'?['available','limited','sold_out'].map(id=>({id,count:null})):facets?.[name]||[];
      root.append(facetGroup(title,key,choices,x=>s[key].includes(x.id),(id,checked)=>{const values=new Set(s[key]);checked?values.add(id):values.delete(id);s[key]=[...values];renderActive();}));
    }
    root.append(facetGroup('حداقل ستارهٔ هتل','stars_min',facets?.stars||[],x=>Number(s.stars_min)===Number(x.id),(id,checked)=>{s.stars_min=checked?Number(id):null;renderActive();}));
    const range=el('fieldset',null,'facet-group');range.append(el('legend','قیمت و مدت'));const grid=el('div',null,'facet-grid');
    for(const [label,id,value] of [['کمترین قیمت هر نفر (تومان)','u-min-price',s.price_min_irr],['بیشترین قیمت هر نفر (تومان)','u-max-price',s.price_max_irr],['حداقل شب','u-min-night',s.nights_min],['حداکثر شب','u-max-night',s.nights_max]]){
      const item=createLabeledInput(label,id,'text','مثلاً ۵۰۰۰۰۰۰');item.querySelector('input').value=value==null?'':id.includes('price')?C.decimalText(value,true):C.digit(value);grid.append(item);
    }
    range.append(grid,el('p','قیمت‌ها بر پایهٔ نرخ منتشرشدهٔ هر نفر هستند؛ هزینه‌های اضافی ممکن است جدا باشند.','facet-note'));root.append(range);
    const strict=el('label',null,'toggle-line strict-toggle'),box=el('input');box.type='checkbox';box.id='u-strict';box.checked=s.match_mode==='strict';strict.append(box,el('span','فقط نتایج کاملاً منطبق'));root.append(strict);
    $('u-show-results').textContent='نمایش '+C.num(lastCount)+' نتیجه';
  }
  function readAdvanced(){const parse=id=>{const v=C.latin($(id).value);return /^\d+$/.test(v)?Number(v):null;};const price=id=>{const v=C.latin($(id).value);if(!/^\d+(?:\.\d+)?$/.test(v))return null;const [whole,fraction='']=v.split('.');const digits=(BigInt(whole)*10n+BigInt((fraction+'0')[0])).toString(),rest=fraction.slice(1).replace(/0+$/,'');return rest?digits+'.'+rest:digits;};
    setState({price_min_irr:price('u-min-price'),price_max_irr:price('u-max-price'),nights_min:parse('u-min-night'),nights_max:parse('u-max-night'),match_mode:$('u-strict').checked?'strict':'relaxed'},false);
  }
  function openSheet(id){if(id==='u-filters')renderAdvanced();else agencySheet();$(id).showModal();}
  function closeSheet(id){$(id).close();if(id==='u-agencies')load(false);}
  function relative(value){if(!value)return 'زمان بررسی نامشخص';const hours=Math.max(0,Math.floor((Date.now()-Date.parse(value))/3600000));return hours<1?'به‌روزرسانی کمتر از یک ساعت پیش':hours<24?'به‌روزرسانی '+C.num(hours)+' ساعت پیش':'به‌روزرسانی '+C.num(Math.floor(hours/24))+' روز پیش';}
  function routeLine(result,expanded=false){const route=result.route,origin=route.origin.city?.name_fa,stops=route.stops||[];const box=el('div',null,'offer-route');
    if(!origin&&route.origin.meeting_point){box.append(el('span','محل حرکت: '+route.origin.meeting_point));if(stops.length)box.append(el('span',' ← '));}
    else box.append(el('bdi',origin||'مبدأ نامشخص'));
    const shown=expanded?stops:stops.slice(0,3);for(const stop of shown)box.append(el('span',' ← '),el('bdi',stop.name_fa));
    if(!expanded&&stops.length>3)box.append(el('span',' · '+C.num(stops.length)+' توقف'));
    if((expanded||stops.length<=3)&&route.return_to_origin&&origin)box.append(el('span',' ← '),el('bdi',origin));
    return box;
  }
  function transportRow(modes){const row=el('div',null,'transport-row');if(!modes?.length){row.append(el('span','وسیلهٔ سفر نامشخص'));return row;}for(const m of modes){const group=el('span',null,'transport-item');group.append(icon(m),el('span',titleFor(m)));row.append(group);}return row;}
  function card(result){const article=el('article',null,'unified-card');const opener=el('button',null,'card-open');opener.type='button';opener.setAttribute('aria-label','جزئیات '+result.title);opener.addEventListener('click',()=>openDetail(result));article.append(opener);
    const top=el('div',null,'offer-top');top.append(el('span',result.agency.name_fa),el('span',titleFor(result.trip_kind),'kind-tag'));article.append(top,el('h3',result.title,'offer-title'));
    let expanded=false;const route=el('div',null,'route-wrap');route.append(routeLine(result));article.append(route);
    const imageUrl=safeLink(typeof result.image==='string'?result.image:result.image?.url);if(imageUrl){const img=el('img',null,'offer-image');img.src=imageUrl;img.alt='تصویر '+result.title;img.loading='lazy';img.decoding='async';article.append(img);}
    if(result.route.stops.length>3){const b=el('button','نمایش همهٔ توقف‌ها','inline-expand');b.type='button';b.setAttribute('aria-expanded','false');b.addEventListener('click',e=>{e.stopPropagation();expanded=!expanded;route.replaceChildren(routeLine(result,expanded));b.textContent=expanded?'بستن مسیر':'نمایش همهٔ توقف‌ها';b.setAttribute('aria-expanded',String(expanded));});article.append(b);}
    const facts=el('div',null,'offer-facts');facts.append(el('span',C.dateLabel(result.date)),el('span',C.durationLabel(result.duration)));article.append(facts,transportRow(result.transport_modes));
    const price=el('div',null,'offer-price');price.append(el('span',C.priceLabel(result.price)),el('strong',C.money(result.price)));if(result.price.original?.currency==='IRR'&&result.price.kind!=='exact')price.append(el('small','نرخ پایه؛ هزینه‌های دیگر ممکن است جدا باشد'));article.append(price);
    const lower=el('div',null,'offer-lower'),status=result.availability.status;lower.append(el('span',titleFor(status),'availability '+(status==='limited'?'is-limited':status==='sold_out'?'is-sold':'is-available')));
    if(result.match.matched.length)lower.append(el('span','✓ '+result.match.matched.map(titleFor).join('، '),'match-known'));
    if(result.match.unknown.length){const b=el('button','؟ '+result.match.unknown.map(titleFor).join('، '),'match-unknown');b.type='button';b.title='این آژانس اطلاعات '+result.match.unknown.map(titleFor).join('، ')+' را منتشر نکرده است';b.addEventListener('click',e=>{e.stopPropagation();b.textContent=b.title;});lower.append(b);}article.append(lower,el('p',relative(result.freshness?.listing_checked_at||result.freshness?.checked_at),'freshness'));
    return article;
  }
  function showWarning(warnings){const box=$('u-warning');box.replaceChildren();if(!warnings?.length||warningDismissed){box.hidden=true;return;}for(const w of warnings){const agency=meta?.agencies.find(a=>a.id===w.agency_id)?.name_fa||w.agency_id;box.append(el('span',agency+': '+(w.message||'اطلاعات این آژانس موقتاً در دسترس نیست.')));}const close=el('button','بستن');close.type='button';close.addEventListener('click',()=>{warningDismissed=true;box.hidden=true;});box.append(close);box.hidden=false;}
  function errorMessage(message,refresh=false){const box=$('u-error');box.replaceChildren(el('span',message));const button=el('button',refresh?'به‌روزرسانی نتایج':'تلاش دوباره');button.type='button';button.addEventListener('click',()=>load(false));box.append(button);box.hidden=false;}
  function limitingFilter(){const active=activeNames();if(!active.length)return null;let winner=active[0],smallest=Infinity;for(const entry of active){const [key,id]=entry;const source=key==='destination_ids'?facets?.destinations:key==='trip_kinds'?facets?.trip_kinds:key==='agency_ids'?meta?.agencies:null;const x=source?.find(v=>v.id===id);const count=x?.count??x?.current_count;if(count!=null&&count<smallest){winner=entry;smallest=count;}}return winner;}
  function showEmpty(){const box=$('u-empty');const worst=limitingFilter();$('u-empty-reason').textContent=worst?'فیلتر «'+worst[2]+'» بیشترین محدودیت را ایجاد کرده است.':'فیلتر دیگری را امتحان کنید.';$('u-remove-limiting').hidden=!worst;$('u-remove-limiting').onclick=worst?()=>removeFilter(worst[0],worst[1]):null;box.hidden=false;}
  async function load(append=false){if(loading||!loaded)return;loading=true;const id=++serial;const cursor=append?nextCursor:null;if(!append){$('u-error').hidden=true;$('u-empty').hidden=true;$('u-results').replaceChildren();nextCursor=null;}
    let timer=setTimeout(()=>{if(id===serial)$('u-skeleton').hidden=false;},300);$('u-more').disabled=true;
    try{const response=await A.search({...s,cursor});if(id!==serial)return;lastResponse=response;lastCount=response.total;facets=response.facets||facets;nextCursor=response.next_cursor;
      $('u-count').textContent=C.num(response.total)+' پیشنهاد از '+C.num(meta?.agencies.length||0)+' آژانس';showWarning(response.warnings);
      const fragment=document.createDocumentFragment();for(const result of response.results)fragment.append(card(result));$('u-results').append(fragment);
      if(!response.total)showEmpty();$('u-more').hidden=!nextCursor;renderQuick();renderActive();if($('u-filters').open)renderAdvanced();
    }catch(e){if(id!==serial)return;errorMessage(e.status===409?'نتایج به‌روز شد. جست‌وجو را تازه کنید.':e.message,e.status===409);nextCursor=null;$('u-more').hidden=true;}
    finally{clearTimeout(timer);$('u-skeleton').hidden=true;$('u-more').disabled=false;loading=false;}
  }
  function detailSection(title,items,render){if(!items?.length)return null;const section=el('section',null,'detail-section');section.append(el('h3',title));const list=el('div',null,'detail-items');for(const item of items)list.append(render(item));section.append(list);return section;}
  function renderDetail(detail,selected){const root=$('tour-detail');root.replaceChildren();const agency=el('p',detail.agency?.name_fa||selected.agency.name_fa,'detail-agency');root.append(agency);
    const source=safeLink(detail.source_url||selected.source_url);if(source){const a=el('a','مشاهده در وب‌سایت آژانس ↗','source-link');a.href=source;a.target='_blank';a.rel='noopener noreferrer';root.append(a);}
    if(detail.offers?.length>1){const label=el('label','انتخاب حرکت یا پیشنهاد','detail-picker'),select=el('select');for(const offer of detail.offers){const op=option(offer.offer_id,C.dateLabel(offer.date)+' · '+C.money(offer.price));select.append(op);}select.value=detail.selected_offer_id||detail.preselected_offer_id||selected.offer_id;select.addEventListener('change',()=>{const found=detail.offers.find(x=>x.offer_id===select.value);if(found)renderDetail({...detail,selected_offer_id:select.value},found);});label.append(select);root.append(label);}
    const summary=el('div',null,'detail-summary');summary.append(el('strong',C.dateLabel(selected.date)),el('span',C.durationLabel(selected.duration)),el('span',C.priceLabel(selected.price)+' · '+C.money(selected.price)));root.append(summary);
    for(const section of [detailSection('برنامهٔ سفر',detail.itinerary_days||detail.itinerary,x=>{const item=el('div',null,'detail-item');item.append(el('strong',(x.day_number?'روز '+C.num(x.day_number)+' · ':'')+(x.title||'برنامهٔ سفر')),el('p',x.description||''));return item;}),
      detailSection('هتل‌ها',detail.hotels,x=>el('p',[x.name||x.name_fa,x.city||x.location?.city,(x.stars??x.star_rating)!=null?C.num(x.stars??x.star_rating)+' ستاره':null].filter(Boolean).join(' · '),'detail-item')),
      detailSection('خدمات',detail.services,x=>el('p',x.description+(x.inclusion_status==='excluded'?' · شامل نیست':''),'detail-item'))])if(section)root.append(section);
    if(selected.capabilities?.live_quote){const block=el('section',null,'detail-section');block.append(el('h3','استعلام زنده'),el('p','برای دریافت نرخ زنده، تاریخ و ترکیب مسافران را انتخاب کنید. استعلام تنها برای گزینه‌های پشتیبانی‌شده فعال می‌شود.'));const button=el('button','استعلام زنده پس از اتصال قرارداد نهایی','secondary');button.disabled=true;block.append(button);root.append(block);}
    else root.append(el('p','استعلام زنده برای این پیشنهاد پشتیبانی نمی‌شود؛ قیمت و ظرفیت را با آژانس تأیید کنید.','detail-note'));
  }
  async function openDetail(result){priorScroll=window.scrollY;detailOpen=true;const dialog=$('tour-dialog');$('tour-detail-title').textContent=result.title;$('tour-detail').replaceChildren(el('p','در حال دریافت جزئیات…'));dialog.showModal();tg?.BackButton?.show?.();try{renderDetail(await A.detail(result.tour_id,result.offer_id,s),result);}catch(e){$('tour-detail').replaceChildren(el('p',e.message));}}
  function closeDetail(){if($('tour-dialog').open)$('tour-dialog').close();}
  function onBack(){if(detailOpen){closeDetail();return;}if($('u-filters').open){closeSheet('u-filters');return;}if($('u-agencies').open){closeSheet('u-agencies');return;}showTab(false);history.replaceState(null,'',location.pathname+location.search+'#map');}
  async function init(){if(loaded)return;loaded=true;
    try{meta=await A.meta();facets=meta.facets;const origin=$('u-origin');for(const x of facets.origin_cities||[])origin.append(option(x.id,x.name_fa+' · '+C.num(x.count)));renderSelections();await load(false);}catch(e){errorMessage(e.message);}
  }
  $('map-tab').addEventListener('click',()=>{showTab(false);history.replaceState(null,'',location.pathname+location.search+'#map');});
  $('tours-tab').addEventListener('click',()=>{showTab(true);updateHash();});
  document.querySelector('.app-tabs').addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) {e.preventDefault();const tours=e.key==='End'||e.key==='ArrowLeft';showTab(tours);(tours?$('tours-tab'):$('map-tab')).focus();}});
  $('unified-form').addEventListener('submit',e=>{e.preventDefault();readHeader();load(false);});
  $('u-sort').addEventListener('change',()=>setState({sort:$('u-sort').value}));
  $('u-more').addEventListener('click',()=>load(true));
  $('u-clear-all').addEventListener('click',()=>{selectedDestination=null;$('u-destination').value='';setState(C.defaults);});
  $('u-advanced-open').addEventListener('click',()=>openSheet('u-filters'));
  $('u-show-results').addEventListener('click',()=>{readAdvanced();closeSheet('u-filters');load(false);});
  $('u-reset-advanced').addEventListener('click',()=>{setState({duration_buckets:[],transport_modes:[],meal_plans:[],availability:[],stars_min:null,price_min_irr:null,price_max_irr:null,nights_min:null,nights_max:null,match_mode:'relaxed'},false);renderAdvanced();});
  $('u-agency-done').addEventListener('click',()=>closeSheet('u-agencies'));
  $('u-agency-find').addEventListener('input',agencySheet);
  document.querySelectorAll('.sheet-close').forEach(b=>b.addEventListener('click',()=>closeSheet(b.dataset.close)));
  $('tour-close').addEventListener('click',closeDetail);$('tour-dialog').addEventListener('close',()=>{detailOpen=false;tg?.BackButton?.hide?.();window.scrollTo(0,priorScroll);});
  tg?.BackButton?.onClick?.(onBack);
  const destination=$('u-destination');destination.addEventListener('input',()=>{clearTimeout(placeTimer);searchAbort?.abort();selectedDestination=null;setState({destination_ids:[]},false);const q=destination.value.trim();if(!q){$('u-place-list').hidden=true;destination.setAttribute('aria-expanded','false');return;}placeTimer=setTimeout(async()=>{searchAbort=new AbortController();try{const places=await A.places(q,{signal:searchAbort.signal});const list=$('u-place-list');list.replaceChildren();for(const p of places){const b=el('button',null,'place-option');b.type='button';b.setAttribute('role','option');b.append(el('strong',p.name_fa),el('small',(p.kind==='city'?'شهر':'مقصد')+(p.parent_name_fa?' · '+p.parent_name_fa:'')+' · '+C.num(p.count)+' پیشنهاد'));b.addEventListener('click',()=>{selectedDestination=p;destination.value=p.name_fa;list.hidden=true;destination.setAttribute('aria-expanded','false');setState({destination_ids:[p.id]},false);destination.focus();});list.append(b);}list.hidden=!places.length;destination.setAttribute('aria-expanded',String(places.length>0));}catch(e){if(e.name!=='AbortError')$('u-place-list').hidden=true;}},250);});
  destination.addEventListener('keydown',e=>{if(e.key==='Escape'){$('u-place-list').hidden=true;destination.setAttribute('aria-expanded','false');}});
  window.addEventListener('hashchange',()=>{if(location.hash.startsWith('#tours')){s=C.fromHash(location.hash);showTab(true);renderSelections();if(loaded)load(false);}else showTab(false);});
  let scrollQueued=false;window.addEventListener('scroll',()=>{if(scrollQueued)return;scrollQueued=true;requestAnimationFrame(()=>{$('unified-form').classList.toggle('is-compact',activeTab&&window.scrollY>320);scrollQueued=false;});},{passive:true});
  if('IntersectionObserver' in window)new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&nextCursor&&!loading&&activeTab)load(true);},{rootMargin:'200px'}).observe($('u-sentinel'));
  if(A.preview){$('preview-label').hidden=false;$('tours-tab').disabled=false;init().then(()=>{showTab(true);updateHash();});}
  else document.addEventListener('miniapp-ready',e=>{A.setCsrf(e.detail.csrf);$('tours-tab').disabled=!e.detail.toursEnabled;if(e.detail.authenticated&&e.detail.toursEnabled)init();if(location.hash.startsWith('#tours')&&e.detail.toursEnabled)showTab(true);});
  if(A.preview){const choices=[['','پیش‌فرض'],['empty','بدون نتیجه'],['warning','اختلال آژانس'],['stale','دادهٔ قدیمی'],['network_error','خطای شبکه'],['catalog_changed','تغییر فهرست']];const label=el('label','حالت پیش‌نمایش','preview-mode'),select=el('select');for(const [id,name] of choices)select.append(option(id,name));select.value=new URLSearchParams(location.search).get('demo')||'';select.addEventListener('change',()=>{const url=new URL(location.href);select.value?url.searchParams.set('demo',select.value):url.searchParams.delete('demo');location.href=url.href;});label.append(select);$('preview-label').after(label);}
})();
