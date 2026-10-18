'use strict';
(function(root){
  const preview=new URLSearchParams(location.search).has('preview'); // Test fixtures only; normal preview uses real v2.
  const core=root.UnifiedToursCore;
  let fixturePromise=null,csrf='',cachedMeta=null;
  const fixture=()=>fixturePromise??=fetch('/assets/unified-tours-preview.json').then(r=>{if(!r.ok)throw Error('دادهٔ پیش‌نمایش بارگیری نشد');return r.json();});
  async function request(path,body,signal){
    const response=await fetch('/api/tours/v2'+path,{method:body?'POST':'GET',credentials:'same-origin',signal,
      headers:body?{'Content-Type':'application/json','X-CSRF-Token':csrf}:{},body:body?JSON.stringify(body):undefined});
    const data=await response.json().catch(()=>({}));
    if(!response.ok){const error=new Error(data.message||'ارتباط برقرار نشد. دوباره تلاش کنید.');error.status=response.status;error.code=data.code;throw error;}
    return data;
  }
  const adapter={preview,setCsrf(value){csrf=value||'';},
    async meta(){if(!preview){const pending=root.UnifiedToursBootstrap?.meta;if(pending){root.UnifiedToursBootstrap.meta=null;return cachedMeta=await pending;}return cachedMeta=await request('/meta');}const data=await fixture();if(new URLSearchParams(location.search).get('demo')!=='stale')return data.meta;
      return {...data.meta,agencies:data.meta.agencies.map(a=>a.id===data.states.stale_agency.id?{...a,stale:true}:a)};},
    async places(q,{signal}={}){if(preview){const data=await fixture();if(signal?.aborted)throw new DOMException('Aborted','AbortError');return data.places.filter(x=>x.name_fa.includes(q)||!q).slice(0,12);}try{const data=await request('/places?q='+encodeURIComponent(q)+'&limit=12',null,signal);return data.items||[];}catch(error){if(error.status<500||!cachedMeta)throw error;const key=q.trim().toLocaleLowerCase('fa-IR');return (cachedMeta.facets.destinations||[]).filter(x=>x.name_fa?.toLocaleLowerCase('fa-IR').includes(key)).slice(0,12).map(x=>({id:x.id,kind:x.kind,name_fa:x.name_fa,parent_name_fa:null,count:x.count}));}},
    async search(body){if(preview){const data=await fixture();const mode=new URLSearchParams(location.search).get('demo')||'';if(mode==='network_error')throw Error(data.states.network_error.message);return core.mockSearch(data,body,mode);}return request('/search',body);},
    async detail(tourId,offerId,filters={},optionDate=null){if(preview){const data=await fixture();const result=data.details[tourId];if(!result)throw Error('جزئیات این تور در نمونه موجود نیست.');return {...result,preselected_offer_id:offerId,option_date:optionDate||result.option_date||null};}
      return request('/'+encodeURIComponent(tourId),{...core.state(filters),offer_id:offerId||null,option_date:optionDate||null});},
    async options(tourId,body){if(preview){const data=await fixture();return data.options?.[tourId]||{dates:[],accommodations:[],offers:[],total:0,next_cursor:null};}
      return request('/'+encodeURIComponent(tourId)+'/options',body);},
    async quote(tourId,body){return requestLegacy('/'+encodeURIComponent(tourId)+'/quote',body);}
  };
  async function requestLegacy(path,body){const response=await fetch('/api/tours'+path,{method:'POST',credentials:'same-origin',
    headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(body)});
    const data=await response.json().catch(()=>({}));if(!response.ok){const e=new Error(data.message||'استعلام موقتاً در دسترس نیست.');e.status=response.status;throw e;}return data;}
  root.UnifiedToursAdapter=adapter;
})(window);
