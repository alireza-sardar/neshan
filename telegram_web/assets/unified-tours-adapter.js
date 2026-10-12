'use strict';
(function(root){
  const preview=new URLSearchParams(location.search).has('preview'); // One-line data-source switch: remove ?preview=1 for real v2.
  const core=root.UnifiedToursCore;
  let fixturePromise=null,csrf='';
  const fixture=()=>fixturePromise??=fetch('/assets/unified-tours-preview.json').then(r=>{if(!r.ok)throw Error('دادهٔ پیش‌نمایش بارگیری نشد');return r.json();});
  async function request(path,body,signal){
    const response=await fetch('/api/tours/v2'+path,{method:body?'POST':'GET',credentials:'same-origin',signal,
      headers:body?{'Content-Type':'application/json','X-CSRF-Token':csrf}:{},body:body?JSON.stringify(body):undefined});
    const data=await response.json().catch(()=>({}));
    if(!response.ok){const error=new Error(data.message||'ارتباط برقرار نشد. دوباره تلاش کنید.');error.status=response.status;throw error;}
    return data;
  }
  const adapter={preview,setCsrf(value){csrf=value||'';},
    async meta(){if(!preview)return request('/meta');const data=await fixture();if(new URLSearchParams(location.search).get('demo')!=='stale')return data.meta;
      return {...data.meta,agencies:data.meta.agencies.map(a=>a.id===data.states.stale_agency.id?{...a,stale:true}:a)};},
    async places(q,{signal}={}){if(preview){const data=await fixture();if(signal?.aborted)throw new DOMException('Aborted','AbortError');return data.places.filter(x=>x.name_fa.includes(q)||!q).slice(0,12);}const data=await request('/places?q='+encodeURIComponent(q),null,signal);return Array.isArray(data)?data:data.items||[];},
    async search(body){if(preview){const data=await fixture();const mode=new URLSearchParams(location.search).get('demo')||'';if(mode==='network_error')throw Error(data.states.network_error.message);return core.mockSearch(data,body,mode);}return request('/search',body);},
    async detail(tourId,offerId,filters={}){if(preview){const data=await fixture();const result=data.details[tourId];if(!result)throw Error('جزئیات این تور در نمونه موجود نیست.');return {...result,selected_offer_id:offerId};}
      return request('/'+encodeURIComponent(tourId),{offer_id:offerId||null,origin_city_id:filters.origin_city_id||null,agency_ids:filters.agency_ids||[],match_mode:filters.match_mode||'relaxed'});}
  };
  root.UnifiedToursAdapter=adapter;
})(window);
