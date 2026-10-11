"""Shared public listing-price DOM facts, including semantic currency icons."""

PRICE_UNIT_JS = r"""
 const priceUnit=value=>{
   const display=(value?.textContent||'').replace(/\s+/g,' ').trim(),unitEvidence=[];
   for(const unit of ['تومان','ریال','یورو','دلار','درهم'])
     if(display.includes(unit))unitEvidence.push({kind:'text',value:unit,unit});
   if(value?.querySelector('.icon-toman'))unitEvidence.push({kind:'icon',value:'icon-toman',unit:'تومان'});
   const units=[...new Set(unitEvidence.map(e=>e.unit))];
   return {unit:units.length===1?units[0]:null,unit_evidence:unitEvidence,unit_conflict:units.length>1};
 };
"""

LISTING_PRICE_JS = PRICE_UNIT_JS + r"""
 const listingPrice=p=>{
   const norm=e=>(e?.textContent||'').replace(/\s+/g,' ').trim();
   const value=p.querySelector('.value'),display=norm(value);
   return {label:norm(p.querySelector('.customTitle')),amount_text:norm(p.querySelector('strong')),
     display,...priceUnit(value)};
 };
"""
