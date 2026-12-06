"""Isolated/source regression checks for the three December 6 MVP changes.
No production server import, sockets, external calls or real write workflows.
"""
from concurrent.futures import ThreadPoolExecutor
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'scratch/mvp-source-verification'
PYTESTS=['test_teacher_services_policy.py','test_student_main_class.py','test_page_title_descriptions.py',
         'test_local_browser_policy.py','test_teacher_portal_standards.py','test_teacher_design_source.py','test_responsive_source.py']
NODETESTS=['test_portal_navigation.cjs','test_teacher_controls.cjs','test_student_classes.cjs','test_roster_loading.cjs',
           'test_search_shared.cjs','test_responsive_shared.cjs','test_materials_shared.cjs','test_mobile_nav_regression.cjs',
           'test_upload_feedback.cjs','test_bulk_upload_feedback.cjs','test_news_upload_recovery.cjs','test_upload_rollout.cjs']
def main():
 OUTPUT.mkdir(parents=True,exist_ok=True)
 commands=[(name,[sys.executable,'-m','unittest','discover','-s','tests','-p',name]) for name in PYTESTS]
 commands += [(name,['node','tests/'+name]) for name in NODETESTS]
 commands += [(Path(name).name,[sys.executable,name]) for name in ('tools/check_statusbar.py','tests/portal-routing.test.py','tests/check_ux_copy.py')]
 def run(item):
  name,command=item
  result=subprocess.run(command,cwd=ROOT,env=dict(os.environ,PYTHONPATH=str(ROOT),PYTHONUTF8='1'),capture_output=True,encoding='utf-8',errors='replace',timeout=90)
  (OUTPUT/(name+'.log')).write_text(result.stdout+result.stderr,encoding='utf-8')
  return dict(test=name,status='passed' if result.returncode==0 else 'failed',exit_code=result.returncode)
 with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(run,commands))
 summary={'status':'passed' if all(r['status']=='passed' for r in results) else 'failed','checks':results,'scope':'isolated API and source/VM checks; no browser or physical-device certification'}
 (OUTPUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8');print(json.dumps(summary,indent=2))
 return 0 if summary['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
