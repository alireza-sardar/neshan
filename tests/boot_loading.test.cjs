'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'..'),createState=require(path.join(root,'telegram_web/assets/boot-shell.js'));
const gate=require(path.join(root,'telegram_web/assets/tours-gate.js'));
const deferred=()=>{let resolve,reject;const promise=new Promise((yes,no)=>{resolve=yes;reject=no;});return {promise,resolve,reject};};
const flush=async()=>{for(let i=0;i<8;i++)await Promise.resolve();};

function clock(){let now=0,id=0;const timers=new Map();return {schedule(fn,delay){timers.set(++id,{fn,at:now+delay});return id;},cancel(id){timers.delete(id);},tick(ms){now+=ms;for(const [id,t] of [...timers])if(t.at<=now){timers.delete(id);t.fn();}}};}

// Execute the actual pre-SDK shell, including select() on first render, not a copy of its guard.
function shell(hash,source=fs.readFileSync(path.join(root,'telegram_web/assets/boot-shell.js'),'utf8')){
  const time=clock(),nodes=new Map(),writes=[],events=new Map();
  const node=id=>{if(!nodes.has(id))nodes.set(id,{hidden:false,attrs:{},handlers:new Map(),setAttribute(k,v){this.attrs[k]=v;},getAttribute(k){return this.attrs[k];},addEventListener(k,f){this.handlers.set(k,f);},focus(){}});return nodes.get(id);};
  const location={hash,pathname:'/miniapp',search:'?keep=1'};
  const window={addEventListener(k,f){events.set(k,f);}};
  const env={window,document:{body:{dataset:{}},documentElement:{dataset:{}},getElementById:node,querySelector:node},location,
    history:{replaceState(_state,_title,url){writes.push(url);location.hash=url.includes('#')?url.slice(url.indexOf('#')):'';}},
    performance:{now:()=>0,mark(){}},matchMedia:()=>({matches:false,addEventListener(){}}),
    setTimeout:time.schedule,clearTimeout:time.cancel,AbortController};
  vm.runInNewContext(source,env);
  return {node,time,writes,location,events,boot:window.MiniAppBoot,
    tap(tab){node(tab+'-tab').handlers.get('click')({preventDefault(){},stopImmediatePropagation(){}});}};
}

function assertLaunchPreserved(hash,source){
  const ui=shell(hash,source),retained=()=>{assert.equal(ui.location.hash,hash);assert.deepEqual(ui.writes,[]);};
  retained(); // Initial select('map') is the incident trigger.
  assert.equal(ui.boot.toursHash,'#tours'); // Launch data never becomes shareable Tours state.
  ui.tap('tours');assert.equal(ui.node('boot-tours-view').hidden,false);retained();
  ui.tap('map');assert.equal(ui.node('map-view').hidden,false);retained();
  ui.node('.app-tabs').handlers.get('keydown')({key:'ArrowLeft',preventDefault(){},stopImmediatePropagation(){}});retained();
  ui.events.get('hashchange')();retained();
  ui.boot.stage('login');ui.boot.mapReady();ui.boot.stage('tours');retained();
  ui.time.tick(12000);assert.equal(ui.boot.state.slow,true);retained();
  ui.time.tick(18000);assert.equal(ui.boot.state.status,'error');retained();
  let retried=0;ui.boot.registerRetry(()=>retried++);ui.node('boot-retry').handlers.get('click')();
  assert.equal(retried,1);assert.equal(ui.boot.state.id,2);retained();
  ui.boot.toursReady();retained();
}

