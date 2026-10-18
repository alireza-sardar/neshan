'use strict';
(() => {
  const $=id=>document.getElementById(id),C=window.UnifiedToursCore,A=window.UnifiedToursAdapter,tg=window.Telegram?.WebApp;
  const labels={package:'پکیج پرواز+هتل',group_tour:'تور گروهی',day_trip:'یک‌روزه',other:'برنامهٔ تفریحی',
    flight:'هواپیما',train:'قطار',bus:'اتوبوس',car:'خودرو',walking:'پیاده',ferry:'کشتی',cruise:'کروز',
    BB:'صبحانه',HB:'نیم‌برد',FB:'فول‌برد',AI:'آل‌اینکلوسیو',UI:'یوآل',RO:'بدون وعده',
    day_trip:'یک‌روزه',flexible:'مدت انتخابی',
    limited:'ظرفیت محدود',available:'ظرفیت دارد',sold_out:'تکمیل',on_request:'نیاز به تأیید ظرفیت',unknown:'ظرفیت نامشخص',
    origin_city_id:'شهر مبدأ',origin_city:'شهر مبدأ',destination_ids:'مقصد',destination:'مقصد',date:'تاریخ',duration_buckets:'مدت سفر',duration:'مدت سفر',nights:'شب‌ها',
    trip_kinds:'نوع سفر',trip_kind:'نوع سفر',transport_modes:'حمل‌ونقل',transport:'حمل‌ونقل',meal_plans:'وعدهٔ غذایی',meal_plan:'وعدهٔ غذایی',stars_min:'ستارهٔ هتل',stars:'ستارهٔ هتل',price:'قیمت',availability:'ظرفیت',query:'نام تور'};
  labels['1-3_nights']='۱ تا ۳ شب';labels['4-7_nights']='۴ تا ۷ شب';labels['8+_nights']='۸ شب و بیشتر';labels.unknown='نامشخص';
  const knownFacets={trip_kinds:['package','group_tour','day_trip','other'],duration_buckets:['day_trip','1-3_nights','4-7_nights','8+_nights','flexible','unknown'],
    transport_modes:['flight','train','bus','car','ferry','cruise','walking','other'],meal_plans:['BB','HB','FB','AI','UI','RO'],stars:['5.0','4.0','3.0','2.0','1.0'],availability:['available','limited','sold_out','on_request','unknown']};
  const icons={flight:'M3 12l8 2 9 7 1-1-7-9 7-5-1-2-9 4-5-2-1 1 7 4-3 4 2 1 4-3z',
    bus:'M4 5a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v11h-2v2h-2v-2H8v2H6v-2H4V5zm3 0v6h10V5H7zm1 9a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm8 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    walking:'M13 2a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm-2 5l-3 4 2 2 2-2 1 3-4 7h2l4-6 2 2v4h2v-5l-4-4-1-3 3 2 3 1 1-2-4-1-4-3z',
    car:'M5 6h14l2 5v8h-2v-2H5v2H3v-8l2-5zm2 2l-1 3h12l-1-3H7zm0 5a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm10 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    train:'M6 2h12a2 2 0 0 1 2 2v13l-3 3h-2l2-3H7l2 3H7l-3-3V4a2 2 0 0 1 2-2zm1 3v6h10V5H7zm1 9a1 1 0 1 0 0 2 1 1 0 0 0 0-2zm8 0a1 1 0 1 0 0 2 1 1 0 0 0 0-2z',
    other:'M3 18h18v2H3zm2-3l5-5 4 3 5-7 2 1-6 9-5-3-4 4z'};
  let s=C.fromHash(window.MiniAppBoot?.toursHash||location.hash),meta=null,facets=null,loaded=false,loading=false,nextCursor=null,serial=0;
  let searchAbort=null,placeTimer=null,placeQueryVersion=0,placeCountries={},selectedDestination=null,placeSheetKind='destination',activeTab=false,priorScroll=0,detailOpen=false,warningDismissed=false;
  let lastResponse=null,lastCount=0,displayRows=[],calYear=null,calMonth=null,calFrom=null,calTo=null,catalogVersion=null;
  let calendarMode='search',quoteCalendarBounds=null,quoteCalendarApply=null;
  let initializing=null,firstResultsMarked=false;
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
  function showTab(tours){activeTab=tours;$('tours-view').hidden=!tours;$('map-view').hidden=tours;document.querySelector('.brand .source').hidden=tours;$('tours-tab').setAttribute('aria-selected',String(tours));$('map-tab').setAttribute('aria-selected',String(!tours));$('tours-tab').tabIndex=tours?0:-1;$('map-tab').tabIndex=tours?-1:0;if(tours&&loaded&&!lastResponse)load(false);}
  function setState(patch,refresh=true){s=C.state({...s,...patch});updateHash();renderSelections();if(refresh&&loaded)load(false);}
  function option(id,text){const x=el('option',text);x.value=id;return x;}
  function inputValue(id){return $(id).value.trim()||null;}
  function readHeader(){const from=inputValue('u-date-from'),to=inputValue('u-date-to');setState({date_from:from,date_to:to,include_on_request_dates:$('u-on-request').checked},false);updateCompact();}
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
    for(const id of s.agency_ids)pairs.push(['agency_ids',id,C.agencyLabel(meta,id)]);
    for(const id of s.trip_kinds)pairs.push(['trip_kinds',id,titleFor(id)]);
    for(const id of s.destination_ids)pairs.push(['destination_ids',id,selectedDestination?.name_fa||facets?.destinations?.find(x=>x.id===id)?.name_fa||'مقصد']);
    if(s.origin_city_id)pairs.push(['origin_city_id',null,'مبدأ: '+(meta?.facets.origin_cities.find(x=>x.id===s.origin_city_id)?.name_fa||'شهر انتخاب‌شده')]);
    if(s.date_from||s.date_to)pairs.push(['date',null,'تاریخ سفر']);
    for(const key of ['duration_buckets','transport_modes','meal_plans','availability'])for(const id of s[key])pairs.push([key,id,titleFor(id)]);
    for(const key of ['stars_min','nights_min','nights_max','price_min_irr','price_max_irr'])if(s[key]!=null)pairs.push([key,null,(labels[key]||key)+': '+C.digit(s[key])]);
    if(s.match_mode==='strict')pairs.push(['match_mode',null,'فقط کاملاً منطبق']);
    return pairs;
  }
  function removeFilter(key,id){if(key==='destination_ids'){selectedDestination=null;$('u-destination').value='';}if(key==='origin_city_id')$('u-origin').value='';if(key==='date'){setState({date_from:null,date_to:null});$('u-date-from').value='';$('u-date-to').value='';}
    else if(Array.isArray(s[key]))setState({[key]:s[key].filter(x=>x!==id)});
    else setState({[key]:key==='match_mode'?'relaxed':null});
  }
  function renderActive(){const holder=$('u-active');holder.replaceChildren();const pairs=activeNames();for(const [key,id,label] of pairs){const b=el('button',label+' ×','active-filter');b.type='button';b.setAttribute('aria-label','حذف فیلتر '+label);b.addEventListener('click',()=>removeFilter(key,id));holder.append(b);}$('u-clear-all').hidden=!pairs.length;$('u-filter-badge').textContent=C.num(pairs.filter(x=>!['agency_ids','trip_kinds','destination_ids','origin_city_id','date'].includes(x[0])).length);}
  function displayDate(value){return value?C.jalaliDateLabel(value):'';}
  function updateCompact(){const parts=[selectedDestination?.name_fa||s.query||'همهٔ مقصدها',s.date_from?(displayDate(s.date_from)+(s.date_to?' تا '+displayDate(s.date_to):'')):'همهٔ تاریخ‌ها'];const count=activeNames().length;if(count)parts.push(C.num(count)+' فیلتر');const summary=$('u-compact-text');summary.setAttribute('aria-label',parts.join('، '));summary.replaceChildren();parts.forEach((part,index)=>{if(index)summary.append(document.createTextNode(' '));const segment=el('bdi',part,'compact-segment');segment.dir='rtl';summary.append(segment);});}
  function renderSelections(){updatePickerChips();renderQuick();renderActive();agencySheet();$('u-on-request').checked=s.include_on_request_dates;$('u-date-from').value=s.date_from||'';$('u-date-to').value=s.date_to||'';$('u-sort').value=s.sort;updateDateNote();updateCompact();}
  function updateDateNote(){const from=s.date_from,to=s.date_to,note=$('u-date-note');note.hidden=!from;note.textContent=from?(displayDate(from)+(to?' تا '+displayDate(to):'')):'';$('u-date-open').textContent=from?'تغییر بازهٔ سفر':'انتخاب بازهٔ سفر';}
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
    for(let day=1;day<=month.days;day++){const value=isoShift(month.first,day-1),button=el('button',C.digit(day),'calendar-day');button.type='button';button.dataset.iso=value;button.setAttribute('aria-label',displayDate(value));if(value===calFrom||value===calTo)button.classList.add('selected');if(calFrom&&calTo&&value>calFrom&&value<calTo)button.classList.add('in-range');
      if(calendarMode==='quote'){
        const startAllowed=value>=quoteCalendarBounds.departureMin&&value<=quoteCalendarBounds.departureMax;
        const returnAllowed=calFrom&&!calTo&&C.validQuoteRange(calFrom,value,quoteCalendarBounds);
        button.disabled=!startAllowed&&!returnAllowed;
      }
      button.addEventListener('click',()=>{if(calendarMode==='quote'){
        if(!calFrom||calTo||!C.validQuoteRange(calFrom,value,quoteCalendarBounds)){calFrom=value;calTo=null;}else calTo=value;
      }else if(!calFrom||calTo||value<calFrom){calFrom=value;calTo=null;}else calTo=value;renderCalendar();});grid.append(button);}
    $('u-cal-selection').textContent=calFrom?displayDate(calFrom)+(calTo?' تا '+displayDate(calTo):' · تاریخ پایان را انتخاب کنید'):'تاریخ آغاز را انتخاب کنید';
    $('u-cal-apply').disabled=calendarMode==='quote'&&!C.validQuoteRange(calFrom,calTo,quoteCalendarBounds);
  }
  function openCalendar(){calendarMode='search';quoteCalendarBounds=null;quoteCalendarApply=null;$('u-calendar-title').textContent='تاریخ سفر';document.querySelector('#u-calendar .calendar-quick').hidden=false;calFrom=s.date_from;calTo=s.date_to;const today=new Date().toISOString().slice(0,10),j=C.jalali(calFrom||today);calYear=j.y;calMonth=j.m;renderCalendar();$('u-calendar').showModal();}
  function openQuoteCalendar(start,end,bounds,apply){calendarMode='quote';quoteCalendarBounds=bounds;quoteCalendarApply=apply;$('u-calendar-title').textContent='تاریخ رفت و برگشت';document.querySelector('#u-calendar .calendar-quick').hidden=true;calFrom=C.validQuoteRange(start,end,bounds)?start:null;calTo=calFrom?end:null;const j=C.jalali(calFrom||bounds.departureMin);calYear=j.y;calMonth=j.m;renderCalendar();$('u-calendar').showModal();}
  function quickRange(kind){const today=new Date().toISOString().slice(0,10),weekday=(new Date(today+'T12:00:00Z').getUTCDay()+1)%7,weekStart=isoShift(today,-weekday);
    if(kind==='week'){calFrom=today;calTo=isoShift(weekStart,6);}else if(kind==='weekend'){calFrom=isoShift(weekStart,5+(weekday>5?7:0));calTo=isoShift(calFrom,1);}else{const j=C.jalali(today),next=C.nextJalaliMonth(j.y,j.m,1),month=C.jalaliMonth(next.y,next.m);calFrom=month.first;calTo=isoShift(month.first,month.days-1);}
    const j=C.jalali(calFrom);calYear=j.y;calMonth=j.m;renderCalendar();
  }
  function relative(value){if(!value)return 'زمان بررسی نامشخص';const hours=Math.max(0,Math.floor((Date.now()-Date.parse(value))/3600000));return hours<1?'به‌روزرسانی کمتر از یک ساعت پیش':hours<24?'به‌روزرسانی '+C.num(hours)+' ساعت پیش':'به‌روزرسانی '+C.num(Math.floor(hours/24))+' روز پیش';}
  function routeLine(result,expanded=false){const route=result.route,nodes=C.routeNodes(route,!expanded,expanded),box=el('div',null,'offer-route');
    if(nodes.length){const shown=expanded?nodes:nodes.slice(0,3);if(route.order_known===false)box.append(el('span','مکان‌های گزارش‌شده: '));shown.forEach((name,index)=>{if(index)box.append(el('span',route.order_known===false?'، ':' ← '));box.append(el('bdi',C.digit(name)));});if(!expanded&&nodes.length>3)box.append(el('span',' · '+C.num(nodes.length)+' توقف'));}
    if(route.origin.meeting_point)box.append(el('span','محل حرکت: '+C.digit(route.origin.meeting_point),'meeting-point'));
    return box;
  }
  function transportRow(modes){if(!modes?.length)return null;const row=el('div',null,'transport-row');for(const m of modes){const group=el('span',null,'transport-item');group.append(icon(m),el('span',titleFor(m)));row.append(group);}return row;}
  function priceAmount(price,tag='strong'){const parts=C.priceParts(price);if(parts.length<2)return el(tag,C.money(price));const row=el(tag,null,'price-components');for(const [index,part] of parts.entries()){if(index)row.append(el('span','+','price-plus'));const amount=el('bdi',part);amount.dir='rtl';row.append(amount);}return row;}
  function card(result,offers=[result]){const article=el('article',null,'unified-card');const opener=el('button',null,'card-open');opener.type='button';opener.setAttribute('aria-label','جزئیات '+result.title);opener.addEventListener('click',()=>openDetail(result,offers));article.append(opener);
    const top=el('div',null,'offer-top');top.append(el('span',C.agencyLabel(meta,result.agency.id)),el('span',titleFor(result.trip_kind),'kind-tag'));article.append(top,el('h3',C.digit(result.title),'offer-title'));
    let expanded=false;const route=el('div',null,'route-wrap');route.append(routeLine(result));article.append(route);
    const imageUrl=safeLink(C.cardImageSource(result));if(imageUrl){const img=el('img',null,'offer-image');img.hidden=true;img.alt='تصویر '+result.title;img.loading='lazy';img.decoding='async';img.addEventListener('load',()=>{img.hidden=false;},{once:true});img.addEventListener('error',()=>img.remove(),{once:true});img.src=imageUrl;article.append(img);}
    if(C.routeNodes(result.route,false,true).length>3||C.routeNodes(result.route,false,true).length!==C.routeNodes(result.route,true).length){const b=el('button','نمایش همهٔ توقف‌ها','inline-expand');b.type='button';b.setAttribute('aria-expanded','false');b.addEventListener('click',e=>{e.stopPropagation();expanded=!expanded;route.replaceChildren(routeLine(result,expanded));b.textContent=expanded?'بستن مسیر':'نمایش همهٔ توقف‌ها';b.setAttribute('aria-expanded',String(expanded));});article.append(b);}
    const facts=el('div',null,'offer-facts'),family=C.familySummary(result);facts.append(el('span',C.durationLabel(result.duration)));
    if(family.options>1){const summary=el('span',null,'family-option-summary');if(family.dates>1){summary.append(el('b',C.num(family.dates)),document.createTextNode(' تاریخ'));if(family.dateMin&&family.dateMax)summary.append(document.createTextNode(' · '+displayDate(family.dateMin)+' تا '+displayDate(family.dateMax)));}else summary.append(el('span',C.dateLabel(result.date)));
      if(family.hotels){summary.append(document.createTextNode(' · '));summary.append(el('b',C.num(family.hotels)),document.createTextNode(' هتل'));if(family.starsMin!=null&&family.starsMax!=null)summary.append(document.createTextNode(' · '+C.num(family.starsMin)+(family.starsMax!==family.starsMin?' تا '+C.num(family.starsMax):'')+' ستاره'));}
      facts.append(summary,el('span',C.num(family.options)+' گزینه مطابق فیلتر شما','matched-options'));}
    else facts.append(el('span',C.dateLabel(result.date)));article.append(facts);const transport=transportRow(result.transport_modes);if(transport)article.append(transport);
    const price=el('div',null,'offer-price'),amount=C.money(result.price);if(amount==='نیاز به استعلام')price.append(el('strong',C.priceLabel(result.price)));else price.append(el('span',C.priceLabel(result.price)),priceAmount(result.price));const extra=C.extraCostText(result.price);if(extra)price.append(el('small',extra));if(amount!=='نیاز به استعلام'&&result.price.kind!=='exact'&&!extra)price.append(el('small','نرخ پایه؛ هزینه‌های دیگر ممکن است جدا باشد'));article.append(price);
    const lower=el('div',null,'offer-lower'),status=result.availability.status;if(C.showAvailabilityBadge(result))lower.append(el('span',titleFor(status),'availability '+(status==='limited'?'is-limited':status==='sold_out'?'is-sold':'is-available')));
    if(C.telegramConfirmation(result))lower.append(el('span','ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت','booking-confirmation'));
    if(result.match.matched.length)lower.append(el('span','✓ '+result.match.matched.map(titleFor).join('، '),'match-known'));
    if(result.date?.kind==='unknown'){const date=el('button','؟ تاریخ','match-unknown');date.type='button';date.title='این آژانس تاریخ این سفر را منتشر نکرده است';date.addEventListener('click',e=>{e.stopPropagation();date.textContent=date.title;});lower.append(date);}
    const unknown=result.match.unknown.filter(x=>x!=='date'||result.date?.kind!=='unknown');if(!result.route.origin?.city)unknown.push('origin_city');if(!result.transport_modes?.length)unknown.push('transport');if(status==='unknown'&&s.availability.length&&!unknown.includes('availability'))unknown.push('availability');if(unknown.length){const names=[...new Set(unknown)].map(x=>x==='transport'?'وسیله':titleFor(x));const b=el('button','؟ '+names.join('، '),'match-unknown');b.type='button';b.title='این آژانس اطلاعات '+names.join('، ')+' را منتشر نکرده است';b.addEventListener('click',e=>{e.stopPropagation();b.textContent=b.title;});lower.append(b);}article.append(lower,el('p',relative(result.freshness?.listing_checked_at||result.freshness?.checked_at),'freshness'));
    return article;
  }
  function showWarning(warnings){const box=$('u-warning');box.replaceChildren();if(!warnings?.length||warningDismissed){box.hidden=true;return;}for(const w of warnings){const agency=C.agencyLabel(meta,w.agency_id);const message=w.message||({stale:'اطلاعات این آژانس قدیمی است.',unavailable:'اطلاعات این آژانس فعلاً در دسترس نیست.',filter_unsupported:'فیلتر «'+titleFor(w.filter)+'» برای این آژانس پشتیبانی نمی‌شود.'}[w.code]||'وضعیت این آژانس نیاز به بررسی دارد.');box.append(el('span',agency+': '+message));}const close=el('button','بستن');close.type='button';close.addEventListener('click',()=>{warningDismissed=true;box.hidden=true;});box.append(close);box.hidden=false;}
  function friendlyError(error){return error?.code==='projection_rebuild_needed'?'در حال به‌روزرسانی نتایج. چند لحظه دیگر دوباره تلاش کنید.':error?.status===409?'نتایج به‌روز شد. جست‌وجو را تازه کنید.':error?.message||'ارتباط برقرار نشد. دوباره تلاش کنید.';}
  function errorMessage(message,refresh=false,retry=()=>load(false)){const box=$('u-error');box.replaceChildren(el('span',message));const button=el('button',refresh?'به‌روزرسانی نتایج':'تلاش دوباره');button.type='button';button.addEventListener('click',retry);box.append(button);box.hidden=false;}
  function limitingFilter(){const active=activeNames();if(!active.length)return null;let winner=active[0],smallest=Infinity;for(const entry of active){const [key,id]=entry;const source=key==='destination_ids'?facets?.destinations:key==='trip_kinds'?facets?.trip_kinds:key==='agency_ids'?meta?.agencies:null;const x=source?.find(v=>v.id===id);const count=x?.count??x?.current_count;if(count!=null&&count<smallest){winner=entry;smallest=count;}}return winner;}
  function showEmpty(){const box=$('u-empty');const worst=limitingFilter();$('u-empty-reason').textContent=worst?'فیلتر «'+worst[2]+'» بیشترین محدودیت را ایجاد کرده است.':'فیلتر دیگری را امتحان کنید.';$('u-remove-limiting').hidden=!worst;$('u-remove-limiting').onclick=worst?()=>removeFilter(worst[0],worst[1]):null;box.hidden=false;}
  async function load(append=false){if(loading||!loaded)return;loading=true;const id=++serial;const cursor=append?nextCursor:null;if(!append){$('u-error').hidden=true;$('u-empty').hidden=true;$('u-results').replaceChildren();displayRows=[];nextCursor=null;}
    let timer=setTimeout(()=>{if(id===serial)$('u-skeleton').hidden=false;},300);$('u-more').disabled=true;
    try{const response=await A.search({...s,cursor});if(id!==serial)return;if(append&&catalogVersion&&response.catalog_version!==catalogVersion){const e=new Error('نتایج به‌روز شد. جست‌وجو را تازه کنید.');e.status=409;throw e;}catalogVersion=response.catalog_version;lastResponse=response;lastCount=response.total;facets=response.facets||facets;nextCursor=response.next_cursor;
      $('u-count').textContent=C.num(response.total)+' پیشنهاد از '+C.num(C.resultAgencyCount(response))+' آژانس';showWarning(response.warnings);
      displayRows.push(...response.results);const fragment=document.createDocumentFragment();for(const group of C.groupOffers(displayRows))fragment.append(card(group.result,group.offers));$('u-results').replaceChildren(fragment);
      if(!firstResultsMarked){window.MiniAppBoot?.mark('first-results');firstResultsMarked=true;}
      if(!response.total)showEmpty();$('u-more').hidden=!nextCursor;renderQuick();renderActive();if($('u-filters').open)renderAdvanced();
    }catch(e){if(id!==serial)return;if(e.code==='projection_rebuild_needed'){$('u-results').replaceChildren();displayRows=[];lastResponse=null;$('u-count').textContent='در حال به‌روزرسانی نتایج';}errorMessage(friendlyError(e),e.status===409);nextCursor=null;$('u-more').hidden=true;}
    finally{clearTimeout(timer);$('u-skeleton').hidden=true;$('u-more').disabled=false;loading=false;}
  }
  function detailSection(title,items,render){if(!items?.length)return null;const section=el('section',null,'detail-section');section.append(el('h3',title));const list=el('div',null,'detail-items');for(const item of items)list.append(render(item));section.append(list);return section;}
  function updateOptionHash(value){const hash=C.optionHash(C.hashState(s),value);history.replaceState(null,'',location.pathname+location.search+hash);}
  async function mountOptionBrowser(host,detail,selected,groupOffers,currentTourId){
    const cardId=selected.card_id||selected.family_id||detail.family_id||selected.tour_id,restored=C.optionFromHash(location.hash),same=restored.product===cardId;
    let direction=same?restored.option_direction:'date_first',chosenDate=same?restored.option_date:(detail.option_date||selected.date?.start||null),chosenAccommodation=same?restored.accommodation:(selected.accommodation?.key||null),sort='price',query='',stars=null,board=null,current=null,busy=false;
    const shell=el('section',null,'option-browser'),heading=el('div',null,'option-heading'),title=el('h3','انتخاب تاریخ، هتل و قیمت'),reverse=el('button','اول هتل را انتخاب کنید','secondary option-direction');reverse.type='button';reverse.setAttribute('aria-pressed',String(direction==='hotel_first'));heading.append(title,reverse);
    const notice=el('p','', 'detail-note option-notice');notice.hidden=true;const skeleton=el('div',null,'option-skeleton');for(let i=0;i<3;i++)skeleton.append(el('span'));
    const months=el('div',null,'option-months');months.setAttribute('aria-label','ماه سفر');
    const dates=el('div',null,'option-dates');dates.setAttribute('role','listbox');dates.setAttribute('aria-label','تاریخ‌های قابل انتخاب');
    const filters=el('div',null,'option-local-filters'),find=el('input'),sortSelect=el('select'),starSelect=el('select'),boardSelect=el('select');find.type='search';find.placeholder='جست‌وجوی نام هتل';find.setAttribute('aria-label','جست‌وجوی نام هتل');sortSelect.setAttribute('aria-label','مرتب‌سازی هتل‌ها');for(const [v,t] of [['price','ارزان‌ترین'],['stars','بیشترین ستاره'],['name','نام هتل']])sortSelect.append(option(v,t));starSelect.setAttribute('aria-label','حداقل ستاره');starSelect.append(option('','همهٔ ستاره‌ها'));boardSelect.setAttribute('aria-label','وعدهٔ غذایی');boardSelect.append(option('','همهٔ وعده‌ها'));filters.append(find,sortSelect,starSelect,boardSelect);
    const list=el('div',null,'option-hotel-list'),more=el('button','نمایش بیشتر','secondary option-more');more.type='button';more.hidden=true;const empty=el('p','برای این تاریخ هتلی موجود نیست — تاریخ دیگری انتخاب کنید','option-empty');empty.hidden=true;
    const partyHost=el('section',null,'party-calculator');partyHost.hidden=true;shell.append(heading,notice,skeleton,months,dates,filters,list,empty,more,partyHost);host.replaceChildren(shell);
    const body=(cursor=null)=>({...s,cursor:null,limit:20,offer_id:selected.offer_id,direction,option_date:chosenDate,accommodation_key:chosenAccommodation,hotel_query:query||null,option_sort:sort,option_cursor:cursor,stars_min:stars,meal_plans:board?[board]:s.meal_plans});
    const exact=async offer=>{if(!offer)return;chosenAccommodation=offer.accommodation?.key||chosenAccommodation;chosenDate=offer.date?.start||chosenDate;updateOptionHash({product:cardId,option_date:chosenDate,accommodation:chosenAccommodation,option_direction:direction});const next=await A.detail(offer.tour_id||currentTourId,offer.offer_id,s,chosenDate);renderDetail(next,{...offer,card_id:cardId,option_summary:selected.option_summary||{option_count:2}},groupOffers,offer.tour_id||currentTourId);};
    function dateText(item){const amount=item.price_min_irr?C.money({kind:'from',per_person_irr:item.price_min_irr}):'نیاز به استعلام';return C.dateLabel({kind:item.kind,start:item.start,end:item.end,start_jalali:item.start_jalali})+' · '+amount;}
    function hotelRow(item,single=false){const b=el(single?'div':'button',null,'option-hotel'+(single?' option-fact':''));if(!single){b.type='button';b.setAttribute('aria-pressed',String(item.key===chosenAccommodation));}const name=el('strong',C.digit(item.name_fa||'اقامت بدون نام'));name.dir='auto';const facts=[item.stars!=null?C.num(item.stars)+' ستاره':null,item.area,item.board,item.room].filter(Boolean).map(C.digit).join(' · ');const price=el('span',C.priceLabel(item.price)+' · '+C.money(item.price),'option-hotel-price');b.append(name,el('span',facts||'جزئیات اقامت را آژانس منتشر نکرده است'),price);if(!single)b.addEventListener('click',async()=>{chosenAccommodation=item.key;notice.hidden=true;try{if(direction==='hotel_first'){chosenDate=null;updateOptionHash({product:cardId,option_date:null,accommodation:chosenAccommodation,option_direction:direction});await fetchOptions();notice.textContent='اکنون تاریخ موجود برای این هتل را انتخاب کنید.';notice.hidden=false;}else await exact(current.offers.find(x=>x.offer_id===item.offer_id)||item);}catch(e){notice.textContent=e.message;notice.hidden=false;}});return b;}
    let chosenMonth=null;const partyCounts=new Map();
    const lineAmounts=line=>{const order={IRR:0,USD:1,EUR:2};return (line.components||[]).slice().sort((a,b)=>(order[a.currency]??99)-(order[b.currency]??99)).map(C.amountText).filter(Boolean).join(' + ');};
    function renderParty(pricing){partyHost.replaceChildren();partyHost.hidden=false;partyHost.append(el('h4','محاسبهٔ قیمت مسافران'));
      if(!chosenDate){partyHost.append(el('p','ابتدا تاریخ سفر را انتخاب کنید.','detail-note'));return;}
      if(!pricing?.supported){const count=pricing?.fixed_count||2,message=pricing?.reason==='fixed_party'?'قیمت فقط برای جستجوی '+C.num(count)+' بزرگسال اعلام شده — برای ترکیب دیگر در سایت آژانس استعلام کنید':'قیمت تفکیکی مسافران برای این گزینه منتشر نشده است.';partyHost.append(el('p',message,'detail-note'));return;}
      const start=C.startPartyLine(pricing);if(start)partyHost.append(el('p','شروع قیمت: '+lineAmounts(start),'party-start-price'));
      const key=[pricing.date,pricing.accommodation_key||''].join('|'),counts=partyCounts.get(key)||{};if(!Object.values(counts).some(Number)&&start)counts[start.id]=1;partyCounts.set(key,counts);
      const rows=el('div',null,'party-rows'),total=el('div',null,'party-total');total.setAttribute('aria-live','polite');const breakdown=el('details',null,'party-breakdown'),breakSummary=el('summary','ریز محاسبه');breakdown.append(breakSummary);partyHost.append(rows,total,breakdown);
      const age=line=>line.age_min!=null&&line.age_max!=null&&!/[0-9۰-۹]/u.test(line.label||'')?' · '+C.num(line.age_min)+' تا '+C.num(line.age_max)+' سال':'';
      const refresh=()=>{const result=C.partyTotals(pricing,counts);total.replaceChildren();breakdown.replaceChildren(breakSummary);const message=result.reason==='adult_required'?'حداقل یک بزرگسال انتخاب کنید.':result.reason==='capacity_exceeded'?'تعداد مسافران از ظرفیت این تاریخ بیشتر است.':result.components.length?result.components.map(C.amountText).join(' + '):'تعداد مسافران را انتخاب کنید.';total.append(el('span',result.valid?'جمع کل':'جمع فعلی'),el('strong',message));if(pricing.price_kind){const kindLabel={exact:'قیمت قطعی',from:'قیمت از',indicative:'قیمت تقریبی',quote_required:'نیاز به استعلام'}[pricing.price_kind]||'نوع قیمت نامشخص';total.append(el('small',kindLabel+(pricing.observed_at?' · '+relative(pricing.observed_at):'')));}for(const item of result.breakdown){const unit=lineAmounts(item.line),sum=item.components.map(C.amountText).join(' + '),row=el('p');row.append(el('span',C.num(item.count)+' × '+C.digit(item.line.label)+' ('),el('bdi',unit),el('span',') = '),el('bdi',sum));breakdown.append(row);}
        for(const row of rows.children){const id=row.dataset.lineId,line=pricing.lines.find(x=>x.id===id),count=Number(counts[id]||0),adults=result.adults;row.querySelector('.party-count').textContent=C.num(count);row.querySelector('.party-minus').disabled=count<1||(line.traveler_category==='adult'&&count===1&&adults===1);row.querySelector('.party-plus').disabled=pricing.capacity!=null&&result.totalCount>=pricing.capacity;}}
      const change=(line,delta)=>{const result=C.partyCountChange(pricing,counts,line.id,delta);if(result.changed){for(const key of Object.keys(counts))delete counts[key];Object.assign(counts,result.counts);}refresh();};
      for(const line of pricing.lines){const row=el('div',null,'party-row');row.dataset.lineId=line.id;const label=el('div',null,'party-label');label.append(el('strong',C.digit(line.label)),el('span',age(line)));const step=el('div',null,'party-stepper'),minus=el('button','−','party-minus'),number=el('output','۰','party-count'),plus=el('button','+','party-plus');minus.type=plus.type='button';minus.setAttribute('aria-label','کم کردن '+line.label);plus.setAttribute('aria-label','افزودن '+line.label);minus.addEventListener('click',()=>change(line,-1));plus.addEventListener('click',()=>change(line,1));step.append(minus,number,plus);row.append(label,step);rows.append(row);}if(pricing.capacity!=null)partyHost.append(el('p','ظرفیت اعلام‌شدهٔ این تاریخ: '+C.num(pricing.capacity)+' نفر','detail-note'));refresh();}
    function renderDates(data){const all=data.dates||[],groups=new Map();for(const item of all){const j=item.start_jalali,key=j?j.y+'-'+j.m:'unknown',label=j?j.month_name+' '+C.num(j.y):'تاریخ‌های دیگر';if(!groups.has(key))groups.set(key,{label,items:[]});groups.get(key).items.push(item);}const selected=all.find(x=>x.start===chosenDate),selectedKey=selected?.start_jalali?selected.start_jalali.y+'-'+selected.start_jalali.m:null;if(!chosenMonth||!groups.has(chosenMonth))chosenMonth=selectedKey||groups.keys().next().value;months.replaceChildren();months.hidden=groups.size<2||direction==='hotel_first'&&!chosenAccommodation;for(const [key,group] of groups){const button=el('button',group.label,'option-month');button.type='button';button.setAttribute('aria-pressed',String(key===chosenMonth));button.addEventListener('click',()=>{chosenMonth=key;renderDates(data);});months.append(button);}dates.replaceChildren();dates.hidden=direction==='hotel_first'&&!chosenAccommodation;if(dates.hidden)return;for(const item of groups.get(chosenMonth)?.items||[]){const b=el('button',dateText(item),'option-date');b.type='button';b.setAttribute('role','option');b.setAttribute('aria-selected',String(item.start===chosenDate));b.addEventListener('click',async()=>{if(item.start===chosenDate)return;chosenDate=item.start;notice.hidden=true;const previous=chosenAccommodation;try{const next=await fetchOptions();if(previous&&next.selected_offer)await exact(next.selected_offer);else if(previous){chosenAccommodation=null;updateOptionHash({product:cardId,option_date:chosenDate,accommodation:null,option_direction:direction});notice.textContent='این هتل در تاریخ تازه موجود نیست؛ هتل دیگری انتخاب کنید.';notice.hidden=false;document.querySelector('.selected-option-content')?.remove();document.querySelector('.option-sticky')?.remove();}}catch(e){notice.textContent=e.message;notice.hidden=false;}});dates.append(b);}}
    function render(data,append=false){current=data;if(!chosenDate&&data.selected_date)chosenDate=data.selected_date;const singleAccommodation=data.total===1&&(data.accommodations||[]).length===1&&!data.next_cursor;if(singleAccommodation&&!chosenAccommodation)chosenAccommodation=data.accommodations[0].key;skeleton.hidden=true;renderDates(data);
      if(!append)list.replaceChildren();for(const item of data.accommodations||[])list.append(hotelRow(item,singleAccommodation));empty.hidden=Boolean(list.children.length);more.hidden=!data.next_cursor;more.dataset.cursor=data.next_cursor||'';
      starSelect.replaceChildren(option('','همهٔ ستاره‌ها'));for(const x of data.facets?.stars||[])starSelect.append(option(x.id,C.num(x.id)+' ستاره · '+C.num(x.count)));
      boardSelect.replaceChildren(option('','همهٔ وعده‌ها'));for(const x of data.facets?.meal_plans||[])boardSelect.append(option(x.id,(labels[x.id]||x.id)+' · '+C.num(x.count)));starSelect.value=stars==null?'':String(stars);boardSelect.value=board||'';renderParty(data.party_pricing);
    }
    async function fetchOptions(cursor=null,append=false){if(busy)return current;busy=true;if(!append){skeleton.hidden=false;empty.hidden=true;}try{const data=await A.options(currentTourId,body(cursor));render(data,append);return data;}finally{busy=false;}}
    reverse.addEventListener('click',async()=>{direction=direction==='date_first'?'hotel_first':'date_first';notice.hidden=true;if(direction==='hotel_first'){chosenDate=null;chosenAccommodation=null;document.querySelector('.selected-option-content')?.remove();}reverse.textContent=direction==='hotel_first'?'اول تاریخ را انتخاب کنید':'اول هتل را انتخاب کنید';reverse.setAttribute('aria-pressed',String(direction==='hotel_first'));updateOptionHash({product:cardId,option_date:chosenDate,accommodation:chosenAccommodation,option_direction:direction});await fetchOptions();});
    sortSelect.addEventListener('change',()=>{sort=sortSelect.value;fetchOptions();});starSelect.addEventListener('change',()=>{stars=starSelect.value?Number(starSelect.value):null;fetchOptions();});boardSelect.addEventListener('change',()=>{board=boardSelect.value||null;fetchOptions();});let timer;find.addEventListener('input',()=>{clearTimeout(timer);timer=setTimeout(()=>{query=find.value.trim();fetchOptions();},250);});more.addEventListener('click',()=>fetchOptions(more.dataset.cursor,true));
    try{const data=await fetchOptions();if(chosenAccommodation&&!data.selected_offer){chosenAccommodation=null;notice.textContent='انتخاب قبلی دیگر در دسترس نیست؛ گزینهٔ دیگری انتخاب کنید.';notice.hidden=false;updateOptionHash({product:cardId,option_date:chosenDate,accommodation:null,option_direction:direction});}}catch(e){skeleton.hidden=true;notice.textContent=e.message;notice.hidden=false;}
  }
  function renderDetail(detail,selected,groupOffers=[selected],currentTourId=selected.tour_id){const root=$('tour-detail');root.replaceChildren();const agency=el('p',C.agencyLabel(meta,selected.agency?.id),'detail-agency');root.append(agency);
    const source=safeLink(detail.source_url||selected.source_url);if(source){const a=el('a','مشاهده در وب‌سایت آژانس ↗','source-link');a.href=source;a.target='_blank';a.rel='noopener noreferrer';root.append(a);}
    const allChoices=[...(detail.offers||[])];for(const offer of groupOffers)if(!allChoices.some(x=>x.offer_id===offer.offer_id||x.offer_ids?.includes(offer.offer_id)))allChoices.push(offer);
    const selectedId=detail.selected_offer_id||detail.preselected_offer_id||selected.offer_id;
    selected=allChoices.find(offer=>offer.offer_id===selectedId)||selected;
    const {choices,similar}=C.distinctDetailChoices(allChoices,selectedId);choices.sort((a,b)=>(a.date?.start||'9999-99-99').localeCompare(b.date?.start||'9999-99-99')||String(a.offer_id).localeCompare(String(b.offer_id)));
    const facts=choices.map(C.detailChoiceFacts);
    const extraLabels={label:'',hotel:'هتل: ',origin:'مبدأ: ',route:'مسیر: ',duration:'مدت: ',transport:'وسیله: ',meal:'وعده: ',availability:'ظرفیت: '};
    const differing=Object.keys(extraLabels).filter(key=>new Set(facts.map(f=>f[key])).size>1);
    const extraText=(key,value)=>extraLabels[key]+(key==='transport'?value.split('، ').map(x=>labels[x]||x).join('، '):key==='meal'||key==='availability'?labels[value]||value:value);
    async function loadFamilyChoice(found,date=detail.option_date){if(!found)return;$('tour-detail').replaceChildren(el('p','در حال دریافت جزئیات…'));try{const targetTourId=found.tour_id||currentTourId;const next=await A.detail(targetTourId,found.offer_id,s,date);const compatible=(next.family_options||[]).find(x=>x.offer_id===found.offer_id)||(next.family_options||[])[0]||found;if(compatible.tour_id&&compatible.tour_id!==targetTourId){const target=await A.detail(compatible.tour_id,compatible.offer_id,s,date);renderDetail(target,compatible,groupOffers,compatible.tour_id);}else renderDetail(next,compatible,groupOffers,targetTourId);}catch(e){$('tour-detail').replaceChildren(el('p',e.message));}}
    async function chooseOffer(found){if(!found)return;const targetTourId=found.tour_id||currentTourId;if(targetTourId!==currentTourId)return loadFamilyChoice(found);renderDetail({...detail,selected_offer_id:found.offer_id},found,groupOffers,currentTourId);}
    const familyOptions=detail.family_options||[],familyDates=(detail.option_dates||[]).filter(x=>x.start),familyMode=Boolean(detail.family_axes?.includes('hotel')&&(familyDates.length>1||detail.family_option_total>1||familyOptions.some(x=>x.tour_id!==currentTourId))),optionMode=familyMode||choices.length>1||Number(selected.option_summary?.option_count)>1;
    if(optionMode){const browser=el('div',null,'option-browser-host');root.append(browser);mountOptionBrowser(browser,detail,selected,groupOffers,currentTourId);}
    else if(choices.length&&(choices.length>1||similar)){const field=el('fieldset',null,'detail-offers');field.append(el('legend','انتخاب حرکت یا پیشنهاد'));const initial=6,hidden=[];for(const [index,offer] of choices.entries()){const card=el('label',null,'detail-offer-card'),radio=el('input');radio.type='radio';radio.name='detail-offer-choice';radio.value=offer.offer_id;radio.checked=offer.offer_id===selectedId;radio.addEventListener('change',()=>chooseOffer(offer));const content=el('span',null,'detail-offer-content'),fact=facts[index];content.append(el('span','گزینه '+C.num(index+1),'detail-offer-index'),el('strong',fact.date),el('span',fact.price));if(fact.amount)content.append(el('bdi',fact.amount));for(const key of differing)if(fact[key])content.append(el('bdi',C.digit(extraText(key,fact[key])),'detail-offer-hotel'));card.append(radio,content);if(index>=initial){card.hidden=true;hidden.push(card);}field.append(card);}if(hidden.length){const datesOnly=new Set(facts.map(x=>x.date)).size===choices.length,more=el('button','نمایش '+C.num(hidden.length)+(datesOnly?' تاریخ دیگر':' گزینهٔ دیگر'),'inline-expand detail-offer-more');more.type='button';more.setAttribute('aria-expanded','false');more.addEventListener('click',()=>{const expanded=more.getAttribute('aria-expanded')==='true';for(const card of hidden)card.hidden=expanded;more.setAttribute('aria-expanded',String(!expanded));more.textContent=expanded?'نمایش '+C.num(hidden.length)+(datesOnly?' تاریخ دیگر':' گزینهٔ دیگر'):'نمایش گزینه‌های کمتر';});field.append(more);}root.append(field);}
    if(similar)root.append(el('p','این تور چند گزینهٔ مشابه دارد؛ جزئیات را با استعلام بررسی کنید','detail-note'));
    const selectedContent=el('div',null,'selected-option-content'),summary=el('div',null,'detail-summary'),parts=C.priceParts(selected.price),priceSummary=el('span',null,'summary-price');priceSummary.append(el('span',C.priceLabel(selected.price)));if(parts.length)priceSummary.append(priceAmount(selected.price,'span'));summary.append(el('strong',C.dateLabel(selected.date)),el('span',C.durationLabel(selected.duration)),priceSummary);const extra=C.extraCostText(selected.price);if(extra)summary.append(el('span',extra));selectedContent.append(summary);root.append(selectedContent);
    if(C.telegramConfirmation(selected))selectedContent.append(el('p','ثبت‌نام از طریق تلگرام · نیاز به تأیید ظرفیت','detail-note'));
    const ownedFacts=C.selectedOfferFacts(detail,selected);
    const selectedHotels=ownedFacts.hasOwnedAccommodation?ownedFacts.stays:(allChoices.length===1?(detail.hotels||[]).map(h=>({hotel:h,nights:null})):[]);
    for(const section of [detailSection('برنامهٔ سفر',detail.itinerary_days||detail.itinerary,x=>{const item=el('div',null,'detail-item');item.append(el('strong',(x.day_number?'روز '+C.num(x.day_number)+' · ':'')+C.digit(x.title||'برنامهٔ سفر')),el('p',C.digit(x.description||'')));return item;}),
      detailSection('رفت و برگشت',selected.transport_details,x=>{const item=el('div',null,'detail-item'),parts=[x.direction==='outbound'?'رفت':x.direction==='inbound'?'برگشت':null,x.operator,x.service_number,x.departure_datetime?C.digit(x.departure_datetime.replace('T',' · ')):null].filter(Boolean);item.append(el('bdi',parts.join(' · ')));return item;}),
      detailSection('هتل‌ها',selectedHotels,x=>{const h=x.hotel,item=el('div',null,'detail-item hotel-detail');item.append(el('bdi',C.digit(h.name||h.name_fa||''),'hotel-name'));const city=h.city_name_fa||h.location?.city_name_fa||h.city||h.location?.city||h.location?.name;const facts=el('span',null,'hotel-facts');if(city)facts.append(el('bdi',C.digit(city)));if(x.nights!=null)facts.append(el('span',C.num(x.nights)+' شب'));const stars=h.stars??h.star_rating;if(stars!=null){const star=el('span',null,'hotel-stars');star.append(starIcon(),el('span',C.num(stars)+' ستاره'));facts.append(star);}item.append(facts);return item;}),
      detailSection('نرخ اتاق‌ها',ownedFacts.roomRates,x=>{const item=el('div',null,'detail-item room-rate-detail');item.append(el('span',C.rateLabel(x.label)),el('bdi',x.amounts.map(C.digit).join(' + ')));return item;}),
      detailSection('خدمات',detail.services,x=>el('p',C.digit(String(x.description||'').replace(/^\s*[-•*]+\s*/u,''))+(x.inclusion_status==='excluded'?' · شامل نیست':''),'detail-item'))])if(section)selectedContent.append(section);
    if(selected.price?.observed_at)selectedContent.append(el('p','زمان مشاهدهٔ قیمت: '+relative(selected.price.observed_at).replace('به‌روزرسانی ','').replace(' پیش',' پیش'),'detail-note'));
    if(selected.capabilities?.live_quote&&selected.quote_inputs?.supported){const block=el('section',null,'detail-section live-quote');selectedContent.append(block);renderQuoteForm(block,currentTourId,selected.quote_inputs);}
    else selectedContent.append(el('p','استعلام آنی برای این پیشنهاد پشتیبانی نمی‌شود؛ قیمت و ظرفیت را با آژانس تأیید کنید.','detail-note'));
    if(optionMode&&source){const sticky=el('div',null,'option-sticky'),text=el('span',C.priceLabel(selected.price)+' · '+C.money(selected.price));const cta=el('a','مشاهده و رزرو در سایت آژانس','primary');cta.href=source;cta.target='_blank';cta.rel='noopener noreferrer';sticky.append(text,cta);selectedContent.append(sticky);}
  }
  function renderQuoteForm(block,tourId,config){block.replaceChildren(el('h3','استعلام آنی پرواز و اتاق'));if(!config?.supported||!config.origins?.length){block.append(el('p','پیکربندی جاری این پیشنهاد برای استعلام آنلاین در دسترس نیست.','detail-note'));return;}
    block.append(el('p','مبلغ‌ها برای همهٔ مسافران و کل اقامت است؛ مشاهدهٔ نرخ و ظرفیت رزرو قطعی نیست.','detail-note'));
    const form=el('form',null,'unified-quote-form');
    const field=(title,type)=>{const label=el('label',title),control=el(type==='select'?'select':'input');if(type!=='select')control.type=type;control.required=true;label.append(control);form.append(label);return control;};
    const origin=field('مبدأ دقیق','select');for(const [index,place] of config.origins.entries()){const op=option(String(index),C.digit(place.names_by_language?.fa||place.name||place.city||place.code));origin.append(op);}
    let dateBounds;try{dateBounds=C.quoteDateBounds(config.constraints,new Date().toISOString().slice(0,10));}catch{block.append(el('p','بازهٔ تاریخ این پیشنهاد برای استعلام در دسترس نیست.','detail-note'));return;}
    const dateLabel=el('div','تاریخ رفت و برگشت','quote-date-label'),dateOpen=el('button','انتخاب تاریخ رفت و برگشت','quote-date-open secondary'),dateNote=el('p','تاریخ سفر را از تقویم شمسی انتخاب کنید.','detail-note quote-date-note');dateOpen.type='button';dateOpen.setAttribute('aria-label','انتخاب تاریخ رفت و برگشت از تقویم شمسی');const start=el('input'),end=el('input');start.type=end.type='hidden';start.name='start_date';end.name='end_date';form.append(dateLabel,dateOpen,dateNote,start,end);
    dateOpen.addEventListener('click',()=>openQuoteCalendar(start.value,end.value,dateBounds,(from,to)=>{start.value=from||'';end.value=to||'';dateNote.textContent=from&&to?displayDate(from)+' تا '+displayDate(to):'تاریخ سفر را از تقویم شمسی انتخاب کنید.';dateOpen.textContent=from&&to?'تغییر تاریخ رفت و برگشت':'انتخاب تاریخ رفت و برگشت';}));
    const count=field('تعداد اتاق','select');for(let i=1;i<=Math.min(config.constraints?.max_rooms||3,3);i++)count.append(option(String(i),C.num(i)));
    const rooms=el('div',null,'quote-room-list');form.append(rooms);
    function roomFields(){rooms.replaceChildren();for(let i=0;i<Number(count.value);i++){const item=el('fieldset',null,'quote-room');item.append(el('legend','اتاق '+C.num(i+1)));const adults=el('input'),ages=el('input');adults.type='text';adults.inputMode='numeric';adults.pattern='[0-9۰-۹٠-٩]+';adults.value=C.num(Math.min(2,config.constraints?.adults_per_room_max||4));adults.required=true;adults.className='quote-adults';ages.type='text';ages.inputMode='numeric';ages.className='quote-ages';for(const input of [adults,ages])input.addEventListener('input',()=>{input.value=C.persianInputDigits(input.value);});const a=el('label','بزرگسال');a.append(adults);const c=el('label','سن کودکان (۱ تا ۱۱، با فاصله)');c.append(ages);item.append(a,c);rooms.append(item);}}
    count.addEventListener('change',roomFields);roomFields();
    const choices=el('div',null,'quote-choices'),hotel=el('select'),flight=el('select');for(const [title,control] of [['هتل',hotel],['پرواز',flight]]){const label=el('label',title);label.append(control);choices.append(label);}choices.hidden=true;form.append(choices);
    const submit=el('button','استعلام قیمت و ظرفیت','primary');submit.type='submit';form.append(submit);const output=el('div',null,'quote-output');output.setAttribute('aria-live','polite');block.append(form,output);
    let selectionKey='',serial=0;
    const quoteMoney=value=>value?.amount!=null?C.money({kind:'exact',original:value}):'مبلغ نامشخص';
    function renderQuote(result){output.replaceChildren();const q=result.quote||{};const status={failed:'استعلام انجام نشد؛ دوباره تلاش کنید.',unsupported:'این تاریخ یا ترکیب مسافران قابل استعلام نیست.',unavailable:'برای انتخاب فعلی اتاق یا پرواز مطابق پیدا نشد.',partial:'بخشی از نتیجه نیازمند تأیید است.'};if(status[q.status])output.append(el('p',status[q.status],'detail-note'));if(result.truncated)output.append(el('p','بخشی از گزینه‌های منبع نمایش داده شده است.','detail-note'));
      for(const offer of q.offers||[]){const live=offer.live_details;if(!live)continue;const box=el('div',null,'quote-result-card');box.append(el('strong',C.digit(live.hotel?.name_fa||live.hotel?.name||'پیشنهاد استعلام‌شده')));if(live.rooms?.length)box.append(el('p',C.num(live.rooms.length)+' اتاق · '+C.num(live.nights??0)+' شب'));if(live.flight?.price)box.append(el('p','پرواز همهٔ مسافران: '+quoteMoney(live.flight.price)));if(live.room_price)box.append(el('p','اقامت کل اتاق‌ها: '+quoteMoney(live.room_price)));if(live.source_display_total)box.append(el('p','جمع نمایش‌داده‌شده در منبع: '+quoteMoney(live.source_display_total)));box.append(el('p','قیمت و ظرفیت را پیش از پرداخت با آژانس تأیید کنید.','detail-note'));output.append(box);}
      const expiry=C.quoteExpiryLabel(q.expires_at);if(expiry)output.append(el('p','اعتبار این نتیجه تا '+expiry+' است.','detail-note'));
    }
    form.addEventListener('submit',async event=>{event.preventDefault();if(submit.disabled)return;try{if(!C.validQuoteRange(start.value,end.value,dateBounds))throw Error('تاریخ رفت و برگشت معتبر را از تقویم انتخاب کنید.');const travelers=[],allocations=[];for(const box of rooms.children){const adultText=C.asciiDigits(box.querySelector('.quote-adults').value.trim()),adults=/^\d+$/.test(adultText)?Number(adultText):NaN,raw=C.asciiDigits(box.querySelector('.quote-ages').value.trim());if(!Number.isInteger(adults)||adults<(config.constraints?.adults_per_room_min||1)||adults>(config.constraints?.adults_per_room_max||4)||raw&&!/^[\d\s,،]+$/.test(raw))throw Error('تعداد بزرگسال یا سن کودکان معتبر نیست.');const ages=raw?raw.split(/[\s,،]+/).filter(Boolean).map(Number):[];if(ages.length>(config.constraints?.children_per_room_max||3)||ages.some(a=>!Number.isInteger(a)||a<(config.constraints?.infant_age_min||1)||a>(config.constraints?.child_age_max||11)))throw Error('سن کودکان باید بین ۱ تا ۱۱ باشد.');const ids=[];for(const age of [...Array(adults).fill(null),...ages]){const id='p'+(travelers.length+1);ids.push(id);travelers.push({id,category:age==null?'adult':age<=2?'infant':'child',...(age==null?{}:{age})});}allocations.push({traveler_ids:ids});}
      if(travelers.length>(config.constraints?.max_travelers||9))throw Error('تعداد مسافران بیش از حد مجاز است.');const request={...config.request_defaults,start_date:start.value,end_date:end.value,origin:config.origins[Number(origin.value)],party:{travelers,rooms:allocations}},key=JSON.stringify(request);if(key===selectionKey){if(hotel.value)request.accommodation_option_id=hotel.value;if(flight.value)request.transport_option_id=flight.value;}const current=++serial;submit.disabled=true;output.replaceChildren(el('p','در حال بررسی نرخ و ظرفیت…','detail-note'));try{const result=await A.quote(tourId,request);if(current!==serial||!$('tour-dialog').open)return;selectionKey=key;hotel.replaceChildren(...(result.hotels||[]).map(h=>option(h.id,C.digit(h.name_fa||h.name||'هتل'))));flight.replaceChildren(...(result.flights||[]).map(f=>option(f.id,C.digit((f.segments||[]).map(x=>x.airline_name||x.airline_code).filter(Boolean).join(' / ')||'پرواز'))));hotel.value=result.selected_hotel_id||hotel.value;flight.value=result.selected_flight_id||flight.value;choices.hidden=!hotel.options.length||!flight.options.length;renderQuote(result);}catch(e){output.replaceChildren(el('p',e.message,'detail-note'));}finally{submit.disabled=false;}}
      catch(e){output.replaceChildren(el('p',e.message,'detail-note'));}});
  }
  async function openDetail(result,offers=[result]){priorScroll=window.scrollY;detailOpen=true;const dialog=$('tour-dialog');$('tour-detail-title').textContent=C.digit(result.title);$('tour-detail').replaceChildren(el('p','در حال دریافت جزئیات…'));dialog.showModal();tg?.BackButton?.show?.();try{renderDetail(await A.detail(result.tour_id,result.offer_id,s),result,offers,result.tour_id);}catch(e){$('tour-detail').replaceChildren(el('p',e.message));}}
  function closeDetail(){if($('tour-dialog').open)$('tour-dialog').close();}
  const pickerIds={destination:{input:'u-destination',field:'u-destination-field',panel:'u-place-panel',list:'u-place-list'},origin:{input:'u-origin',field:'u-origin-field',panel:'u-origin-panel',list:'u-origin-list'}};
  let suppressPickerFocus=false;
  const placeKey=value=>String(value||'').normalize('NFKC').replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\u064B-\u065F\u0670]/g,'').toLocaleLowerCase('fa-IR').trim();
  const placeKind=kind=>({country:'کشور',city:'شهر',province:'استان',attraction:'جاذبه'})[kind]||'مقصد';
  function picker(kind){const ids=pickerIds[kind];return {input:$(ids.input),field:$(ids.field),panel:$(ids.panel),list:$(ids.list)};}
  function updatePickerChips(){
    const id=s.destination_ids[0],known=meta?.facets.destinations.find(x=>x.id===id);
    selectedDestination=id?(known||(selectedDestination?.id===id?selectedDestination:{id,name_fa:'مقصد انتخاب‌شده'})):null;
    $('u-destination-chip').hidden=!id;$('u-destination-chip-name').textContent=selectedDestination?.name_fa||'';
    const origin=meta?.facets.origin_cities.find(x=>x.id===s.origin_city_id);
    $('u-origin-chip').hidden=!s.origin_city_id;$('u-origin-chip-name').textContent=origin?.name_fa||'شهر انتخاب‌شده';
  }
  function cancelPlaceRequest(){clearTimeout(placeTimer);searchAbort?.abort();searchAbort=null;placeQueryVersion++;}
  function closePicker(kind){const {input,panel}=picker(kind);panel.hidden=true;input.setAttribute('aria-expanded','false');input.removeAttribute('aria-activedescendant');if(kind==='destination')cancelPlaceRequest();}
  function placeOption(place,kind,index,panel=true){
    const button=el('button',null,'place-option');button.type='button';button.disabled=Number(place.count)===0;
    if(panel){button.id='u-'+kind+'-option-'+index;button.setAttribute('role','option');button.setAttribute('aria-selected','false');}
    const name=el('strong',C.digit(place.name_fa));name.dir='auto';
    const detail=placeKind(place.kind)+(place.parent_name_fa?' · '+place.parent_name_fa:'')+' · '+C.num(place.count)+' پیشنهاد';
    button.append(name,el('small',C.digit(detail)));button.addEventListener('click',()=>selectPlace(kind,place));return button;
  }
  function selectPlace(kind,place){
    const input=picker(kind).input;input.value='';
    if(kind==='destination'){selectedDestination=place;setState({destination_ids:[place.id]},false);}
    else setState({origin_city_id:place.id},false);
    closePicker(kind);if($('u-places').open)$('u-places').close();
    suppressPickerFocus=true;input.focus({preventScroll:true});suppressPickerFocus=false;
  }
  function placeGroup(list,title,places,kind,startIndex){
    if(!places.length)return startIndex;
    const group=el('div',null,'place-group');group.setAttribute('role','group');group.setAttribute('aria-label',title);group.append(el('div',title,'place-group-title'));
    places.forEach(place=>group.append(placeOption(place,kind,startIndex++,true)));list.append(group);return startIndex;
  }
  function placeMessage(list,text){list.replaceChildren(el('div',text,'place-empty'));}
  function fitPickerRows(kind){
    const {panel,list}=picker(kind);panel.style.maxHeight='';
    if(panel.hidden||!list.querySelector('.place-option'))return;
    const cap=Math.min(window.innerHeight*.6,420);
    const fixed=panel.getBoundingClientRect().height-list.getBoundingClientRect().height;
    let used=0,complete=0;
    for(const item of list.querySelectorAll('.place-group-title,.place-option')){
      used+=item.getBoundingClientRect().height;
      if(item.classList.contains('place-option')&&used<=cap-fixed+.5)complete=used;
    }
    if(complete)panel.style.maxHeight=Math.min(cap,complete+fixed)+'px';
  }
  function renderPopular(kind){
    const {list}=picker(kind);list.replaceChildren();list.scrollTop=0;if(!meta){placeMessage(list,'در حال آماده‌سازی مکان‌ها…');return;}
    if(kind==='origin'){
      const origins=[...(meta.facets.origin_cities||[])].filter(x=>Number(x.count)>0).sort((a,b)=>b.count-a.count).slice(0,8);
      placeGroup(list,'مبدأهای پرطرفدار',origins,kind,0);
    }else{
      let index=0;
      index=placeGroup(list,'خارجی',C.popularPlaces(meta.facets.destinations,placeCountries,'foreign'),kind,index);
      placeGroup(list,'داخلی',C.popularPlaces(meta.facets.destinations,placeCountries,'domestic'),kind,index);
    }
    if(!list.querySelector('[role=option]'))placeMessage(list,'مقصدهای پرطرفدار در حال آماده‌سازی‌اند. فهرست کامل را باز کنید.');
    fitPickerRows(kind);
  }
  function renderTyped(kind,rows){
    const {list}=picker(kind);list.replaceChildren();list.scrollTop=0;
    if(!rows.length){placeMessage(list,'نتیجه‌ای پیدا نشد. املای مکان را بررسی کنید یا فهرست کامل را باز کنید.');return;}
    placeGroup(list,'نتایج جست‌وجو',rows,kind,0);
    fitPickerRows(kind);
  }
  function startPlaceSearch(kind){
    const {input,list}=picker(kind),query=input.value.trim();
    if(!query){renderPopular(kind);return;}
    if(kind==='origin'){
      const rows=(meta?.facets.origin_cities||[]).filter(x=>placeKey(x.name_fa).includes(placeKey(query))&&Number(x.count)>0).sort((a,b)=>b.count-a.count).slice(0,12);
      renderTyped(kind,rows);return;
    }
    cancelPlaceRequest();placeMessage(list,'در حال جست‌وجوی مقصدها…');const version=placeQueryVersion;
    placeTimer=setTimeout(async()=>{
      searchAbort=new AbortController();
      try{const rows=await A.places(query,{signal:searchAbort.signal});if(version!==placeQueryVersion||input.value.trim()!==query)return;renderTyped(kind,rows);}
      catch(error){if(version===placeQueryVersion&&error.name!=='AbortError')placeMessage(list,'جست‌وجو در دسترس نیست. فهرست کامل را باز کنید.');}
    },250);
  }
  function openPicker(kind){
    for(const other of Object.keys(pickerIds))if(other!==kind)closePicker(other);
    const {input,panel}=picker(kind);panel.hidden=false;input.setAttribute('aria-expanded','true');input.removeAttribute('aria-activedescendant');startPlaceSearch(kind);
  }
  function movePickerActive(kind,step){
    const {input,list}=picker(kind),choices=[...list.querySelectorAll('[role=option]:not(:disabled)')];if(!choices.length)return;
    const current=choices.findIndex(x=>x.id===input.getAttribute('aria-activedescendant'));
    const next=choices[(current+step+choices.length)%choices.length];
    for(const option of choices)option.setAttribute('aria-selected',String(option===next));
    input.setAttribute('aria-activedescendant',next.id);next.scrollIntoView({block:'nearest'});
  }
  function fullPlaceRows(kind){return kind==='destination'?meta?.facets.destinations||[]:meta?.facets.origin_cities||[];}
  function renderPlaceSheet(){
    const root=$('u-places-list'),query=placeKey($('u-places-search').value),rows=fullPlaceRows(placeSheetKind).filter(x=>!query||placeKey(x.name_fa).includes(query));root.replaceChildren();
    if(!rows.length){root.append(el('p','نتیجه‌ای پیدا نشد. نام یا املای مکان را بررسی کنید.','place-empty'));return;}
    const groups=placeSheetKind==='origin'?[['شهرهای مبدأ',rows]]:[['خارجی',rows.filter(x=>C.placeRegion(x,placeCountries)==='foreign')],['داخلی',rows.filter(x=>C.placeRegion(x,placeCountries)==='domestic')],['سایر مقصدها',rows.filter(x=>!C.placeRegion(x,placeCountries))]];
    const rank={country:0,city:0,province:1,attraction:2};
    for(const [title,items] of groups){if(!items.length)continue;root.append(el('h3',title,'place-group-title'));
      items.sort((a,b)=>(rank[a.kind]??3)-(rank[b.kind]??3)||Number(b.count)-Number(a.count)||String(a.name_fa).localeCompare(String(b.name_fa),'fa'));
      for(const item of items)root.append(placeOption(item,placeSheetKind,0,false));
    }
  }
  function openPlaceSheet(kind){
    closePicker(kind);placeSheetKind=kind;$('u-places-title').textContent=kind==='destination'?'همه مقصدها':'همهٔ مبدأها';
    $('u-places-clear').textContent=kind==='destination'?'همهٔ مقصدها':'همهٔ مبدأها';$('u-places-search').value='';
    renderPlaceSheet();$('u-places').showModal();$('u-places-search').focus();
  }
  function onBack(){if(detailOpen){closeDetail();return;}for(const id of ['u-places','u-calendar','u-filters','u-agencies'])if($(id).open){closeSheet(id);return;}showTab(false);history.replaceState(null,'',location.pathname+location.search+'#map');}
  async function init(bootAttempt=window.MiniAppBoot?.state.id){if(loaded){window.MiniAppBoot?.toursReady(bootAttempt);return;}if(initializing===bootAttempt)return;initializing=bootAttempt;
    const active=()=>!window.MiniAppBoot||window.MiniAppBoot.current(bootAttempt);
    const countries=window.UnifiedToursBootstrap?.countries||fetch('/assets/unified-tours-place-countries.json').then(r=>r.ok?r.json():{});
    countries.then(value=>{if(!window.MiniAppBoot||window.MiniAppBoot.state.id===bootAttempt){placeCountries=value;for(const kind of ['destination','origin'])if(!picker(kind).panel.hidden&&!picker(kind).input.value.trim())renderPopular(kind);}}).catch(()=>{});
    try{const response=await A.meta();if(!active())return;meta=response;facets=meta.facets;loaded=true;renderSelections();window.MiniAppBoot?.mark('tours-meta-end');window.MiniAppBoot?.toursReady(bootAttempt);load(false);}catch(e){if(!active())return;loaded=false;errorMessage(friendlyError(e),false,()=>init());window.MiniAppBoot?.fail(friendlyError(e),bootAttempt);}finally{if(initializing===bootAttempt)initializing=null;}
  }
  $('map-tab').addEventListener('click',()=>{showTab(false);history.replaceState(null,'',location.pathname+location.search+'#map');});
  $('tours-tab').addEventListener('click',()=>{showTab(true);updateHash();});
  document.querySelector('.app-tabs').addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) {e.preventDefault();const tours=e.key==='End'||e.key==='ArrowLeft';showTab(tours);(tours?$('tours-tab'):$('map-tab')).focus();}});
  $('unified-form').addEventListener('submit',e=>{e.preventDefault();if($('u-destination').value.trim()){errorMessage('مقصد را از فهرست پیشنهادها انتخاب کنید.');return;}if($('u-origin').value.trim()){errorMessage('شهر مبدأ را از فهرست پیشنهادها انتخاب کنید.');return;}readHeader();load(false);});
  $('u-date-open').addEventListener('click',openCalendar);
  $('u-cal-prev').addEventListener('click',()=>{const j=C.nextJalaliMonth(calYear,calMonth,-1);calYear=j.y;calMonth=j.m;renderCalendar();});
  $('u-cal-next').addEventListener('click',()=>{const j=C.nextJalaliMonth(calYear,calMonth,1);calYear=j.y;calMonth=j.m;renderCalendar();});
  document.querySelectorAll('[data-range]').forEach(b=>b.addEventListener('click',()=>quickRange(b.dataset.range)));
  $('u-cal-apply').addEventListener('click',()=>{if(calendarMode==='quote'){if(!C.validQuoteRange(calFrom,calTo,quoteCalendarBounds))return;quoteCalendarApply?.(calFrom,calTo);}else setState({date_from:calFrom,date_to:calTo},false);closeSheet('u-calendar');});
  $('u-cal-clear').addEventListener('click',()=>{calFrom=null;calTo=null;if(calendarMode==='quote')quoteCalendarApply?.(null,null);else setState({date_from:null,date_to:null},false);closeSheet('u-calendar');});
  $('u-edit-search').addEventListener('click',()=>{$('unified-form').scrollIntoView({block:'start',behavior:'instant'});$('u-destination').focus({preventScroll:true});});
  $('u-sort').addEventListener('change',()=>setState({sort:$('u-sort').value}));
  $('u-more').addEventListener('click',()=>load(true));
  $('u-clear-all').addEventListener('click',()=>{selectedDestination=null;$('u-destination').value='';$('u-origin').value='';setState(C.defaults);});
  $('u-advanced-open').addEventListener('click',()=>openSheet('u-filters'));
  $('u-show-results').addEventListener('click',()=>{readAdvanced();closeSheet('u-filters');load(false);});
  $('u-reset-advanced').addEventListener('click',()=>{setState({duration_buckets:[],transport_modes:[],meal_plans:[],availability:[],stars_min:null,price_min_irr:null,price_max_irr:null,nights_min:null,nights_max:null,match_mode:'relaxed'},false);renderAdvanced();});
  $('u-agency-done').addEventListener('click',()=>closeSheet('u-agencies'));
  $('u-agency-find').addEventListener('input',agencySheet);
  $('u-places-search').addEventListener('input',renderPlaceSheet);
  $('u-places-done').addEventListener('click',()=>closeSheet('u-places'));
  $('u-places-clear').addEventListener('click',()=>{if(placeSheetKind==='destination'){selectedDestination=null;$('u-destination').value='';setState({destination_ids:[]});}else{$('u-origin').value='';setState({origin_city_id:null});}closeSheet('u-places');});
  document.querySelectorAll('.sheet-close').forEach(b=>b.addEventListener('click',()=>closeSheet(b.dataset.close)));
  $('tour-close').addEventListener('click',closeDetail);$('tour-dialog').addEventListener('close',()=>{detailOpen=false;tg?.BackButton?.hide?.();window.scrollTo(0,priorScroll);});
  tg?.BackButton?.onClick?.(onBack);
  for(const kind of Object.keys(pickerIds)){
    const {input,field,panel,list}=picker(kind);
    input.addEventListener('focus',()=>{if(!suppressPickerFocus)openPicker(kind);});
    input.addEventListener('click',()=>{if(panel.hidden)openPicker(kind);});
    input.addEventListener('input',()=>{
      if(kind==='destination'&&s.destination_ids.length){selectedDestination=null;setState({destination_ids:[]},false);}
      if(kind==='origin'&&s.origin_city_id)setState({origin_city_id:null},false);
      openPicker(kind);
    });
    input.addEventListener('keydown',event=>{
      if(event.key==='Escape'){if(!panel.hidden){event.preventDefault();closePicker(kind);}return;}
      if(event.key==='ArrowDown'||event.key==='ArrowUp'){
        event.preventDefault();if(panel.hidden)openPicker(kind);movePickerActive(kind,event.key==='ArrowDown'?1:-1);return;
      }
      if(event.key==='Enter'&&!panel.hidden){const target=list.querySelector('#'+input.getAttribute('aria-activedescendant'))||list.querySelector('[role=option]:not(:disabled)');if(target){event.preventDefault();target.click();}}
    });
    $(kind==='destination'?'u-destination-toggle':'u-origin-toggle').addEventListener('click',()=>{input.focus();openPicker(kind);});
    $(kind==='destination'?'u-destination-clear':'u-origin-clear').addEventListener('click',()=>{
      input.value='';if(kind==='destination'){selectedDestination=null;setState({destination_ids:[]});}else setState({origin_city_id:null});
      input.focus();openPicker(kind);
    });
    $(kind==='destination'?'u-place-more':'u-origin-more').addEventListener('click',()=>openPlaceSheet(kind));
    field.addEventListener('focusout',()=>{setTimeout(()=>{if(!field.contains(document.activeElement)&&!$('u-places').open)closePicker(kind);},0);});
  }
  document.addEventListener('pointerdown',event=>{for(const kind of Object.keys(pickerIds))if(!picker(kind).field.contains(event.target))closePicker(kind);});
  window.addEventListener('resize',()=>{for(const kind of Object.keys(pickerIds))if(!picker(kind).panel.hidden)fitPickerRows(kind);});
  window.addEventListener('hashchange',()=>{if(location.hash.startsWith('#tours')){s=C.fromHash(location.hash);showTab(true);renderSelections();if(loaded)load(false);}else showTab(false);});
  let scrollQueued=false;function updateCompactVisibility(){const compact=activeTab&&$('unified-form').getBoundingClientRect().bottom<0;$('u-compact-bar').hidden=!compact;}
  window.addEventListener('scroll',()=>{if(scrollQueued)return;scrollQueued=true;requestAnimationFrame(()=>{updateCompactVisibility();scrollQueued=false;});},{passive:true});
  if('IntersectionObserver' in window)new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&nextCursor&&!loading&&activeTab)load(true);},{rootMargin:'200px'}).observe($('u-sentinel'));
  if(A.preview){$('preview-label').hidden=false;$('tours-tab').disabled=false;init().then(()=>{showTab(true);updateHash();});}
  else document.addEventListener('miniapp-ready',e=>{if(!e.detail.gateReady)return;A.setCsrf(e.detail.csrf);$('tours-tab').disabled=false;if(e.detail.authenticated&&e.detail.toursEnabled)init(e.detail.bootAttempt);if(location.hash.startsWith('#tours')&&e.detail.toursEnabled)showTab(true);});
  if(A.preview){const choices=[['','پیش‌فرض'],['empty','بدون نتیجه'],['warning','اختلال آژانس'],['stale','دادهٔ قدیمی'],['network_error','خطای شبکه'],['catalog_changed','تغییر فهرست'],['projection_rebuild_needed','به‌روزرسانی فهرست']];const panel=el('div',null,'preview-dev'),toggle=el('button','حالت‌های نمونه','preview-dev-toggle'),label=el('label','حالت پیش‌نمایش'),select=el('select');toggle.type='button';toggle.setAttribute('aria-expanded','false');toggle.addEventListener('click',()=>{label.hidden=!label.hidden;toggle.setAttribute('aria-expanded',String(!label.hidden));});label.hidden=true;for(const [id,name] of choices)select.append(option(id,name));select.value=new URLSearchParams(location.search).get('demo')||'';select.addEventListener('change',()=>{const url=new URL(location.href);select.value?url.searchParams.set('demo',select.value):url.searchParams.delete('demo');location.href=url.href;});label.append(select);panel.append(toggle,label);document.body.append(panel);}
})();
