// Deterministic frontend-only scenarios. No browser, API or persistent data writes.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
let checks=0,clock=0,serial=0,locks=0,releases=0,requests=0;
const raf=new Map(),timers=new Map(),events={};
function check(value,label){assert.ok(value,label);checks++;console.log('PASS '+label);}
function node(tag='div'){
  const classes=new Set(),selectors=new Map();
  const n={tagName:tag.toUpperCase(),children:[],dataset:{},attrs:{},style:{setProperty(k,v){this[k]=v;}},isConnected:true,
    classList:{add(...v){v.forEach(x=>classes.add(x));},toggle(x,on){on?classes.add(x):classes.delete(x);},contains:x=>classes.has(x)},
    setAttribute(k,v){this.attrs[k]=v;},removeAttribute(k){delete this.attrs[k];},getAttribute(k){return this.attrs[k]??null;},
    appendChild(child){this.children.push(child);child.parentNode=this;return child;},replaceChildren(){this.children=[];},
    addEventListener(name,fn){this[name]=fn;},remove(){this.isConnected=false;if(this.parentNode)this.parentNode.children=this.parentNode.children.filter(x=>x!==this);},
    focus(){document.activeElement=this;},getBoundingClientRect:()=>({width:400,height:400}),
    querySelector(selector){if(!selectors.has(selector)){const child=node();if(selector==='.uf-design-bar')child.firstElementChild=node();selectors.set(selector,child);}return selectors.get(selector);},
    querySelectorAll(selector){return selector==='button'?this.querySelector('.uf-design-actions').children:[];}};
  return n;
}
const document={body:node(),activeElement:node('button'),createElement:node,addEventListener(name,fn){events[name]=fn;}};
const window={matchMedia:()=>({matches:false}),performance:{now:()=>clock},
  requestAnimationFrame(fn){raf.set(++serial,fn);return serial;},cancelAnimationFrame:id=>raf.delete(id),
  setTimeout(fn,delay){timers.set(++serial,{fn,delay});return serial;},clearTimeout:id=>timers.delete(id),
  NGIS_MODAL:{adopt(){locks++;return {release(){releases++;}};}},fetch(){requests++;throw Error('Demo must not send requests');}};
const source=fs.readFileSync('assets/js/upload-feedback-design.js','utf8');
vm.runInNewContext(source,{window,document,console,Map,Object,Math,Promise,String});
const design=window.NGIS_UPLOAD_DESIGN;
const drain=()=>new Promise(resolve=>setImmediate(resolve));
const popup=()=>document.body.children.find(n=>n.className==='uf-design-overlay');
const card=()=>popup().children[0];
async function frame(ms){clock=ms;const callbacks=[...raf.values()];raf.clear();callbacks.forEach(fn=>fn(ms));await drain();}
async function dismissSuccess(){const hold=[...timers.values()][0];assert.ok(hold);timers.clear();hold.fn();await drain();}
async function main(){
  check(Object.keys(design.scenarios).length===7,'Seven required demonstration scenarios are available');
  check(design.timing.normal===6000&&design.timing.slow===11000,'Standard and slow demos provide six and eleven seconds');
  check(design.timing.successHold===1800&&design.timing.check===600,'Success hold and checkmark timing match the review brief');
  let handle=design.demo('success');check(card().dataset.state==='uploading','Successful demo begins in Uploading');
  await frame(3000);const mid=+card().querySelector('.uf-design-bar').getAttribute('aria-valuenow');
  check(mid>0&&mid<100,'Progress advances smoothly before completion');await frame(5999);
  check(card().dataset.state==='uploading','Demo does not finish before six seconds');await frame(6000);
  check(card().dataset.state==='success','Successful demo transitions to Success');
  check(card().querySelector('.uf-design-ring').getAttribute('hidden')==='','Loading ring is completely removed in the result state');
  check([...timers.values()][0].delay===1800,'Success remains visible for the requested review interval');
  await dismissSuccess();check(!popup()&&locks===releases,'Success auto-closes and releases its modal owner');
  handle=design.demo('error');await frame(12000);
  check(card().dataset.state==='error'&&timers.size===0,'Error remains visible until the user chooses an action');
  const actions=card().querySelector('.uf-design-actions').children;
  check(actions.map(n=>n.textContent).join('|')==='Cancel Upload|Try Again','Error offers cancellation and an explicit retry');
  actions[1].click();await drain();check(card().dataset.state==='uploading','Retry smoothly restores Uploading');
  await frame(18000);check(card().dataset.state==='success','Retried demonstration can complete successfully');await dismissSuccess();
  handle=design.demo('multiple');await frame(21000);
  check(card().querySelector('.uf-design-file').textContent.includes('of 12 files'),'Multiple-file demo uses the same progress card with actual demo counts');
  await frame(24000);check(card().querySelector('h2').textContent==='12 files uploaded','Multiple-file success uses the correct result');await dismissSuccess();
  handle=design.demo('partial');await frame(30000);
  check(card().dataset.state==='error'&&card().querySelector('.uf-design-message').textContent.startsWith('2 files'),'Partial failure identifies the files needing attention');
  await handle.close();
  handle=design.demo('unknown');await frame(33000);
  check(card().querySelector('.uf-design-bar').getAttribute('aria-valuenow')===null&&card().querySelector('.uf-design-percent').textContent==='','Unknown progress has no fabricated percentage');
  await frame(36000);await dismissSuccess();
  handle=design.demo('slow');await frame(42000);check(card().dataset.state==='uploading','Slow demonstration stays open beyond the normal duration');
  await frame(47000);check(card().dataset.state==='success','Slow demonstration completes after eleven seconds');await dismissSuccess();
  handle=design.demo('retry',{longFilename:true});
  check(card().querySelector('.uf-design-file').textContent.length>70,'Long filenames are retained without truncation');
  await frame(53000);check(card().dataset.state==='error','Recovery-specific scenario begins with the expected failure');
  await handle.close();check(raf.size===0&&timers.size===0,'Cancellation removes all scheduled work');
  handle=design.demo('success');const before=popup();design.demo('unknown');
  check(!before.isConnected&&document.body.children.length===1,'Starting another preview replaces the previous popup');
  events['ngis:page-destroy']();check(!popup()&&locks===releases&&raf.size===0,'Teardown removes overlays, timers and modal ownership');
  check(requests===0&&!/\bfetch\s*\(|XMLHttpRequest|new FormData|new File\b|localStorage|sessionStorage/.test(source),'Candidate has no network, real-file or persistent-storage operations');
  for(const file of ['assets/js/layout.js','assets/js/ngis-router.js'])check(!fs.readFileSync(file,'utf8').includes('upload-feedback-design'),'Candidate is not activated by '+file);
  console.log(`${checks} upload design demonstration checks passed.`);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
