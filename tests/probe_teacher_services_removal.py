"""Read-only live portal checks; write requests use isolated browser fixtures."""
import argparse,json,base64
from pathlib import Path
from urllib.parse import urlparse
from browser_support import launch_browser
from local_browser_policy import install_local_only
from probe_mobile_navigation import MEASURE

ROOT=Path(__file__).resolve().parents[1]


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--base',default='http://127.0.0.1:3000')
 parser.add_argument('--output',type=Path,default=ROOT/'scratch/teacher-services-removal')
 args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 report={'status':'running','cases':[],'external_dependencies':[],'runtime_errors':[]}
 def save(): (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 def check(label,fn):
  item={'name':label}
  try:fn();item['status']='passed'
  except Exception as error:item.update(status='failed',error=str(error)[:450])
  report['cases'].append(item);save()
 def require(value,message):
  if not value:raise AssertionError(message)
 from playwright.sync_api import sync_playwright
 with sync_playwright() as runtime:
  browser=launch_browser(runtime)
  try:
   api=runtime.request.new_context(base_url=args.base)
   def api_check(role,path,status):
    response=api.get(path,headers={'Authorization':'Bearer mock-jwt-token-'+role})
    require(response.status==status,f'{role} {path}: {response.status}')
   for role in ('teacher','student','admin','principal','staff'):
    check(role+' service API permissions',lambda role=role:api_check(role,'/api/service-requests',403 if role=='teacher' else 200))
   check('Retired Teacher URL denied',lambda:api_check('teacher','/pages/teacher/teacher-services.html',403))
   for path in ('/pages/student/student-services.html','/pages/admin/admin-services.html','/pages/principal/principal-services.html'):
    check('Teacher direct URL denied '+path,lambda path=path:api_check('teacher',path,403))
   check('Teacher Lost & Found API retained',lambda:api_check('teacher','/api/lost-found',200))
   check('Student Lost & Found API retained',lambda:api_check('student','/api/lost-found',200))
   def teacher_search():
    response=api.get('/api/search?portal=teacher&q=services',headers={'Authorization':'Bearer mock-jwt-token-teacher'})
    require(response.status==200,'Teacher search unavailable')
    data=response.json()
    require(not any('-services.html' in item.get('url','') for group in data.get('categories',[]) for item in group.get('items',[])),'Services leaked into Teacher search')
   check('Teacher global search excludes Services Hub',teacher_search)
   nav=api.get('/api/nav/published').json()['data']
   def links(value):
    if isinstance(value,dict):return [value.get('href','')]+[url for v in value.values() for url in links(v)]
    if isinstance(value,list):return [url for v in value for url in links(v)]
    return []
   check('Published Teacher navigation excludes Services',lambda:require(not any('-services.html' in u for u in links(nav['teacher'])),'Services entry remains'))
   for role in ('student','principal','staff'):
    check(role+' Services navigation retained',lambda role=role:require(any('-services.html' in u for u in links(nav[role])),'Other portal service entry missing'))
   api.dispose()
   for path in ('pages/teacher/teacher.html','pages/teacher/teacher-lost-found.html','pages/student/student-lost-found.html','pages/student/student-services.html','pages/admin/admin-services.html','pages/principal/principal-services.html'):
    context=browser.new_context(viewport={'width':390,'height':844})
    blocked=set();install_local_only(context,args.base,blocked)
    page=context.new_page()
    page.on('pageerror',lambda error:report['runtime_errors'].append(str(error).splitlines()[0][:200]))
    def failed(req):
     if urlparse(req.url).netloc!=urlparse(args.base).netloc and req.resource_type in ('script','stylesheet','font'):
      report['external_dependencies'].append(req.url.split('?')[0])
    page.on('requestfailed',failed)
    try:
     response=page.goto(args.base+'/'+path,wait_until='domcontentloaded',timeout=25000)
     page.wait_for_function("document.querySelector('#sidebar')",timeout=15000)
     page.wait_for_timeout(800)
     check(path+' opens',lambda:require(response.status==200,'Page failed'))
     for width in (390,768,1440):
      page.set_viewport_size({'width':width,'height':844});page.wait_for_timeout(200)
      def geometry():
       measure=page.evaluate("""() => ({overflow:document.documentElement.scrollWidth-innerWidth,
         links:[...document.querySelectorAll('#sidebar a[href],.tw-quick a[href],#ngisChipDock a[href]')].map(n=>n.getAttribute('href')),
         h:document.querySelector('#ngisGlobalNavbar')?getComputedStyle(document.querySelector('#ngisGlobalNavbar')).backdropFilter:'none'})""")
       require(measure['overflow']<=1,'Horizontal page overflow')
       require(measure['h']=='none','Topbar blur')
       if '/teacher/' in path:require(not any('-services.html' in u for u in measure['links']),'Teacher Services shortcut remains')
      check(path+' responsive '+str(width),geometry)
     if path.endswith('teacher.html'):
      check('Teacher quick access contains eight real shortcuts',lambda:require(page.locator('.tw-quick-card').count()==8,'Unexpected card count'))
      check('Teacher quick access retains 3D art',lambda:require(page.locator('.tw-quick img.ngis-3d-icon').count()==8,'Shortcut artwork missing'))
     if 'lost-found.html' in path:
      page.wait_for_selector('.lf-card, .lf-state-card',timeout=15000)
      check(path+' shared catalog renders',lambda:require(page.locator('.lf-controls-card').count()==1,'Shared catalog missing'))
      page.set_viewport_size({'width':390,'height':844})
      page.locator('#lfOpenUploadBtn').click();page.wait_for_timeout(250)
      check(path+' upload popup opens',lambda:require(page.locator('#lfUploadModal').is_visible(),'Upload dialog missing'))
      check(path+' popup hides mobile dock',lambda:require(page.evaluate(MEASURE)['hidden'],'Dock visible during popup'))
      page.locator('#lfUploadCancelBtn').click();page.wait_for_timeout(250)
      check(path+' upload popup closes',lambda:require(not page.locator('#lfUploadModal').is_visible(),'Upload dialog retained'))
      check(path+' popup restores mobile dock',lambda:require(not page.evaluate(MEASURE)['hidden'],'Dock did not restore'))
      if page.locator('.lf-card').count():
       page.locator('.lf-card').first.click();page.wait_for_timeout(350)
       check(path+' real item details',lambda:require(page.locator('#detailModal').is_visible(),'Details failed'))
       page.locator('#lfDialogCloseBtn').click();page.wait_for_timeout(250)
     page.screenshot(path=str(args.output/(Path(path).stem+'.png')),full_page=True)
    except Exception as error:report['cases'].append({'name':path,'status':'failed','error':str(error)[:450]})
    finally:report['external_dependencies'].extend(blocked);context.close();save()
   # Exercise the complete client photo/create flow using response fixtures only.
   # The local policy denies writes that do not have an explicit fixture handler.
   for role in ('teacher','student'):
    context=browser.new_context(viewport={'width':390,'height':844});blocked=set();install_local_only(context,args.base,blocked)
    page=context.new_page();captured=[]
    item={'id':900,'title':'QA bottle','description':'Blue QA bottle','type':'found','status':'active','campus':'Sensok',
          'category':'bottles','location':'QA library','collectionLocation':'QA Reception','staffInstructions':'Bring proof of ownership',
          'image':'/assets/images/ngis-seal.svg','date':'2026-12-06'}
    def catalog(route):
     if route.request.method=='POST':
      captured.append({'payload':route.request.post_data_json,'authorization':route.request.headers.get('authorization')})
      return route.fulfill(status=201,json={'data':item})
     return route.fulfill(json={'data':[item]})
    page.route('**/api/lost-found',catalog)
    page.route('**/api/lost-found/900',lambda route:route.fulfill(json={'data':item}))
    page.route('**/api/lost-found/upload',lambda route:route.fulfill(json={'url':'/assets/images/ngis-seal.svg'}))
    try:
     page.goto(args.base+f'/pages/{role}/{role}-lost-found.html',wait_until='domcontentloaded')
     page.wait_for_selector('.lf-card',timeout=15000)
     page.locator('.lf-card').first.click();page.wait_for_selector('#detailModal.is-open')
     check(role+' shared detail preserves description/location/collection (fixture)',lambda:require(
       all(text in page.locator('#detailModal').inner_text() for text in ('Blue QA bottle','QA library','QA Reception','Bring proof of ownership')),'Item context missing'))
     page.locator('#lfDialogCloseBtn').click();page.wait_for_timeout(250)
     page.locator('#lfOpenUploadBtn').click();page.locator('#lfUpTitle').fill('QA item')
     page.locator('#lfUpLocation').fill('QA library');page.locator('#lfUpDesc').fill('Fixture only; never sent to school storage')
     page.locator('#lfUpFile').set_input_files({'name':'qa.png','mimeType':'image/png','buffer':base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aXioAAAAASUVORK5CYII=')})
     page.locator('#lfUploadSubmitBtn').click();page.wait_for_function("() => !document.querySelector('#lfUploadModal').classList.contains('is-open')",timeout=10000)
     check(role+' photo/create request flow completes (fixture)',lambda:require(len(captured)==1 and captured[0]['payload'].get('image')=='/assets/images/ngis-seal.svg','Photo was not attached to saved request'))
     check(role+' upload uses own authenticated identity (fixture)',lambda:require(captured[0]['authorization']=='Bearer mock-jwt-token-'+role,'Wrong portal identity'))
    except Exception as error:report['cases'].append({'name':role+' Lost & Found write fixture','status':'failed','error':str(error)[:450]})
    finally:report['external_dependencies'].extend(blocked);context.close();save()
  finally:browser.close()
 report['external_dependencies']=sorted(set(report['external_dependencies']))
 report['runtime_errors']=sorted(set(report['runtime_errors']))
 report['functional_status']='failed' if any(x['status']=='failed' for x in report['cases']) else 'passed'
 report['status']='failed' if report['functional_status']=='failed' else 'partial' if report['external_dependencies'] or report['runtime_errors'] else 'passed'
 save();print(json.dumps({k:v for k,v in report.items() if k!='cases'}));print(str(len(report['cases']))+' cases')
 return 1 if report['status']=='failed' else 0

if __name__=='__main__':raise SystemExit(main())
