'use strict';
(() => {
  const mode = ready => ready?.authenticated && ready?.toursEnabled && ready?.toursV2Enabled === true ? 'v2' : 'v1';
  function assetLoader(doc){
    const downloads=new Map(),executions=new Map();
    const item=(tag,path,properties,cache)=>{
      if(cache.has(path))return cache.get(path);
      const promise=new Promise((resolve,reject)=>{const node=doc.createElement(tag);Object.assign(node,properties);node.onload=resolve;node.onerror=()=>{node.remove();cache.delete(path);reject(Error('نمایش تورها بارگیری نشد. دوباره تلاش کنید.'));};doc.head.append(node);});
      cache.set(path,promise);return promise;
    };
    return async(paths,css,active=()=>true)=>{
      // Download the whole dependency chain concurrently, then execute it in order.
      await Promise.all([...paths.map(path=>item('link',path,{rel:'preload',as:'script',href:path},downloads)),...(css?[item('link',css,{rel:'stylesheet',href:css},downloads)]:[])]);
      for(const path of paths){if(!active())return false;await item('script',path,{src:path,async:false},executions);}
      return active();
    };
  }
  mode.assetLoader=assetLoader;
  if (typeof module !== 'undefined' && module.exports) module.exports = mode;
  if (typeof document === 'undefined') return;
  const load=assetLoader(document),shell=window.MiniAppBoot;
  let mounted=null;
  document.addEventListener('miniapp-ready', async event => {
    if(event.detail?.gateReady)return;
    const ready = event.detail || {};
    const selected = mode(ready),id=ready.bootAttempt,active=()=>!shell||shell.current(id);
    if(!active())return;
    if(!ready.toursEnabled){shell?.unavailable('تورهای سفر فعلاً در دسترس نیست.',id);return;}
    try {
      if(mounted&&mounted!==selected)throw Error('تنظیمات تورها تغییر کرده است؛ برنامه را دوباره باز کنید.');
      if(!mounted){const template=document.getElementById(selected==='v2'?'unified-tours-template':'legacy-tours-template');document.querySelector('main').insertBefore(template.content.cloneNode(true),document.querySelector('main > footer'));mounted=selected;}
      shell?.mark('assets-start');
      if (selected === 'v2') {
        shell?.mark('tours-meta-start');
        const meta=fetch('/api/tours/v2/meta',{credentials:'same-origin',signal:shell?.state.signal}).then(async response=>{const data=await response.json();if(!response.ok){const error=Error(data.message||'بارگذاری اطلاعات تورها انجام نشد.');error.status=response.status;error.code=data.code;throw error;}return data;});
        meta.catch(error=>{if(active())shell?.fail(error.code==='projection_rebuild_needed'?'در حال به‌روزرسانی نتایج؛ دوباره تلاش کنید.':error.message,id);});
        const countries=fetch('/assets/unified-tours-place-countries.json',{signal:shell?.state.signal}).then(r=>r.ok?r.json():{}).catch(()=>({}));window.UnifiedToursBootstrap={meta,countries};
        if(!await load(['/assets/unified-tours-core.js','/assets/unified-tours-adapter.js','/assets/unified-tours.js'],'/assets/unified-tours.css',active))return;
      } else if(!await load(['/assets/tours.js'],null,active))return;
      if(!active())return;shell?.mark('assets-end');
      document.dispatchEvent(new CustomEvent('miniapp-ready', {detail:{...ready,gateReady:true}}));
    } catch (error) {
      if(active())shell?.fail(error.message,id);
    }
  });
})();
