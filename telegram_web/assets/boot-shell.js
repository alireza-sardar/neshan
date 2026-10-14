'use strict';
(function(root){
  function createBootState({schedule=setTimeout,cancel=clearTimeout,changed=()=>{},mark=()=>{}}={}){
    let value={id:0,status:'pending',stage:'connect',map:'pending',tours:'pending',slow:false,message:''},controller=null,timers=[];
    const clear=()=>{timers.forEach(cancel);timers=[];};
    const current=id=>id===value.id&&value.status==='pending';
    const publish=()=>changed({...value});
    const fail=(message,id=value.id)=>{if(!current(id))return;clear();value.status='error';value.message=message;controller.abort();mark('error');publish();};
    return {
      get state(){return {...value,signal:controller?.signal};},current,
      begin(elapsed=0){clear();controller?.abort();controller=new AbortController();value={id:value.id+1,status:'pending',stage:'connect',map:'pending',tours:'pending',slow:false,message:''};mark('boot-start');publish();const id=value.id;timers=[schedule(()=>{if(current(id)){value.slow=true;publish();}},Math.max(0,12000-elapsed)),schedule(()=>fail('آماده‌سازی بیشتر از انتظار طول کشید. اتصال را بررسی کنید و دوباره تلاش کنید.',id),Math.max(0,30000-elapsed))];return this.state;},
      stage(stage,id=value.id){if(!current(id))return;value.stage=stage;mark(stage);publish();},
      mapReady(id=value.id){if(!current(id))return;value.map='ready';publish();},
      toursReady(id=value.id){if(!current(id))return;value.tours='ready';value.status='ready';clear();mark('tab-usable');publish();},
      unavailable(message,id=value.id){if(!current(id))return;value.tours='unavailable';value.status='ready';value.message=message;clear();publish();},
      fail
    };
  }
  const tabHash=(hash,tab,remembered='#tours')=>tab==='tours'?(hash.startsWith('#tours')?hash:remembered):'#map';
  createBootState.tabHash=tabHash;
  if(typeof module!=='undefined'&&module.exports)module.exports=createBootState;
  if(typeof document==='undefined')return;
  const $=id=>document.getElementById(id),mark=name=>performance.mark('miniapp:'+name);
  let selected=location.hash.startsWith('#tours')?'tours':'map',toursHash=location.hash.startsWith('#tours')?location.hash:'#tours',retryHandler=null;
  function select(tab){if(location.hash.startsWith('#tours'))toursHash=location.hash;selected=tab;const tours=tab==='tours';$('map-view').hidden=tours;$('boot-tours-view').hidden=!tours;const view=$('tours-view');if(view)view.hidden=true;for(const [id,on] of [['tours-tab',tours],['map-tab',!tours]]){$(id).setAttribute('aria-selected',String(on));$(id).tabIndex=on?0:-1;}document.querySelector('.brand .source').hidden=tours;if(!/tgWebApp/.test(location.hash))history.replaceState(null,'',location.pathname+location.search+tabHash(location.hash,tab,toursHash));}
  function render(state){
    document.body.dataset.bootStatus=state.status;document.body.dataset.bootMap=state.map;document.body.dataset.bootTours=state.tours;
    const busy=state.status==='pending';$('tours-tab').disabled=false;$('tours-tab').setAttribute('aria-busy',String(busy));$('tours-tab').setAttribute('aria-disabled',String(state.tours!=='ready'));$('tours-tab').setAttribute('aria-controls',state.tours==='ready'?'tours-view':'boot-tours-view');
    $('boot-stage').textContent=state.status==='error'?'آماده‌سازی انجام نشد':({connect:'اتصال…',login:'ورود…',tours:'بارگذاری تورها…'}[state.stage]||'اتصال…');
    $('boot-slow').hidden=!busy||!state.slow;$('boot-error').textContent=state.message;$('boot-error').hidden=!state.message;$('boot-retry').hidden=state.status!=='error';$('boot-status').hidden=state.status==='ready';
    $('boot-tours-note').textContent=state.tours==='unavailable'?state.message:state.status==='error'?'آماده‌سازی تورها متوقف شد.':'در حال آماده‌سازی تورها…';$('boot-map-note').textContent=state.status==='error'?'بارگذاری متوقف شد.':'در حال بارگذاری…';
    if(state.tours==='ready'){$('boot-tours-view').hidden=true;const tours=selected==='tours';if($('tours-view'))$('tours-view').hidden=!tours;$('map-view').hidden=tours;}
    else select(selected);
  }
  const state=createBootState({changed:render,mark});
  root.MiniAppBoot={get state(){return state.state;},get toursHash(){return toursHash;},current:id=>state.current(id),mark,stage:(name,id)=>state.stage(name,id),mapReady:id=>state.mapReady(id),toursReady:id=>state.toursReady(id),unavailable:(message,id)=>state.unavailable(message,id),fail:(message,id)=>state.fail(message,id),registerRetry(handler){retryHandler=handler;},theme(){const tg=root.Telegram?.WebApp;document.documentElement.dataset.uiTheme=['light','dark'].includes(tg?.colorScheme)?tg.colorScheme:matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';}};
  root.MiniAppBoot.theme();
  matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change',()=>root.MiniAppBoot.theme());
  for(const tab of ['map','tours'])$(tab+'-tab').addEventListener('click',event=>{if(state.state.tours==='ready')return;event.preventDefault();event.stopImmediatePropagation();select(tab);},true);
  document.querySelector('.app-tabs').addEventListener('keydown',event=>{if(state.state.tours==='ready'||!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();event.stopImmediatePropagation();const tab=event.key==='Home'||event.key==='ArrowRight'?'map':'tours';select(tab);$(tab+'-tab').focus();},true);
  window.addEventListener('hashchange',()=>{if(state.state.tours!=='ready')select(location.hash.startsWith('#tours')?'tours':'map');});
  $('boot-retry').addEventListener('click',()=>{if(!retryHandler){location.reload();return;}selected=$('tours-tab').getAttribute('aria-selected')==='true'?'tours':'map';state.begin();retryHandler();});
  state.begin(performance.now());
})(typeof window!=='undefined'?window:globalThis);
