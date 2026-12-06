// Real component lifecycle and CSS ownership checks. These do not render CSS.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const css=fs.readFileSync('assets/css/bottom-nav.css','utf8');
const layout=fs.readFileSync('assets/js/layout.js','utf8');
const source=fs.readFileSync('assets/js/chip-nav.js','utf8');
let checks=0;
function check(ok,label){assert.ok(ok,label);checks++;console.log('PASS '+label);}
function block(selector){const start=css.indexOf(selector+' {');assert.ok(start>=0,selector);return css.slice(start,css.indexOf('}',start));}
const dock=block('#ngisChipDock.ngis-chip-dock'),track=block('#ngisChipDock > .ngis-chip-dock-track'),item=block('#ngisChipDock .ngis-chip-item');
check(['height: 64px !important','min-height: 64px !important','max-height: 64px !important','padding: 0 !important','aspect-ratio: auto !important'].every(v=>dock.includes(v)), 'Dock owns bounded 64px geometry independent of stale measurements');
check(track.includes('flex-flow: row nowrap !important')&&track.includes('padding: 8px !important'), 'Track owns one horizontal row and 8px internal padding');
check(['height: 48px !important','min-height: 48px !important','max-height: 48px !important'].every(v=>item.includes(v)), 'Every item retains 48px height across active states');
check(block('#ngisChipDock .ngis-chip-icon svg').includes('width: 24px !important'), 'Small phones retain 24px icons');
check(block('#ngisChipDock .ngis-chip-item:focus-visible').includes('outline: 2px solid'), 'Component isolation preserves visible keyboard focus');
check(css.includes('[data-theme="dark"] #ngisChipDock > .ngis-chip-dock-track'), 'Component specificity preserves the existing dark surface variant');
check(!layout.includes('root.style.setProperty("--ngis-dock-height", h + "px")')&&!layout.includes('new ResizeObserver(publish)'), 'Layout never feeds measured geometry back into dock dimensions');
check(layout.includes("'--ngis-dock-height', '--ngis-dock-clearance', '--ngis-fab-bottom'"), 'Old inline measurement tokens are removed');
check(dock.includes('width: calc(100% - 32px)')&&dock.includes('margin: 0 !important'), 'Capsule keeps symmetric 16px margins without the old 8px-phone override');
check(dock.includes('margin-inline: auto !important')&&!dock.includes('translateX(-50%)'), 'Structural centering survives global reduced-motion transform resets');
check(css.includes('body.ngis-modal-open,')&&css.includes('body.ngis-kb-open,')&&css.includes('body:not(:has(#ngisChipDock))'), 'Hidden modal/keyboard/missing dock releases body clearance');
check(css.includes('var(--ngis-sa-bottom, env(safe-area-inset-bottom, 0px))'), 'Shared safe area participates once in the dock offset and clearance');
const mobile=fs.readFileSync('assets/css/mobile-shell.css','utf8');
check(!mobile.includes('body:has(.modal-backdrop:not([hidden]))')&&!mobile.includes('body:has(.drawer-backdrop:not([hidden]))'), 'A retained CSS-hidden backdrop cannot keep the dock hidden after close');
check(!css.includes('body:has(.modal.show)')&&css.includes('body.modal-open .ngis-chip-dock'), 'Retained modal classes cannot suppress the dock after the shared modal owner closes');
check(mobile.includes('html body #ngisGlobalNavbar.ngis-navbar,')&&mobile.includes('html body .ngis-sticky-active,'), 'Actual global navbar and legacy sticky header are inside the mobile blur ban');
function element(attrs={}){
 const e={attrs,children:[],dataset:{},events:{},isConnected:true,style:{},sheet:null};
 const classes=new Set((attrs.class||'').split(' ').filter(Boolean));
 e.classList={contains:x=>classes.has(x),add:x=>classes.add(x),remove:x=>classes.delete(x),toggle(x,on){on?classes.add(x):classes.delete(x);}};
 e.setAttribute=(k,v)=>e.attrs[k]=v;e.getAttribute=k=>e.attrs[k]??null;e.removeAttribute=k=>delete e.attrs[k];
 e.appendChild=c=>{e.children.push(c);return c;};e.remove=()=>e.isConnected=false;
 e.addEventListener=(n,fn)=>e.events[n]=fn;e.focus=()=>e.focused=true;
 e.querySelectorAll=()=>[];e.querySelector=()=>null;
 Object.defineProperty(e,'innerHTML',{set(html){
   const nav=element({id:'ngisChipDock','data-role':(html.match(/data-role="([^"]+)/)||[])[1]});
   nav.items=[...html.matchAll(/<a ([\s\S]*?)<\/a>/g)].map(m=>{
     const a=Object.fromEntries([...m[1].matchAll(/([\w-]+)="([^"]*)"/g)].map(x=>[x[1],x[2]]));
     const link=element(a),label=element();link.querySelector=()=>label;return link;
   });nav.querySelectorAll=()=>nav.items;e.firstElementChild=nav;
 }});
 return e;
}
for(const role of ['student','teacher','principal','admin','superadmin','staff']){
 const events={},windowEvents={},body=element({'data-role':role}),head=element(),stylesheet=element();let mounted=null,scrolled=false;
 body.appendChild=e=>{mounted=e;return e;};
 const document={body,head,readyState:'loading',createElement:()=>element(),
   querySelector:s=>s.includes('bottom-nav.css')?stylesheet:null,querySelectorAll:()=>[],getElementById:id=>id==='ngisChipDock'?mounted:null,
   addEventListener:(n,fn)=>events[n]=fn};
 const window={innerHeight:844,location:{pathname:'/pages/'+(role==='superadmin'?'admin':role)+'/index.html',protocol:'http:'},
   addEventListener:(n,fn)=>windowEvents[n]=fn,scrollTo:()=>scrolled=true};
 const context={window,document,localStorage:{getItem:()=>null},console};vm.runInNewContext(source,context);
 events.DOMContentLoaded();check(!mounted,role+': delayed stylesheet cannot mount oversized unstyled navigation');
 stylesheet.sheet={};stylesheet.events.load();check(mounted&&mounted.items.length>=4,role+': stylesheet completion mounts the real compact component');
 const target=mounted.items[1];target.events.click({preventDefault(){}});
 check(mounted.items.filter(e=>e.classList.contains('is-active')).length===1&&target.attrs['aria-current']==='page',role+': active switch updates one accessible destination');
 target.events.click({preventDefault(){}});check(scrolled,role+': tapping the active item retains scroll-to-top behavior');
 target.events.keydown({key:'ArrowRight',preventDefault(){}});check(mounted.items[2].focused,role+': keyboard navigation stays available');
 for(const entry of mounted.items){
   entry.events.click({preventDefault(){}});
   check(entry.classList.contains('is-active')&&mounted.items.filter(e=>e.classList.contains('is-active')).length===1,role+': '+entry.attrs['data-id']+' selects exactly one destination');
 }
 window.innerHeight=390;windowEvents.resize();check(mounted.classList.contains('is-hidden'),role+': short landscape hides dock without resizing it');
 window.innerHeight=844;windowEvents.resize();check(!mounted.classList.contains('is-hidden'),role+': portrait restores the dock');
}
console.log(`${checks} navigation lifecycle/source checks passed; browser geometry is a separate gate.`);
