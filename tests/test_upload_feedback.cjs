// Exercise the real request observer without a browser or writes to school data.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
let checks = 0;
function check(value, label) { assert.ok(value, label); checks++; console.log('PASS ' + label); }
function element() {
  const e = {isConnected:true,style:{},dataset:{},attributes:{},children:[],classList:{toggle(){}},
    setAttribute(k,v){this.attributes[k]=v;},removeAttribute(k){delete this.attributes[k];},
    appendChild(child){this.children.push(child); child.parentNode=this;},replaceChildren(){this.children=[];},
    addEventListener(name,fn){this[name]=fn;},remove(){this.isConnected=false;},querySelector(){}};
  return e;
}
const roots = [], events = {}, timers = new Map(); let tid=0, released=0, adopted=0;
const document = {body:element(),addEventListener(name,fn){events[name]=fn;},createElement(){
  const root=element(), progress=element(), actions=element(); progress.firstElementChild=element();
  const selectors={'.ngis-upload-content':element(),'.ngis-upload-icon':element(),'h2':element(),'.ngis-upload-detail':element(),'.ngis-upload-progress':progress,'.ngis-upload-error':element(),'.ngis-upload-actions':actions};
  root.querySelector=s=>selectors[s]; root.firstElementChild=element(); roots.push(root); return root;
}};
let resolveRequest, rejectRequest, requests=0;
const window = {FormData,Blob,matchMedia:()=>({matches:false}),
  NGIS_MODAL:{adopt(){adopted++;return {release(){released++;}};}},
  fetch(){requests++;return new Promise((yes,no)=>{resolveRequest=yes;rejectRequest=no;});}};
class FakeXHR {
  constructor(){this.events={};this.upload={events:{},addEventListener(n,fn){this.events[n]=fn;},removeEventListener(n){delete this.events[n];}};}
  addEventListener(n,fn){this.events[n]=fn;}
  send(body){this.body=body;}
  complete(data,status=200){this.status=status;this.responseText=JSON.stringify(data);this.events.loadend();}
}
window.XMLHttpRequest=FakeXHR;
vm.runInNewContext(fs.readFileSync('assets/js/upload-feedback.js','utf8'),{window,document,console,Map,WeakSet,Number,Array,JSON,
  setTimeout(fn){const id=++tid;timers.set(id,fn);return id;},clearTimeout(id){timers.delete(id);}});