async function main(){
  for(const hash of [
    '#tgWebAppData=user%3Dsynthetic%26hash%3Dnot-a-live-signature&tgWebAppVersion=8.0&tgWebAppPlatform=web',
    '#tgWebAppVersion=8.0&tgWebAppData=auth_date%3D0%26user%3Dsynthetic',
    '#tgWebAppThemeParams=%7B%7D&tgWebAppPlatform=web'
  ])assertLaunchPreserved(hash);
  const actualShell=fs.readFileSync(path.join(root,'telegram_web/assets/boot-shell.js'),'utf8');
  const beforeHotfix=actualShell.replace('if(!/tgWebApp/.test(location.hash))history.replaceState','history.replaceState');
  assert.notEqual(beforeHotfix,actualShell);
  assert.throws(()=>assertLaunchPreserved('#tgWebAppData=synthetic',beforeHotfix),assert.AssertionError);
  const normalShell=shell('#map');normalShell.tap('tours');assert.equal(normalShell.location.hash,'#tours');normalShell.tap('map');assert.equal(normalShell.location.hash,'#map');
  const sharedShell=shell('#tours?state=shared-filter');sharedShell.tap('map');sharedShell.tap('tours');assert.equal(sharedShell.location.hash,'#tours?state=shared-filter');
  assert.equal(createState.tabHash('#tours?state=shared-filter','tours'),'#tours?state=shared-filter');
  assert.equal(createState.tabHash('#map','tours'),'#tours');
  assert.equal(createState.tabHash('#map','tours','#tours?state=shared-filter'),'#tours?state=shared-filter');
  const time=clock(),seen=[],state=createState({...time,changed:s=>seen.push(s)});
  const first=state.begin();assert.equal(first.status,'pending');time.tick(11999);assert.equal(state.state.slow,false);time.tick(1);assert.equal(state.state.slow,true);
  state.stage('login');state.mapReady();assert.equal(state.state.map,'ready');time.tick(18000);assert.equal(state.state.status,'error');assert.equal(first.signal.aborted,true);
  const retry=state.begin();state.toursReady(first.id);assert.equal(state.state.status,'pending');assert.equal(state.state.slow,false);state.toursReady(retry.id);time.tick(30000);assert.equal(state.state.status,'ready');assert.equal(retry.signal.aborted,false);
  state.begin();state.fail('network failed');assert.equal(state.state.message,'network failed');state.begin();state.unavailable('feature disabled');assert.equal(state.state.tours,'unavailable');assert.equal(state.state.status,'ready');

  const nodes=[],doc={createElement(tag){return {tag,remove(){this.removed=true;}};},head:{append(node){nodes.push(node);}}};
  const load=gate.assetLoader(doc),pending=load(['core','adapter','controller'],'css');
  assert.deepEqual(nodes.map(n=>[n.tag,n.rel,n.href]),[['link','preload','core'],['link','preload','adapter'],['link','preload','controller'],['link','stylesheet','css']]);
  nodes[2].onload();nodes[0].onload();nodes[3].onload();await flush();assert.equal(nodes.length,4);nodes[1].onload();await flush();assert.equal(nodes[4].src,'core');assert.equal(nodes[4].async,false);
  nodes[4].onload();await flush();assert.equal(nodes[5].src,'adapter');nodes[5].onload();await flush();assert.equal(nodes[6].src,'controller');nodes[6].onload();assert.equal(await pending,true);
  await load(['core','adapter','controller'],'css');assert.equal(nodes.length,7);
  const failed=load(['bad'],null);nodes[7].onerror();await assert.rejects(failed);const again=load(['bad'],null);assert.equal(nodes.length,9);nodes[8].onload();await flush();nodes[9].onload();assert.equal(await again,true);
  const abandoned=load(['never-execute'],null,()=>false);nodes[10].onload();assert.equal(await abandoned,false);assert.equal(nodes.length,11);

  const source=fs.readFileSync(path.join(root,'telegram_web/assets/app.js'),'utf8');
  const functions=source.slice(source.indexOf('async function boot(){'),source.indexOf('window.MiniAppBoot?.registerRetry'));
  const job=deferred(),events=[],marks=[],bootState=createState({schedule:()=>0,cancel:()=>{}});bootState.begin();
  const elements=new Map(),element=id=>{if(!elements.has(id))elements.set(id,{});return elements.get(id);};
  const sandbox={window:{MiniAppBoot:{get state(){return bootState.state;},current:id=>bootState.current(id),stage:(s,id)=>bootState.stage(s,id),mapReady:id=>bootState.mapReady(id),fail:(message,id)=>bootState.fail(message,id),theme(){},mark:name=>marks.push(name)}},tg:{initData:'synthetic',ready(){},expand(){}},$ :element,meta:null,authenticated:false,csrf:'',nextAt:0,clockOffset:0,jobId:'',current:null,updateQuota(){},countdown(){},alertMessage(){},loadSavedSearches:async()=>{},refreshJob:()=>{events.push('restore-start');return job.promise;},connectStream(){events.push('stream');},CustomEvent:class {constructor(type,value){this.type=type;this.detail=value.detail;}},document:{dispatchEvent:e=>events.push(e),querySelector:()=>null},api:async path=>path==='/api/meta'?{tours_enabled:true,bot_username:'PreviewBot'}:path==='/api/me'?{csrf:'synthetic',next_at:0,server_time:Date.now()/1000,features:{tours_v2_enabled:true},last_job_id:'synthetic-job'}:{},Date};
  sandbox.restoringMaps=false;vm.createContext(sandbox);vm.runInContext(functions,sandbox);await sandbox.boot();
  assert.equal(events[0].type,'miniapp-ready');assert.equal(events[0].detail.authenticated,true);assert.equal(events[1],'restore-start');assert.ok(marks.includes('auth-ready'));assert.ok(!marks.includes('maps-restore-end'));
  assert.equal(sandbox.restoringMaps,true);job.resolve();await flush();assert.ok(marks.includes('maps-restore-end'));assert.equal(sandbox.restoringMaps,false);
  events.length=0;bootState.begin();sandbox.tg.initData='';sandbox.api=async path=>{if(path==='/api/me'){const e=Error('login needed');e.status=401;throw e;}return {tours_enabled:true};};await sandbox.boot();assert.equal(events[0].detail.authenticated,false);assert.equal(events[0].detail.toursV2Enabled,false);
  events.length=0;bootState.begin();sandbox.api=async()=>{const e=Error('server down');e.status=503;throw e;};await sandbox.boot();assert.equal(events.length,0);assert.equal(bootState.state.status,'error');
  events.length=0;bootState.begin();const oldMeta=deferred();sandbox.api=()=>oldMeta.promise;const oldBoot=sandbox.boot();bootState.begin();oldMeta.resolve({tours_enabled:true});await oldBoot;assert.equal(events.length,0);

  global.location={search:''};let fetches=0;global.fetch=async()=>{fetches++;throw Error('unexpected duplicate meta request');};global.window={UnifiedToursBootstrap:{meta:Promise.resolve({agencies:[],facets:{}})}};
  require(path.join(root,'telegram_web/assets/unified-tours-adapter.js'));assert.deepEqual(await global.window.UnifiedToursAdapter.meta(),{agencies:[],facets:{}});assert.equal(fetches,0);
  const html=fs.readFileSync(path.join(root,'telegram_web/index.html'),'utf8');
  assert.match(html,/<script src="https:\/\/telegram.org\/js\/telegram-web-app.js\?64" defer>/);
  assert.ok(html.indexOf('/assets/boot-shell.js')<html.indexOf('telegram.org/js/telegram-web-app.js'));
  assert.ok(html.indexOf('telegram.org/js/telegram-web-app.js')<html.indexOf('/assets/app.js'));
  console.log('pre-SDK launch-hash preservation (rejects pre-hotfix code), boot loading, retry, ordered parallel assets, auth-before-restore and metadata reuse checks passed');
}
main().catch(error=>{console.error(error);process.exitCode=1;});
