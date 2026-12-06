// Source/VM/browser verification. Incomplete or stale browser evidence cannot pass.
const fs=require('node:fs'),path=require('node:path'),cp=require('node:child_process'),http=require('node:http'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'..');
const viewports=['320x700','375x812','390x844','430x932','768x1024','1024x768','844x390','1025x844'];

function browserResult(result,artifact,expectedPages,runId){
 const evidence=artifact&&typeof artifact==='object'?artifact:{};
 const cases=Array.isArray(evidence.cases)?evidence.cases:[];
 if(evidence.run_id!==runId)return {status:'blocked',pages_tested:0,error:'No browser evidence from this run.'};
 if(evidence.status==='failed'||cases.some(c=>c.status==='failed'))return {...evidence,status:'failed'};
 if(result.error)return {...evidence,status:'blocked',error:String(result.error)};
 if(result.status!==0)return {...evidence,status:evidence.status==='passed'?'failed':'blocked',error:evidence.error||'Browser process did not complete successfully.'};
 if(evidence.status!=='passed')return {...evidence,status:'blocked',error:evidence.error||'Browser verification is incomplete.'};
 const completed=new Set(cases.filter(c=>c.status==='passed'&&c.checks>0).map(c=>`${c.page}:${c.width}x${c.height}`));
 const complete=expectedPages.length>0&&evidence.pages_tested===expectedPages.length&&expectedPages.every(p=>viewports.every(v=>completed.has(`${p}:${v}`)));
 if(!complete)return {...evidence,status:'failed',error:'Reported pass is missing required page/viewport checks.'};
 return {...evidence,status:'passed'};
}

function overallStatus(report){
 if(report.checks.some(t=>t.status==='failed')||report.browser.status==='failed')return 'failed';
 return report.checks.every(t=>t.status==='passed')&&report.browser.status==='passed'?'passed':'incomplete';
}

function walk(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(path.join(dir,e.name)):[path.join(dir,e.name)]);}
function healthy(base){return new Promise(resolve=>{
 const request=http.get(base+'/api/health',r=>{r.resume();resolve(r.statusCode===200);});
 request.on('error',()=>resolve(false));request.setTimeout(3000,()=>{request.destroy();resolve(false);});
});}

async function main(){
 const output=path.join(root,'scratch/mobile-navigation-verification');fs.mkdirSync(output,{recursive:true});
 const pages=walk(path.join(root,'pages')).filter(p=>p.endsWith('.html')&&fs.readFileSync(p,'utf8').includes('layout.js')).map(p=>path.relative(root,p).replaceAll('\\','/'));
 const runId=crypto.randomUUID();
 const report={run_id:runId,started_at:new Date().toISOString(),status:'running',pages_discovered:pages.length,pages,browser:{status:'pending',pages_tested:0},checks:[]};
 const save=()=>fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(report,null,2));
 for(const file of ['test_mobile_nav_regression.cjs','test_roster_loading.cjs','test_mobile_navigation_runner.cjs','test_portal_navigation.cjs','test_responsive_shared.cjs','test_materials_shared.cjs','test_upload_feedback.cjs']){
  const result=cp.spawnSync(process.execPath,[path.join('tests',file)],{cwd:root,encoding:'utf8',timeout:30000,windowsHide:true});
  fs.writeFileSync(path.join(output,file+'.log'),(result.stdout||'')+(result.stderr||''));
  report.checks.push({test:file,status:result.error?'blocked':result.status===0?'passed':'failed'});save();
 }
 const base=process.env.NGIS_QA_BASE||'http://127.0.0.1:3000';
 if(!await healthy(base))report.browser={status:'blocked',pages_tested:0,error:'Application health endpoint unavailable at '+base};
 else{
  const filename=path.join(output,'browser-'+runId+'.json');
  const args=['tests/probe_mobile_navigation.py','--base',base,'--output',filename,'--run-id',runId,'--fail-fast'];
  const result=cp.spawnSync(process.env.NGIS_QA_PYTHON||'python',args,{cwd:root,encoding:'utf8',timeout:1800000,windowsHide:true});
  fs.writeFileSync(path.join(output,'browser-'+runId+'.log'),(result.stdout||'')+(result.stderr||''));
  let artifact;try{artifact=JSON.parse(fs.readFileSync(filename,'utf8'));}catch{}
  report.browser=browserResult(result,artifact,pages,runId);
  report.browser_artifact=path.relative(root,filename);
 }
 report.status=overallStatus(report);save();
 console.log(JSON.stringify({status:report.status,run_id:runId,pages_discovered:pages.length,checks:report.checks,browser:report.browser},null,2));
 process.exitCode=report.status==='passed'?0:1;
}
module.exports={browserResult,overallStatus,viewports};
if(require.main===module)main().catch(error=>{console.error(error);process.exitCode=1;});
