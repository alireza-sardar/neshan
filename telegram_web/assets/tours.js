'use strict';
(() => {
  const modes = {flight:'هواپیما',train:'قطار',bus:'اتوبوس',car:'خودرو',ferry:'کشتی',cruise:'کروز',walking:'پیاده',other:'سایر'};
  const meals = {BB:'صبحانه',HB:'صبحانه و یک وعده',FB:'سه وعده',AI:'همهٔ وعده‌ها و خدمات منتخب',UAI:'خدمات فراگیر',UI:'خدمات فراگیر طبق منبع',RO:'بدون وعدهٔ غذایی'};
  const currencies = {IRR:'تومان',USD:'دلار آمریکا',EUR:'یورو'};
  let canUse = null, featureEnabled = null, active = false, initialized = false, tourMeta = null;
  let applied = {}, loaded = 0, requestSerial = 0, controller = null, detailSerial = 0;
  let bootAttempt=null,initializing=false,firstResultsMarked=false;
  const fields = {'tour-query':'query','tour-origin':'origin','tour-destination':'destination','tour-nights':'nights',
    'tour-stars':'hotel_stars_min','tour-meal':'meal_plan','tour-transport':'transport_mode','tour-hotel':'hotel_name',
    'tour-date':'start_date','tour-currency':'currency','tour-price-min':'price_min','tour-price-max':'price_max'};

  const faDigits = value => String(value).replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]);
  const latinDigits = value => String(value).replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[٬,\s]/g,'').replace(/٫/g,'.');
  const absent = new Set(['تعداد شب انتخابی','نرخ پرواز','انتخاب تاریخ','انتخاب هتل','unknown hotel','unknown','unspecified','unavailable','not_applicable','unpriced','نامشخص','null','undefined','-','--','—']);
  const known = value => value != null && (typeof value !== 'string' || Boolean(value.trim()) && !absent.has(value.trim().toLowerCase()));
  const join = (values, separator=' · ') => (values||[]).filter(known).join(separator);
  function factText(value) {
    if(!known(value))return '';
    if(Array.isArray(value))return join(value.map(factText),'، ');
    if(typeof value==='object')return join(Object.entries(value).map(([key,item])=>factText(item)?key+': '+factText(item):''));
    return String(value);
  }
  const locationName = value => known(value?.name) ? value.name : known(value?.city) ? value.city : '';
  function money(value, currency) {
    // Decimal strings remain decimal strings; IRR is displayed as toman without FX conversion.
    let [whole, fraction=''] = String(value).split('.');
    if(currency==='IRR') { fraction=whole.slice(-1)+fraction; whole=whole.slice(0,-1)||'0'; }
    fraction=fraction.replace(/0+$/,'');
    try { return new Intl.NumberFormat('fa-IR').format(BigInt(whole))+(fraction?'٫'+faDigits(fraction):'')+' '+(currencies[currency]||currency); }
    catch { return faDigits(value)+' '+(currencies[currency]||currency); }
  }
  function priceText(components) { return Object.entries(components||{}).filter(([c,a])=>known(c)&&known(a)).map(([c,a])=>money(a,c)).join(' + '); }
  function dateText(value) {
    if(!known(value))return '';
    try { return new Intl.DateTimeFormat('fa-IR',{year:'numeric',month:'long',day:'numeric'}).format(new Date(value.length===10?value+'T12:00:00Z':value)); }
    catch { return value; }
  }
  const isolate = (value, direction='auto') => known(value) ? ({auto:'\u2068',ltr:'\u2066',rtl:'\u2067'}[direction])+String(value)+'\u2069' : '';
  function quoteDateTime(value, observation=false, dateOnly=false) {
    if(typeof value!=='string'||!known(value))return '';
    if(dateOnly) { if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return '';value+='T00:00:00'; }
    const match=value.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?(Z|[+-]\d{2}:\d{2})?$/);
    if(!match)return '';
    const [,year,month,day,hour,minute,second='00',offset]=match;
    // Source flight times have no zone. UTC is only a civil-calendar container;
    // do not shift source wall clocks into the browser's zone or Tehran.
    const civil=new Date(`${year}-${month}-${day}T${hour}:${minute}:${second}Z`);
    if(!Number.isFinite(civil.getTime())||civil.toISOString().slice(0,19)!==`${year}-${month}-${day}T${hour}:${minute}:${second}`)return '';
    const instant=offset?new Date(value):civil;
    if(!Number.isFinite(instant.getTime())||(observation&&!offset))return '';
    const timeZone=observation?'Asia/Tehran':'UTC',date=observation?instant:civil;
    const calendar=new Intl.DateTimeFormat('fa-IR-u-ca-persian',{timeZone,year:'numeric',month:'long',day:'numeric'}).format(date);
    if(dateOnly)return calendar;
    const clock=new Intl.DateTimeFormat('fa-IR',{timeZone,hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(date);
    const zone=observation?' (تهران)':offset?' ('+isolate(offset==='Z'?'UTC':'UTC'+faDigits(offset),'ltr')+')':'';
    return calendar+'، ساعت '+isolate(clock,'ltr')+zone;
  }
  function duration(value) {
    if(value?.nights!=null)return number(value.nights)+' شب'+(value.days!=null?' و '+number(value.days)+' روز':'');
    if(value?.days!=null)return number(value.days)+' روز';
    return known(value?.original_text)?value.original_text:'';
  }
  const factKey = value => String(value||'').replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/\u200c/g,' ').replace(/\s+/g,' ').trim().toLowerCase();
  function variantSummary(variants, mainDuration) {
    const main=factKey(duration(mainDuration)), seen=new Set(), labels=[];
    for(const variant of variants||[]) {
      const name=known(variant.name)?variant.name:'', length=duration(variant.duration);
      if(!name&&factKey(length)===main)continue;
      const label=join([name,length]), key=factKey(label);
      if(key&&!seen.has(key)) { seen.add(key);labels.push(label); }
    }
    return labels;
  }
  function scheduleDate(spec, window=false) {
    if(!spec?.iso_date)return known(spec?.original_text)?spec.original_text:'';
    const value=dateText(spec.iso_date);
    if(spec.value_status!=='derived')return value;
    const method=spec.conversion_method||'';
    if(method==='start + stated nights')return value+' (برآورد بر اساس تعداد شب؛ زمان پرواز تأیید نشده)';
    if(window||method.includes('window boundary'))return value+' (مرز بازهٔ اعلام‌شده؛ تاریخ حرکت دقیق نیست)';
    if(method.startsWith('jdatetime.togregorian'))return value+' (تبدیل از تاریخ شمسی منبع)';
    return value+' (برگرفته از اطلاعات منبع؛ نیازمند تأیید)';
  }
  function hotelLabel(name, stars) {
    if(!known(name)&&stars==null)return null;
    const label=elem('span',null,'tour-hotel-label');label.dir='rtl';
    if(known(name)) { const text=elem('bdi',name);text.dir='auto';label.append(text); }
    if(stars!=null) {
      if(known(name))label.append(document.createTextNode(' · '));
      const rating=elem('span',null,'tour-star-rating');rating.dir='ltr';
      rating.setAttribute('role','img');rating.setAttribute('aria-label',number(stars)+' ستاره');
      const count=elem('span',null,'tour-star-count');count.textContent=number(stars);count.setAttribute('aria-hidden','true');
      const icon=document.createElementNS('http://www.w3.org/2000/svg','svg');
      icon.classList.add('tour-star-icon');icon.setAttribute('viewBox','0 0 24 24');
      icon.setAttribute('aria-hidden','true');icon.setAttribute('focusable','false');
      const path=document.createElementNS('http://www.w3.org/2000/svg','path');
      path.setAttribute('d','M12 2l3.09 6.26L22 9.27l-5 4.87L18.18 21 12 17.76 5.82 21 7 14.14 2 9.27l6.91-1.01z');
      icon.append(path);rating.append(count,icon);label.append(rating);
    }
    return label;
  }
  function error(text) { $('tour-error').textContent=text||''; $('tour-error').hidden=!text; }
  function setBusy(busy) {
    $('tour-loading').hidden=!busy; $('tour-cards').setAttribute('aria-busy',String(busy));
    $('tour-submit').disabled=canUse!==true||busy; $('tour-more').disabled=busy;
  }
  function inputs() {
    const values={sort:$('tour-sort').value,limit:20};
    for(const [id,key] of Object.entries(fields)) {
      let value=$(id).value.trim();
      if(!value)continue;
      if(['nights','hotel_stars_min'].includes(key)) value=Number(value);
      if(['price_min','price_max'].includes(key))value=latinDigits(value);
      values[key]=value;
    }
    return values;
  }
  function options(id, values, label) {
    const select=$(id), first=select.firstElementChild;
    select.replaceChildren(first);
    for(const value of (values||[]).filter(known)) { const option=elem('option',label?label(value):value); option.value=value; select.append(option); }
  }
  async function initialize() {
    if(canUse!==true||initialized||initializing)return;
    initializing=true;const attempt=bootAttempt;
    setBusy(true);
    try {
      window.MiniAppBoot?.mark('tours-meta-start');tourMeta=await api('/api/tours/meta',{signal:window.MiniAppBoot?.state.signal});
      if(window.MiniAppBoot&&!window.MiniAppBoot.current(attempt))return;
      options('tour-origin',tourMeta.origins); options('tour-destination',tourMeta.destinations);
      options('tour-nights',tourMeta.nights,n=>number(n)+' شب');
      options('tour-meal',tourMeta.meal_plans,m=>join([m,meals[m]]));
      options('tour-transport',tourMeta.transport_modes,m=>modes[m]||m);
      $('tour-freshness').textContent=`${number(tourMeta.record_count)} تور در فهرست فعلی سایت${dateText(tourMeta.observed_at)?' · آخرین بررسی فهرست: '+dateText(tourMeta.observed_at):''}`;
      initialized=true;
      window.MiniAppBoot?.mark('tours-meta-end');window.MiniAppBoot?.toursReady(attempt);
      if(active)await load(false);else setBusy(false);
    } catch(e) { if(!window.MiniAppBoot||window.MiniAppBoot.current(attempt)){error(e.message);setBusy(false);window.MiniAppBoot?.fail(e.message,attempt);} }
    finally{initializing=false;}
  }
  function showTab(tours) {
    if(featureEnabled===false)tours=false;
    active=tours;
    $('map-view').hidden=tours; $('tours-view').hidden=!tours;
    for(const [id,selected] of [['map-tab',!tours],['tours-tab',tours]]) { $(id).setAttribute('aria-selected',String(selected)); $(id).tabIndex=selected?0:-1; }
    document.querySelector('.source').textContent=tours?'طاهاگشت':'Google Maps';
    document.title=tours?'نقشه خوان · تورهای طاهاگشت':'نقشه خوان · جست‌وجوی مکان';
    document.querySelector('footer>div').textContent=tours?'داده‌های تور از اطلاعات عمومی طاهاگشت گردآوری شده‌اند.':'داده ها از اطلاعات عمومی گوگل مپ گردآوری می‌شوند.';
    history.replaceState(null,'',tours?'#tours':location.pathname);
    if(tours) { $('tour-guest').hidden=canUse!==false; if(canUse===true)initialize(); }
  }
  function activeFilters() {
    const labels={query:'عبارت',origin:'مبدأ',destination:'مقصد',nights:'شب',hotel_stars_min:'حداقل ستاره',meal_plan:'غذا',hotel_name:'هتل',transport_mode:'سفر',start_date:'حرکت',price_min:'حداقل قیمت',price_max:'حداکثر قیمت',currency:'ارز'};
    const chips=[];
    for(const [key,label] of Object.entries(labels))if(applied[key]!=null&&applied[key]!=='') {
      let value=applied[key];
      if(key==='transport_mode')value=modes[value]||value;
      if(key==='currency')value=currencies[value]||value;
      if(key==='start_date')value=dateText(value);
      chips.push(elem('span',label+': '+faDigits(value),'badge'));
    }
    $('tour-active-filters').replaceChildren(...chips);
    const code=applied.currency||'IRR';
    $('tour-sort-note').textContent=applied.sort?.startsWith('price')?`مقایسهٔ نرخ‌های منتشرشده در ${currencies[code]}؛ تبدیل ارز انجام نمی‌شود.`:applied.sort==='departure'?'مرتب‌سازی بر اساس تاریخ‌های دقیقِ ثبت‌شده برای پیشنهادها.':'';
  }
  function cardPrice(tour) {
    const code=applied.currency||'IRR';
    const singles=tour.prices.filter(p=>p.components_complete&&Object.keys(p.components).length===1&&p.components[code]!=null);
    if(singles.length)return {text:'از '+money(singles.reduce((a,b)=>Number(a.components[code])<=Number(b.components[code])?a:b).components[code],code),note:'هر بزرگسال در اتاق دو‌تخته · نرخ منتشرشده'};
    const published=tour.prices.find(p=>priceText(p.components));
    if(published)return {text:priceText(published.components),note:'اجزای منتشرشدهٔ نرخ دو‌تخته'};
    const advertised=(tour.advertised_prices||[]).find(p=>priceText(p.components));
    return advertised?{text:(advertised.price_kind==='from'?'از ':'')+priceText(advertised.components),note:'قیمت اعلام‌شده در فهرست'}:null;
  }
  function tourCard(tour) {
    const article=elem('article',null,'tour-card'); article.dataset.id=tour.id;
    if(known(tour.title))article.append(elem('h3',tour.title));
    const route=routeText(tour.origins,tour.destinations,tour.route_order_known,locationName(tour.return_destination));
    if(route)article.append(elem('p',route,'tour-route'));
    const badges=elem('div',null,'tour-meta');
    if(duration(tour.duration))badges.append(elem('span',duration(tour.duration),'badge'));
    if(tour.exact_departure_dates?.length)badges.append(elem('span','حرکت: '+dateText(tour.exact_departure_dates[0]),'badge'));
    else if(join(tour.departure_labels,'، '))badges.append(elem('span','زمان اعلام‌شده: '+join(tour.departure_labels,'، '),'badge'));
    if(badges.children.length)article.append(badges);
    const hotels=(tour.hotels||[]).map(h=>hotelLabel(h.name,h.stars)).filter(Boolean);
    if(hotels.length) {
      const line=elem('p',tour.hotels_bound_to_offers===false?'هتل‌های معرفی‌شده: ':'','tour-hotel');
      hotels.slice(0,3).forEach((hotel,i)=> { if(i)line.append(document.createTextNode(' / '));line.append(hotel); });
      if(hotels.length>3)line.append(document.createTextNode(` · ${number(hotels.length-3)} گزینهٔ دیگر`));
      article.append(line);
    }
    const price=cardPrice(tour);
    if(price) { const box=elem('div',null,'tour-price');box.append(elem('small',price.note),elem('strong',price.text));article.append(box); }
    const actions=elem('div',null,'card-actions'), button=elem('button','جزئیات و گزینه‌ها','secondary');button.type='button';button.addEventListener('click',()=>openDetail(tour));actions.append(button);
    const link=actionLink(tour.url_kind==='listing'?'صفحهٔ فهرست تور ↗':'صفحهٔ تور ↗',tour.url);if(link)actions.append(link);
    article.append(actions);return article;
  }
  async function load(more) {
    if(canUse!==true)return;
    const serial=++requestSerial;
    controller?.abort();controller=new AbortController();
    error('');setBusy(true);
    const filters=more?{...applied,offset:loaded}:{...inputs(),offset:0};
    try {
      const data=await api('/api/tours/search',{method:'POST',body:JSON.stringify(filters),signal:controller.signal});
      if(serial!==requestSerial)return;
      applied={...filters};
      if(!more) { loaded=0; $('tour-cards').replaceChildren(); }
      for(const tour of data.results)$('tour-cards').append(tourCard(tour));
      if(!firstResultsMarked){window.MiniAppBoot?.mark('first-results');firstResultsMarked=true;}
      loaded+=data.results.length;
      $('tour-count').textContent=number(data.total);
      $('tour-empty').hidden=data.total!==0;
      $('tour-empty').querySelector('h3').textContent=tourMeta?.record_count===0?'هیچ تور پیش‌رویی در فهرست بررسی‌شده پیدا نشد':'توری با این فیلترها پیدا نشد';
      $('tour-empty').querySelector('p').textContent=tourMeta?.record_count===0?'برای مشاهدهٔ پیشنهادهای جدید، بعداً دوباره بررسی کنید.':'یک فیلتر را حذف کنید یا فیلترها را پاک کنید.';
      $('tour-more').hidden=loaded>=data.total;
      $('tour-more').textContent=`نمایش تورهای بیشتر (${number(loaded)} از ${number(data.total)})`;
      activeFilters();
    } catch(e) { if(e.name!=='AbortError')error(e.message); }
    finally { if(serial===requestSerial)setBusy(false); }
  }
  function section(parent,title) { const s=elem('section',null,'tour-detail-section');s.append(elem('h3',title));parent.append(s);return s; }
  function textList(parent,items,ordered=false) { const list=elem(ordered?'ol':'ul');for(const item of items.filter(known))list.append(elem('li',item));if(list.children.length)parent.append(list); }
  function quoteLine(parent,parts,className='') {
    const line=elem('p',null,className);line.dir='rtl';
    for(const part of parts.filter(known)) {
      if(line.childNodes.length)line.append(document.createTextNode(' · '));
      if(part instanceof Node)line.append(part);
      else { const text=elem('bdi',part);text.dir='auto';line.append(text); }
    }
    if(line.childNodes.length)parent.append(line);
    return line;
  }
  function quoteAirport(place,plain=false) {
    const name=known(place?.city)?place.city:known(place?.name)?place.name:'',code=known(place?.code)?place.code:'';
    if(plain)return join([isolate(name),code?isolate('('+code+')','ltr'):''],' ');
    if(!name&&!code)return '';
    const label=elem('span',null,'tour-quote-airport');label.dir='rtl';
    if(name) { const text=elem('bdi',name);text.dir='auto';label.append(text); }
    if(code) { if(name)label.append(document.createTextNode(' '));const text=elem('bdi','('+code+')');text.dir='ltr';label.append(text); }
    return label;
  }
  function quoteRooms(parent,rooms) {
    const groups=new Map();
    for(const room of rooms||[]) {
      const name=known(room?.name)?room.name.trim():'',meal=known(room?.meal_plan)?meals[room.meal_plan]||room.meal_plan.trim():'';
      if(!name&&!meal)continue;
      const key=JSON.stringify([name,meal]),group=groups.get(key)||{name,meal,count:0};group.count++;groups.set(key,group);
    }
    const list=elem('ul',null,'tour-quote-room-list');list.dir='rtl';
    for(const {name,meal,count} of groups.values()) {
      const item=elem('li');quoteLine(item,[count>1?number(count)+' اتاق':'',name,meal]);list.append(item);
    }
    if(list.children.length)parent.append(list);
  }
  function quoteFlight(parent,segments) {
    for(const segment of segments||[]) {
      const flight=elem('div',null,'tour-quote-flight');
      quoteLine(flight,[{outbound:'رفت',inbound:'برگشت'}[segment.direction],segment.airline_name||segment.airline_code,
        known(segment.flight_number)?'شمارهٔ پرواز '+isolate(faDigits(segment.flight_number),'ltr'):''],'tour-quote-flight-title');
      const from=quoteAirport(segment.origin),to=quoteAirport(segment.destination),route=elem('p',null,'tour-quote-route');route.dir='rtl';
      if(from)route.append(from);if(from&&to)route.append(elem('span',' ← ','tour-quote-arrow'));if(to)route.append(to);
      if(route.childNodes.length)flight.append(route);
      const departure=quoteDateTime(segment.departure),arrival=quoteDateTime(segment.arrival);
      quoteLine(flight,[departure?'خروج: '+departure:'']);quoteLine(flight,[arrival?'ورود: '+arrival:'']);
      if(flight.childNodes.length)parent.append(flight);
    }
  }
  function facts(parent,pairs) { const box=elem('div',null,'tour-facts');for(const [label,value] of pairs)if(known(value))box.append(elem('p',label+': '+value));if(box.children.length)parent.append(box); }
  function components(parts) {
    return (parts||[]).map(p=>{
      if(p.amount_status==='known'&&known(p.amount_decimal)&&known(p.currency_code))return money(p.amount_decimal,p.currency_code)+(p.component_type==='discount'?' (تخفیف، مشروط)':'');
      return known(p.original_amount_text)?p.original_amount_text:'';
    }).filter(Boolean).join(' + ');
  }
  function ageText(line) {
    const min=line.age_min, max=line.age_max;
    if(min!=null&&max!=null)return `${number(min)} تا ${number(max)} سال${line.age_max_inclusive===false?' (کمتر از حد بالا)':''}`;
    if(min!=null)return `${line.age_min_inclusive===false?'بیش از':'از'} ${number(min)} سال`;
    if(max!=null)return `${line.age_max_inclusive===false?'کمتر از':'تا'} ${number(max)} سال`;
    return '';
  }
  const chargeLabels={per_person:'برای هر نفر',per_room:'برای هر اتاق',per_booking:'برای هر رزرو',per_group:'برای کل گروه',per_night:'برای هر شب',per_segment:'برای هر مسیر'};
  function roomContext(line) {
    return join([line.room_occupancy!=null?'اتاق '+number(line.room_occupancy)+' نفره':'',
      {with_bed:'با تخت',without_bed:'بدون تخت',extra_bed:'تخت اضافه'}[line.bed_requirement],ageText(line)]);
  }
  function routeText(origins, destinations, orderKnown, returnDestination) {
    const start=join(origins,' / '), stops=(destinations||[]).filter(known);
    const end=stops.join(orderKnown||stops.length===1?' ← ':'، ');
    if(stops.length>1&&!orderKnown)return join([start?'مبدأ: '+start:'',end?'مقصدها: '+end:''],' · ');
    const route=start&&end?start+' ← '+end:start?'مبدأ: '+start:end?'مقصد: '+end:'';
    return route&&known(returnDestination)?route+' ← '+returnDestination:route;
  }
  function renderDetail(data) {
    const root=$('tour-detail'), p=data.product;
    root.replaceChildren(elem('p','اطلاعات گردآوری‌شده؛ قیمت و ظرفیت نهایی باید با آژانس تأیید شوند.','notice'));
    if(data.live_quote?.supported)liveQuoteForm(root,data);
    else if(data.live_quote)root.append(elem('p','استعلام آنلاین تاریخ و اتاق برای این پکیج در دسترس نیست؛ برای ظرفیت و مبلغ نهایی با آژانس تماس بگیرید.','quiet'));
    const general=section(root,'دربارهٔ سفر');
    if(known(p.summary))general.append(elem('p',p.summary));
    if(known(p.description)) { const d=elem('details');d.append(elem('summary','توضیحات کامل منبع'),elem('p',p.description));general.append(d); }
    const route=routeText((p.origin_options||[]).map(locationName),(p.destination_stops||[]).map(locationName),p.route_order_known,locationName(p.return_destination));
    if(route)general.append(elem('p',route,'tour-route'));
    facts(general,[['مدت',duration(p.duration)],['بررسی فهرست',dateText(p.listing_checked_at)],['گردآوری',dateText(p.observed_at)],['نوع سفر',p.tour_type],['حداقل گروه',p.group_size_min],['حداکثر گروه',p.group_size_max],['زبان راهنما',join(p.guide_languages,'، ')]]);
    textList(general,variantSummary(data.variants,p.duration));
    if(data.departures.length) {
      const dates=section(root,'زمان‌های حرکت و برگشت');
      const sourceTexts=[...new Map(data.departures.flatMap(d=>[d.start,d.end,...(d.start_window||[]),...(d.end_window||[])]).filter(s=>known(s?.original_text)).map(s=>[factKey(s.original_text),s.original_text])).values()];
      textList(dates,sourceTexts.map(text=>'زمان اعلام‌شده در منبع: '+text));
      for(const d of data.departures) {
        const box=elem('div',null,'tour-choice');
        facts(box,[['حرکت',scheduleDate(d.start)],['برگشت',scheduleDate(d.end)],['بازهٔ حرکت',join([...new Set((d.start_window||[]).map(s=>scheduleDate(s,true)))],' تا ')],['بازهٔ برگشت',join([...new Set((d.end_window||[]).map(s=>scheduleDate(s,true)))],' تا ')]]);
        if(known(d.departure_conditions))box.append(elem('p',d.departure_conditions));
        if(d.remaining_capacity!=null)box.append(elem('p','ظرفیت ثبت‌شده در زمان گردآوری: '+number(d.remaining_capacity)));
        if(box.children.length)dates.append(box);
      }
    }
    const hotels=new Map(data.hotels.map(h=>[h.id,h])), stays=new Map(data.accommodation_options.map(a=>[a.id,a]));
    const vehicles=new Map(data.transport_options.map(t=>[t.id,t]));
    if(data.hotels.length) {
      const hs=section(root,'هتل‌ها و اقامت');
      for(const hotel of data.hotels) {
        const box=elem('div',null,'tour-choice'), label=hotelLabel(hotel.name,hotel.star_rating);
        if(label) { const heading=elem('h4');heading.append(label);box.append(heading); }
        const location=join([hotel.location?.city,hotel.location?.address]);
        if(location)box.append(elem('p',location));
        if(known(hotel.description)) { const d=elem('details');d.append(elem('summary','معرفی هتل'),elem('p',hotel.description));box.append(d); }
        const amenityLabels={pool:'استخر',gym:'باشگاه',spa:'اسپا',wifi:'وای‌فای',parking:'پارکینگ',restaurant:'رستوران',beach_access:'دسترسی ساحل'};
        textList(box,Object.entries(hotel.amenities||{}).filter(([,v])=>typeof v==='boolean').map(([k,v])=>(amenityLabels[k]||k)+': '+(v?'دارد':'ندارد')));
        facts(box,[['امتیاز مهمان',hotel.guest_rating],['تعداد رأی',hotel.review_count],['پذیرش',hotel.check_in_time],['تخلیه',hotel.check_out_time],['شرایط کودک',hotel.children_policy]]);
        const link=actionLink('وب‌سایت هتل ↗',hotel.website_url);if(link)box.append(link);
        for(const a of data.accommodation_options)for(const stay of a.stay_items.filter(stay=>stay.hotel_id===hotel.id)) {
          if(known(stay.meal_plan))box.append(elem('p','غذا: '+join([stay.meal_plan,meals[stay.meal_plan]||stay.meal_plan_description])));
          if(stay.nights!=null)box.append(elem('p','اقامت: '+number(stay.nights)+' شب'));
          textList(box,(stay.room_options||[]).map(r=>join([r.name,r.room_type,r.bed_configuration,r.view])));
        }
        if(box.children.length)hs.append(box);
      }
    }
    if(data.transport_options.length) {
      const transport=section(root,'حمل‌ونقل');
      for(const option of data.transport_options)for(const segment of option.segments) {
        const box=elem('div',null,'tour-choice');
        const heading=join([modes[segment.mode],join([locationName(segment.origin),locationName(segment.destination)],' ← ')]);
        if(heading)box.append(elem('h4',heading));
        facts(box,[['شرکت',segment.operator||segment.marketing_carrier||segment.operating_carrier],['شماره',segment.service_number],['کلاس',segment.travel_class],['حرکت',segment.departure_datetime],['رسیدن',segment.arrival_datetime],['مدت (دقیقه)',segment.duration_minutes],['وسیله',segment.vehicle_type]]);
        if(known(segment.original_text))box.append(elem('p',segment.original_text));
        if(known(segment.transfer_details))box.append(elem('p',segment.transfer_details));
        textList(box,Object.entries(segment.baggage_allowance||{}).filter(([,v])=>factText(v)).map(([k,v])=>k+': '+factText(v)));
        if(box.children.length)transport.append(box);
      }
    }
    const offers=section(root,'گزینه‌های قیمت و شرایط');
    const matching=new Set(data.matching_offer_ids);
    const ordered=[...data.offers].sort((a,b)=>Number(matching.has(b.id))-Number(matching.has(a.id)));
    for(const offer of ordered) {
      const box=elem('div',null,'tour-choice tour-offer'+(matching.has(offer.id)?' tour-matched':''));box.dataset.offerId=offer.id;
      const accommodation=stays.get(offer.accommodation_option_id);
      const rates=(offer.price_lines||[]).map(line=>({line,amount:components(line.components),label:known(line.original_label)?line.original_label:({adult:'بزرگسال',child:'کودک',infant:'نوزاد',senior:'سالمند',student:'دانشجو',other:'سایر مسافران'}[line.traveler_category]||''),
        explicitlyUnpriced:known(line.original_label)&&(line.components||[]).some(c=>c.amount_status==='unpriced'&&c.original_amount_text!=null)})).filter(rate=>rate.amount||rate.explicitlyUnpriced);
      const advertised=String(offer.advertised_price_text||'').split(/\s*\|\s*/).filter(known);
      const stayItems=accommodation?.stay_items||[];
      const bound=stayItems.some(stay=>known(hotels.get(stay.hotel_id)?.name));
      if(bound) {
        const heading=elem('h4',stayItems.length>1?'ترکیب هتل‌ها: ':'هتل: ');
        stayItems.forEach((stay,i)=> { const hotel=hotels.get(stay.hotel_id),label=hotelLabel(hotel?.name,hotel?.star_rating);if(label){if(i)heading.append(document.createTextNode(' ← '));heading.append(label);} });
        box.append(heading);
        const context=elem('div',null,'tour-offer-context');
        textList(context,stayItems.map(stay=>join([stayItems.length>1?hotels.get(stay.hotel_id)?.name:'',locationName(hotels.get(stay.hotel_id)?.location),stay.nights!=null?number(stay.nights)+' شب اقامت':'',known(stay.meal_plan)?'غذا: '+join([stay.meal_plan,meals[stay.meal_plan]||stay.meal_plan_description]):''])),stayItems.length>1);
        if(context.children.length)box.append(context);
      } else if(rates.length||components(offer.price_components)||advertised.length) {
        const category=!(offer.price_lines||[]).length&&/^(فهرست منتشرکننده:|برچسب نرخ در منبع:)/.test(offer.pricing_conditions||'');
        box.classList.add('tour-offer-unbound');box.append(elem('h4',category?'آگهی نرخ پکیج در فهرست تورها':'نرخ اعلام‌شده بدون هتل مشخص'),elem('p',category?'هتل، اتاق و مبنای مسافر برای این آگهی مشخص نشده؛ به جدول پکیج یا استعلام از آژانس مراجعه کنید.':'هتل و اتاقِ این نرخ در منبع مشخص نشده؛ آن را به هتل‌های بالا نسبت ندهید.','tour-rate-note'));
        if(!rates.length&&known(offer.pricing_conditions))box.append(elem('p','آگهی این پکیج در فهرست تورها · '+offer.pricing_conditions,'tour-rate-note'));
      }
      const vehicle=vehicles.get(offer.transport_option_id);
      const transport=join((vehicle?.segments||[]).map(segment=>join([modes[segment.mode],segment.operator||segment.marketing_carrier,segment.travel_class])),' / ');
      if(transport)box.append(elem('p',transport));
      const labelled=rates.filter(rate=>rate.label||ageText(rate.line));
      if(labelled.length) {
        const table=elem('table',null,'tour-rate-table'),head=elem('tr');head.append(elem('th','مسافر و وضعیت اتاق'),elem('th','مبلغ و مبنای نرخ'));table.append(head);
        for(const {line,amount,label} of labelled) {
          const row=elem('tr'),cell=elem('td',label);
          if(roomContext(line))cell.append(elem('p',roomContext(line),'quiet'));
          const price=elem('td',amount||'نرخ اعلام نشده؛ استعلام از آژانس');
          price.append(elem('small',chargeLabels[line.charge_basis]||'مبنای نرخ در منبع مشخص نشده','tour-rate-basis'));
          if(amount&&(line.components||[]).some(c=>c.amount_status!=='known'&&c.mandatory!==false))price.append(elem('small','بخشی از هزینه مشخص نیست؛ مبلغ نهایی نیازمند استعلام است.','tour-rate-basis'));
          row.append(cell,price);table.append(row);
        }
        box.append(table);
      }
      for(const rate of rates.filter(rate=>!rate.label&&!ageText(rate.line)))box.append(elem('p',rate.amount));
      if(!rates.length&&components(offer.price_components))box.append(elem('p',(offer.price_kind==='from'?'شروع قیمت از: ':'')+components(offer.price_components)));
      if(advertised.length) { const source=elem('details',null,'tour-rate-source');source.append(elem('summary','متن اصلی نرخ‌ها در منبع'));textList(source,advertised);box.append(source); }
      if(!bound) { const link=actionLink('صفحهٔ منبع این نرخ ↗',offer.booking_url);if(link&&box.children.length)box.append(link); }
      const policy=offer.policies||{}, payment=offer.payment_policy||{};
      const conditions=elem('details');conditions.append(elem('summary','شرایط پرداخت، مدارک و لغو'));
      if(payment.deposit_percentage!=null)conditions.append(elem('p','پیش‌پرداخت: '+number(payment.deposit_percentage)+'٪'));
      if(components([payment.deposit_amount].filter(Boolean)))conditions.append(elem('p','مبلغ پیش‌پرداخت: '+components([payment.deposit_amount])));
      if(known(payment.payment_deadline))conditions.append(elem('p','مهلت پرداخت: '+payment.payment_deadline));
      if(policy.refundability==='non_refundable')conditions.append(elem('p','طبق منبع، غیرقابل استرداد است.'));
      if(policy.passport_validity_months!=null)conditions.append(elem('p','اعتبار گذرنامه: '+number(policy.passport_validity_months)+' ماه'));
      textList(conditions,policy.required_documents||[]);
      for(const text of [...new Set([policy.original_text,policy.special_conditions,policy.visa_requirements,policy.insurance_details,payment.original_text].filter(known))])conditions.append(elem('p',text));
      textList(conditions,[...(policy.cancellation_rules||[]),...(policy.change_rules||[])].map(v=>typeof v==='string'?v:factText(v)));
      if(conditions.children.length>1)box.append(conditions);
      if(box.children.length) {
        const badge=elem('span',matching.has(offer.id)?'مطابق فیلترهای شما':'گزینهٔ دیگر این تور','badge');
        box.insertBefore(badge,box.querySelector('h4')?.nextSibling||box.firstChild);offers.append(box);
      }
    }
    if(offers.children.length>1)offers.insertBefore(elem('p','هر جدول متعلق به هتلِ نوشته‌شده بالای آن است. ردیف‌ها نرخ‌های متفاوت مسافر و وضعیت اتاق هستند؛ مبنای هر مبلغ کنار آن آمده است. آگهی‌های فهرست ممکن است تکرار همین پکیج در چند صفحه باشند. نرخ نهایی و ظرفیت باید با آژانس تأیید شوند.','quiet'),offers.children[1]);
    if(p.services.length) { const sectionNode=section(root,'خدمات سفر');textList(sectionNode,p.services.filter(v=>known(v.description)).map(v=>v.description+({included:' · شامل',excluded:' · خارج از پکیج',optional:' · اختیاری'}[v.inclusion_status]||''))); }
    if(p.itinerary.length) { const sectionNode=section(root,'برنامهٔ سفر');textList(sectionNode,p.itinerary.map(v=>join([v.day_number?'روز '+number(v.day_number):'',v.title,v.description,...v.activities])),true); }
    const links=section(root,'صفحه و مدارک منبع');
    for(const item of [{url:data.source_link?.url||p.canonical_url,text:data.source_link?.kind==='listing'?'باز کردن فهرست تور در طاهاگشت ↗':'باز کردن صفحهٔ تور ↗'},...p.documents]) { const link=actionLink(item.text||item.name||'مدرک ↗',item.url);if(link){const line=elem('p');line.append(link);links.append(line);} }
    // Remove headings for sections containing no actual source data.
    for(const sectionNode of root.querySelectorAll('.tour-detail-section'))if(sectionNode.children.length===1)sectionNode.remove();
  }
  function liveQuoteForm(root, data) {
    const panel=section(root,'استعلام پرواز و اتاق برای تاریخ شما'), form=elem('form',null,'tour-quote-form');
    panel.append(elem('p','مبلغ‌ها برای همهٔ مسافران، همهٔ اتاق‌ها و کل اقامت است. نتیجه برای مدت کوتاهی معتبر است و رزرو قطعی نیست.','quiet'),form);
    const field=(label,type,value)=> {
      const box=elem('label'),input=elem(type==='select'?'select':'input');box.append(elem('span',label));
      if(type!=='select')input.type=type;
      input.required=true;if(value!=null)input.value=value;
      box.append(input);form.append(box);return input;
    };
    const origin=field('مبدأ دقیق','select');
    for(const place of data.live_quote.origins) {
      const opt=elem('option',quoteAirport(place,true));opt.value=place.code;origin.append(opt);
    }
    const start=field('تاریخ رفت (میلادی)','date'),end=field('تاریخ برگشت (میلادی)','date');
    const today=new Date(Date.now()+86400000).toISOString().slice(0,10);start.min=today;end.min=today;
    start.addEventListener('change',()=>{end.min=start.value||today;});
    const count=field('تعداد اتاق','select');
    for(let n=1;n<=data.live_quote.max_rooms;n++){const opt=elem('option',number(n));opt.value=n;count.append(opt);}
    const rooms=elem('div',null,'tour-quote-rooms');form.append(rooms);
    function roomFields() {
      rooms.replaceChildren();
      for(let n=0;n<Number(count.value);n++) {
        const box=elem('fieldset'),legend=elem('legend','اتاق '+number(n+1));box.append(legend);
        const adultLabel=elem('label'),adults=elem('input');adultLabel.append(elem('span','بزرگسال (۱۲ سال به بالا)'));
        adults.type='number';adults.min=1;adults.max=4;adults.value=2;adults.required=true;adults.className='quote-adults';adultLabel.append(adults);
        const childLabel=elem('label'),ages=elem('input');childLabel.append(elem('span','سن کودکان؛ بین ۱ تا ۱۱، با فاصله جدا کنید'));
        ages.type='text';ages.inputMode='numeric';ages.dir='ltr';ages.className='quote-ages';ages.placeholder='';childLabel.append(ages);
        box.append(adultLabel,childLabel);rooms.append(box);
      }
    }
    count.addEventListener('change',roomFields);roomFields();
    const choose=elem('div',null,'tour-quote-choices'),hotel=elem('select'),flight=elem('select');choose.hidden=true;
    for(const [label,input] of [['هتل',hotel],['پرواز رفت و برگشت',flight]]){const box=elem('label');box.append(elem('span',label),input);choose.append(box);}
    form.append(choose);
    const submit=elem('button','استعلام قیمت و ظرفیت','secondary');submit.type='submit';form.append(submit);
    const output=elem('div');output.setAttribute('aria-live','polite');panel.append(output);
    let selectionKey='',serial=0;
    function populate(select,values,selected,label) {
      select.replaceChildren();for(const value of values||[]){const opt=elem('option',label(value));opt.value=value.id;opt.selected=value.id===selected;select.append(opt);}
    }
    function flightLabel(f) {
      const segments=f.segments||[],carriers=[...new Set(segments.map(s=>s.airline_name||s.airline_code).filter(known))];
      const legs=segments.map(s=>{
        const departure=quoteDateTime(s.departure),arrival=quoteDateTime(s.arrival);
        const route=isolate(join([quoteAirport(s.origin,true),quoteAirport(s.destination,true)],' ← '),'rtl');
        return isolate(join([{outbound:'رفت',inbound:'برگشت'}[s.direction],
          known(s.flight_number)?isolate(faDigits(s.flight_number),'ltr'):'',route,
          departure?'خروج: '+departure:'',arrival?'ورود: '+arrival:'']),'rtl');
      });
      return isolate(join([join(carriers.map(s=>isolate(s)),' / '),join(legs,' / '),
        f.price?isolate(money(f.price.amount,f.price.currency)):'']),'rtl');
    }
    form.addEventListener('submit',async event=>{
      event.preventDefault();if(submit.disabled)return;
      const travelers=[],allocations=[];
      try {
        for(const box of rooms.children) {
          const adults=Number(box.querySelector('.quote-adults').value);
          const raw=box.querySelector('.quote-ages').value.trim().replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d));
          if(raw&&!/^[\d\s,،]+$/.test(raw))throw Error('سن کودکان را با عدد کامل و فاصله وارد کنید.');
          const ages=raw?raw.split(/[\s,،]+/).filter(Boolean).map(Number):[];
          if(!Number.isInteger(adults)||adults<1||adults>4||ages.length>3||ages.some(a=>!Number.isInteger(a)||a<1||a>11))throw Error('تعداد بزرگسال یا سن کودکان معتبر نیست.');
          const ids=[];
          for(const age of [...Array(adults).fill(null),...ages]){const id='p'+(travelers.length+1);ids.push(id);travelers.push({id,category:age==null?'adult':age<=2?'infant':'child',...(age==null?{}:{age})});}
          allocations.push({traveler_ids:ids});
        }
        if(travelers.length>9)throw Error('در هر استعلام حداکثر ۹ مسافر قابل بررسی است.');
        const request={start_date:start.value,end_date:end.value,origin:{code:origin.value,code_system:'IATA'},party:{travelers,rooms:allocations}};
        const key=JSON.stringify(request);
        if(key===selectionKey){if(hotel.value)request.accommodation_option_id=hotel.value;if(flight.value)request.transport_option_id=flight.value;}
        const current=++serial,detail=detailSerial;submit.disabled=true;output.replaceChildren(elem('p','در حال بررسی پرواز و اتاق…','quiet'));
        try {
          const result=await api('/api/tours/'+encodeURIComponent(data.product.id)+'/quote',{method:'POST',body:JSON.stringify(request)});
          if(current!==serial||detail!==detailSerial||!$('tour-dialog').open)return;
          selectionKey=key;
          populate(hotel,result.hotels,result.selected_hotel_id,h=>isolate(join([isolate(h.name_fa||h.name),h.stars!=null?number(h.stars)+' ستاره':'']),'rtl'));
          populate(flight,result.flights,result.selected_flight_id,flightLabel);
          choose.hidden=!hotel.options.length||!flight.options.length;
          output.replaceChildren();const q=result.quote;
          const status={failed:'استعلام انجام نشد؛ کمی بعد دوباره تلاش کنید.',unsupported:'این تاریخ یا ترکیب مسافران قابل استعلام نیست.',unavailable:'برای انتخاب فعلی اتاق یا پرواز مطابق پیدا نشد.',partial:'بخشی از گزینه‌ها یا شرایط نیازمند بررسی است.'};
          if(status[q.status])output.append(elem('p',status[q.status],'notice'));
          if(q.errors?.includes('selected_choice_changed_or_unavailable'))output.append(elem('p','گزینهٔ قبلی تغییر کرده است؛ هتل و پرواز را از فهرست تازه انتخاب و دوباره استعلام کنید.','notice'));
          const expiry=quoteDateTime(q.expires_at,true);
          if(expiry)quoteLine(output,['اعتبار این مشاهده تا '+expiry,'پس از آن دوباره استعلام کنید.'],'quiet');
          if(result.truncated)output.append(elem('p','بخشی از گزینه‌های منبع نمایش داده شده است. برای سایر گزینه‌ها صفحهٔ آژانس را بررسی کنید.','quiet'));
          if(q.errors?.includes('hotel_tag_association_unverified'))output.append(elem('p','ارتباط این هتل با پکیج انتخاب‌شده تأیید نشده است.','notice'));
          if((result.flights||[]).some(f=>(f.segments||[]).some(s=>[s.departure,s.arrival].some(t=>quoteDateTime(t)&&!/(Z|[+-]\d{2}:\d{2})$/.test(t)))))output.append(elem('p','ساعت‌های بدون منطقهٔ زمانی عین ساعت اعلام‌شده در منبع هستند؛ منطقهٔ زمانی این موارد در منبع مشخص نشده است.','quiet'));
          for(const offer of q.offers||[]) {
            const live=offer.live_details,box=elem('div',null,'tour-choice');if(!live)continue;
            const heading=elem('h4'),label=hotelLabel(live.hotel.name_fa||live.hotel.name,live.hotel.stars);if(label)heading.append(label);box.append(heading);
            quoteRooms(box,live.rooms);
            facts(box,[['رفت',quoteDateTime(start.value,false,true)],['برگشت',quoteDateTime(end.value,false,true)],['اقامت',known(live.nights)?number(live.nights)+' شب':''],['مسافران',number(travelers.length)],['اتاق‌ها',known(live.rooms_count)?number(live.rooms_count):'']]);
            if(live.flight?.price)quoteLine(box,['پرواز رفت و برگشت، همهٔ مسافران: '+isolate(money(live.flight.price.amount,live.flight.price.currency))]);
            if(live.room_price)quoteLine(box,['اقامت، همهٔ اتاق‌ها و شب‌ها: '+isolate(money(live.room_price.amount,live.room_price.currency))]);
            if(priceText(live.source_display_total)) { const total=quoteLine(box,['جمع نمایش‌داده‌شده در منبع: '+isolate(priceText(live.source_display_total))],'tour-quote-total');total.setAttribute('role','note'); }
            quoteFlight(box,live.flight?.segments);
            box.append(elem('p','قیمت و ظرفیت ممکن است تغییر کند؛ پیش از پرداخت با آژانس تأیید کنید.','quiet'));output.append(box);
          }
        } catch(e) {output.replaceChildren(elem('p',e.message,'notice'));}
        finally {submit.disabled=false;}
      } catch(e) {output.replaceChildren(elem('p',e.message,'notice'));}
    });
  }
  async function openDetail(tour) {
    const serial=++detailSerial;
    $('tour-detail-title').textContent=known(tour.title)?tour.title:'جزئیات تور';
    $('tour-detail').replaceChildren(elem('p','در حال دریافت جزئیات، هتل‌ها و نرخ‌ها…','quiet'));
    $('tour-dialog').showModal();tg?.BackButton?.show?.();
    try {
      const data=await api('/api/tours/'+encodeURIComponent(tour.id),{method:'POST',body:JSON.stringify(applied)});
      if(serial===detailSerial&&$('tour-dialog').open)renderDetail(data);
    } catch(e) { if(serial===detailSerial)$('tour-detail').replaceChildren(elem('p',e.message,'notice')); }
  }
  function closeDetail() { $('tour-dialog').close(); }
  $('tour-close').addEventListener('click',closeDetail);
  $('tour-dialog').addEventListener('close',()=>{detailSerial++;tg?.BackButton?.hide?.();});
  $('tour-dialog').addEventListener('click',event=>{if(event.target===$('tour-dialog')) {const r=$('tour-dialog').getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)closeDetail();}});
  tg?.BackButton?.onClick?.(closeDetail);
  $('map-tab').addEventListener('click',()=>showTab(false));$('tours-tab').addEventListener('click',()=>showTab(true));
  window.addEventListener('hashchange',()=>showTab(location.hash==='#tours'));
  document.querySelector('.app-tabs').addEventListener('keydown',event=>{if(!$('tours-tab').disabled&&['ArrowLeft','ArrowRight','Home','End'].includes(event.key)){event.preventDefault();showTab(event.key==='End'||event.key!=='Home'&&!active);$(active?'tours-tab':'map-tab').focus();}});
  $('tour-form').addEventListener('submit',event=>{event.preventDefault();if(!initialized)initialize();else load(false);});
  $('tour-sort').addEventListener('change',()=>load(false));$('tour-more').addEventListener('click',()=>load(true));
  $('tour-reset').addEventListener('click',()=>{$('tour-form').reset();$('tour-sort').value='title';load(false);});
  document.addEventListener('miniapp-ready',event=>{
    if(!event.detail.gateReady)return;bootAttempt=event.detail.bootAttempt;
    featureEnabled=event.detail.toursEnabled;
    $('tours-tab').disabled=false;
    if(!event.detail.toursEnabled) { showTab(false); return; }
    canUse=event.detail.authenticated;
    for(const control of document.querySelectorAll('#tour-form input,#tour-form select,#tour-form button,#tour-sort'))control.disabled=!canUse;
    $('tour-guest').hidden=canUse;
    if(!canUse)$('tour-freshness').textContent='برای دریافت فهرست، از داخل تلگرام وارد شوید.';
    if(canUse){if(initialized)window.MiniAppBoot?.toursReady(bootAttempt);else initialize();}else window.MiniAppBoot?.toursReady(bootAttempt);
  });
  for(const control of document.querySelectorAll('#tour-form input,#tour-form select,#tour-form button,#tour-sort'))control.disabled=true;
  showTab(location.hash==='#tours');
})();
