"""Render Main Class consumers with isolated response fixtures; no school writes
or external connections. Real persistence/permissions are tested in Flask tests.
"""
import argparse,json
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from browser_support import launch_browser
from local_browser_policy import install_local_only
ROOT=Path(__file__).resolve().parents[1]
MAIN='Khmer — Grade 12A';OTHER='English — Grade 11B'
# v3.0 renders Main Class as structured spans (grade + department), not a flat label.
MAIN_GRADE='Grade 12A';MAIN_DEPT='Khmer';OTHER_GRADE='Grade 11B';OTHER_DEPT='English'
PLACEMENTS=[dict(classId='test-khm',className='Grade 12A',department='Khmer',departmentId='khm',label=MAIN,grade='12'),
            dict(classId='test-eng',className='Grade 11B',department='English',departmentId='eng',label=OTHER,grade='11')]
def summary(key,version=1,label=MAIN):
 first,other=(PLACEMENTS[1],PLACEMENTS[0]) if label==OTHER else (PLACEMENTS[0],PLACEMENTS[1])
 return dict(id=key,studentKey=key,name='QA Student',mainClass=first,mainClassLabel=label,
             additionalClasses=[other],classAssignments=[first,other],mainClassVersion=version,
             mainClassAcademicYearId='qa-current',canChangeMainClass=False)

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',default='http://127.0.0.1:3000');parser.add_argument('--output',type=Path,default=ROOT/'scratch/main-class-consumers');args=parser.parse_args()
 args.output.mkdir(parents=True,exist_ok=True);report={'status':'running','cases':[],'scope':'isolated browser response fixtures','external_connections':'blocked'}
 from playwright.sync_api import sync_playwright
 with sync_playwright() as runtime:
  browser=launch_browser(runtime)
  try:
   pages=[('pages/student/student.html','#workspaceHeroSub'),('pages/student/student-profile.html','#pf2Grade'),
          ('pages/student/student-notebook.html','#nbStudentScopeMeta'),('pages/student/student-grades.html','#infoGradeClass'),
          ('pages/teacher/teacher-roster.html','#rosterTableBody'),('pages/admin/admin-users-students.html','.smx-table'),
          ('pages/principal/principal-student-profiles.html','#profilesRoot')]
   for path,selector in pages:
    case={'page':path,'checks':0};errors=[];deps=set();version=[1];label=[MAIN]
    context=browser.new_context(viewport={'width':390,'height':844})
    # The shared component only queries /api/student-classes when an authenticated
    # token is present; without it the isolated fixtures below are never requested
    # and the demo fallback renders instead.
    context.add_init_script("try{localStorage.setItem('ngis_token','verified-session')}catch(_){}")
    install_local_only(context,args.base,deps);page=context.new_page()
    page.on('pageerror',lambda error:errors.append(str(error).splitlines()[0][:180]))
    def class_data(route):
     ids=parse_qs(urlparse(route.request.url).query).get('ids',['self'])[0].split(',')
     route.fulfill(json={'data':{key:summary(key,version[0],label[0]) for key in ids}})
    page.route('**/api/student-classes?*',class_data)
    page.route('**/api/notebook/**',lambda route:route.fulfill(json={'data':{'student':summary('qa-student'),'preferences':{},'storage':{},'notebooks':[],'counts':{},'items':[],'folders':[],'breadcrumbs':[],'total':0}}))
    if path.endswith('teacher-roster.html'):
     # The roster ships in frontend-demo mode (useBackend:false), so it never
     # requests the API fixtures below. Flip that flag in the served script only.
     def roster_demo(route):
      response=route.fetch()
      route.fulfill(response=response,body=response.text().replace('useBackend: false','useBackend: true'))
     page.route('**/js/teacher-roster-demo-data.js',roster_demo)
     roster_student=dict(summary('qa-student'),campus='Sensok',status='active',
       contextClass={'classId':'test-eng','className':'Grade 11B','department':'English','label':OTHER})
     page.route('**/api/students',lambda route:route.fulfill(json={'data':[roster_student],'meta':{'academicYear':{'label':'2026–2027'}}}))
     page.route('**/api/teacher/classes/*/students',lambda route:route.fulfill(json={'data':[roster_student],'meta':{'academicYear':{'label':'2026–2027'}}}))
    if path.endswith('student-grades.html'):
     def report_data(route):
      department=parse_qs(urlparse(route.request.url).query).get('dept',['all'])[0]
      route.fulfill(json={'success':True,'student':summary('qa-student'),'data':[],'enrollments':[],
                         'activeEnrollment':{'gradeClass':OTHER if department=='english' else MAIN,'department':department},'counts':{}})
     page.route('**/api/student/academic-reports*',report_data)
    def verify(value,message):
     if not value:raise AssertionError(message)
     case['checks']+=1
    try:
     page.goto(args.base+'/'+path,wait_until='domcontentloaded',timeout=30000)
     page.wait_for_function("([selector,grade])=>{const n=document.querySelector(selector);return n&&n.textContent.includes(grade)}",arg=[selector,MAIN_GRADE],timeout=18000)
     surface=page.locator(selector).inner_text()
     verify(MAIN_GRADE in surface and MAIN_DEPT in surface,'General surface does not show Main Class')
     if path.endswith('student-notebook.html'):
      # Notebook uses the documented compact inline surface, not the structured block.
      verify(MAIN_GRADE in surface and MAIN_DEPT in surface,'Compact notebook surface missing Main Class')
     elif not path.endswith('student-grades.html'):
      primary=page.locator(selector).locator('.ngis-main-class-label').first
      verify(MAIN_GRADE in primary.inner_text() and MAIN_DEPT in primary.inner_text(),'Main Class is not the primary label')
      if page.locator(selector).locator('.ngis-other-classes').count():
       verify(page.locator(selector).locator('.ngis-other-classes').first.get_attribute('data-expanded')!='true','Other Classes expanded by default')
     for width in (390,768,1440):
      page.set_viewport_size({'width':width,'height':844});page.wait_for_timeout(120)
      verify(page.locator(selector).is_visible(),'General class surface unavailable at '+str(width))
     if path.endswith('teacher-roster.html'):
      page.select_option('#rosterClassFilter','test-eng');page.wait_for_timeout(150)
      context_labels=page.locator('#rosterTableBody').locator('.ngis-main-class-label')
      verify(context_labels.count()>0 and OTHER_GRADE in context_labels.first.inner_text(),'English roster substitutes Main Class')
      verify(MAIN_GRADE not in context_labels.first.inner_text(),'Context row still displays Main Class')
     elif path.endswith('student-grades.html'):
      page.goto(args.base+'/'+path+'?dept=english',wait_until='domcontentloaded')
      page.wait_for_function("([s,text])=>document.querySelector(s)?.textContent.includes(text)",arg=[selector,OTHER_GRADE],timeout=12000)
      verify(OTHER_GRADE in page.locator(selector).inner_text(),'English report scope substitutes Main Class')
     elif path.endswith(('student.html','student-profile.html','student-notebook.html')):
      version[0]=2;label[0]=OTHER
      page.evaluate("window.dispatchEvent(new Event('ngis:main-class-changed'))")
      if path.endswith('student-notebook.html'):
       page.wait_for_function("([s,text])=>document.querySelector(s)?.textContent.includes(text)",arg=[selector,OTHER_GRADE],timeout=12000)
       verify(OTHER_GRADE in page.locator(selector).inner_text(),'Main Class change does not refresh live surface')
      else:
       # textContent of the whole surface also contains the collapsed Other
       # Classes panel, so assert against the visible Main Class label only.
       page.wait_for_function("([s,text])=>document.querySelector(s+' .ngis-main-class-label')?.textContent.includes(text)",arg=[selector,OTHER_GRADE],timeout=12000)
       verify(OTHER_GRADE in page.locator(selector).locator('.ngis-main-class-label').first.inner_text(),'Main Class change does not refresh live surface')
     case['status']='passed'
    except Exception as error:
     case.update(status='failed',error=str(error)[:450]);page.screenshot(path=str(args.output/(Path(path).stem+'.png')))
    finally:
     case['runtimeErrors']=errors;case['blockedDependencies']=sorted(deps);report['cases'].append(case);context.close()
     (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
  finally:browser.close()
 report['functional_status']='failed' if any(c['status']=='failed' for c in report['cases']) else 'passed'
 report['status']='failed' if report['functional_status']=='failed' else 'partial' if any(c['runtimeErrors'] or c['blockedDependencies'] for c in report['cases']) else 'passed'
 (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report,indent=2))
 return 1 if report['status']=='failed' else 0
if __name__=='__main__':raise SystemExit(main())
