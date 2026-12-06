"""Read-only live smoke checks, in order: connection, docks, real lesson popup, roster.

External dependency failures are reported separately and prevent a complete app
pass. No uploads, saves, notifications or changes to school data are submitted.
"""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from browser_support import launch_browser
from probe_mobile_navigation import MEASURE

ROOT=Path(__file__).resolve().parents[1]
PAGES={
 'teacher':'pages/teacher/teacher-roster.html',
 'student':'pages/student/student.html',
 'admin':'pages/admin/admin.html',
 'principal':'pages/principal/principal.html'
}
SIZES=[(320,700),(390,844),(768,1024),(1024,768),(844,390),(1025,844)]


def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--base',default='http://127.0.0.1:3000')
 parser.add_argument('--output',type=Path,default=ROOT/'scratch/live-navigation-steps')
 args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 report={'status':'running','scope':'live navigation, lesson dialog and roster read-only smoke checks','cases':[]}
 def save(): (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 def track(page):
  errors=[];dependencies=set()
  page.on('pageerror',lambda error:errors.append(str(error).splitlines()[0][:200]))
  def failed(request):
   url=urlparse(request.url)
   if request.resource_type in ('script','stylesheet','font') and url.netloc!=urlparse(args.base).netloc:
    dependencies.add(url.scheme+'://'+url.netloc+url.path)
  page.on('requestfailed',failed)
  return errors,dependencies
 def finish(record,errors,dependencies):
  record['runtimeErrors']=list(errors);record['blockedDependencies']=sorted(dependencies)
  report['cases'].append(record);save()
 save()
 try:
  from playwright.sync_api import sync_playwright
  with sync_playwright() as runtime:
   browser=launch_browser(runtime)
   try:
    for role,path in PAGES.items():
     context=browser.new_context(viewport={'width':390,'height':844})
     page=context.new_page();errors,deps=track(page)
     try:
      response=page.goto(args.base+'/'+path,wait_until='domcontentloaded',timeout=20000)
      page.wait_for_function("window.NGISChipNav && window.NGIS_MODAL && document.getElementById('ngisChipDock')",timeout=15000)
      for width,height in SIZES:
       record={'step':'navigation','portal':role,'page':path,'width':width,'height':height,'checks':0}
       try:
        def verify(value,message):
         if not value:raise AssertionError(message)
         record['checks']+=1
        page.set_viewport_size({'width':width,'height':height});page.wait_for_timeout(350)
        verify(response.status==200 and urlparse(page.url).path=='/'+path,'Page did not open at the requested route')
        m=page.evaluate(MEASURE);verify(not m.get('missing'),'Dock missing')
        if width>1024 or height<=480:verify(m['hidden'],'Dock should be hidden at desktop/short landscape boundary')
        else:
         verify(not m['hidden'],'Dock unexpectedly hidden')
         verify(abs(m['height']-64)<1,'Dock height differs from 64px')
         verify(m['left']>=15 and m['right']<=width-15,'Dock exceeds horizontal margins')
         verify(all(abs(h-48)<1 for h in m['items']),'Item height differs from 48px')
         verify(all(abs(w-24)<1 for w in m['icons']),'Icon width differs from 24px')
         verify(m['overflow']<=1,'Page has horizontal overflow')
         verify(m['padding']>=m['height']+m['bottom']+15,'Content clearance is insufficient')
         if m['header']:verify(m['header']['filter']=='none' and m['header']['backdrop']=='none','Topbar has a filter')
        record['status']='passed'
       except Exception as error:
        record.update(status='failed',error=str(error)[:350]);page.screenshot(path=str(args.output/f'failure-{role}-{width}.png'))
       finish(record,errors,deps)
      print('Checked live '+role+' navigation',flush=True)
     except Exception as error:finish({'step':'navigation','portal':role,'status':'failed','checks':0,'error':str(error)[:350]},errors,deps)
     finally:context.close()
    context=browser.new_context(viewport={'width':390,'height':844});page=context.new_page();errors,deps=track(page)
    popup={'step':'lesson_popup','status':'running','checks':0}
    try:
     page.goto(args.base+'/pages/teacher/teacher-lessons.html',wait_until='domcontentloaded',timeout=20000)
     page.wait_for_function("window.openUploadModal && window.NGIS_MODAL",timeout=15000)
     page.locator('#openUploadBtn').click();page.wait_for_timeout(350)
     assert page.locator('#uploadModal').is_visible(),'Real lesson popup did not open';popup['checks']+=1
     assert page.evaluate('NGIS_MODAL.isOpen()'),'Popup did not acquire the shared modal owner';popup['checks']+=1
     assert page.evaluate(MEASURE)['hidden'],'Dock remains visible above the popup';popup['checks']+=1
     page.locator('#uploadModal [data-lesson-close]').first.click();page.wait_for_timeout(350)
     assert not page.locator('#uploadModal').is_visible(),'Lesson popup did not close';popup['checks']+=1
     m=page.evaluate(MEASURE);assert not m['hidden'] and abs(m['height']-64)<1,'Closing lesson popup did not restore the compact dock';popup['checks']+=1
     popup['status']='passed';page.screenshot(path=str(args.output/'lesson-popup-restored.png'))
    except Exception as error:popup.update(status='failed',error=str(error)[:350]);page.screenshot(path=str(args.output/'lesson-popup-failure.png'))
    finally:finish(popup,errors,deps);context.close()
    context=browser.new_context(viewport={'width':390,'height':844});page=context.new_page();errors,deps=track(page)
    roster={'step':'roster','status':'running','checks':0}
    try:
     page.goto(args.base+'/pages/teacher/teacher-roster.html',wait_until='domcontentloaded',timeout=20000)
     page.wait_for_function("document.getElementById('feedbackCount') && !document.getElementById('feedbackCount').textContent.includes('Loading')",timeout=15000)
     roster['state']=page.locator('#feedbackCount').inner_text()
     roster['count']=page.locator('#kpiTotalStudents').inner_text()
     if roster['state']=='0 students':
      assert 'Academic year:' in page.locator('#rosterTableState').inner_text(),'Empty roster omitted the active academic year';roster['checks']+=1
      assert 'administrator' in page.locator('#rosterTableState').inner_text(),'Empty roster has no recovery guidance';roster['checks']+=1
     else:assert roster['state']!='Roster unavailable','Live roster request did not load';roster['checks']+=1
     roster['status']='passed';page.screenshot(path=str(args.output/'roster-state.png'))
    except Exception as error:roster.update(status='failed',error=str(error)[:350])
    finally:finish(roster,errors,deps);context.close()
    for scenario,status in [('server_error',500),('forbidden',403),('year_unavailable',409),('network_error',0),('malformed_response',200)]:
     context=browser.new_context(viewport={'width':390,'height':844});page=context.new_page();errors,deps=track(page)
     case={'step':'roster_error_recovery','scenario':scenario,'fault_injection':True,'status':'running','checks':0}
     def fail_request(route):
      if scenario=='network_error':route.abort('failed')
      elif scenario=='malformed_response':route.fulfill(status=200,content_type='application/json',body='not JSON')
      else:route.fulfill(status=status,json={'error':{'message':'PRIVATE_SQL_MARKER'}})
     page.route('**/api/students',fail_request)
     try:
      page.goto(args.base+'/pages/teacher/teacher-roster.html',wait_until='domcontentloaded',timeout=20000)
      page.wait_for_function("document.getElementById('feedbackCount')?.textContent==='Roster unavailable'",timeout=15000)
      assert page.locator('#kpiTotalStudents').inner_text()=='\u2014','A failed request displayed a numeric total';case['checks']+=1
      assert page.locator('#kpiActiveStudents').inner_text()=='\u2014','A failed request displayed a numeric active count';case['checks']+=1
      assert 'PRIVATE_SQL_MARKER' not in page.locator('#rosterTableState').inner_text(),'Raw server details leaked into the error';case['checks']+=1
      if scenario=='year_unavailable':assert 'activate one academic year' in page.locator('#rosterTableState').inner_text();case['checks']+=1
      page.unroute('**/api/students')
      button=page.get_by_role('button',name='Retry Loading',exact=True)
      rect=button.bounding_box()
      assert rect and rect['x']>=0 and rect['x']+rect['width']<=390,'Retry requires horizontal scrolling to reach';case['checks']+=1
      button.click()
      page.wait_for_function("!document.getElementById('feedbackCount').textContent.includes('Loading') && document.getElementById('feedbackCount').textContent!=='Roster unavailable'",timeout=15000)
      case['checks']+=1;case['status']='passed'
     except Exception as error:case.update(status='failed',error=str(error)[:350]);page.screenshot(path=str(args.output/f'roster-{scenario}-failure.png'))
     finally:finish(case,errors,deps);context.close()
    context=browser.new_context(viewport={'width':390,'height':844});page=context.new_page();errors,deps=track(page);held=[]
    pending={'step':'roster_loading','fault_injection':True,'status':'running','checks':0}
    page.route('**/api/students',lambda route:held.append(route))
    try:
     page.goto(args.base+'/pages/teacher/teacher-roster.html',wait_until='domcontentloaded',timeout=20000)
     page.wait_for_function("document.getElementById('feedbackCount')?.textContent==='Loading students...'",timeout=15000)
     assert page.locator('#kpiTotalStudents').inner_text()=='\u2014','Loading displayed a misleading numeric total';pending['checks']+=1
     assert held,'Expected a pending roster request'
     held[0].continue_()
     page.wait_for_function("!document.getElementById('feedbackCount').textContent.includes('Loading')",timeout=15000)
     assert page.locator('#feedbackCount').inner_text()!='Roster unavailable','Pending request did not resume';pending['checks']+=1
     pending['status']='passed'
    except Exception as error:pending.update(status='failed',error=str(error)[:350])
    finally:finish(pending,errors,deps);context.close()
   finally:browser.close()
  functional=all(c['status']=='passed' for c in report['cases'])
  dependencies=any(c.get('blockedDependencies') or c.get('runtimeErrors') for c in report['cases'])
  report['navigation_and_roster_status']='passed' if functional else 'failed'
  report['status']='failed' if not functional else 'partial' if dependencies else 'passed'
 except Exception as error:report.update(status='blocked',error=str(error)[:350])
 save();print(json.dumps({k:v for k,v in report.items() if k!='cases'}),flush=True)
 return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
