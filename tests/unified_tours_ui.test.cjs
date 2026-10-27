'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const root=path.resolve(__dirname,'..');
const core=require(path.join(root,'telegram_web/assets/unified-tours-core.js'));
const toursMode=require(path.join(root,'telegram_web/assets/tours-gate.js'));
const fixture=JSON.parse(fs.readFileSync(path.join(root,'telegram_web/assets/unified-tours-preview.json'),'utf8'));
const countries=JSON.parse(fs.readFileSync(path.join(root,'telegram_web/assets/unified-tours-place-countries.json'),'utf8'));

async function main(){
  assert.equal(toursMode({authenticated:true,toursEnabled:true,toursV2Enabled:false}),'v1');
  assert.equal(toursMode({authenticated:true,toursEnabled:true}),'v1');
  assert.equal(toursMode({authenticated:false,toursEnabled:true,toursV2Enabled:true}),'v1');
  assert.equal(toursMode({authenticated:true,toursEnabled:true,toursV2Enabled:true}),'v2');
  assert.equal(core.latin('۱۲٬٣٤۵'),'12345');
  assert.equal(core.rateLabel('کودک 2~۴ سال'),'کودک \u2066۲~۴\u2069 سال');
  assert.equal(core.persianInputDigits('2 ٣،۴'),'۲ ۳،۴');
  assert.equal(core.asciiDigits('۲ ٣،۴'),'2 3،4');
  const quoteBounds=core.quoteDateBounds({departure_after:'today_utc',departure_within_days:365,nights_min:1,nights_max:30},'2026-10-12');
  assert.deepEqual(quoteBounds,{departureMin:'2026-10-13',departureMax:'2027-10-12',nightsMin:1,nightsMax:30});
  assert.equal(core.validQuoteRange('2026-10-13','2026-10-14',quoteBounds),true);
  assert.equal(core.validQuoteRange('2027-10-12','2027-11-11',quoteBounds),true);
  for(const [start,end] of [['2026-10-12','2026-10-14'],['2027-10-13','2027-10-14'],['2026-10-13','2026-10-13'],['2026-10-13','2026-11-13'],['2026-02-30','2026-03-01']])assert.equal(core.validQuoteRange(start,end,quoteBounds),false);
  assert.throws(()=>core.quoteDateBounds({departure_after:'today_utc',departure_within_days:0,nights_min:1,nights_max:30},'2026-10-12'),RangeError);
  assert.equal(core.money({kind:'exact',original:{amount:'35000000',currency:'IRR'}}),'۳٬۵۰۰٬۰۰۰ تومان');
  assert.equal(core.money({kind:'quote_required',original:null}),'نیاز به استعلام');
  assert.equal(core.money({kind:'indicative',original:{amount:'1750',currency:'USD'}}),'۱٬۷۵۰ دلار');
  assert.equal(core.compactDatePrice({kind:'indicative',per_person_irr:'189000000',original:{amount:'189000000',currency:'IRR'}}),'از ۱۸٫۹ م تومان');
  assert.equal(core.compactDatePrice({kind:'indicative',original:{amount:'1750',currency:'USD'}}),'از ۱٬۷۵۰ دلار');
  assert.equal(core.compactDatePrice({kind:'quote_required',original:null}),'نیاز به استعلام');
  assert.equal(core.money({kind:'exact',original:{amount:'90071992547409930',currency:'IRR'}}),'۹٬۰۰۷٬۱۹۹٬۲۵۴٬۷۴۰٬۹۹۳ تومان');
  assert.equal(core.money({kind:'exact',original:{amount:'123',currency:'IRR'}}),'۱۲٫۳ تومان');
  const mixed={kind:'from',original:null,components:[{amount:'2050000000',currency:'IRR'},{amount:'1295',currency:'USD'}],additional_costs:[{type:'visa',amount:'45',currency:'USD',status:'known'}]};
  assert.deepEqual(core.priceParts(mixed),['۲۰۵٬۰۰۰٬۰۰۰ تومان','۱٬۲۹۵ دلار']);
  assert.deepEqual(core.priceParts({...mixed,components:[...mixed.components].reverse()}),['۲۰۵٬۰۰۰٬۰۰۰ تومان','۱٬۲۹۵ دلار']);
  assert.equal(core.money(mixed),'\u2067۲۰۵٬۰۰۰٬۰۰۰ تومان\u2069 + \u2067۱٬۲۹۵ دلار\u2069');
  assert.equal(core.priceLabel(mixed),'از');
  assert.equal(core.priceLabel({kind:'indicative',basis:'قیمت لحظه‌ای هر نفر (جستجوی ۲ بزرگسال) — قابل تغییر',original:{amount:'10000000',currency:'IRR'}}),'قیمت لحظه‌ای هر نفر — قابل تغییر');
  assert.equal(core.priceLabel({kind:'indicative',family_price_from:true,basis:'قیمت لحظه‌ای هر نفر (جستجوی ۲ بزرگسال) — قابل تغییر',original:{amount:'10000000',currency:'IRR'}}),'از قیمت لحظه‌ای هر نفر — قابل تغییر');
  assert.equal(core.priceBasisLabel({basis:'سهم تقریبی هر نفر از مجموع 2 مسافر'}),'مجموع ۲ بزرگسال');
  assert.equal(core.priceBasisLabel({basis:'per_booking_2_adults'}),'مجموع ۲ بزرگسال');
  assert.equal(core.priceBasisLabel({basis:'سهم تقریبی هر نفر'}),'حدود هر نفر');
  assert.equal(core.digit('1 x DELUXE DOUBLE'),'۱ × DELUXE DOUBLE');
  assert.equal(fs.readFileSync(path.join(root,'telegram_web/assets/unified-tours.js'),'utf8').includes('تومانمجموع'),false);
assert.equal(fs.readFileSync(path.join(root,'telegram_web/assets/unified-tours.js'),'utf8').includes(' (۲ بزرگسال)'),true);
assert.equal(fs.readFileSync(path.join(root,'telegram_web/assets/unified-tours.js'),'utf8').includes("'room-code'"),true);
assert.equal(fs.readFileSync(path.join(root,'telegram_web/assets/unified-tours.js'),'utf8').includes("roomCode.dir='ltr'"),true);
  assert.equal(core.priceLabel({kind:'indicative',requires_confirmation:true,basis:'سهم تقریبی هر نفر از مجموع ۲ مسافر',original:{amount:'795020000',currency:'IRR'}}),'قیمت لحظه‌ای — در سایت آژانس تأیید شود');
  assert.equal(core.extraCostText(mixed),'هزینهٔ جدا: ۴۵ دلار ویزا');
  const sourceRows=require('./fixtures/alibaba/group-vietnam-prices.json');
  const category=key=>key==='infant'?'infant':key.startsWith('child')?'child':'adult';
  const vietnam={supported:true,capacity:20,price_kind:'indicative',lines:sourceRows.map(row=>({
    id:row.key.toLowerCase(),label:row.title,traveler_category:category(row.key),age_min:row.startRange,age_max:row.endRange,
    room_occupancy:row.title.includes('دوتخته')?2:row.title.includes('سینگل')?1:null,
    bed_requirement:row.title.includes('بدون تخت')?'without_bed':row.title.includes('با تخت')?'with_bed':'unknown',
    quantity_constraints:{source_position:row.position},components:row.priceItem.map(part=>({
      amount:part.price,currency:part.currency==='rial'?'IRR':'USD'}))}))};
  const totalText=counts=>core.partyTotals(vietnam,counts).components.map(core.amountText).join(' + ');
  assert.equal(totalText({adult:2}),'۲۵۸٬۰۰۰٬۰۰۰ تومان + ۲٬۹۸۰ دلار');
  assert.equal(totalText({adult:2,adult2:1}),'۳۸۷٬۰۰۰٬۰۰۰ تومان + ۵٬۱۷۰ دلار');
  assert.equal(totalText({adult:2,adult2:1,child:1}),'۵۱۶٬۰۰۰٬۰۰۰ تومان + ۶٬۳۶۰ دلار');
  assert.equal(totalText({adult:2,adult2:1,child:1,child2:1}),'۶۴۵٬۰۰۰٬۰۰۰ تومان + ۷٬۲۵۰ دلار');
  assert.equal(totalText({adult:2,adult2:1,child:1,child2:1,infant:1}),'۶۴۵٬۰۰۰٬۰۰۰ تومان + ۷٬۸۴۰ دلار');
  assert.equal(core.partyTotals(vietnam,{child:1}).reason,'adult_required');
  assert.equal(core.partyTotals({...vietnam,capacity:2},{adult:2,infant:1}).reason,'capacity_exceeded');
  assert.equal(core.startPartyLine(vietnam).id,'adult');
  assert.equal(core.partyTotals({supported:false,reason:'fixed_party',fixed_count:2,lines:[]},{}).reason,'fixed_party');
  assert.deepEqual(core.partyCountChange(vietnam,{adult:1},'adult',-1),
    {changed:false,reason:'adult_required',counts:{adult:1}});
  assert.deepEqual(core.partyCountChange({...vietnam,capacity:2},{adult:1,child:1},'infant',1),
    {changed:false,reason:'capacity_exceeded',counts:{adult:1,child:1}});
  assert.deepEqual(core.partyCountChange(vietnam,{adult:1},'child',1),
    {changed:true,reason:null,counts:{adult:1,child:1}});
  assert.deepEqual(core.detailChoiceFacts({date:{kind:'unknown'},price:mixed}).amount,core.money(mixed));
  assert.equal(core.money({kind:'from',original:null,components:[{amount:'bad',currency:'IRR'}]}),'نیاز به استعلام');
  assert.equal(core.money({kind:'from',original:null,components:{amount:'123',currency:'IRR'}}),'نیاز به استعلام');
  assert.equal(core.priceLabel({kind:'from',original:null,components:[]}), 'نیاز به استعلام');
  assert.equal(core.extraCostText({additional_costs:[{type:'visa',amount:null,currency:'USD',status:'unknown'}]}),'');
  assert.equal(core.extraCostText({additional_costs:{amount:'45',currency:'USD',status:'known'}}),'');
  const hotelChoice={offer_id:'agency:x:eco',price:{kind:'from',original:{amount:'1295',currency:'USD'},
    additional_costs:[{type:'flight',amount:'2050000000',currency:'IRR',status:'known',conditions:'برآورد تقریبی بلیط پرواز'},
      {type:'visa',amount:'45',currency:'USD',status:'known'}]}};
  assert.equal(core.money(hotelChoice.price),'۱٬۲۹۵ دلار');
  assert.equal(core.extraCostText(hotelChoice.price),'هزینهٔ جدا: ۲۰۵٬۰۰۰٬۰۰۰ تومان پرواز (تقریبی) + ۴۵ دلار ویزا');
  const ownedDetail={published_offers:[
    {id:'agency:x:five',accommodation_option_id:'stay:five',price_lines:[{original_label:'اتاق 2 تخته (هر نفر)',components:[{amount_status:'known',amount_decimal:'1550',currency_code:'USD'}]}]},
    {id:'agency:x:eco',accommodation_option_id:'stay:eco',price_lines:[{original_label:'اتاق دو تخته هر نفر',components:[{amount_status:'known',amount_decimal:'1295',currency_code:'USD'}]}]}],
    accommodation_options:[{id:'stay:five',stay_items:[{hotel_id:'hotel:king',nights:2}]},{id:'stay:eco',stay_items:[{hotel_id:'hotel:kije',nights:null}]}],
    hotels:[{id:'hotel:king',name:'هتل Kingfisher'},{id:'hotel:kije',name:'kije place'}]};
  const five=core.selectedOfferFacts(ownedDetail,{offer_id:'agency:x:five'}),eco=core.selectedOfferFacts(ownedDetail,hotelChoice);
  assert.deepEqual(five.stays.map(x=>[x.hotel.name,x.nights]),[['هتل Kingfisher',2]]);
  assert.deepEqual(eco.stays.map(x=>[x.hotel.name,x.nights]),[['kije place',null]]);
  assert.deepEqual(five.roomRates,[{label:'اتاق 2 تخته (هر نفر)',amounts:['۱٬۵۵۰ دلار']}]);
  assert.deepEqual(eco.roomRates,[{label:'اتاق دو تخته هر نفر',amounts:['۱٬۲۹۵ دلار']}]);
  const ordered=core.selectedOfferFacts({published_offers:[{id:'mixed',price_lines:[{original_label:'اتاق دوتخته',components:[
    {amount_status:'known',amount_decimal:'1590',currency_code:'USD'},
    {amount_status:'known',amount_decimal:'589000000',currency_code:'IRR'}]}]}]},{offer_id:'mixed'});
  assert.deepEqual(ordered.roomRates,[{label:'اتاق دوتخته',amounts:['۵۸٬۹۰۰٬۰۰۰ تومان','۱٬۵۹۰ دلار']}]);
  const unavailable=core.selectedOfferFacts({published_offers:[{id:'offer:one',price_lines:[
    {original_label:'کودک ۲~۴ سال (بدون تخت)',components:[{amount_status:'unavailable',original_amount_text:'امکان ثبت نام نیست'}]}]}]},
    {offer_id:'offer:one'});
  assert.deepEqual(unavailable.roomRates,[{label:'کودک ۲~۴ سال (بدون تخت)',amounts:['امکان ثبت نام نیست']}]);
  const partyFacts=core.selectedOfferFacts({published_offers:[{id:'party',price_lines:[
    {charge_basis:'per_booking',room_occupancy:2,original_label:'مجموع ۲ مسافر',components:[{amount_status:'known',amount_decimal:'1590040000',currency_code:'IRR'}]}
  ]}]},{offer_id:'party'});
  assert.deepEqual(partyFacts.partyTotal,[{amount:'1590040000',currency:'IRR'}]);
  assert.equal(partyFacts.partyCount,2);
  assert.equal(core.quoteExpiryLabel('2026-10-12T14:42:51.435818+00:00'),'دوشنبه ۲۰ مهر ۱۴۰۵، ساعت ۱۸:۱۲ به وقت تهران');
  assert.equal(core.quoteExpiryLabel('2026-10-12T14:42:51'),null);
  assert.equal(core.quoteExpiryLabel('invalid'),null);
  assert.equal(core.cardImageSource({agency:{id:'agency-one'},image:{url:'https://example.test/photo.png',generic:true}}),null);
  assert.equal(core.cardImageSource({agency:{id:'agency-two'},image:{url:'https://example.test/photo.png',generic:true}}),null);
  assert.equal(core.cardImageSource({agency:{id:'agency-one'},image:{url:'https://example.test/photo.png'}}),'https://example.test/photo.png');
  assert.equal(core.cardImageSource({agency:{id:'agency-two'},image:{url:'https://example.test/photo.png',generic:false}}),'https://example.test/photo.png');
  assert.equal(core.cardImageSource({image:null}),null);
  assert.equal(core.agencyLabel({agencies:[{id:'agency-one',name_fa:'نام رسمی'}]},'agency-one'),'نام رسمی');
  assert.equal(core.agencyLabel({agencies:[{id:'agency-one',name_fa:'نام رسمی'}]},'agency-two'),'آژانس');
  assert.equal(core.durationLabel({nights:0,days:1,flexible:false}),'یک‌روزه');
  assert.equal(core.durationLabel({nights:0,days:null,flexible:false}),'مدت نامشخص');
  assert.equal(core.durationLabel({nights:'4',days:'5',flexible:false}),'۴ شب و ۵ روز');
  assert.equal(core.canonicalTitle('تور استانبول از تهران · 4.0 شب',{nights:4}),'تور استانبول از تهران — ۴ شب');
  assert.equal(core.canonicalTitle('تور استانبول از تهران · ۴۰ شب',{nights:4}),'تور استانبول از تهران — ۴ شب');
  assert.equal(core.canonicalTitle('تور کیش از تهران · 30 شب',{nights:3}),'تور کیش از تهران — ۳ شب');
  assert.equal(core.canonicalTitle('تور ویتنام؛ سایگون، دانانگ، هانوی (۸ روزه)',{nights:10}),'تور ویتنام؛ سایگون، دانانگ، هانوی — ۱۰ شب');
  assert.equal(core.canonicalTitle('تور بدون مدت',{nights:4}),'تور بدون مدت');
  assert.equal(core.canonicalTitle('تور استانبول از تهران — — ۴ شب',{nights:4}),'تور استانبول از تهران — ۴ شب');
  assert.equal(core.detailTitle('تور ویتنام؛ سایگون، دانانگ، هانوی و خلیج هالونگ (۸ روزه)',{nights:10}),'تور ویتنام؛ سایگون، دانانگ، هانوی و خلیج هالونگ (۸ روزه)');
  assert.equal(core.dateLabel({kind:'unknown',start:null,end:null,start_jalali:null}),'تاریخ نامشخص');
  assert.equal(core.dateLabel({kind:'on_request',start:null,end:null,start_jalali:null}),'تاریخ دلخواه');
  const foreign=core.popularPlaces(fixture.meta.facets.destinations,countries,'foreign');
  const domestic=core.popularPlaces(fixture.meta.facets.destinations,countries,'domestic');
  assert.equal(foreign.length,8);assert.equal(domestic.length,8);
  assert.equal(foreign[0].name_fa,'ترکیه');assert.equal(domestic[0].name_fa,'ایران');
  assert.ok(foreign.every(x=>core.placeRegion(x,countries)==='foreign'&&x.count>0));
  assert.ok(domestic.every(x=>core.placeRegion(x,countries)==='domestic'&&x.count>0));
  for(const group of [foreign,domestic]){
    const firstProvince=group.findIndex(x=>x.kind==='province');
    assert.ok(firstProvince>0);
    assert.ok(group.slice(0,firstProvince).every(x=>['country','city'].includes(x.kind)));
    assert.ok(group.slice(firstProvince).every(x=>x.kind==='province'));
  }
  assert.equal(core.placeRegion({id:'place:unreviewed'},countries),null);
  assert.deepEqual(core.jalali('2026-10-16'),{y:1405,m:7,d:24});
  assert.equal(core.jalaliMonthLabel({y:1405,m:7,month_name:'مهر'},'2026-10-18'),'مهر');
  assert.equal(core.jalaliMonthLabel({y:1406,m:1,month_name:'فروردین'},'2026-10-18'),'فروردین ۱۴۰۶');
  assert.deepEqual(core.jalali('2025-03-20'),{y:1403,m:12,d:30});
  assert.deepEqual(core.jalali('2025-03-21'),{y:1404,m:1,d:1});
  assert.equal(core.jalaliDateLabel('2099-01-01'),'۱۲ دی ۱۴۷۷');
  for(const value of ['2025-03-20','2025-03-21','2026-03-20','2026-03-21','2027-03-20','2027-03-21','2099-01-01','9999-12-31']){
    assert.equal(core.jalaliToIso(...Object.values(core.jalali(value))),value);
  }
  for(let year=2024;year<=2028;year++)for(let month=1;month<=12;month++){
    const last=new Date(Date.UTC(year,month,0)).getUTCDate();
    for(const day of [1,last]){
      const value=[year,month,day].map((x,index)=>index?String(x).padStart(2,'0'):String(x)).join('-');
      assert.equal(core.jalaliToIso(...Object.values(core.jalali(value))),value);
    }
  }
  for(let year=1402;year<=1406;year++)for(let month=1;month<=12;month++){
    const info=core.jalaliMonth(year,month);
    assert.deepEqual(core.jalali(core.jalaliToIso(year,month,1)),{y:year,m:month,d:1});
    assert.deepEqual(core.jalali(core.jalaliToIso(year,month,info.days)),{y:year,m:month,d:info.days});
  }
  for(const value of ['2026-02-30','2025-02-29','2026-00-01','2026-13-01','2026-03-00','2026-3-01','0000-01-01','bad']){
    assert.equal(core.validIso(value),false);
    assert.throws(()=>core.jalali(value),RangeError);
    assert.equal(core.fromHash('#tours?state='+encodeURIComponent(JSON.stringify({date_from:value}))).date_from,null);
  }
  assert.throws(()=>core.jalaliToIso(1404,12,30),RangeError);
  assert.equal(core.jalaliToIso(1403,12,30),'2025-03-20');
  assert.throws(()=>core.jalaliToIso(1405,13,1),RangeError);
  assert.throws(()=>core.jalaliToIso(1405,1,0),RangeError);
  assert.equal(core.state({date_from:'2026-03-21',date_to:'2026-03-20'}).date_to,null);
  assert.deepEqual(core.jalaliMonth(1405,7),{first:'2026-09-23',days:30,offset:4});
  assert.equal(core.jalaliMonth(1405,12).days>=29,true);
  assert.deepEqual(core.routeNodes({origin:{city:null,meeting_point:'پردیس سینمایی هدیش مال'},stops:[{name_fa:'پردیس سینمایی هدیش مال'},{name_fa:'تهران'}],return_to_origin:false}),['تهران']);
  assert.deepEqual(core.routeNodes({origin:{city:null,meeting_point:'تهران'},stops:[{name_fa:'تهران'}]}),[]);
  const repeatedRoute={origin:{city:{name_fa:'تهران'}},stops:[{name_fa:'خلخال'},{name_fa:'خلخال'},{name_fa:'اسالم'},{name_fa:'خلخال'}]};
  const sourceRoute=JSON.stringify(repeatedRoute);
  assert.deepEqual(core.routeNodes(repeatedRoute,true),['تهران','خلخال','اسالم','خلخال']);
  assert.deepEqual(core.routeNodes(repeatedRoute),['تهران','خلخال','خلخال','اسالم','خلخال']);
  assert.equal(JSON.stringify(repeatedRoute),sourceRoute);
  assert.deepEqual(core.routeNodes({origin:{},stops:[{name_fa:'كیوتو'},{name_fa:'کیوتو'}]},true),['كیوتو']);
  const meetingStop={origin:{meeting_point:'گردهمایی'},stops:[{name_fa:'گردهمایی'},{name_fa:'گردهمایی'}]};
  assert.deepEqual(core.routeNodes(meetingStop,false,true),['گردهمایی','گردهمایی']);
  const channelOffer={booking:{method:'agency_registration_channel',channel:'telegram',requires_confirmation:true},availability:{status:'on_request'}};
  assert.equal(core.telegramConfirmation(channelOffer),true);
  assert.equal(core.showAvailabilityBadge(channelOffer),false);
  for(const status of ['available','limited','sold_out'])assert.equal(core.showAvailabilityBadge({...channelOffer,availability:{status}}),true);
  assert.equal(core.showAvailabilityBadge({...channelOffer,booking:{method:'source_cart'}}),true);
  assert.equal(core.showAvailabilityBadge({availability:{status:'unknown'}}),false);
  assert.equal(core.resultAgencyCount({agency_counts:{one:26,two:0,three:0}}),1);
  assert.equal(core.resultAgencyCount({agency_counts:{one:20,two:4},results:[{}]}),2);
  assert.deepEqual(core.familySummary({option_summary:{date_count:3,date_min:'2026-10-17',date_max:'2026-10-31',hotel_count:74,product_count:79,option_count:158,matched_option_count:158,duration_count:1,stars_min:2,stars_max:5}}),
    {dates:3,hotels:74,options:158,matchedOptions:158,durations:1,dateMin:'2026-10-17',dateMax:'2026-10-31',starsMin:2,starsMax:5});
  assert.deepEqual(core.familySummary({option_summary:{option_count:200,matched_option_count:42}}).matchedOptions,42);
  assert.equal(core.jalaliDateRange('2026-10-18','2026-11-21','2026-10-18'),'۲۶ مهر تا ۳۰ آبان');
  assert.equal(core.jalaliDateRange('2027-03-20','2027-03-21','2026-10-18'),'۲۹ اسفند ۱۴۰۵ تا ۱ فروردین ۱۴۰۶');
  assert.equal(core.boardLabel('RO'),'بدون وعدهٔ غذایی');
  assert.equal(core.boardLabel('بدون وعده غذایی، RO'),'بدون وعدهٔ غذایی');
  assert.equal(core.boardLabel('UAI'),'همه‌چیز شامل ویژه');
  assert.equal(core.durationInTitle('تور تهران به استانبول · ۵ شب',{nights:5}),true);
  assert.equal(core.durationInTitle('تور تهران به استانبول',{nights:5}),false);
  const optionHash=core.optionHash(core.hashState(core.state({agency_ids:['dalahoo']})),{product:'card:one',option_date:'2026-10-17',accommodation:'hotel:one',option_direction:'hotel_first'});
  assert.deepEqual(core.optionFromHash(optionHash),{product:'card:one',option_date:'2026-10-17',accommodation:'hotel:one',option_direction:'hotel_first'});
  assert.deepEqual(core.fromHash(optionHash).agency_ids,['dalahoo']);
  assert.equal(core.familyOptionLabel({hotel:{name_fa:'هتل نمونه'},offer_label:'اتاق 2 تخته',date:{kind:'fixed',start:'2026-10-23'},price:{kind:'indicative',original:{amount:'277647000',currency:'IRR'}}}),'هتل نمونه — اتاق ۲ تخته — قیمت تقریبی — ۲۷٬۷۶۴٬۷۰۰ تومان');
  assert.equal(core.resultAgencyCount({agency_counts:{one:0}}),0);
  assert.deepEqual(core.routeNodes({origin:{city:null,meeting_point:'پردیس سینمایی هدیش مال (نزدیک‌ترین ایستگاه مترو: هروی)'},stops:[{name_fa:'پردیس سینمایی هدیش مال'}]}),[]);
  const repeated={origin:{city:{name_fa:'تهران'},meeting_point:'میدان آرژانتین'},stops:[{name_fa:'خلخال'},{name_fa:'خلخال'},{name_fa:'اسالم'}],return_to_origin:true};
  assert.deepEqual(core.routeNodes(repeated),['تهران','خلخال','خلخال','اسالم','تهران']);
  assert.deepEqual(core.routeNodes(repeated,true),['تهران','خلخال','اسالم','تهران']);
  const telegram={booking:{method:'agency_registration_channel',channel:'telegram',requires_confirmation:true},availability:{status:'on_request'}};
  assert.equal(core.telegramConfirmation(telegram),true);
  assert.equal(core.showAvailabilityBadge(telegram),false);
  assert.equal(core.showAvailabilityBadge({...telegram,availability:{status:'limited'}}),true);
  assert.equal(core.resultAgencyCount({agency_counts:{narvan:26,arand:0,dalahoo:0}}),1);
  const groupSeed=fixture.search.results[0],otherDate={...groupSeed,offer_id:'different-date',date:{...groupSeed.date,start:'2026-10-17'}};
  assert.equal(core.groupOffers([groupSeed,otherDate]).length,1);
  assert.equal(core.groupOffers([groupSeed,{...groupSeed,offer_id:'same-date-duplicate'}]).length,1);
  assert.equal(core.otherDateCount([groupSeed,{...groupSeed,offer_id:'same-date-duplicate'}]),0);
  assert.equal(core.otherDateCount([groupSeed,otherDate]),1);
  assert.equal(core.groupOffers([groupSeed,{...otherDate,price:{...otherDate.price,kind:'indicative'}}]).length,2);
  assert.equal(core.groupOffers([groupSeed,{...otherDate,route:{...otherDate.route,origin:{city:{id:'other-city',name_fa:'شهر دیگر'},meeting_point:null}}}]).length,2);
  assert.equal(core.groupOffers([groupSeed,{...otherDate,hotel:{name_fa:'هتل دیگر',stars:4}}]).length,2);
  assert.equal(core.groupOffers([groupSeed,{...otherDate,tour_id:'another-departure-id'}]).length,2);
  assert.equal(core.groupOffers([{...groupSeed,family_id:'family:one'},{...otherDate,tour_id:'another-product',hotel:{name_fa:'هتل دیگر'},family_id:'family:one'}]).length,1);
  assert.equal(core.groupOffers([groupSeed,{...otherDate,agency:{...otherDate.agency,id:'another-agency'}}]).length,2);
  const twin={...groupSeed,offer_id:'another-identical-offer'};
  assert.deepEqual(core.distinctDetailChoices([groupSeed,twin],twin.offer_id),{choices:[twin],similar:true});
  assert.equal(core.distinctDetailChoices([groupSeed,{...twin,hotel:{name_fa:'هتل دیگر'}}],groupSeed.offer_id).choices.length,2);
  assert.equal(core.distinctDetailChoices([groupSeed,otherDate],groupSeed.offer_id).choices.length,2);
  assert.equal(core.distinctDetailChoices([groupSeed,{...twin,offer_label:'بزرگسال در اتاق یک تخته'}],groupSeed.offer_id).choices.length,2);
  const state=core.state({agency_ids:['dalahoo'],match_mode:'strict',destination_ids:['place:thr']});
  assert.deepEqual(core.fromHash(core.hashState(state)).agency_ids,['dalahoo']);
  assert.equal(core.fromHash('#tours?state=%ZZ').match_mode,'relaxed');
  const origin=fixture.meta.facets.origin_cities[0]?.id;
  assert.ok(origin);
  assert.ok(fixture.search.results.some(x=>x.date.kind==='unknown'));
  assert.ok(fixture.places.some(x=>x.parent_name_fa));
  assert.ok(Object.values(fixture.details).some(item=>item.offers.some(offer=>offer.offer_ids?.length>1)));
  const relaxed=core.mockSearch(fixture,{...core.state(),origin_city_id:origin,limit:50});
  assert.ok(relaxed.results.some(x=>x.match.unknown.includes('origin_city_id')));
  const strict=core.mockSearch(fixture,{...core.state(),origin_city_id:origin,match_mode:'strict',limit:50});
  assert.ok(strict.total<relaxed.total);
  const page=core.mockSearch(fixture,{...core.state(),limit:10});
  assert.equal(page.results.length,10);assert.equal(page.next_cursor,'10');
  const next=core.mockSearch(fixture,{...core.state(),cursor:page.next_cursor,limit:10});
  assert.ok(!next.results.some(x=>page.results.some(y=>y.result_id===x.result_id)));
  assert.throws(()=>core.mockSearch(fixture,{...core.state(),cursor:'10'},'catalog_changed'),e=>e.status===409);
  assert.throws(()=>core.mockSearch(fixture,core.state(),'projection_rebuild_needed'),e=>e.status===503&&e.code==='projection_rebuild_needed');
  const failedAgency=fixture.meta.agencies.find(a=>a.id!==fixture.states.partial_failure.agency_id).id;
  const alternateFixture={...fixture,states:{...fixture.states,partial_failure:{agency_id:failedAgency,code:'unavailable'},stale_agency:{id:failedAgency,stale:true}}};
  const warning=core.mockSearch(alternateFixture,core.state(),'warning');
  assert.deepEqual(warning.warnings,[alternateFixture.states.partial_failure]);
  assert.ok(warning.results.length>0&&warning.results.every(row=>row.agency.id!==failedAgency));
  assert.deepEqual(core.mockSearch(alternateFixture,core.state(),'stale').warnings,[{agency_id:failedAgency,code:'stale'}]);
  global.window={UnifiedToursCore:core};global.location={search:'?preview=1'};
  global.fetch=async()=>({ok:true,json:async()=>fixture});
  require(path.join(root,'telegram_web/assets/unified-tours-adapter.js'));
  const adapter=global.window.UnifiedToursAdapter;
  assert.equal((await adapter.meta()).agencies.length,2);
  assert.ok((await adapter.places(fixture.places[0].name_fa)).some(x=>x.id===fixture.places[0].id));
  const search=await adapter.search({...core.state(),limit:5});
  assert.equal(search.results.length,5);
  const detail=await adapter.detail(search.results[0].tour_id,search.results[0].offer_id);
  assert.equal(detail.preselected_offer_id,search.results[0].offer_id);
  assert.ok(Object.values(fixture.details).some(item=>item.offers.some(offer=>offer.quote_inputs?.supported&&offer.quote_inputs.origins?.length)));
  const adapterPath=path.join(root,'telegram_web/assets/unified-tours-adapter.js');
  delete require.cache[require.resolve(adapterPath)];
  global.window={UnifiedToursCore:core};global.location={search:''};
  const seen=[];global.fetch=async(url,options)=>{seen.push({url,options});return {ok:true,json:async()=>url.includes('/places')?{items:[fixture.places[0]],catalog_version:'v'}:{offers:[]}};};
  require(adapterPath);
  const real=global.window.UnifiedToursAdapter;real.setCsrf('test-only');
  assert.equal((await real.places('تهران')).length,1);
  await real.detail('tour-id','offer-id',{origin_city_id:'place:thr',agency_ids:['dalahoo'],match_mode:'strict'});
  assert.equal(seen[1].options.headers['X-CSRF-Token'],'test-only');
  const posted=JSON.parse(seen[1].options.body);
  assert.equal(posted.offer_id,'offer-id');assert.equal(posted.origin_city_id,'place:thr');
  assert.deepEqual(posted.agency_ids,['dalahoo']);assert.equal(posted.match_mode,'strict');
  assert.equal(posted.include_on_request_dates,true);assert.equal(posted.sort,'best');
  delete require.cache[require.resolve(adapterPath)];
  global.window={UnifiedToursCore:core};global.location={search:''};
  global.fetch=async url=>url.includes('/places')?
    {ok:false,status:500,json:async()=>({message:'places failed'})}:
    {ok:true,json:async()=>fixture.meta};
  require(adapterPath);
  const fallback=global.window.UnifiedToursAdapter;
  await fallback.meta();
  const place=fixture.meta.facets.destinations[0];
  assert.deepEqual((await fallback.places(place.name_fa))[0],{id:place.id,kind:place.kind,name_fa:place.name_fa,parent_name_fa:null,count:place.count});
  delete require.cache[require.resolve(adapterPath)];
  global.window={UnifiedToursCore:core};global.location={search:''};
  global.fetch=async()=>({ok:false,status:409,json:async()=>({code:'catalog_changed',message:'changed'})});
  require(adapterPath);
  await assert.rejects(global.window.UnifiedToursAdapter.search(core.state()),e=>e.status===409&&e.code==='catalog_changed');
  console.log('unified UI formatter/state/adapter checks passed');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
