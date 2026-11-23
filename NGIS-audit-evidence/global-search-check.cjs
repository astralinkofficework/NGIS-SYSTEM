const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const {chromium}=require(process.argv[2]);
const base='http://ngis-audit.local', root=process.cwd();
(async()=>{
 const b=await chromium.launch({executablePath:process.argv[3]});
 try{
 const p=await b.newPage();
 const mime={'.html':'text/html; charset=utf-8','.css':'text/css','.js':'application/javascript','.json':'application/json','.svg':'image/svg+xml'};
 await p.route('**/*',async route=>{
  const u=new URL(route.request().url());
  if(u.hostname==='cdn.tailwindcss.com')return route.fulfill({contentType:'application/javascript',body:'window.tailwind={};'});
  if(u.origin!==base)return route.abort();
  if(u.pathname==='/api/search'){
   assert.ok(route.request().headers().authorization);
   const items=[{title:'Timetable',url:'/pages/student/student-timetable.html',icon:'calendar'}];
   return route.fulfill({json:{filters:['Academics'],total:1,categories:[{name:'Academics',items}]}});
  }
  if(u.pathname.startsWith('/api/'))return route.fulfill({json:{success:true,data:[]}});
  const file=path.join(root,decodeURIComponent(u.pathname));
  if(!file.startsWith(root+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile())return route.fulfill({status:404,body:''});
  return route.fulfill({path:file,contentType:mime[path.extname(file)]});
 });
 for(const width of [320,375,390,430,768,1024,1440,1920]){
  await p.setViewportSize({width,height:850});
  await p.goto(base+'/pages/student/student.html',{waitUntil:'domcontentloaded'});
  const dialog=p.getByRole('dialog',{name:'Search NGIS'});
  const trigger=p.locator('#workspaceSearchInput, #htbSearchInput').filter({visible:true}).first();
  await trigger.waitFor();
  await p.waitForFunction(()=>[...document.scripts].some(s=>s.src.includes('/global-search.js')));
  await p.keyboard.press('Control+k');
  await dialog.waitFor({timeout:4000});
  await dialog.getByRole('link',{name:'Timetable'}).waitFor();
  assert.equal(await dialog.evaluate(e=>e.scrollWidth<=e.clientWidth+1),true,width);
  if ([375, 1440].includes(width)) await dialog.screenshot({path:'NGIS-audit-evidence/global-search-'+width+'.png'});
  await p.keyboard.press('ArrowDown');
  assert.equal(await p.evaluate(()=>document.activeElement.textContent.trim()),'Timetable');
  await p.keyboard.press('Escape');
  await dialog.waitFor({state:'hidden'});
  assert.equal(await trigger.evaluate(e=>document.activeElement===e),true);
 }
 await p.goto(base+'/pages/teacher/teacher.html',{waitUntil:'domcontentloaded'});
 await p.locator('#ngisGlobalSearchInput, #workspaceSearchInput, #htbSearchInput').filter({visible:true}).first().click();
 await p.getByRole('dialog',{name:'Search NGIS'}).getByRole('link',{name:'Timetable'}).waitFor();
 console.log('Student search passed at eight widths. Shared Teacher navbar search opened and rendered.');
 } finally {await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});


