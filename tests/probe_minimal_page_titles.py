"""Discover live shell pages; verify title cleanup and viewport layout separately
from unavailable external resources. No write actions are submitted.
"""
import argparse,asyncio,json
from pathlib import Path
from urllib.parse import urlparse
from browser_support import launch_browser
import os

ROOT=Path(__file__).resolve().parents[1]
MEASURE="""() => {
 const visible=n=>!!(n.getClientRects().length&&getComputedStyle(n).visibility!=='hidden');
 const excluded=n=>n.closest('article,form,[role="dialog"],dialog,#artReader,.art-header,.ld-header,#ldError,.ld-error-card,.ngis-err-card,.ngis-state-card');
 const titles=[...document.querySelectorAll('main h1,.main h1')].filter(n=>visible(n)&&!excluded(n));
 const descriptions=[];
 titles.forEach(title=>{
   const candidates=[title.nextElementSibling,title.parentElement&&title.parentElement.nextElementSibling];
   const group=title.closest('.hero-text,.tp-page-heading,.exw-head,.ngis-compact-header-text,.smx-head');
   if(group)candidates.push(...group.querySelectorAll('p.hero-greeting,p.page-subtitle,p.page-description,p.exw-page-sub,p.smx-sub,p.ngis-compact-header-subtitle'));
   candidates.filter(Boolean).forEach(n=>{
     if(n.tagName!=='P'||!visible(n)||excluded(n)||n.hasAttribute('data-ngis-header-context')||n.hasAttribute('data-ngis-student-classes')||n.querySelector('a,button,input,select,time'))return;
     const text=n.textContent.trim();
     if(!text||/^Academic Year\\s+\\d{4}|^Academic year loading|^Class:|^Main Class:/i.test(text))return;
     if(n.id==='revIntakeRef')return;
     descriptions.push({id:n.id,text:text.slice(0,220)});
   });
 });
 const header=document.querySelector('#ngisGlobalNavbar');
 return {titles:titles.map(t=>t.textContent.trim()),descriptions,
   overflow:document.documentElement.scrollWidth-innerWidth,
   topbar:header?{filter:getComputedStyle(header).filter,backdrop:getComputedStyle(header).backdropFilter,background:getComputedStyle(header).backgroundColor}:null};
}"""

async def run(args):
 from playwright.async_api import async_playwright
 files=[p for p in (ROOT/'pages').rglob('*.html') if 'assets/js/layout.js' in p.read_text(encoding='utf-8-sig')]
 paths=sorted(str(p.relative_to(ROOT)).replace('\\','/') for p in files)
 report={'status':'running','pages_discovered':len(paths),'pages':paths,'cases':[],'physical_devices':'not_tested'}
 args.output.mkdir(parents=True,exist_ok=True)
 def save(): (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 gate=asyncio.Semaphore(3)
 async with async_playwright() as runtime:
  options={'headless':True}
  if os.environ.get('NGIS_QA_BROWSER'):options['executable_path']=os.environ['NGIS_QA_BROWSER']
  browser=await runtime.chromium.launch(**options)
  async def page_check(path):
   async with gate:
    context=await browser.new_context(viewport={'width':390,'height':844})
    # Local-only verification: block all external assets and telemetry before
    # any page is opened. Never transmit page/runtime metadata to third parties.
    async def local_only(route):
     target=urlparse(route.request.url)
     if target.scheme in ('http','https') and target.netloc!=urlparse(args.base).netloc:
      await route.abort('blockedbyclient')
     else:await route.continue_()
    await context.route('**/*',local_only)
    page=await context.new_page();errors=[];deps=set()
    page.on('pageerror',lambda error:errors.append(str(error).splitlines()[0][:180]))
    def failed(req):
     url=urlparse(req.url)
     if url.netloc!=urlparse(args.base).netloc and req.resource_type in ('script','stylesheet','font'):deps.add(url.scheme+'://'+url.netloc+url.path)
    page.on('requestfailed',failed)
    # Notebook GET bootstrap can seed personal data; use a read-only empty fixture.
    await page.route('**/api/notebook/**',lambda route:route.fulfill(json={'data':{'student':{},'notebooks':[],'items':[],'folders':[],'counts':{},'storage':{},'preferences':{},'breadcrumbs':[],'total':0}}))
    # Do not allow background writes from page initializers during a read audit.
    async def prevent_writes(route):
     if route.request.method not in ('GET','HEAD','OPTIONS'):
      await route.fulfill(status=409,json={'error':{'message':'Read-only verification: no changes submitted.'}})
     else:await route.fallback()
    await page.route('**/api/**',prevent_writes)
    try:
     response=await page.goto(args.base+'/'+path,wait_until='domcontentloaded',timeout=30000)
     await page.wait_for_function("document.querySelector('#sidebar')",timeout=15000)
     await page.wait_for_timeout(700)
     for width in (390,768,1440):
      await page.set_viewport_size({'width':width,'height':844});await page.wait_for_timeout(150)
      measurement=await page.evaluate(MEASURE)
      failures=[]
      if not response or response.status!=200:failures.append('Route did not return 200')
      if measurement['descriptions']:failures.append('Generic description remains under page title')
      if measurement['overflow']>1:failures.append('Horizontal page overflow')
      if measurement['topbar'] and (measurement['topbar']['filter']!='none' or measurement['topbar']['backdrop']!='none'):failures.append('Topbar filter remains')
      report['cases'].append({'page':path,'width':width,'status':'failed' if failures else 'passed','checks':4,
        'measurement':measurement,'failures':failures,'runtimeErrors':list(errors),'blockedDependencies':sorted(deps)})
      if failures:await page.screenshot(path=str(args.output/(Path(path).stem+'-'+str(width)+'.png')))
    except Exception as error:
     report['cases'].append({'page':path,'status':'failed','checks':0,'error':str(error)[:350],
                            'runtimeErrors':errors,'blockedDependencies':sorted(deps)})
    finally:
     await context.close();save()
     if len(report['cases'])%30==0:print(str(len(report['cases']))+' viewport cases completed',flush=True)
  try:await asyncio.gather(*(page_check(path) for path in paths))
  finally:await browser.close()
 report['functional_status']='failed' if any(c['status']=='failed' for c in report['cases']) else 'passed'
 report['status']='failed' if report['functional_status']=='failed' else 'partial' if any(c['runtimeErrors'] or c['blockedDependencies'] for c in report['cases']) else 'passed'
 save();print(json.dumps({'status':report['status'],'cases':len(report['cases']),'failures':sum(c['status']=='failed' for c in report['cases'])}))
 return 1 if report['status']=='failed' else 0

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',default='http://127.0.0.1:3000');parser.add_argument('--output',type=Path,default=ROOT/'scratch/minimal-page-titles')
 raise SystemExit(asyncio.run(run(parser.parse_args())))