const api=window.NGIS_UPLOAD;
const file = new File(['pdf'],'Academic report.pdf',{type:'application/pdf'});
const fd = () => {const body=new FormData();body.append('file',file);return body;};
const current = () => roots.filter(r=>r.isConnected && r.dataset.state).at(-1);
const response = (data,status=200) => ({ok:status<300,status,clone:()=>({json:async()=>data})});
const flush = () => {const pending=[...timers.values()];timers.clear();pending.forEach(fn=>fn());};
async function main(){
  let body=fd(), request=window.fetch('/api/files',{method:'POST',body});
  check(current().dataset.state==='uploading','File request opens Uploading before completion');
  check(!current().querySelector('.ngis-upload-progress').attributes['aria-valuenow'],'Unknown progress never invents a percentage');
  resolveRequest(response({success:true})); const result=await request;
  check(result.status===200 && current().dataset.state==='success','Confirmed upload preserves response and displays Success');
  flush();check(!current() && adopted===released,'Success removes feedback and releases its modal owner');
  request=window.fetch('/api/files',{method:'POST',body:fd()});resolveRequest(response({success:false,error:{message:'SQL exception /private/data'}}));await request;
  check(current().dataset.state==='error','Application failure on HTTP 200 never reports Success');
  check(!current().querySelector('.ngis-upload-error').textContent.includes('SQL'),'Raw server internals stay hidden');
  const recovery=current().querySelector('.ngis-upload-actions').children[0];recovery.click();
  check(!current() && requests===2,'Return to Form never replays a mutation');
  request=window.fetch('/api/files',{body:fd()});rejectRequest(new TypeError('Network unavailable'));
  await assert.rejects(request);check(current().dataset.state==='error','Network errors retain the rejected promise and display Error');
  current().querySelector('.ngis-upload-actions').children[0].click();
  request=window.fetch('/api/files',{body:fd()});resolveRequest(response({success:true,failedFiles:1}));await request;
  check(current().dataset.state==='error','Partial failure cannot masquerade as full Success');
  current().querySelector('.ngis-upload-actions').children[0].click();
  request=window.fetch('/api/files',{body:fd()});resolveRequest(response({success:true},202));await request;
  check(current().dataset.state==='error','Accepted asynchronous work is never treated as completed');
  current().querySelector('.ngis-upload-actions').children[0].click();
  const task=api.begin({files:[file]});task.progress(50);
  check(current().querySelector('.ngis-upload-progress').attributes['aria-valuenow']==='50','Explicit progress renders a measured percentage');
  task.progress(100);check(!current().querySelector('.ngis-upload-progress').attributes['aria-valuenow'],'100 percent transfer returns to indeterminate until confirmation');
  task.close();task.success();check(!current(),'Closed tasks ignore late responses');
  const a=api.begin({files:[file]}),b=api.begin({files:[file]});
  check(roots.filter(r=>r.isConnected&&r.dataset.state).length===1,'Concurrent uploads share one popup');
  a.success();check(current().dataset.state==='uploading','One completion cannot dismiss another pending upload');b.error();
  check(current().dataset.state==='error','Concurrent failed file remains actionable');
  events['ngis:page-destroy']();check(!current()&&adopted===released,'SPA teardown removes feedback and releases ownership');
  const ignored=api.ignore(fd());request=window.fetch('/api/bulk',{body:ignored});check(!current(),'Bulk owner can suppress the automatic observer');resolveRequest(response({success:true}));await request;
  check(api.filesIn(JSON.stringify({avatarBase64:'data:image/png;base64,YQ=='})).length===1,'Encoded profile images reuse the upload observer');
  check(api.filesIn(JSON.stringify({image:'data:image/webp;base64,YQ=='}))[0].name==='Cover image','Announcement cover writes reuse shared feedback');
  check(api.filesIn(JSON.stringify({photo:'data:image/jpeg;base64,YQ=='})).length===1,'Registration photo writes reuse shared feedback');
  check(api.filesIn(JSON.stringify({image:'https://example.test/cover.png',photo:null})).length===0,'Remote image references do not pretend to upload a file');
  check(api.filesIn(new FormData()).length===0,'Ordinary form fields do not open upload feedback');
  const xhr=new window.XMLHttpRequest();xhr.send(fd());xhr.upload.events.progress({lengthComputable:true,loaded:20,total:100});
  check(current().querySelector('.ngis-upload-progress').attributes['aria-valuenow']==='20','XHR upload uses actual transport progress');
  xhr.complete({success:true});check(current().dataset.state==='success','XHR confirms the final application result');flush();
  const aborted=new window.XMLHttpRequest();aborted.send(fd());aborted.events.abort();aborted.complete({},0);
  check(!current(),'XHR abort closes feedback without false success or error');
  const rejected=new window.XMLHttpRequest();rejected.send(fd());rejected.complete({success:false,error:'unsupported file type'},400);
  check(current().dataset.state==='error'&&current().querySelector('.ngis-upload-error').textContent.includes('not supported'),'XHR validation errors provide a safe recovery message');
  events['ngis:page-destroy']();
  const animated=api.begin({files:[file]}), content=current().querySelector('.ngis-upload-content'), animations=[];
  content.getAnimations=()=>[];
  content.animate=()=>{let finish;const animation={finished:new Promise(resolve=>finish=resolve),finish:()=>finish()};animations.push(animation);return animation;};
  animated.success();check(current().dataset.state==='uploading','State replacement waits until previous content fades out');
  animations.shift().finish();await new Promise(resolve=>setImmediate(resolve));
  check(current().dataset.state==='success','Success replaces the previous state after fade-out');
  animations.shift().finish();flush();
  const interrupted=api.begin({files:[file]}), interruption=current().querySelector('.ngis-upload-content');
  let finishFade;interruption.getAnimations=()=>[];interruption.animate=()=>({finished:new Promise(resolve=>finishFade=resolve)});
  interrupted.error();interrupted.close();finishFade();await new Promise(resolve=>setImmediate(resolve));
  check(!current(),'A late animation cannot resurrect dismissed feedback');
  console.log(`${checks} upload feedback checks passed.`);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
