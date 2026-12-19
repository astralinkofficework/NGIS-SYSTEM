// Execute the actual roster controller without network calls or school-data writes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('pages/teacher/teacher-roster.html','utf8');
const source=[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m=>m[1]).find(s=>s.includes('async function fetchStudentsData('));
let checks=0;
function check(ok,label){assert.ok(ok,label);checks++;console.log('PASS '+label);}
function element(id){return {id,value:'',textContent:'',innerHTML:'',children:[],options:[],hidden:false,classList:{add(){},remove(){},toggle(){},contains(){return false;}},
 appendChild(e){this.children.push(e);this.options=this.children;},replaceChildren(){this.children=[];this.options=[];},addEventListener(){},setAttribute(){},getAttribute(){},querySelectorAll:()=>[],querySelector:()=>null};}
async function setup(response, status=200, failure=false){
 const nodes=new Map(),events={};let resolve,reject,request;
 const get=id=>{if(!nodes.has(id))nodes.set(id,element(id));return nodes.get(id);};
 get('rosterClassFilter').value='ALL';get('rosterStatusFilter').value='ALL';get('rosterSortBy').value='name_asc';
 const document={getElementById:get,createElement:()=>element(),querySelectorAll:()=>[],querySelector:()=>null,addEventListener:(n,fn)=>events[n]=fn};
 const classes={contextLabel:()=>'English - Grade 12A',label:()=>'Main class not assigned',html:()=>'Main class not assigned',escape:s=>s};
 const context={document,URLSearchParams,console,Set,Map,Number,Array,
   localStorage:{getItem:()=>null},sessionStorage:{getItem:()=>null,setItem(){}},NGISStudentClasses:classes,
   addEventListener(){},removeEventListener(){},setTimeout:(fn)=>{fn();return 0;},
   fetch(url,options){request={url,options};return new Promise((yes,no)=>{resolve=yes;reject=no;});},
   location:{search:''},NGISAuth:{getToken:()=>null}};context.window=context;
 vm.runInNewContext(source,context);const pending=events.DOMContentLoaded();
 check(get('kpiTotalStudents').textContent==='\u2014'&&get('feedbackCount').textContent==='Loading students...','Loading never presents a zero count');
 if(failure)reject(new TypeError('Disconnected'));else resolve({ok:status<300,status,json:async()=>response});
 await pending;return {context,get,request};
}
async function main(){
 for(const status of [401,403,404,409,500]){
   const r=await setup({error:{message:'private SQL path'}},status);
   check(r.get('kpiTotalStudents').textContent==='\u2014'&&r.get('feedbackCount').textContent==='Roster unavailable','HTTP '+status+' preserves unavailable statistics');
   check(r.get('rosterTableState').innerHTML.includes('Retry Loading')&&!r.get('rosterTableState').innerHTML.includes('private SQL'),'HTTP '+status+' retains a recoverable error beside the table');
   check(!r.get('rosterTableState').hidden&&r.get('rosterTableScroll').hidden,'HTTP '+status+' keeps recovery controls outside the horizontal table scroller');
 }
 for(const bad of [{success:false,data:[]},{data:{}},{data:[{name:'Missing identity'}]}]){
   const r=await setup(bad);check(r.get('feedbackCount').textContent==='Roster unavailable','Malformed/application-failed data never becomes an empty roster');
 }
 const offline=await setup(null,200,true);check(offline.get('kpiActiveStudents').textContent==='\u2014','Network failure never creates zero active students');
 const empty=await setup({data:[]});check(empty.get('kpiTotalStudents').textContent===0&&empty.get('rosterTableState').innerHTML.includes('active academic year'),'Confirmed empty response explains current academic scope');
 const scoped=await setup({data:[],meta:{academicYear:{id:'private-year-key',label:'2026-2027'}}});
 check(scoped.get('rosterTableState').innerHTML.includes('Academic year: 2026-2027')&&!scoped.get('rosterTableState').innerHTML.includes('private-year-key'),'Empty roster displays the year label without exposing the internal year key');
 check(scoped.get('rosterAcademicYearContext').textContent==='Academic year 2026-2027','Roster heading uses the same validated academic year');
 check(!html.includes('Academic Year 2024-2025'),'Roster heading does not retain an obsolete hardcoded year');
 const populated=await setup({data:[{id:'internal-test',name:'Test Student',status:'active',classAssignments:[{classId:'class-test',className:'Grade 12A',label:'English - Grade 12A'}]}]});
 check(populated.get('kpiTotalStudents').textContent===1&&populated.get('kpiAvgGpa').textContent==='\u2014','A valid Grade 12 roster is not hidden behind hardcoded Grade 10 or fake GPA');
 check(populated.get('rosterTableState').hidden&&!populated.get('rosterTableScroll').hidden,'Loaded records restore the table and hide the separate state panel');
 check(populated.get('rosterClassFilter').options.some(o=>o.value==='class-test')&&populated.request.options.cache==='no-store','Class options derive from authorized returned placements with uncached reads');
 check(!html.includes('<option value="10A" selected>'),'Initial roster does not select an unrelated class');
 console.log(`${checks} roster loading/data-state checks passed.`);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
