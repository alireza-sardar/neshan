"""Tahagasht DOM extraction JavaScript; runs in the attached browser."""

from .prices import LISTING_PRICE_JS

EXTRACT = r"""({html, url, rendered=false}) => {
 const doc = rendered ? document : new DOMParser().parseFromString(html, 'text/html');
 const norm = s => (s || '').replace(/\s+/g,' ').trim();
 const text = e => norm(e?.textContent);
 const abs = s => {try{return new URL(s,url).href}catch{return s || ''}};
 const sel = e => {if(!e)return '';return e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+
   [...e.classList].slice(0,4).map(c=>'.'+c).join('')};
 const region = e => e.closest('footer')?'footer':e.closest('header,nav')?'navigation':'content';
 const all = (q,root=doc) => [...root.querySelectorAll(q)];
 const metas = all('meta').map(e=>({name:e.getAttribute('name')||e.getAttribute('property')||e.getAttribute('itemprop'),content:e.getAttribute('content')})).filter(x=>x.name);
 const links=all('a[href]').map(e=>({url:abs(e.getAttribute('href')),text:text(e),rel:e.rel,region:region(e)}));
 const scripts=all('script').map(e=>({url:e.src?abs(e.getAttribute('src')):null,type:e.type||'text/javascript',code:e.src?'':e.textContent}));
 const entities=[];
 const jsonld=[];
 for(const s of scripts.filter(s=>s.type==='application/ld+json')){
   try {const data=JSON.parse(s.code);jsonld.push(data)}catch{jsonld.push({_invalid_json:true,text:s.code})}
 }
 const endpointRefs=[];
 for(const s of scripts.filter(s=>!s.url)){
   for(const m of s.code.matchAll(/(\w+)\s*:\s*_defines\.domain\s*\+\s*['"]([^'"]+)['"]/g))
     endpointRefs.push({name:m[1],path:m[2]});
 }
 const headings=all('h1,h2,h3,h4,h5,h6').map(e=>({level:+e.tagName[1],text:text(e),selector:sel(e),region:region(e)}));
 const sections=all('[id^="secBlock-"],article,main,.tours-item-page,.entry-content,.block_faqs,.blog-text,.blog-content,.page-content,.tour-description').filter(e=>!e.parentElement?.closest('[id^="secBlock-"],article,main,.tours-item-page')).map(e=>({selector:sel(e),heading:text(e.querySelector('h1,h2,h3')),text:text(e)}));
 const tables=all('table').map(e=>({
   selector:sel(e),caption:text(e.querySelector('caption')),headers:all('thead th',e).map(text),
   rows:all('tr',e).map(tr=>all('th,td',tr).map(cell=>({
     text:text(cell),colspan:cell.colSpan,rowspan:cell.rowSpan,
     links:all('a[href]',cell).map(a=>({text:text(a),url:abs(a.getAttribute('href'))}))
   })))
 }));
 const faqs=all('.faql-item,.faqli,.faq-item,details,[itemscope][itemtype*="Question"]').map(e=>({question:text(e.querySelector('.faqli-title,.faq-question,summary,[itemprop="name"],h3,button')),answer:text(e.querySelector('.faqli-content,.faq-answer,[itemprop="acceptedAnswer"],.accordion-body'))})).filter(f=>f.question);
 const forms=all('form').map(f=>({id:f.id,selector:sel(f),method:f.method,action:abs(f.getAttribute('action')||url),fields:all('input,select,textarea,button',f).map(e=>({tag:e.tagName.toLowerCase(),type:e.type,name:e.name,id:e.id,placeholder:e.placeholder,label:e.tagName==='BUTTON'?text(e):undefined,required:e.required,disabled:e.disabled,min:e.getAttribute('min'),max:e.getAttribute('max'),pattern:e.getAttribute('pattern'),value:['tour-filter-form','hotel-price-filter-form','search_flight_form','search_hotel_form'].includes(f.id)&&!/token|password|csrf|session|secret/i.test(e.name)?e.getAttribute('value'):undefined,options:e.tagName==='SELECT'?all('option',e).map(o=>({text:text(o),value:o.value})):undefined}))}));
 const images=all('img').map(e=>({url:abs(e.getAttribute('data-src')||e.getAttribute('src')||''),alt:e.alt,srcset:e.getAttribute('srcset'),width:e.getAttribute('width'),height:e.getAttribute('height')}));
 const microdata=all('[itemscope]').map(e=>({type:e.getAttribute('itemtype'),id:e.getAttribute('itemid'),properties:all('[itemprop]',e).map(p=>({name:p.getAttribute('itemprop'),value:p.getAttribute('content')||p.getAttribute('href')||text(p)}))}));
 const tourPackages=all('.packageInfoList').map(e=>{const parent=e.closest('.tourPackageItem,.lmst-ticket,[class*="customTours"],.card')||e.parentElement;return {title:text(e.querySelector('.customTitle')),subtitle:text(e.querySelector('.subTitlePackage')),text:text(parent),links:all('a[href]',parent).map(a=>({text:text(a),url:abs(a.getAttribute('href'))})),selector:sel(parent),departure:parent.getAttribute('data-pkg-source'),airlines:all('.airline-pic',parent).map(i=>i.alt),accommodation:text(e.querySelector('.airline-hotel')),duration:text(e.querySelector('.daynights')),tags:all('.packageTagItem',parent).map(text),prices:all('.lmsttl-price',parent).map(listingPrice)}}).filter(e=>e.title);
 const domStats={elements:all('*').length,tags:{},classes:{}};
 for(const e of all('*')){domStats.tags[e.tagName.toLowerCase()]=(domStats.tags[e.tagName.toLowerCase()]||0)+1;for(const c of e.classList)domStats.classes[c]=(domStats.classes[c]||0)+1}
 const content=doc.body?.cloneNode(true);
 if(content)for(const e of all('script,style,noscript,header,footer,nav,.modal,[id*="Auth"],[id*="auth"]',content))e.remove();
 const bodyText=text(content);
 const clone=doc.documentElement.cloneNode(true);
 for(const e of all('input',clone))e.removeAttribute('value');
 for(const e of all('textarea',clone))e.textContent='';
 for(const e of all('*',clone))for(const a of [...e.attributes]){
   if(/^on/i.test(a.name)||a.name==='srcdoc'||(['href','src'].includes(a.name)&&/^javascript:/i.test(a.value)))e.removeAttribute(a.name);
   else if(/token|password|csrf|session|authorization|cookie|secret|nonce|api[-_]?key/i.test(a.name))e.setAttribute(a.name,'<redacted>');
 }
 // Keep script URLs and JSON-LD separately. Executable inline code is not part of
 // the archive, avoiding embedded session credentials and accidental execution.
 for(const e of all('script',clone)){if(e.getAttribute('src'))e.textContent='';else e.remove()}
 return {title:text(doc.querySelector('title')),canonical:abs(doc.querySelector('link[rel="canonical"]')?.getAttribute('href')||url),language:doc.documentElement.lang,metas,links,headings,sections,tables,faqs,forms,images,microdata,tourPackages,jsonld,endpointRefs,scripts:scripts.filter(s=>s.url).map(s=>s.url),domStats,contentText:bodyText,html:clone.outerHTML};
}"""

EXTRACT = EXTRACT.replace(" const metas =", LISTING_PRICE_JS + "\n const metas =", 1)
