// Execute the actual bulk engine through upload, readiness, errors and submission.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const elements=new Map(),intervals=new Map(),requests=[],feedback=[];let timer=0,checks=0;
function check(value,label){assert.ok(value,label);checks++;console.log('PASS '+label);}
function node(){const classes=new Set();return {value:'',textContent:'',innerHTML:'',style:{},children:[],offsetWidth:10,
  classList:{add(...v){v.forEach(x=>classes.add(x));},remove(...v){v.forEach(x=>classes.delete(x));},toggle(x,on){on?classes.add(x):classes.delete(x);},contains:x=>classes.has(x)},
  querySelector:()=>node(),querySelectorAll:()=>[],setAttribute(){},getAttribute(){return null;},addEventListener(){},remove(){}};}
const document={body:node(),getElementById(id){if(!elements.has(id))elements.set(id,node());return elements.get(id);},querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){}};
const context={document,console,FormData,File,URL,CustomEvent:class{},Promise,
  setTimeout:fn=>{fn();return 1;},clearTimeout(){},setInterval(fn,ms){intervals.set(++timer,{fn,ms});return timer;},clearInterval:id=>intervals.delete(id),requestAnimationFrame:fn=>fn(),
  fetch(url,options){return new Promise(resolve=>requests.push({url,options,resolve}));},
  dispatchEvent(){},confirm:()=>true,
  NGIS_MODAL:{adopt:()=>({release(){}})},
  NGIS_UPLOAD:{ignore:body=>body,begin(options){const task={options,state:'uploading',progress(percent){task.percent=percent;},success(){task.state='success';},error(){task.state='error';},close(){task.state='closed';},setCancel(fn){task.cancel=fn;}};feedback.push(task);return task;}}
};context.window=context;
// Expose private state in the test VM only; production has no testing globals.
let source=fs.readFileSync('assets/js/bulk-reports-wizard.js','utf8');
source=source.replace('  window.BWstartProcessing =','  window.__testState = S;\n  window.BWstartProcessing =');
vm.runInNewContext(source,context);
const S=context.__testState;
const drain=()=>new Promise(resolve=>setImmediate(resolve));
const reply=async(data,status=200)=>{const request=requests.shift();assert.ok(request,'Expected request');request.resolve({ok:status<300,json:async()=>data});await drain();return request;};
async function tick(){const poll=[...intervals.values()].find(t=>t.ms===500);assert.ok(poll,'Expected poll interval');poll.fn();await drain();}
async function main(){
  S.mode='files';S.files=[new File(['pdf'],'Teacher Report.pdf')];
  context.BWstartProcessing();context.BWstartProcessing();
  check(requests.length===1&&feedback[0].state==='uploading','Repeated start creates one upload and one shared feedback owner');
  const upload=await reply({success:true,batchId:'batch-test'});
  check(upload.options.body.getAll('files').length===1,'Original selected files remain in the multipart request');
  check(feedback[0].state==='uploading','Accepted batch waits for backend readiness');
  await tick();await reply({success:true,status:'matching',percent:70});
  check(feedback[0].state==='uploading'&&feedback[0].percent===70,'Matching waits in shared feedback with measured backend progress');
  await tick();await reply({success:true,status:'ready',items:[],students:[]});
  check(S.step===3&&feedback[0].state==='success','Ready response opens manual Review and confirms upload');
  S.items=[{itemId:'item-a',studentId:'internal-a',included:true,status:'Matched'}];
  context.BWsubmit();const submitted=await reply({success:true,submissionId:'submission-a',status:'completed',savedCount:1,results:[]});
  check(submitted.url.endsWith('/submit')&&!S.submitting,'Final submission preserves the real review workflow');
  S.failedItems=['item-a'];context.BWretryFailed();await reply({success:true,submissionId:'retry-a'});
  await tick();await reply({success:true,submissionId:'retry-a',status:'completed',savedCount:1,results:[]});
  check(!S.submitting,'Retry preserves the existing submission workflow');
  S.step=1;context.BWstartProcessing();await reply({success:true,batchId:'batch-error'});
  for(let i=0;i<3;i++){await tick();await reply({success:false},503);}
  check(feedback.at(-1).state==='error'&&intervals.size===0,'Repeated status failures stop polling and expose recoverable Error');
  feedback.at(-1).options.onReturn();check(S.step===1&&S.files.length===1,'Error recovery preserves the selected files');
  context.BWstartProcessing();await reply({success:true,batchId:'batch-cancel'});
  await tick();context.BWcancel();context.BWcancel();
  check(requests.length===2,'Repeated cancellation sends one cancel while status is in flight');
  await reply({success:true,status:'ready',items:[],students:[]});
  check(S.step===2,'Late readiness cannot open Review during cancellation');
  const cancelled=await reply({success:true});
  check(cancelled.url.endsWith('/cancel')&&S.step===1&&feedback.at(-1).state==='closed','Confirmed backend cancellation closes feedback and preserves upload selection');
  context.BWstartProcessing();await reply({success:true,batchId:'batch-cancel-error'});
  context.BWcancel();await reply({success:false},503);
  check(feedback.at(-1).state==='error'&&S.batchId==='batch-cancel-error','Unconfirmed cancellation shows Error without claiming cleanup');
  console.log(`${checks} bulk upload integration checks passed.`);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
