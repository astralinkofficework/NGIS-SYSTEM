// Execute the announcement save handler with isolated responses and form state.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync('pages/admin/admin-news.html','utf8');
const source=html.slice(html.indexOf('  function submitDrawerForm('),html.indexOf('  if (btnDrawerSubmitPublish)'));
let checks=0;
async function scenario(edit, result, status=200, network=false) {
  let closed=false,reply,reject;const notices=[];
  const c={console,alert(){throw new Error('Unexpected validation alert');},
    state:{news:[{id:1,title:'Saved title'}]},drawerAudiencePills:[],
    drawerThumbnailImg:{src:'data:image/png;base64,YQ=='},
    drawerArticleTitle:{value:'New title'},drawerArticleBody:{value:'New body'},
    editorNoticeId:{value:edit?'1':''},drawerCategory:{value:'general'},drawerPriority:{value:'normal'},
    drawerFlagUrgentPin:{checked:false},drawerPublishTiming:{value:'draft'},drawerTargetCampus:{value:'all'},
    drawerTargetGrade:{value:'all'},drawerScheduledDateInput:{value:''},drawerExpiryRule:{value:'never'},drawerFlagTelegram:{checked:false},
    closeDrawer(){closed=true;},renderTable(){},updateKpis(){},toast:(...args)=>notices.push(args),
    fetch(){return new Promise((yes,no)=>{reply=yes;reject=no;});}};
  c.window=c;vm.runInNewContext(source,c);c.submitDrawerForm(false);
  if(network)reject(new TypeError('Disconnected'));else reply({ok:status<300,json:async()=>result});
  await new Promise(resolve=>setImmediate(resolve));
  return {c,closed,notices};
}
async function main(){
  for(const edit of [false,true]) for(const kind of ['http','application','network']) {
    const r=await scenario(edit,{success:false,error:{message:'Failure'}},kind==='http'?503:200,kind==='network');
    assert.ok(!r.closed && r.c.state.news.length===1 && r.c.state.news[0].title==='Saved title');
    assert.ok(r.notices.every(n=>n[1]==='error'));
    checks++;console.log(`PASS ${edit?'Edit':'Create'} ${kind} failure preserves form and saved records`);
  }
  const r=await scenario(false,{data:{id:2,title:'Confirmed title',category:'general'}},201);
  assert.ok(r.closed&&r.c.state.news[0].id===2);checks++;console.log('PASS Confirmed cover save updates the announcement list');
  console.log(`${checks} announcement upload recovery checks passed.`);
}
main().catch(e=>{console.error(e);process.exitCode=1;});
