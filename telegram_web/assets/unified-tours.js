'use strict';
(() => {
  const $=id=>document.getElementById(id),C=window.UnifiedToursCore,A=window.UnifiedToursAdapter,tg=window.Telegram?.WebApp;
  const labels={package:'پکیج پرواز+هتل',group_tour:'تور گروهی',day_trip:'یک‌روزه',other:'برنامهٔ تفریحی',
    flight:'هواپیما',train:'قطار',bus:'اتوبوس',car:'خودرو',walking:'پیاده',ferry:'کشتی',cruise:'کروز',
    BB:'صبحانه',HB:'نیم‌برد',FB:'فول‌برد',AI:'آل‌اینکلوسیو',UI:'یوآل',RO:'بدون وعده',
    day_trip:'یک‌روزه',flexible:'مدت انتخابی',
    limited:'ظرفیت محدود',available:'ظرفیت دارد',sold_out:'تکمیل',unknown:'ظرفیت نامشخص',
    origin_city_id:'شهر مبدأ',origin_city:'شهر مبدأ',destination_ids:'مقصد',destination:'مقصد',date:'تاریخ',duration_buckets:'مدت سفر',duration:'مدت سفر',nights:'شب‌ها',
    trip_kinds:'نوع سفر',trip_kind:'نوع سفر',transport_modes:'حمل‌ونقل',transport:'حمل‌ونقل',meal_plans:'وعدهٔ غذایی',meal_plan:'وعدهٔ غذایی',stars_min:'ستارهٔ هتل',stars:'ستارهٔ هتل',price:'قیمت',availability:'ظرفیت'};
  labels['1-3_nights']='۱ تا ۳ شب';labels['4-7_nights']='۴ تا ۷ شب';labels['8+_nights']='۸ شب و بیشتر';labels.unknown='نامشخص';
  const knownFacets={trip_kinds:['package','group_tour','day_trip','other'],duration_buckets:['day_trip','1-3_nights','4-7_nights','8+_nights','flexible','unknown'],
    transport_modes:['flight','train','bus','car','ferry','cruise','walking','other'],meal_plans:['BB','HB','FB','AI','UI','RO'],stars:['5.0','4.0','3.0','2.0','1.0'],availability:['available','limited','sold_out','unknown']};
  const icons={flight:'M3 12l8 2 9 7 1-1-7-9 7-5-1-2-9 4-5-2-1 1 7 4-3 4 2 1 4-3z',
    bus:'M4 5a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v11h-2v2h-2v-2H8v2H6v-2H4V5zm3 0v6h10V5H7zm1 9a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm8 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    walking:'M13 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm-2 5l-3 4 2 2 2-2 1 3-4 7h2l4-6 2 2v4h2v-5l-4-4-1-3 3 2 3 1 1-2-4-1-4-3z',
    car:'M5 6h14l2 5v8h-2v-2H5v2H3v-8l2-5zm2 2l-1 3h12l-1-3H7zm0 5a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm10 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    train:'M6 2h12a2 2 0 0 1 2 2v13l-3 3h-2l2-3H7l2 3H7l-3-3V4a2 2 0 0 1 2-2zm1 3v6h10V5H7zm1 9a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm8 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    other:'M3 18h18v2H3zm2-3l5-5 4 3 5-7 2 1-6 9-5-3-4 4z'};
  let s=C.fromHash(location.hash),meta=null,facets=null,loaded=false,loading=false,nextCursor=null,serial=0;
  let searchAbort=null,placeTimer=null,selectedDestination=null,activeTab=false,priorScroll=0,detailOpen=false,warningDismissed=false;
  let lastResponse=null,lastCount=0,displayRows=[],calYear=null,calMonth=null,calFrom=null,calTo=null,catalogVersion=null,quoteSerial=0;
  function contrast(a,b){const channel=c=>{c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4;};const light=v=>{const m=/^#([a-f0-9]{6})$/i.exec(v||'');if(!m)return null;const n=parseInt(m[1],16);return .2126*channel(n>>16)+.7152*channel((n>>8)&255)+.0722*channel(n&255);};const x=light(a),y=light(b);return x==null||y==null?0:(Math.max(x,y)+.05)/(Math.min(x,y)+.05);}
  function applyTheme(){const root=document.documentElement,requested=A.preview&&window.__unifiedPreviewTheme,insideTelegram=!!(tg?.initData||(tg?.platform&&tg.platform!=='unknown'));const explicit=insideTelegram&&['light','dark'].includes(tg?.colorScheme)?tg.colorScheme:null;root.dataset.uiTheme=requested||explicit||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');const p=insideTelegram?tg.themeParams||{}:{};
    for(const name of ['--bg','--surface','--text','--accent'])root.style.removeProperty(name);
    const bg=p.bg_color,surface=p.secondary_bg_color||p.bg_color,txt=p.text_color,link=p.link_color;
    if(bg&&surface&&txt&&contrast(txt,bg)>=4.5&&contrast(txt,surface)>=4.5){root.style.setProperty('--bg',bg);root.style.setProperty('--surface',surface);root.style.setProperty('--text',txt);if(link&&contrast(link,surface)>=4.5)root.style.setProperty('--accent',link);}
  }
  applyTheme();tg?.onEvent?.('themeChanged',applyTheme);matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change',applyTheme);
  if(A.preview)window.__setUnifiedPreviewTheme=mode=>{window.__unifiedPreviewTheme=mode;applyTheme();};
  function el(tag,text,className){const x=document.createElement(tag);if(text!=null)x.textContent=String(text);if(className)x.className=className;return x;}
  function safeLink(value){try{const u=new URL(value);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password?u.href:null;}catch{return null;}}
  function icon(mode){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.classList.add('transport-icon');const path=document.createElementNS('http://www.w3.org/2000/svg','path');path.setAttribute('d',icons[mode]||icons.other);svg.append(path);return svg;}
  function checkIcon(){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');const path=document.createElementNS('http://www.w3.org/2000/svg','path');path.setAttribute('d','M4 12l5 5L20 6');svg.append(path);return svg;}
  function starIcon(){const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');const path=document.createElementNS('http://www.w3.org/2000/svg','path');path.setAttribute('d','M12 2l3.1 6.3 7 .9-5.1 5 .9 7-5.9-3.3-6 3.3 1.1-7-5.1-5 7-.9z');svg.append(path);return svg;}
  function updateHash(){history.replaceState(null,'',location.pathname+location.search+C.hashState(s));}
  function showTab(tours){activeTab=tours;$('tours-view').hidden=!tours;$('map-view').hidden=tours;$('tours-tab').setAttribute('aria-selected',String(tours));$('map-tab').setAttribute('aria-selected',String(!tours));$('tours-tab').tabIndex=tours?0:-1;$('map-tab').tabIndex=tours?-1:0;if(tours&&loaded&&!lastResponse)load(false);}
  function setState(patch,refresh=true){s=C.state({...s,...patch});updateHash();renderSelections();if(refresh&&loaded)load(false);}
  function option(id,text){const x=el('option',text);x.value=id;return x;}
  function inputValue(id){return $(id).value.trim()||null;}
  function readHeader(){const from=inputValue('u-date-from'),to=inputValue('u-date-to');setState({origin_city_id:inputValue('u-origin'),date_from:from,date_to:to,include_on_request_dates:$('u-on-request').checked},false);updateCompact();}
  function titleFor(item){return C.digit(labels[item]||item);}
  function facetValues(name){const current=facets?.[name]||[],initial=meta?.facets?.[name]||[];if(!Array.isArray(current))return [];const ids=[...new Set([...(knownFacets[name]||[]),...initial.map(x=>x.id),...current.map(x=>x.id)])];return ids.map(id=>current.find(x=>x.id===id)||{...(initial.find(x=>x.id===id)||{id}),count:name==='availability'?null:0});}
  function chip(text,active,click,count){const b=el('button',text+(count!=null?' · '+C.num(count):''),'unified-chip'+(active?' selected':''));b.type='button';b.setAttribute('aria-pressed',String(active));b.addEventListener('click',click);return b;}
  function toggleArray(key,id){const values=new Set(s[key]);values.has(id)?values.delete(id):values.add(id);setState({[key]:[...values]});}
  function renderQuick(){const kinds=$('u-kind-chips');kinds.replaceChildren();for(const x of facetValues('trip_kinds')){if(x.id==='other')continue;const b=chip(titleFor(x.id),s.trip_kinds.includes(x.id),()=>toggleArray('trip_kinds',x.id),x.count);if(!x.count&&!s.trip_kinds.includes(x.id)){b.disabled=true;b.title='با فیلترهای فعلی نتیجه‌ای ندارد';}kinds.append(b);}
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
  const jalaliFormat=new Intl.DateTimeFormat('fa-IR-u-ca-persian',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});
  function displayDate(value){return value?jalaliFormat.format(new Date(value+'T12:00:00Z')):'';}
  function updateCompact(){const parts=[selectedDestination?.name_fa||s.query||'همهٔ مقصدها',s.date_from?(displayDate(s.date_from)+(s.date_to?' تا '+displayDate(s.date_to):'')):'همهٔ تاریخ‌ها'];const count=activeNames().length;if(count)parts.push(C.num(count)+' فیلتر');$('u-compact-text').textContent=parts.join(' · ');}
  function renderSelections(){renderQuick();renderActive();agencySheet();$('u-on-request').checked=s.include_on_request_dates;$('u-origin').value=s.origin_city_id||'';$('u-date-from').value=s.date_from||'';$('u-date-to').value=s.date_to||'';$('u-sort').value=s.sort;updateDateNote();updateCompact();}
  function updateDateNote(){const from=s.date_from,to=s.date_to;$('u-date-note').textContent=from?(displayDate(from)+(to?' تا '+displayDate(to):'')):'تاریخ دلخواه';$('u-date-open').textContent=from?'تغییر بازهٔ سفر':'انتخاب بازهٔ سفر';}
  function facetGroup(title,key,values,selected,change){const group=el('fieldset',null,'facet-group');group.append(el('legend',title));const wrap=el('div',null,'facet-options');
    const repaint=()=>{for(const b of wrap.children){const on=selected(values.find(x=>x.id===b.dataset.value));b.setAttribute('aria-pressed',String(on));b.classList.toggle('selected',on);b.querySelector('svg')?.remove();if(on)b.prepend(checkIcon());}};
    for(const x of values){const b=el('button',null,'facet-option');b.type='button';b.dataset.value=x.id;b.disabled=x.count===0&&!selected(x);b.setAttribute('aria-pressed',String(selected(x)));if(selected(x))b.append(checkIcon());b.append(el('span',titleFor(x.id)),el('small',x.count==null?'—':C.num(x.count)));if(b.disabled)b.title='با فیلترهای فعلی نتیجه‌ای ندارد';else if(x.count==null)b.title='تعداد این گزینه در قرارداد فعلی ارائه نشده است';b.addEventListener('click',()=>{change(x.id,!selected(x));repaint();});wrap.append(b);}group.append(wrap);return group;}
  function createLabeledInput(labelText,id,type,placeholder){const label=el('label',labelText,'facet-field');const input=el('input');input.id=id;input.type=type;if(placeholder)input.placeholder=placeholder;if(type==='text')input.inputMode='numeric';label.append(input);return label;}
  function renderAdvanced(){const root=$('u-facet-fields');root.replaceChildren();
    for(const [title,key,name] of [['مدت سفر','duration_buckets','duration_buckets'],['وسیلهٔ سفر','transport_modes','transport_modes'],['وعدهٔ غذایی','meal_plans','meal_plans'],['وضعیت ظرفیت','availability','availability']]){
      const choices=facetValues(name);
      root.append(facetGroup(title,key,choices,x=>s[key].includes(x.id),(id,checked)=>{const values=new Set(s[key]);checked?values.add(id):values.delete(id);s[key]=[...values];renderActive();}));
    }
    root.append(facetGroup('حداقل ستارهٔ هتل','stars_min',facetValues('stars'),x=>s.stars_min!=null&&Number(s.stars_min)===Number(x.id),(id,checked)=>{s.stars_min=checked?Number(id):null;renderActive();}));
    const range=el('fieldset',null,'facet-group');range.append(el('legend','قیمت و مدت'));const grid=el('div',null,'facet-grid');
    for(const [label,id,value,placeholder] of [['کمترین قیمت هر نفر (تومان)','u-min-price',s.price_min_irr,'مثلاً ۵۰۰۰۰۰۰'],['بیشترین قیمت هر نفر (تومان)','u-max-price',s.price_max_irr,'مثلاً ۵۰۰۰۰۰۰'],['حداقل شب','u-min-night',s.nights_min,'مثلاً ۱'],['حداکثر شب','u-max-night',s.nights_max,'مثلاً ۱۲']]){
      const item=createLabeledInput(label,id,'text',placeholder);item.querySelector('input').value=value==null?'':id.includes('price')?C.decimalText(value,true):C.digit(value);grid.append(item);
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
  function isoShift(value,days){const d=new Date(value+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+days);return d.toISOString().slice(0,10);}
  function renderCalendar(){const month=C.jalaliMonth(calYear,calMonth),monthDate=new Date(month.first+'T12:00:00Z');$('u-cal-month').textContent=new Intl.DateTimeFormat('fa-IR-u-ca-persian',{month:'long',year:'numeric',timeZone:'UTC'}).format(monthDate);
    const grid=$('u-cal-grid');grid.replaceChildren();for(const day of ['ش','ی','د','س','چ','پ','ج'])grid.append(el('span',day,'calendar-weekday'));
    for(let i=0;i<month.offset;i++)grid.append(el('span',null,'calendar-spacer'));
    for(let day=1;day<=month.days;day++){const value=isoShift(month.first,day-1),button=el('button',C.digit(day),'calendar-day');button.type='button';button.dataset.iso=value;button.setAttribute('aria-label',displayDate(value));if(value===calFrom||value===calTo)button.classList.add('selected');if(calFrom&&calTo&&value>calFrom&&value<calTo)button.classList.add('in-range');button.addEventListener('click',()=>{if(!calFrom||calTo||value<calFrom){calFrom=value;calTo=null;}else calTo=value;renderCalendar();});grid.append(button);}
    $('u-cal-selection').textContent=calFrom?displayDate(calFrom)+(calTo?' تا '+displayDate(calTo):' · تاریخ پایان را انتخاب کنید'):'تاریخ آغاز را انتخاب کنید';
  }
  function openCalendar(){calFrom=s.date_from;calTo=s.date_to;const today=new Date().toISOString().slice(0,10),j=C.jalali(calFrom||today);calYear=j.y;calMonth=j.m;renderCalendar();$('u-calendar').showModal();}
  function quickRange(kind){const today=new Date().toISOString().slice(0,10),weekday=(new Date(today+'T12:00:00Z').getUTCDay()+1)%7,weekStart=isoShift(today,-weekday);
    if(kind==='week'){calFrom=today;calTo=isoShift(weekStart,6);}else if(kind==='weekend'){calFrom=isoShift(weekStart,5+(weekday>5?7:0));calTo=isoShift(calFrom,1);}else{const j=C.jalali(today),next=C.nextJalaliMonth(j.y,j.m,1),month=C.jalaliMonth(next.y,next.m);calFrom=month.first;calTo=isoShift(month.first,month.days-1);}
    const j=C.jalali(calFrom);calYear=j.y;calMonth=j.m;renderCalendar();
  }
  function relative(value){if(!value)return 'زمان بررسی نامشخص';const hours=Math.max(0,Math.floor((Date.now()-Date.parse(value))/3600000));return hours<1?'به‌روزرسانی کمتر از یک ساعت پیش':hours<24?'به‌روزرسانی '+C.num(hours)+' ساعت پیش':'به‌روزرسانی '+C.num(Math.floor(hours/24))+' روز پیش';}
  function routeLine(result,expanded=false){const route=result.route,nodes=C.routeNodes(route),box=el('div',null,'offer-route');
    if(nodes.length){const shown=expanded?nodes:nodes.slice(0,3);if(route.order_known===false)box.append(el('span','مکان‌های گزارش‌شده: '));shown.forEach((name,index)=>{if(index)box.append(el('span',route.order_known===false?'، ':' ← '));box.append(el('bdi',C.digit(name)));});if(!expanded&&nodes.length>3)box.append(el('span',' · '+C.num(nodes.length)+' توقف'));}
    if(route.origin.meeting_point)box.append(el('span','محل حرکت: '+C.digit(route.origin.meeting_point),'meeting-point'));
    return box;
  }
  function transportRow(modes){if(!modes?.length)return null;const row=el('div',null,'transport-row');for(const m of modes){const group=el('span',null,'transport-item');group.append(icon(m),el('span',titleFor(m)));row.append(group);}return row;}
  function card(result,offers=[result]){const article=el('article',null,'unified-card');const opener=el('button',null,'card-open');opener.type='button';opener.setAttribute('aria-label','جزئیات '+result.title);opener.addEventListener('click',()=>openDetail(result,offers));article.append(opener);
    const top=el('div',null,'offer-top');top.append(el('span',meta?.agencies.find(a=>a.id===result.agency.id)?.name_fa||result.agency.name_fa),el('span',titleFor(result.trip_kind),'kind-tag'));article.append(top,el('h3',C.digit(result.title),'offer-title'));
    let expanded=false;const route=el('div',null,'route-wrap');route.append(routeLine(result));article.append(route);
    const imageUrl=result.image?.generic===true?null:safeLink(typeof result.image==='string'?result.image:result.image?.url);if(imageUrl){const img=el('img',null,'offer-image');img.src=imageUrl;img.alt='تصویر '+result.title;img.loading='lazy';img.decoding='async';article.append(img);}
    if(C.routeNodes(result.route).length>3){const b=el('button','نمایش همهٔ توقف‌ها','inline-expand');b.type='button';b.setAttribute('aria-expanded','false');b.addEventListener('click',e=>{e.stopPropagation();expanded=!expanded;route.replaceChildren(routeLine(result,expanded));b.textContent=expanded?'بستن مسیر':'نمایش همهٔ توقف‌ها';b.setAttribute('aria-expanded',String(expanded));});article.append(b);}
    const facts=el('div',null,'offer-facts');facts.append(el('span',C.dateLabel(result.date)),el('span',C.durationLabel(result.duration)));if(offers.length>1)facts.append(el('span',C.num(offers.length-1)+' تاریخ دیگر','other-dates'));article.append(facts);const transport=transportRow(result.transport_modes);if(transport)article.append(transport);
    const price=el('div',null,'offer-price');if(result.price.kind==='quote_required')price.append(el('strong',C.priceLabel(result.price)));else price.append(el('span',C.priceLabel(result.price)),el('strong',C.money(result.price)));if(result.price.original?.currency==='IRR'&&result.price.kind!=='exact')price.append(el('small','نرخ پایه؛ هزینه‌های دیگر ممکن است جدا باشد'));article.append(price);
    const lower=el('div',null,'offer-lower'),status=result.availability.status;if(status!=='unknown')lower.append(el('span',titleFor(status),'availability '+(status==='limited'?'is-limited':status==='sold_out'?'is-sold':'is-available')));
    if(result.match.matched.length)lower.append(el('span','✓ '+result.match.matched.map(titleFor).join('، '),'match-known'));
    const unknown=[...result.match.unknown];if(!result.route.origin?.city)unknown.push('origin_city');if(!result.transport_modes?.length)unknown.push('transport');if(status==='unknown'&&s.availability.length&&!unknown.includes('availability'))unknown.push('availability');if(unknown.length){const names=[...new Set(unknown)].map(x=>x==='transport'?'وسیله':titleFor(x));const b=el('button','؟ '+names.join('، '),'match-unknown');b.type='button';b.title='این آژانس اطلاعات '+names.join('، ')+' را منتشر نکرده است';b.addEventListener('click',e=>{e.stopPropagation();b.textContent=b.title;});lower.append(b);}article.append(lower,el('p',relative(result.freshness?.listing_checked_at||result.freshness?.checked_at),'freshness'));
    return article;
  }
  function showWarning(warnings){const box=$('u-warning');box.replaceChildren();if(!warnings?.length||warningDismissed){box.hidden=true;return;}for(const w of warnings){const agency=meta?.agencies.find(a=>a.id===w.agency_id)?.name_fa||w.agency_id;const message=w.message||({stale:'اطلاعات این آژانس قدیمی است.',unavailable:'اطلاعات این آژانس فعلاً در دسترس نیست.',filter_unsupported:'فیلتر «'+titleFor(w.filter)+'» برای این آژانس پشتیبانی نمی‌شود.'}[w.code]||'وضعیت این آژانس نیاز به بررسی دارد.');box.append(el('span',agency+': '+message));}const close=el('button','بستن');close.type='button';close.addEventListener('click',()=>{warningDismissed=true;box.hidden=true;});box.append(close);box.hidden=false;}
  function errorMessage(message,refresh=false){const box=$('u-error');box.replaceChildren(el('span',message));const button=el('button',refresh?'به‌روزرسانی نتایج':'تلاش دوباره');button.type='button';button.addEventListener('click',()=>load(false));box.append(button);box.hidden=false;}
  function limitingFilter(){const active=activeNames();if(!active.length)return null;let winner=active[0],smallest=Infinity;for(const entry of active){const [key,id]=entry;const source=key==='destination_ids'?facets?.destinations:key==='trip_kinds'?facets?.trip_kinds:key==='agency_ids'?meta?.agencies:null;const x=source?.find(v=>v.id===id);const count=x?.count??x?.current_count;if(count!=null&&count<smallest){winner=entry;smallest=count;}}return winner;}
  function showEmpty(){const box=$('u-empty');const worst=limitingFilter();$('u-empty-reason').textContent=worst?'فیلتر «'+worst[2]+'» بیشترین محدودیت را ایجاد کرده است.':'فیلتر دیگری را امتحان کنید.';$('u-remove-limiting').hidden=!worst;$('u-remove-limiting').onclick=worst?()=>removeFilter(worst[0],worst[1]):null;box.hidden=false;}
  async function load(append=false){if(loading||!loaded)return;loading=true;const id=++serial;const cursor=append?nextCursor:null;if(!append){$('u-error').hidden=true;$('u-empty').hidden=true;$('u-results').replaceChildren();displayRows=[];nextCursor=null;}
    let timer=setTimeout(()=>{if(id===serial)$('u-skeleton').hidden=false;},300);$('u-more').disabled=true;
    try{const response=await A.search({...s,cursor});if(id!==serial)return;if(append&&catalogVersion&&response.catalog_version!==catalogVersion){const e=new Error('نتایج به‌روز شد. جست‌وجو را تازه کنید.');e.status=409;throw e;}catalogVersion=response.catalog_version;lastResponse=response;lastCount=response.total;facets=response.facets||facets;nextCursor=response.next_cursor;
      $('u-count').textContent=C.num(response.total)+' پیشنهاد از '+C.num(meta?.agencies.length||0)+' آژانس';showWarning(response.warnings);
      displayRows.push(...response.results);const fragment=document.createDocumentFragment();for(const group of C.groupOffers(displayRows))fragment.append(card(group.result,group.offers));$('u-results').replaceChildren(fragment);
      if(!response.total)showEmpty();$('u-more').hidden=!nextCursor;renderQuick();renderActive();if($('u-filters').open)renderAdvanced();
    }catch(e){if(id!==serial)return;errorMessage(e.status===409?'نتایج به‌روز شد. جست‌وجو را تازه کنید.':e.message,e.status===409);nextCursor=null;$('u-more').hidden=true;}
    finally{clearTimeout(timer);$('u-skeleton').hidden=true;$('u-more').disabled=false;loading=false;}
  }
  function detailSection(title,items,render){if(!items?.length)return null;const section=el('section',null,'detail-section');section.append(el('h3',title));const list=el('div',null,'detail-items');for(const item of items)list.append(render(item));section.append(list);return section;}
  function renderDetail(detail,selected,groupOffers=[selected],currentTourId=selected.tour_id){const root=$('tour-detail');root.replaceChildren();const agency=el('p',meta?.agencies.find(a=>a.id===selected.agency?.id)?.name_fa||detail.agency?.name_fa||selected.agency?.name_fa||'آژانس','detail-agency');root.append(agency);
    const source=safeLink(detail.source_url||selected.source_url);if(source){const a=el('a','مشاهده در وب‌سایت آژانس ↗','source-link');a.href=source;a.target='_blank';a.rel='noopener noreferrer';root.append(a);}
    const allChoices=[...(detail.offers||[])];for(const offer of groupOffers)if(!allChoices.some(x=>x.offer_id===offer.offer_id))allChoices.push(offer);
    const selectedId=detail.selected_offer_id||detail.preselected_offer_id||selected.offer_id;
    const {choices,similar}=C.distinctDetailChoices(allChoices,selectedId);
    const facts=choices.map(C.detailChoiceFacts);
    const extraLabels={label:'',hotel:'هتل: ',origin:'مبدأ: ',route:'مسیر: ',duration:'مدت: ',transport:'وسیله: ',meal:'وعده: ',availability:'ظرفیت: '};
    const differing=Object.keys(extraLabels).filter(key=>new Set(facts.map(f=>f[key])).size>1);
    const extraText=(key,value)=>extraLabels[key]+(key==='transport'?value.split('، ').map(x=>labels[x]||x).join('، '):key==='meal'||key==='availability'?labels[value]||value:value);
    async function chooseOffer(found){if(!found)return;const targetTourId=found.tour_id||currentTourId;if(targetTourId!==currentTourId){$('tour-detail').replaceChildren(el('p','در حال دریافت جزئیات…'));try{renderDetail(await A.detail(targetTourId,found.offer_id,s),found,groupOffers,targetTourId);}catch(e){$('tour-detail').replaceChildren(el('p',e.message));}}else renderDetail({...detail,selected_offer_id:found.offer_id},found,groupOffers,currentTourId);}
    if(choices.length&&choices.length<8&&(choices.length>1||similar)){const field=el('fieldset',null,'detail-offers');field.append(el('legend','انتخاب حرکت یا پیشنهاد'));for(const [index,offer] of choices.entries()){const card=el('label',null,'detail-offer-card'),radio=el('input');radio.type='radio';radio.name='detail-offer-choice';radio.value=offer.offer_id;radio.checked=offer.offer_id===selectedId;radio.addEventListener('change',()=>chooseOffer(offer));const content=el('span',null,'detail-offer-content'),fact=facts[index];content.append(el('span','گزینه '+C.num(index+1),'detail-offer-index'),el('strong',fact.date),el('span',fact.price));if(fact.amount)content.append(el('bdi',fact.amount));for(const key of differing)if(fact[key])content.append(el('bdi',C.digit(extraText(key,fact[key])),'detail-offer-hotel'));card.append(radio,content);field.append(card);}root.append(field);}
    else if(choices.length>=8){const label=el('label','انتخاب حرکت یا پیشنهاد','detail-picker'),select=el('select');for(const [index,offer] of choices.entries()){const fact=facts[index];select.append(option(offer.offer_id,'گزینه '+C.num(index+1)+' · '+fact.date+' · '+fact.price+(fact.amount?' · '+fact.amount:'')+differing.filter(key=>fact[key]).map(key=>' · '+extraText(key,fact[key])).join('')));}select.value=selectedId;select.addEventListener('change',()=>chooseOffer(choices.find(x=>x.offer_id===select.value)));label.append(select);root.append(label);}
    if(similar)root.append(el('p','این تور چند گزینهٔ مشابه دارد؛ جزئیات را با استعلام بررسی کنید','detail-note'));
    const summary=el('div',null,'detail-summary');summary.append(el('strong',C.dateLabel(selected.date)),el('span',C.durationLabel(selected.duration)),el('span',C.priceLabel(selected.price)+(selected.price.kind==='quote_required'?'':' · '+C.money(selected.price))));root.append(summary);
    for(const section of [detailSection('برنامهٔ سفر',detail.itinerary_days||detail.itinerary,x=>{const item=el('div',null,'detail-item');item.append(el('strong',(x.day_number?'روز '+C.num(x.day_number)+' · ':'')+C.digit(x.title||'برنامهٔ سفر')),el('p',C.digit(x.description||'')));return item;}),
      detailSection('هتل‌ها',detail.hotels,x=>{const item=el('div',null,'detail-item hotel-detail');item.append(el('bdi',C.digit(x.name||x.name_fa||''),'hotel-name'));const city=x.city_name_fa||x.location?.city_name_fa||({Dubai:'دبی'}[x.city||x.location?.city]||x.city||x.location?.city);const facts=el('span',null,'hotel-facts');if(city)facts.append(el('bdi',C.digit(city)));const stars=x.stars??x.star_rating;if(stars!=null){const star=el('span',null,'hotel-stars');star.append(starIcon(),el('span',C.num(stars)+' ستاره'));facts.append(star);}item.append(facts);return item;}),
      detailSection('خدمات',detail.services,x=>el('p',C.digit(String(x.description||'').replace(/^\s*[-•*]+\s*/u,''))+(x.inclusion_status==='excluded'?' · شامل نیست':''),'detail-item'))])if(section)root.append(section);
    const currentQuote=++quoteSerial;
    if(selected.capabilities?.live_quote){const block=el('section',null,'detail-section live-quote');block.append(el('h3','استعلام آنی'),el('p','در حال آماده‌سازی گزینه‌های استعلام…'));root.append(block);
      A.quoteConfig(currentTourId).then(config=>{if(currentQuote!==quoteSerial||!$('tour-dialog').open)return;renderQuoteForm(block,currentTourId,config.live_quote);}).catch(e=>{if(currentQuote===quoteSerial)block.replaceChildren(el('h3','استعلام آنی'),el('p',e.message,'detail-note'));});}
    else root.append(el('p','استعلام آنی برای این پیشنهاد پشتیبانی نمی‌شود؛ قیمت و ظرفیت را با آژانس تأیید کنید.','detail-note'));
  }
  function renderQuoteForm(block,tourId,config){block.replaceChildren(el('h3','استعلام آنی پرواز و اتاق'));if(!config?.supported||!config.origins?.length){block.append(el('p','پیکربندی جاری این پیشنهاد برای استعلام آنلاین در دسترس نیست.','detail-note'));return;}
    block.append(el('p','مبلغ‌ها برای همهٔ مسافران و کل اقامت است؛ مشاهدهٔ نرخ و ظرفیت رزرو قطعی نیست.','detail-note'));
    const form=el('form',null,'unified-quote-form');
    const field=(title,type)=>{const label=el('label',title),control=el(type==='select'?'select':'input');if(type!=='select')control.type=type;control.required=true;label.append(control);form.append(label);return control;};
    const origin=field('مبدأ دقیق','select');for(const place of config.origins){const op=option(place.code,C.digit(place.names_by_language?.fa||place.name||place.city||place.code));origin.append(op);}
    const start=field('تاریخ رفت','date'),end=field('تاریخ برگشت','date');const tomorrow=new Date(Date.now()+86400000).toISOString().slice(0,10);start.min=tomorrow;end.min=tomorrow;start.addEventListener('change',()=>{end.min=start.value||tomorrow;});
    const count=field('تعداد اتاق','select');for(let i=1;i<=Math.min(config.max_rooms||3,3);i++)count.append(option(String(i),C.num(i)));
    const rooms=el('div',null,'quote-room-list');form.append(rooms);
    function roomFields(){rooms.replaceChildren();for(let i=0;i<Number(count.value);i++){const item=el('fieldset',null,'quote-room');item.append(el('legend','اتاق '+C.num(i+1)));const adults=el('input'),ages=el('input');adults.type='number';adults.min='1';adults.max='4';adults.value='2';adults.required=true;adults.className='quote-adults';ages.type='text';ages.inputMode='numeric';ages.className='quote-ages';const a=el('label','بزرگسال');a.append(adults);const c=el('label','سن کودکان (۱ تا ۱۱، با فاصله)');c.append(ages);item.append(a,c);rooms.append(item);}}
    count.addEventListener('change',roomFields);roomFields();
    const choices=el('div',null,'quote-choices'),hotel=el('select'),flight=el('select');for(const [title,control] of [['هتل',hotel],['پرواز',flight]]){const label=el('label',title);label.append(control);choices.append(label);}choices.hidden=true;form.append(choices);
    const submit=el('button','استعلام قیمت و ظرفیت','primary');submit.type='submit';form.append(submit);const output=el('div',null,'quote-output');output.setAttribute('aria-live','polite');block.append(form,output);
    let selectionKey='',serial=0;
    const quoteMoney=value=>value?.amount!=null?C.money({kind:'exact',original:value}):'مبلغ نامشخص';
    function renderQuote(result){output.replaceChildren();const q=result.quote||{};const status={failed:'استعلام انجام نشد؛ دوباره تلاش کنید.',unsupported:'این تاریخ یا ترکیب مسافران قابل استعلام نیست.',unavailable:'برای انتخاب فعلی اتاق یا پرواز مطابق پیدا نشد.',partial:'بخشی از نتیجه نیازمند تأیید است.'};if(status[q.status])output.append(el('p',status[q.status],'detail-note'));if(result.truncated)output.append(el('p','بخشی از گزینه‌های منبع نمایش داده شده است.','detail-note'));
      for(const offer of q.offers||[]){const live=offer.live_details;if(!live)continue;const box=el('div',null,'quote-result-card');box.append(el('strong',C.digit(live.hotel?.name_fa||live.hotel?.name||'پیشنهاد استعلام‌شده')));if(live.rooms?.length)box.append(el('p',C.num(live.rooms.length)+' اتاق · '+C.num(live.nights??0)+' شب'));if(live.flight?.price)box.append(el('p','پرواز همهٔ مسافران: '+quoteMoney(live.flight.price)));if(live.room_price)box.append(el('p','اقامت کل اتاق‌ها: '+quoteMoney(live.room_price)));if(live.source_display_total)box.append(el('p','جمع نمایش‌داده‌شده در منبع: '+quoteMoney(live.source_display_total)));box.append(el('p','قیمت و ظرفیت را پیش از پرداخت با آژانس تأیید کنید.','detail-note'));output.append(box);}
      if(q.expires_at)output.append(el('p','اعتبار این مشاهده: '+C.digit(q.expires_at),'detail-note'));
    }
    form.addEventListener('submit',async event=>{event.preventDefault();if(submit.disabled)return;try{const travelers=[],allocations=[];for(const box of rooms.children){const adults=Number(box.querySelector('.quote-adults').value),raw=box.querySelector('.quote-ages').value.trim().replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d));if(!Number.isInteger(adults)||adults<1||adults>4||raw&&!/^[\d\s,،]+$/.test(raw))throw Error('تعداد بزرگسال یا سن کودکان معتبر نیست.');const ages=raw?raw.split(/[\s,،]+/).filter(Boolean).map(Number):[];if(ages.length>3||ages.some(a=>!Number.isInteger(a)||a<1||a>11))throw Error('سن کودکان باید بین ۱ تا ۱۱ باشد.');const ids=[];for(const age of [...Array(adults).fill(null),...ages]){const id='p'+(travelers.length+1);ids.push(id);travelers.push({id,category:age==null?'adult':age<=2?'infant':'child',...(age==null?{}:{age})});}allocations.push({traveler_ids:ids});}
      if(travelers.length>(config.max_travelers||9))throw Error('تعداد مسافران بیش از حد مجاز است.');const request={start_date:start.value,end_date:end.value,origin:{code:origin.value,code_system:'IATA'},party:{travelers,rooms:allocations}},key=JSON.stringify(request);if(key===selectionKey){if(hotel.value)request.accommodation_option_id=hotel.value;if(flight.value)request.transport_option_id=flight.value;}const current=++serial;submit.disabled=true;output.replaceChildren(el('p','در حال بررسی نرخ و ظرفیت…','detail-note'));try{const result=await A.quote(tourId,request);if(current!==serial||!$('tour-dialog').open)return;selectionKey=key;hotel.replaceChildren(...(result.hotels||[]).map(h=>option(h.id,C.digit(h.name_fa||h.name||'هتل'))));flight.replaceChildren(...(result.flights||[]).map(f=>option(f.id,C.digit((f.segments||[]).map(x=>x.airline_name||x.airline_code).filter(Boolean).join(' / ')||'پرواز'))));hotel.value=result.selected_hotel_id||hotel.value;flight.value=result.selected_flight_id||flight.value;choices.hidden=!hotel.options.length||!flight.options.length;renderQuote(result);}catch(e){output.replaceChildren(el('p',e.message,'detail-note'));}finally{submit.disabled=false;}}
      catch(e){output.replaceChildren(el('p',e.message,'detail-note'));}});
  }
  async function openDetail(result,offers=[result]){priorScroll=window.scrollY;detailOpen=true;const dialog=$('tour-dialog');$('tour-detail-title').textContent=C.digit(result.title);$('tour-detail').replaceChildren(el('p','در حال دریافت جزئیات…'));dialog.showModal();tg?.BackButton?.show?.();try{renderDetail(await A.detail(result.tour_id,result.offer_id,s),result,offers,result.tour_id);}catch(e){$('tour-detail').replaceChildren(el('p',e.message));}}
  function closeDetail(){if($('tour-dialog').open)$('tour-dialog').close();}
  function onBack(){if(detailOpen){closeDetail();return;}for(const id of ['u-calendar','u-filters','u-agencies'])if($(id).open){closeSheet(id);return;}showTab(false);history.replaceState(null,'',location.pathname+location.search+'#map');}
  async function init(){if(loaded)return;loaded=true;
    try{meta=await A.meta();facets=meta.facets;const origin=$('u-origin');for(const x of facets.origin_cities||[])origin.append(option(x.id,x.name_fa+' · '+C.num(x.count)));renderSelections();await load(false);}catch(e){errorMessage(e.message);}
  }
  $('map-tab').addEventListener('click',()=>{showTab(false);history.replaceState(null,'',location.pathname+location.search+'#map');});
  $('tours-tab').addEventListener('click',()=>{showTab(true);updateHash();});
  document.querySelector('.app-tabs').addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) {e.preventDefault();const tours=e.key==='End'||e.key==='ArrowLeft';showTab(tours);(tours?$('tours-tab'):$('map-tab')).focus();}});
  $('unified-form').addEventListener('submit',e=>{e.preventDefault();if($('u-destination').value.trim()&&!selectedDestination){errorMessage('مقصد را از فهرست پیشنهادها انتخاب کنید.');return;}readHeader();load(false);});
  $('u-date-open').addEventListener('click',openCalendar);
  $('u-cal-prev').addEventListener('click',()=>{const j=C.nextJalaliMonth(calYear,calMonth,-1);calYear=j.y;calMonth=j.m;renderCalendar();});
  $('u-cal-next').addEventListener('click',()=>{const j=C.nextJalaliMonth(calYear,calMonth,1);calYear=j.y;calMonth=j.m;renderCalendar();});
  document.querySelectorAll('[data-range]').forEach(b=>b.addEventListener('click',()=>quickRange(b.dataset.range)));
  $('u-cal-apply').addEventListener('click',()=>{setState({date_from:calFrom,date_to:calTo},false);closeSheet('u-calendar');});
  $('u-cal-clear').addEventListener('click',()=>{calFrom=null;calTo=null;setState({date_from:null,date_to:null},false);closeSheet('u-calendar');});
  $('u-edit-search').addEventListener('click',()=>{$('unified-form').scrollIntoView({block:'start',behavior:'instant'});$('u-destination').focus({preventScroll:true});});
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
  let scrollQueued=false;function updateCompactVisibility(){const compact=activeTab&&$('unified-form').getBoundingClientRect().bottom<0;$('u-compact-bar').hidden=!compact;}
  window.addEventListener('scroll',()=>{if(scrollQueued)return;scrollQueued=true;requestAnimationFrame(()=>{updateCompactVisibility();scrollQueued=false;});},{passive:true});
  if('IntersectionObserver' in window)new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&nextCursor&&!loading&&activeTab)load(true);},{rootMargin:'200px'}).observe($('u-sentinel'));
  if(A.preview){$('preview-label').hidden=false;$('tours-tab').disabled=false;init().then(()=>{showTab(true);updateHash();});}
  else document.addEventListener('miniapp-ready',e=>{A.setCsrf(e.detail.csrf);$('tours-tab').disabled=!e.detail.toursEnabled;if(e.detail.authenticated&&e.detail.toursEnabled)init();if(location.hash.startsWith('#tours')&&e.detail.toursEnabled)showTab(true);});
  if(A.preview){const choices=[['','پیش‌فرض'],['empty','بدون نتیجه'],['warning','اختلال آژانس'],['stale','دادهٔ قدیمی'],['network_error','خطای شبکه'],['catalog_changed','تغییر فهرست']];const panel=el('div',null,'preview-dev'),toggle=el('button','حالت‌های نمونه','preview-dev-toggle'),label=el('label','حالت پیش‌نمایش'),select=el('select');toggle.type='button';toggle.setAttribute('aria-expanded','false');toggle.addEventListener('click',()=>{label.hidden=!label.hidden;toggle.setAttribute('aria-expanded',String(!label.hidden));});label.hidden=true;for(const [id,name] of choices)select.append(option(id,name));select.value=new URLSearchParams(location.search).get('demo')||'';select.addEventListener('change',()=>{const url=new URL(location.href);select.value?url.searchParams.set('demo',select.value):url.searchParams.delete('demo');location.href=url.href;});label.append(select);panel.append(toggle,label);document.body.append(panel);}
})();
