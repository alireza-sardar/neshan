'use strict';
(function (root) {
  const defaults = Object.freeze({agency_ids:[],query:null,origin_city_id:null,destination_ids:[],date_from:null,date_to:null,
    include_on_request_dates:true,duration_buckets:[],nights_min:null,nights_max:null,trip_kinds:[],transport_modes:[],
    meal_plans:[],stars_min:null,price_min_irr:null,price_max_irr:null,availability:[],match_mode:'relaxed',sort:'best',cursor:null,limit:20});
  const arrays = new Set(['agency_ids','destination_ids','duration_buckets','trip_kinds','transport_modes','meal_plans','availability']);
  const digit = value => String(value ?? '').replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]).replace(/([۰-۹0-9])\s*x\s*/giu,'$1 × ');
  const rateLabel = value => digit(value).replace(/([۰-۹]+)\s*([~–-])\s*([۰-۹]+)/gu,(_,a,sep,b)=>'\u2066'+a+sep+b+'\u2069');
  const latin = value => String(value ?? '').replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[٬,\s]/g,'').replace(/٫/g,'.');
  const num = value => new Intl.NumberFormat('fa-IR').format(Number(value));
  function decimalText(value,divideTen=false){
    const match=/^(\d+)(?:\.(\d+))?$/.exec(String(value));if(!match)return digit(value);
    let whole=match[1],fraction=match[2]||'';
    if(divideTen){fraction=whole.slice(-1)+fraction;whole=whole.slice(0,-1)||'0';}
    fraction=fraction.replace(/0+$/,'');
    return new Intl.NumberFormat('fa-IR').format(BigInt(whole))+(fraction?'٫'+digit(fraction):'');
  }
  function amountText(value) {
    if(!value||!/^\d+(?:\.\d+)?$/.test(String(value.amount))||!['IRR','USD','EUR'].includes(value.currency))return null;
    if(value.currency==='IRR')return decimalText(value.amount,true)+' تومان';
    return decimalText(value.amount)+' '+({USD:'دلار',EUR:'یورو'}[value.currency]);
  }
  function decimalParts(value){const match=/^(\d+)(?:\.(\d+))?$/.exec(String(value));if(!match)return null;const fraction=match[2]||'';return {n:BigInt(match[1]+fraction),scale:fraction.length};}
  function addScaled(current,value,count){const part=decimalParts(value);if(!part||!Number.isInteger(count)||count<0)return null;if(!current)return {n:part.n*BigInt(count),scale:part.scale};const scale=Math.max(current.scale,part.scale);return {n:current.n*10n**BigInt(scale-current.scale)+part.n*BigInt(count)*10n**BigInt(scale-part.scale),scale};}
  function compareDecimal(left,right){const a=decimalParts(left),b=decimalParts(right);if(!a||!b)return String(left).localeCompare(String(right));const scale=Math.max(a.scale,b.scale),an=a.n*10n**BigInt(scale-a.scale),bn=b.n*10n**BigInt(scale-b.scale);return an<bn?-1:an>bn?1:0;}
  function scaledText(value){if(!value)return '0';let raw=value.n.toString().padStart(value.scale+1,'0');if(!value.scale)return raw;const whole=raw.slice(0,-value.scale),fraction=raw.slice(-value.scale).replace(/0+$/,'');return fraction?whole+'.'+fraction:whole;}
  function partyTotals(pricing,counts={}){const sums={},breakdown=[];let adults=0,totalCount=0;
    if(!pricing?.supported)return {valid:false,reason:pricing?.reason||'unsupported',adults,totalCount,components:[],breakdown};
    for(const line of pricing.lines||[]){const count=Number(counts[line.id]||0);if(!Number.isInteger(count)||count<0)return {valid:false,reason:'invalid_count',adults,totalCount,components:[],breakdown};if(!count)continue;totalCount+=count;if(line.traveler_category==='adult')adults+=count;const parts={};for(const component of line.components||[]){const currency=component.currency;if(!['IRR','USD','EUR'].includes(currency))continue;sums[currency]=addScaled(sums[currency],component.amount,count);parts[currency]=addScaled(parts[currency],component.amount,count);}breakdown.push({line,count,components:Object.entries(parts).map(([currency,value])=>({amount:scaledText(value),currency}))});}
    const reason=adults<1?'adult_required':pricing.capacity!=null&&totalCount>pricing.capacity?'capacity_exceeded':null;
    const order={IRR:0,USD:1,EUR:2},components=Object.entries(sums).map(([currency,value])=>({amount:scaledText(value),currency})).sort((a,b)=>order[a.currency]-order[b.currency]);
    for(const item of breakdown)item.components.sort((a,b)=>order[a.currency]-order[b.currency]);
    return {valid:!reason,reason,adults,totalCount,components,breakdown};}
  function startPartyLine(pricing){const adults=(pricing?.lines||[]).filter(x=>x.traveler_category==='adult'&&x.components?.length);if(!adults.length)return null;const order={IRR:0,USD:1,EUR:2};return adults.slice().sort((a,b)=>{const ac=a.components.slice().sort((x,y)=>order[x.currency]-order[y.currency]),bc=b.components.slice().sort((x,y)=>order[x.currency]-order[y.currency]);if(ac.map(x=>x.currency).join('|')!==bc.map(x=>x.currency).join('|'))return (a.quantity_constraints?.source_position??999)-(b.quantity_constraints?.source_position??999);for(let i=0;i<ac.length;i++){const compared=compareDecimal(ac[i].amount,bc[i].amount);if(compared)return compared;}return (a.quantity_constraints?.source_position??999)-(b.quantity_constraints?.source_position??999);})[0];}
  function partyCountChange(pricing,counts,lineId,delta){const next={...counts},line=(pricing?.lines||[]).find(x=>x.id===lineId);if(!line||![-1,1].includes(delta))return {changed:false,reason:'invalid_count',counts:next};const current=Number(next[lineId]||0);if(!Number.isInteger(current)||current+delta<0)return {changed:false,reason:'invalid_count',counts:next};next[lineId]=current+delta;const result=partyTotals(pricing,next);if(result.reason==='adult_required'||result.reason==='capacity_exceeded')return {changed:false,reason:result.reason,counts:{...counts}};return {changed:true,reason:null,counts:next};}
  function priceParts(price) {
    if (!price || price.kind==='quote_required') return [];
    const original=amountText(price.original);
    if(original)return [original];
    const order={IRR:0,USD:1,EUR:2};
    const components=(Array.isArray(price.components)?price.components:[]).slice().sort((a,b)=>(order[a?.currency]??99)-(order[b?.currency]??99)||String(a?.currency||'').localeCompare(String(b?.currency||''))).map(amountText);
    return components.length&&components.every(Boolean)?components:[];
  }
  function money(price) {
    const components=priceParts(price);
    if(!components.length)return 'نیاز به استعلام';
    // Select options need plain text; isolate each part in their RTL context.
    return components.length>1?components.map(x=>'\u2067'+x+'\u2069').join(' + '):components[0];
  }
  function compactDatePrice(price) {
    const parts=priceParts(price);
    if(!parts.length)return 'نیاز به استعلام';
    const raw=price?.per_person_irr??(price?.original?.currency==='IRR'?price.original.amount:null);
    if(raw!=null&&/^\d+$/.test(String(raw))){
      const toman=BigInt(raw)/10n;
      if(toman>=1000000n){const whole=toman/1000000n,tenth=(toman%1000000n)/100000n;
        return 'از '+digit(whole)+(tenth?'٫'+digit(tenth):'')+' م تومان';}
    }
    return 'از '+money(price);
  }
  function extraCostText(price) {
    const types={visa:'ویزا',flight:'پرواز',airfare:'پرواز',insurance:'بیمه'};
    const extras=(Array.isArray(price?.additional_costs)?price.additional_costs:[]).filter(x=>x?.status==='known').map(x=>{
      const amount=amountText(x),type=types[x.type]||'';
      return amount?amount+(type?' '+type:'')+(String(x.conditions||'').includes('تقریبی')?' (تقریبی)':''):null;
    }).filter(Boolean);
    return extras.length?'هزینهٔ جدا: '+extras.join(' + '):'';
  }
  function priceLabel(price) {
    if(money(price)==='نیاز به استعلام')return 'نیاز به استعلام';
    if(price?.kind==='indicative'&&String(price.basis||'').includes('قیمت لحظه‌ای'))return (price.family_price_from?'از ':'')+String(price.basis).replace(/\s*\([^)]*\)/u,'');
    if(price?.kind==='indicative'&&price?.requires_confirmation&&priceParts(price).length)return 'قیمت لحظه‌ای — در سایت آژانس تأیید شود';
    return ({exact:'قیمت قطعی هر نفر',from:'از',indicative:'قیمت تقریبی'})[price?.kind]||'نیاز به استعلام';
  }
  function priceBasisLabel(price) {
    const basis=String(price?.basis||'');
    if(/per_booking_2_adults|مجموع\s*2\s*مسافر|مجموع\s*۲\s*مسافر/iu.test(basis))return 'مجموع ۲ بزرگسال';
    if(/per_person|هر\s*نفر|سهم\s*تقریبی/iu.test(basis))return 'حدود هر نفر';
    return '';
  }
  function dateLabel(value) {
    if (!value || value.kind==='unknown') return 'تاریخ نامشخص';
    if (value.kind==='on_request') return 'تاریخ دلخواه';
    const j=value.start_jalali;
    if(!j) return value.kind==='window'?'بازهٔ سفر؛ تاریخ دقیق نامشخص':'تاریخ نامشخص';
    const day=value.start?new Intl.DateTimeFormat('fa-IR',{weekday:'long',timeZone:'UTC'}).format(new Date(value.start+'T12:00:00Z')):'';
    return (value.kind==='window'?'از ':'')+day+' '+digit(j.d)+' '+j.month_name;
  }
  function jalaliMonthLabel(value,currentIso=iso(new Date())) {
    if(!value?.month_name||!Number.isInteger(value.y))return 'تاریخ‌های دیگر';
    const current=jalali(currentIso).y;
    return value.month_name+(value.y===current?'':' '+digit(String(value.y)));
  }
  function quoteExpiryLabel(value){
    if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})$/i.test(value))return null;
    const instant=new Date(value);if(Number.isNaN(instant.getTime()))return null;
    const parts=Object.fromEntries(new Intl.DateTimeFormat('fa-IR-u-ca-persian',{timeZone:'Asia/Tehran',weekday:'long',day:'numeric',month:'long',year:'numeric',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(instant).map(part=>[part.type,part.value]));
    return `${parts.weekday} ${parts.day} ${parts.month} ${parts.year}، ساعت ${parts.hour}:${parts.minute} به وقت تهران`;
  }
  function cardImageSource(result){if(result.image?.generic===true)return null;return typeof result.image==='string'?result.image:result.image?.url||null;}
  function agencyLabel(meta,id){return meta?.agencies?.find(agency=>agency.id===id)?.name_fa||'آژانس';}
  function durationLabel(v) {
    if(!v)return 'مدت نامشخص';
    if(v.flexible)return 'مدت انتخابی';
    const nights=v.nights==null?null:Number(v.nights),days=v.days==null?null:Number(v.days);
    if(nights===0&&days===1)return 'یک‌روزه';
    if(nights===0&&days==null)return 'مدت نامشخص';
    if(Number.isFinite(nights)&&Number.isFinite(days))return digit(nights)+' شب و '+digit(days)+' روز';
    if(Number.isFinite(days))return digit(days)+' روز';
    if(Number.isFinite(nights)&&nights>0)return digit(nights)+' شب';
    return 'مدت نامشخص';
  }
  function canonicalTitle(title,duration) {
    const raw=String(title??'').trim().replace(/\s*(?:—\s*){2,}/gu,' — '), nights=duration?.nights==null?null:Number(duration.nights);
    if(!raw||!Number.isInteger(nights)||nights<0)return raw;
    // Replace only a trailing source duration; never remove decimal points
    // from unrelated text or silently turn `4.0` into `40`.
    const suffix=/\s*[·•—-]?\s*[0-9۰-۹٠-٩]+(?:[.,٫][0-9۰-۹٠-٩]+)?\s*شب(?:\s*و\s*[0-9۰-۹٠-٩]+(?:[.,٫][0-9۰-۹٠-٩]+)?\s*روز)?\s*$/u;
    if(suffix.test(raw))return raw.replace(suffix,'').trim()+' — '+digit(nights)+' شب';
    const daySuffix=/\s*[（(][^()（）]*[0-9۰-۹٠-٩]+\s*روزه?[^()（）]*[)）]\s*$/u;
    if(daySuffix.test(raw))return raw.replace(daySuffix,'').trim()+' — '+digit(nights)+' شب';
    return raw;
  }
  function detailTitle(title,duration) {
    const raw=String(title??'').trim();
    // A source-owned parenthetical duration is authoritative when a dated
    // departure carries a different stay.
    if(/[（(][^()（）]*[0-9۰-۹٠-٩]+\s*روزه?[^()（）]*[)）]\s*$/u.test(raw))return raw.replace(/\s*(?:—\s*){2,}/gu,' — ');
    return canonicalTitle(raw,duration);
  }
  const persianParts=new Intl.DateTimeFormat('en-US-u-ca-persian',{year:'numeric',month:'numeric',day:'numeric',timeZone:'UTC'});
  const jalaliMonths=['فروردین','اردیبهشت','خرداد','تیر','مرداد','شهریور','مهر','آبان','آذر','دی','بهمن','اسفند'];
  const iso=d=>d.toISOString().slice(0,10);
  function fromIso(value){
    if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))throw RangeError('Invalid ISO date');
    const [y,m,day]=value.split('-').map(Number),date=new Date(0);
    if(y<1)throw RangeError('Invalid ISO date');
    date.setUTCHours(12,0,0,0);date.setUTCFullYear(y,m-1,day);
    if(date.getUTCFullYear()!==y||date.getUTCMonth()+1!==m||date.getUTCDate()!==day)throw RangeError('Invalid ISO date');
    return date;
  }
  function validIso(value){try{fromIso(value);return true;}catch{return false;}}
  function shiftIso(value,days){if(!Number.isInteger(days))throw RangeError('Invalid day offset');return iso(new Date(fromIso(value).getTime()+days*86400000));}
  function quoteDateBounds(constraints,today){
    if(!validIso(today)||constraints?.departure_after!=='today_utc')throw RangeError('Unsupported quote date bounds');
    const horizon=Number(constraints.departure_within_days),nightsMin=Number(constraints.nights_min),nightsMax=Number(constraints.nights_max);
    if(!Number.isInteger(horizon)||horizon<1||!Number.isInteger(nightsMin)||nightsMin<1||!Number.isInteger(nightsMax)||nightsMax<nightsMin)throw RangeError('Invalid quote date bounds');
    return {departureMin:shiftIso(today,1),departureMax:shiftIso(today,horizon),nightsMin,nightsMax};
  }
  function validQuoteRange(start,end,bounds){
    if(!validIso(start)||!validIso(end)||!bounds||start<bounds.departureMin||start>bounds.departureMax)return false;
    const nights=Math.round((fromIso(end)-fromIso(start))/86400000);
    return nights>=bounds.nightsMin&&nights<=bounds.nightsMax;
  }
  function asciiDigits(value){return String(value).replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d));}
  function persianInputDigits(value){return digit(asciiDigits(value));}
  function jalali(value){const parts=Object.fromEntries(persianParts.formatToParts(fromIso(value)).map(x=>[x.type,Number(x.value)]));if(![parts.year,parts.month,parts.day].every(Number.isInteger))throw RangeError('Jalali date unavailable');return {y:parts.year,m:parts.month,d:parts.day};}
  function jalaliDateLabel(value){const {y,m,d}=jalali(value);return digit(d)+' '+jalaliMonths[m-1]+' '+digit(y);}
  function jalaliDateRange(min,max,today=new Date().toISOString().slice(0,10)){if(!min||!max)return '';const a=jalali(min),b=jalali(max),current=jalali(today).y,omit=a.y===current&&b.y===current;const one=x=>digit(x.d)+' '+jalaliMonths[x.m-1]+(omit?'':' '+digit(x.y));return one(a)+' تا '+one(b);}
  function jalaliMonthStart(y,m){if(!Number.isInteger(y)||y<1||!Number.isInteger(m)||m<1||m>12)throw RangeError('Invalid Jalali month');let date=new Date(Date.UTC(y+621,2,20+(m-1)*30,12));for(let n=-20;n<=20;n++){const candidate=new Date(date.getTime()+n*86400000),value=iso(candidate);if(!validIso(value))continue;const p=jalali(value);if(p.y===y&&p.m===m&&p.d===1)return value;}throw RangeError('Jalali month unavailable');}
  function jalaliMonth(y,m){const first=jalaliMonthStart(y,m),next=m===12?jalaliMonthStart(y+1,1):jalaliMonthStart(y,m+1);return {first,days:Math.round((fromIso(next)-fromIso(first))/86400000),offset:(fromIso(first).getUTCDay()+1)%7};}
  function jalaliToIso(y,m,d){if(!Number.isInteger(d)||d<1||d>31)throw RangeError('Invalid Jalali date');const first=jalaliMonthStart(y,m),value=iso(new Date(fromIso(first).getTime()+(d-1)*86400000));if(!validIso(value))throw RangeError('Invalid Jalali date');const back=jalali(value);if(back.y!==y||back.m!==m||back.d!==d)throw RangeError('Invalid Jalali date');return value;}
  function nextJalaliMonth(y,m,step){const n=y*12+m-1+step;return {y:Math.floor(n/12),m:(n%12+12)%12+1};}
  function placeRegion(place,countries){const code=countries?.[place?.id];return code==='IR'?'domestic':code?'foreign':null;}
  function popularPlaces(items,countries,region,limit=8){
    const choices=(items||[]).filter(x=>Number(x.count)>0&&placeRegion(x,countries)===region);
    const ranked=list=>list.sort((a,b)=>Number(b.count)-Number(a.count)||String(a.name_fa).localeCompare(String(b.name_fa),'fa'));
    const primary=ranked(choices.filter(x=>x.kind==='country'||x.kind==='city'));
    const provinces=ranked(choices.filter(x=>x.kind==='province'));
    const other=ranked(choices.filter(x=>x.kind!=='country'&&x.kind!=='city'&&x.kind!=='province'));
    const selected=[...primary.slice(0,Math.min(5,limit)),...provinces.slice(0,Math.min(3,Math.max(0,limit-5)))];
    return [...selected,...primary.slice(5),...provinces.slice(3),...other].slice(0,limit);
  }
  const routeNameKey=name=>String(name).normalize('NFKC').replace(/[يى]/gu,'ی').replace(/ك/gu,'ک').replace(/[‌\s]+/gu,' ').trim().toLocaleLowerCase('fa-IR');
  function routeNodes(route,summary=false,allStops=false){const point=String(route?.origin?.meeting_point||'').trim().replace(/\s*\([^)]*\)\s*$/u,'').replace(/[‌\s]+/gu,' ');const nodes=[];const city=route?.origin?.city?.name_fa;if(city)nodes.push(city);for(const stop of route?.stops||[]){const name=String(stop.name_fa||'').trim();if(name&&(allStops||name.replace(/[‌\s]+/gu,' ')!==point))nodes.push(name);}if(route?.return_to_origin&&city&&nodes.length>1)nodes.push(city);return summary?nodes.filter((name,index)=>!index||routeNameKey(name)!==routeNameKey(nodes[index-1])):nodes;}
  const telegramConfirmation=r=>r?.booking?.method==='agency_registration_channel'&&r.booking.channel==='telegram'&&r.booking.requires_confirmation===true;
  const showAvailabilityBadge=r=>Boolean(r?.availability?.status&&r.availability.status!=='unknown'&&!(r.availability.status==='on_request'&&telegramConfirmation(r)));
  const resultAgencyCount=response=>Object.values(response?.agency_counts||{}).filter(value=>Number(value)>0).length;
  function groupKey(r){return r.family_id?JSON.stringify([r.agency?.id,r.family_id]):JSON.stringify([r.agency?.id,r.tour_id,norm(r.title),r.trip_kind,r.route,r.duration,r.transport_modes,r.hotel,r.meal_plan,r.price,r.availability?.status,r.capabilities]);}
  function groupOffers(rows){const groups=[],seen=new Map();for(const r of rows){const key=groupKey(r);let group=seen.get(key);if(!group){group={result:r,offers:[]};seen.set(key,group);groups.push(group);}group.offers.push(r);}return groups;}
  function otherDateCount(offers){return Math.max(0,new Set(offers.map(offer=>JSON.stringify([offer.date?.kind||'unknown',offer.date?.start||null,offer.date?.end||null]))).size-1);}
  function detailChoiceFacts(offer){
    const hotelNames=(offer.hotels||[]).map(h=>h.name_fa||h.name).filter(Boolean);
    if(!hotelNames.length&&offer.hotel)hotelNames.push(offer.hotel.name_fa||offer.hotel.name);
    const amount=money(offer.price);
    return {date:dateLabel(offer.date),price:priceLabel(offer.price),amount:amount==='نیاز به استعلام'?'':amount,
      label:offer.offer_label||offer.display_label||'',hotel:hotelNames.join('، '),
      origin:offer.route?.origin?.city?.name_fa||offer.route?.origin?.meeting_point||'',
      route:routeNodes(offer.route).join(' ← '),duration:durationLabel(offer.duration),
      transport:(offer.transport_modes||[]).join('، '),meal:offer.meal_plan||'',
      availability:offer.availability?.status&&offer.availability.status!=='unknown'?offer.availability.status:''};
  }
  function familySummary(result){const value=result?.option_summary||{};return {
    dates:Math.max(0,Number(value.date_count)||0),hotels:Math.max(0,Number(value.hotel_count??value.product_count)||0),
    options:Math.max(0,Number(value.option_count)||0),matchedOptions:Math.max(0,Number(value.matched_option_count??value.option_count)||0),durations:Math.max(0,Number(value.duration_count)||0),
    dateMin:value.date_min||null,dateMax:value.date_max||null,starsMin:value.stars_min,starsMax:value.stars_max};}
  function boardLabel(value){const raw=String(value||'').trim();if(!raw)return '';const names={RO:'بدون وعدهٔ غذایی',BB:'صبحانه',HB:'صبحانه و یک وعده',FB:'صبحانه، ناهار و شام',AI:'همه‌چیز شامل',UAI:'همه‌چیز شامل ویژه'};for(const [code,label] of Object.entries(names))if(new RegExp('(?:^|[\\s،,])'+code+'(?:$|[\\s،,])','iu').test(raw)||raw.toUpperCase()===code)return label;return raw;}
  function durationInTitle(title,duration){const nights=Number(duration?.nights);if(!Number.isFinite(nights))return false;const normalized=asciiDigits(title||'').replace(/[‌\s]+/gu,' ');return new RegExp('(?:^|[^0-9])'+nights+'\\s*شب(?:$|[^0-9])','u').test(normalized);}
  function optionHash(hash,value={}){const parts=String(hash||'#tours').split('?'),params=new URLSearchParams(parts[1]||'');
    for(const key of ['product','option_date','accommodation','option_direction']){const v=value[key];if(v)params.set(key,v);else params.delete(key);}
    const query=params.toString();return (parts[0]||'#tours')+(query?'?'+query:'');}
  function optionFromHash(hash){try{const p=new URLSearchParams(String(hash).split('?')[1]||'');return {product:p.get('product'),option_date:p.get('option_date'),accommodation:p.get('accommodation'),option_direction:p.get('option_direction')==='hotel_first'?'hotel_first':'date_first'};}catch{return {product:null,option_date:null,accommodation:null,option_direction:'date_first'};}}
  function familyOptionLabel(offer){const fact=detailChoiceFacts(offer),parts=[];if(fact.hotel)parts.push(fact.hotel);if(fact.label)parts.push(rateLabel(fact.label));
    const price=[fact.price,fact.amount].filter(Boolean).join(' — ');if(price)parts.push(price);if(fact.meal)parts.push(fact.meal);return parts.join(' — ')||'جزئیات این گزینه';}
  function selectedOfferFacts(detail,offer){
    const owned=(detail?.published_offers||[]).find(x=>x.id===offer?.offer_id||offer?.offer_ids?.includes(x.id));
    if(!owned)return {stays:[],roomRates:[],hasOwnedAccommodation:false};
    const accommodation=(detail.accommodation_options||[]).find(x=>x.id===owned.accommodation_option_id);
    const hotelById=new Map((detail.hotels||[]).map(x=>[x.id,x]));
    const stays=(accommodation?.stay_items||[]).map(x=>({hotel:hotelById.get(x.hotel_id),nights:x.nights})).filter(x=>x.hotel);
    const order={IRR:0,USD:1,EUR:2};
    const roomRates=(owned.price_lines||[]).map(line=>({label:line.original_label||'',
      amounts:(line.components||[]).slice().sort((a,b)=>(order[a?.currency_code]??99)-(order[b?.currency_code]??99)||String(a?.currency_code||'').localeCompare(String(b?.currency_code||''))).map(x=>x.amount_status==='known'?amountText({amount:x.amount_decimal,currency:x.currency_code}):
        x.amount_status==='unavailable'?(x.original_amount_text||'قابل ثبت‌نام نیست'):null).filter(Boolean)}))
      .filter(x=>x.label&&x.amounts.length);
    const partyLine=(owned.price_lines||[]).find(line=>line.charge_basis==='per_booking');
    const partyTotal=(partyLine?.components||[]).filter(x=>x.amount_status==='known'&&x.amount_decimal!=null&&x.currency_code)
      .map(x=>({amount:String(x.amount_decimal),currency:x.currency_code}));
    const partyCount=Number(partyLine?.room_occupancy)||Number((partyLine?.original_label||'').match(/(\d+)/)?.[1])||null;
    const result={stays,roomRates,hasOwnedAccommodation:!!accommodation};
    if(partyLine)Object.assign(result,{partyTotal,partyCount});
    return result;
  }
  function distinctDetailChoices(offers,selectedId){const groups=new Map();for(const offer of offers){const key=JSON.stringify(detailChoiceFacts(offer));const existing=groups.get(key);if(!existing||offer.offer_id===selectedId)groups.set(key,offer);}return {choices:[...groups.values()],similar:offers.length>groups.size};}
  function state(value={}) {
    const s={...defaults};
    for(const key of Object.keys(defaults)) if(Object.hasOwn(value,key)) s[key]=arrays.has(key)?Array.isArray(value[key])?value[key].slice(0,100):[]:value[key];
    s.cursor=null;s.limit=Math.min(50,Math.max(1,Number(s.limit)||20));
    if(!['relaxed','strict'].includes(s.match_mode))s.match_mode='relaxed';
    if(!['best','price_asc','price_desc','departure','duration'].includes(s.sort))s.sort='best';
    if(!validIso(s.date_from))s.date_from=null;
    if(!validIso(s.date_to)||s.date_from&&s.date_to<s.date_from)s.date_to=null;
    return s;
  }
  function hashState(s) {
    const compact={};for(const [k,v] of Object.entries(state(s)))if(JSON.stringify(v)!==JSON.stringify(defaults[k]))compact[k]=v;
    return '#tours?state='+encodeURIComponent(JSON.stringify(compact));
  }
  function fromHash(hash) {
    if(!hash.startsWith('#tours'))return state();
    try {const raw=new URLSearchParams(hash.split('?')[1]||'').get('state');return state(raw?JSON.parse(raw):{});}catch{return state();}
  }
  const norm = x=>String(x||'').trim().toLocaleLowerCase('fa-IR');
  function evaluate(result,req,skip) {
    const matched=[],unknown=[];
    const check=(key,active,predicate,known=true)=>{
      if(!active||key===skip)return true;
      if(!known){unknown.push(key);return req.match_mode!=='strict';}
      if(!predicate())return false;
      matched.push(key);return true;
    };
    if(req.agency_ids.length&&!req.agency_ids.includes(result.agency.id))return null;
    if(!check('query',!!req.query,()=>norm(result.title).includes(norm(req.query))))return null;
    if(!check('origin_city_id',!!req.origin_city_id,()=>result.route.origin.city.id===req.origin_city_id,!!result.route.origin.city))return null;
    if(!check('destination_ids',req.destination_ids.length,()=>result.route.stops.some(x=>x.id&&req.destination_ids.includes(x.id)),result.route.stops.some(x=>x.resolved)))return null;
    const d=result.date;
    if((req.date_from||req.date_to)&&d.kind==='on_request'&&!req.include_on_request_dates)return null;
    if(!check('date',!!(req.date_from||req.date_to),()=>d.start>= (req.date_from||'') && (!req.date_to||d.start<=req.date_to),!!d.start))return null;
    if(!check('duration_buckets',req.duration_buckets.length,()=>req.duration_buckets.includes(result.duration.bucket),!!result.duration.bucket))return null;
    if(!check('nights',req.nights_min!=null||req.nights_max!=null,()=> (req.nights_min==null||result.duration.nights>=req.nights_min)&&(req.nights_max==null||result.duration.nights<=req.nights_max),result.duration.nights!=null))return null;
    if(!check('trip_kinds',req.trip_kinds.length,()=>req.trip_kinds.includes(result.trip_kind),result.trip_kind!=='other'))return null;
    if(!check('transport_modes',req.transport_modes.length,()=>req.transport_modes.some(v=>result.transport_modes.includes(v)),result.transport_modes.length>0))return null;
    if(!check('meal_plans',req.meal_plans.length,()=>req.meal_plans.includes(result.meal_plan),!!result.meal_plan))return null;
    if(!check('stars_min',req.stars_min!=null,()=>result.hotel.stars>=req.stars_min,result.hotel?.stars!=null))return null;
    const p=result.price.per_person_irr;
    if(!check('price',req.price_min_irr!=null||req.price_max_irr!=null,()=> (req.price_min_irr==null||Number(p)>=Number(req.price_min_irr))&&(req.price_max_irr==null||Number(p)<=Number(req.price_max_irr)),p!=null))return null;
    if(!check('availability',req.availability.length,()=>req.availability.includes(result.availability.status),result.availability.status!=='unknown'))return null;
    return {score:matched.length,matched,unknown,relaxed:req.match_mode==='relaxed'&&unknown.length>0};
  }
  function sortRows(rows,key) {
    const cmp=(a,b)=>a<b?-1:a>b?1:0;
    return rows.sort((a,b)=>{
      const x=a.result,y=b.result;
      if(key==='best')return cmp(b.match.matched.length,a.match.matched.length)||cmp(Number(y.price.kind==='exact'),Number(x.price.kind==='exact'))||cmp(y.freshness.listing_checked_at||'',x.freshness.listing_checked_at||'')||cmp(Number(x.price.per_person_irr??Infinity),Number(y.price.per_person_irr??Infinity))||cmp(x.result_id,y.result_id);
      const value=r=>key.startsWith('price')?Number(r.price.per_person_irr??Infinity):key==='departure'?r.date.start||'9999-12-31':r.duration.days??Infinity;
      const ax=value(x),by=value(y);
      if(key==='price_desc'&&Number.isFinite(ax)&&Number.isFinite(by))return cmp(by,ax)||cmp(x.result_id,y.result_id);
      return cmp(ax,by)||cmp(x.result_id,y.result_id);
    });
  }
  function countFacets(all,req,seed) {
    const facets=JSON.parse(JSON.stringify(seed));
    const keys={origin_cities:'origin_city_id',destinations:'destination_ids',trip_kinds:'trip_kinds',duration_buckets:'duration_buckets',transport_modes:'transport_modes',meal_plans:'meal_plans',stars:'stars_min'};
    for(const [name,key] of Object.entries(keys)) for(const option of facets[name]||[]) {
      const rows=all.filter(r=>evaluate(r,req,key));
      option.count=rows.filter(r=>name==='origin_cities'?r.route.origin.city?.id===option.id:name==='destinations'?r.route.stops.some(s=>s.id===option.id):name==='trip_kinds'?r.trip_kind===option.id:name==='duration_buckets'?r.duration.bucket===option.id:name==='transport_modes'?r.transport_modes.includes(option.id):name==='meal_plans'?r.meal_plan===option.id:r.hotel?.stars!=null&&r.hotel.stars>=option.id).length;
    }
    return facets;
  }
  function mockSearch(fixture,request,mode='') {
    if(mode==='catalog_changed'&&request.cursor){const e=new Error('نتایج به‌روز شد');e.status=409;throw e;}
    if(mode==='projection_rebuild_needed'){const e=new Error('Projection rebuild needed');e.status=503;e.code='projection_rebuild_needed';throw e;}
    const req={...state(request),cursor:request.cursor||null};
    let source=fixture.search.results;
    const warnings=[];
    if(mode==='warning'){const failure=fixture.states.partial_failure;source=source.filter(x=>x.agency.id!==failure.agency_id);warnings.push(failure);}
    if(mode==='stale')warnings.push({agency_id:fixture.states.stale_agency.id,code:'stale'});
    let rows=source.map(result=>({result,match:evaluate(result,req)})).filter(x=>x.match);
    if(mode==='empty')rows=[];
    sortRows(rows,req.sort);
    const total=rows.length,offset=Math.max(0,Number(req.cursor)||0),page=rows.slice(offset,offset+req.limit);
    return {results:page.map(x=>({...x.result,match:x.match})),total,next_cursor:offset+req.limit<total?String(offset+req.limit):null,
      agency_counts:Object.fromEntries(fixture.meta.agencies.map(a=>[a.id,rows.filter(x=>x.result.agency.id===a.id).length])),
      facets:countFacets(source,req,fixture.meta.facets),applied:req,warnings,catalog_version:fixture.search.catalog_version};
  }
  const api={defaults,state,hashState,fromHash,digit,rateLabel,latin,num,decimalText,priceParts,money,compactDatePrice,extraCostText,priceLabel,priceBasisLabel,dateLabel,jalaliMonthLabel,quoteExpiryLabel,cardImageSource,agencyLabel,durationLabel,canonicalTitle,detailTitle,detailChoiceFacts,familySummary,familyOptionLabel,selectedOfferFacts,distinctDetailChoices,optionHash,optionFromHash,partyTotals,startPartyLine,partyCountChange,amountText,validIso,shiftIso,quoteDateBounds,validQuoteRange,asciiDigits,persianInputDigits,jalali,jalaliDateLabel,jalaliDateRange,jalaliToIso,jalaliMonth,jalaliMonthStart,nextJalaliMonth,placeRegion,popularPlaces,routeNodes,telegramConfirmation,showAvailabilityBadge,resultAgencyCount,groupOffers,otherDateCount,boardLabel,durationInTitle,evaluate,mockSearch};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  root.UnifiedToursCore=api;
})(typeof window!=='undefined'?window:globalThis);
