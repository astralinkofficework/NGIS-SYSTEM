const http=require('node:http'),cp=require('node:child_process'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
(async()=>{
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'ngis-nav-browser-'));
 const server=http.createServer((q,r)=>r.end('<!doctype html><title>NGIS QA</title><main id="ready">Browser ready</main>'));
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const child=cp.spawn('C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',['--headless','--dump-dom','--no-first-run','--user-data-dir='+profile,'http://127.0.0.1:'+server.address().port],{windowsHide:true});
 let out='',err='',timedOut=false;child.stdout.on('data',b=>out+=b);child.stderr.on('data',b=>err+=b);
 const timer=setTimeout(()=>{timedOut=true;cp.spawnSync('taskkill',['/PID',String(child.pid),'/T','/F'],{windowsHide:true});},15000);
 const exit=await new Promise(resolve=>{child.on('exit',resolve);child.on('error',e=>resolve(e.message));});
 clearTimeout(timer);server.close();console.log(JSON.stringify({exit,timedOut,rendered:out.includes('Browser ready'),stderr:err.slice(-800)}));
 process.exitCode=timedOut||!out.includes('Browser ready')?1:0;
})();
