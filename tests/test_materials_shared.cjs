// Shared lifecycle/cache regressions, runnable without a browser or live user data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
let checks = 0;
function check(value, label) { assert.ok(value, label); checks++; console.log('PASS ' + label); }
function element() {
  const classes = new Set();
  return {hidden:true, isConnected:true, style:{}, appendChild(e){e.parentNode=this;},removeChild(e){e.parentNode=null;},classList:{add(...c){c.forEach(x=>classes.add(x));}, remove(...c){c.forEach(x=>classes.delete(x));}, contains:c=>classes.has(c)}, querySelectorAll:()=>[], querySelector:()=>null, offsetWidth:100};
}
async function main() {
  const body = element(), html = element(), box = element(), exits = [], handlers = {};
  const document = {body, documentElement:html, createElement:element, activeElement:{focus(){}}, readyState:'loading', addEventListener(name, cb){handlers[name]=cb;}};
  let locks = 0, unlocks = 0;
  const window = {scrollY:120, innerWidth:390, addEventListener(){}, scrollTo(){}, matchMedia:()=>({matches:false}), getComputedStyle:e=>({display:e.hidden?'none':'flex'}),
    NGIS_MODAL_LOCK:{lock(){locks++;},unlock(){unlocks++;}}, NGIS_MOTION:{modalEnter(a,b,done){done();},modalExit(a,b,done){exits.push(done);}}};
  const context = {window, document, requestAnimationFrame:cb=>cb(), setTimeout, console};
  vm.runInNewContext(fs.readFileSync(path.join(root,'assets/js/modal-system.js'),'utf8'), context);
  const modal = window.NGIS_MODAL;
  modal.reconcile(); check(unlocks === 0, 'Resume with no modal does not release another component lock');
  const overlay = element(); overlay.parentNode = body; overlay.querySelector = ()=>box;
  modal.open(overlay, {box, persist:true}); modal.open(overlay, {box, persist:true});
  check(locks === 1 && modal.isOpen(), 'Repeated open does not duplicate modal ownership');
  modal.close(overlay,true);
  check(modal.isOpen() && unlocks === 0 && !overlay.hidden, 'Exit keeps ownership and scroll lock until animation ends');
  modal.close(overlay,true); check(exits.length === 1, 'Repeated close starts only one exit');
  exits.shift()(); check(!modal.isOpen() && overlay.hidden && unlocks === 1, 'Close hides persistent overlay and releases its lock');
  modal.open(overlay,{box,persist:true,canClose:()=>false}); modal.close(overlay,true);
  check(modal.isOpen() && exits.length === 0, 'Busy submission cannot be dismissed');
  modal.reconcile(); check(modal.isOpen(), 'Resume preserves a visible dialog');
  overlay.hidden = true; modal.reconcile(); check(!modal.isOpen(), 'Resume releases a hidden stale dialog');
  const first = element(), second = element(); first.parentNode = second.parentNode = body;
  modal.open(first,{box,persist:true}); modal.open(second,{box,persist:true});
  const unlockBefore = unlocks; modal.close(second,true); exits.shift()();
  check(modal.isOpen() && unlocks === unlockBefore, 'Closing nested dialog leaves parent locked');
  modal.close(first,true); exits.shift()(); check(!modal.isOpen(), 'Closing final parent releases modal stack');
  vm.runInNewContext(fs.readFileSync(path.join(root,'assets/js/modal-system.js'),'utf8'), context);
  check(window.NGIS_MODAL === modal, 'Duplicate script load preserves shared modal instance');

  const swHandlers = {}, deleted = [], writes = [], fetches = [];
  const cache = {addAll:async()=>{}, put:async(req,res)=>writes.push(req.url), match:async()=>undefined};
  const sw = {self:{location:{origin:'https://ngis.test'},clients:{claim:async()=>{}},skipWaiting:async()=>{},addEventListener(n,cb){swHandlers[n]=cb;}},
    caches:{open:async()=>cache,keys:async()=>['other-app-cache','ngis-static-v2.0.0','ngis-static-v2.1.0','ngis-static-v2.2.0','ngis-static-v2.2.1','ngis-static-v2.3.1','ngis-static-v2.3.2','ngis-static-v2.3.3','ngis-static-v2.3.4','ngis-static-v2.3.5','ngis-static-v2.3.6','ngis-static-v2.3.7'],delete:async key=>deleted.push(key)},
    URL,Response,fetch:async(req, options)=>{fetches.push(options);return new Response('fresh',{status:200});}};
  vm.runInNewContext(fs.readFileSync(path.join(root,'service-worker.js'),'utf8'), sw);
  let pending;
  swHandlers.activate({waitUntil:p=>pending=p}); await pending;
  check(JSON.stringify(deleted) === '["ngis-static-v2.0.0","ngis-static-v2.1.0","ngis-static-v2.2.0","ngis-static-v2.2.1","ngis-static-v2.3.1","ngis-static-v2.3.2","ngis-static-v2.3.3","ngis-static-v2.3.4","ngis-static-v2.3.5","ngis-static-v2.3.6"]', 'Cache activation deletes only old NGIS shell caches');
  async function dispatch(url, navigation=false) {
    let result;
    swHandlers.fetch({request:{url:'https://ngis.test'+url,method:'GET',mode:navigation?'navigate':'cors',headers:{get:()=>navigation?'text/html':''}},respondWith:p=>{result=p;}});
    return result ? await result : null;
  }
  check(await dispatch('/api/lessons') === null && await dispatch('/assets/uploads/private.pdf') === null, 'Private API and uploaded files bypass service worker caches');
  await dispatch('/pages/teacher/teacher-lessons.html',true);
  check(writes.length === 0 && fetches[0].cache === 'no-cache', 'Navigation is fresh and never cached across accounts');
  await dispatch('/assets/js/layout.js');
  check(writes.length === 1 && fetches[1].cache === 'no-cache', 'Shell script is revalidated before versioned caching');
  sw.fetch = async()=>{throw new Error('offline');};
  const offline = await dispatch('/pages/teacher/teacher-lessons.html',true);
  check(offline.status === 503 && (await offline.text()).includes('Connection unavailable'), 'Offline navigation gives an honest reconnect screen');
  console.log(`${checks} shared regression checks passed.`);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
