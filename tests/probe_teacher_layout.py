"""Teacher-only rendered layout matrix. Requires a running authorized dev session.

Never creates screenshot baselines or reports a skipped page as verified.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from audit_teacher_design import discover


MEASURE=r'''() => {
  const visible=el=>{const r=el.getBoundingClientRect(),s=getComputedStyle(el);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none';};
  const teacher=document.body.dataset.role==='teacher'||document.body.dataset.portal==='teacher';
  const boundary=document.querySelector('.tp-workspace,.tw-shell,#annPortal');
  const controls=[...document.querySelectorAll('.tp-input,.tp-select,.tp-textarea')].filter(visible).filter(el=>!el.closest('.ngis-search,.tp-search-box'));
  const main=document.querySelector('main,.main');
  const titles=main?[...main.querySelectorAll('h1')].filter(visible):[];
  const cards=[...document.querySelectorAll('.tp-kpi-card,.tw-stat')].filter(visible);
  const mobile=innerWidth<=1024;
  const menus=[...document.querySelectorAll('[data-action="toggle-sidebar"]')].filter(visible);
  return {teacher,url:location.href,titleCount:titles.length,overflow:document.documentElement.scrollWidth-innerWidth,
    gutter:getComputedStyle(document.body).getPropertyValue('--tp-page-gutter').trim(),
    boundary:boundary?{width:boundary.getBoundingClientRect().width,paddingLeft:getComputedStyle(boundary).paddingLeft,paddingRight:getComputedStyle(boundary).paddingRight}:null,
    controls:controls.map(el=>({id:el.id,tag:el.tagName,height:el.getBoundingClientRect().height,font:getComputedStyle(el).fontSize,radius:getComputedStyle(el).borderRadius})),
    kpis:cards.map(el=>({height:el.getBoundingClientRect().height,minHeight:getComputedStyle(el).minHeight})),
    hamburger:!mobile||menus.some(el=>el.getAttribute('aria-label')==='Open menu'),
    weights:titles.map(el=>Number(getComputedStyle(el).fontWeight)),
    scrollLocked:document.body.classList.contains('ngis-viewport-lock')||getComputedStyle(document.body).position==='fixed'};
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default='http://127.0.0.1:8933')
    parser.add_argument('--output',type=Path,default=ROOT/'scratch'/('teacher-layout-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')))
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    inventory=discover()
    pages=[p['page'] for p in inventory['teacher_pages']]
    pages+=sorted(set(inventory['shared_targets']+inventory['shared_registry_candidates'])-{'pages/shared/access-denied.html'})
    summary={'status':'running','pages_discovered':len(pages),'pages_tested':0,'physical_devices':'not_tested','results':[]}
    def save(): (args.output/'results.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    try:
        with urllib.request.urlopen(args.base+'/api/health',timeout=3) as response:
            if response.status!=200:raise RuntimeError('Application health check failed')
        from playwright.sync_api import sync_playwright
        from browser_support import launch_browser
        with sync_playwright() as runtime:
            browser=launch_browser(runtime)
            try:
                viewports=[(width,844) for width in [320,375,390,430,768,1024,1280,1440,1920]]+[(844,390)]
                for width,height in viewports:
                    for path in pages:
                        page=browser.new_page(viewport={'width':width,'height':height})
                        errors=[]
                        page.on('pageerror',lambda error:errors.append(str(error)))
                        record={'page':path,'width':width,'height':height}
                        try:
                            query='?portal=teacher' if '/shared/' in path else ''
                            page.goto(args.base+'/'+path+query,wait_until='domcontentloaded',timeout=20000)
                            page.wait_for_timeout(900)
                            record.update(page.evaluate(MEASURE))
                            problems=[]
                            if not record['teacher']:problems.append('Teacher session/context not available')
                            else:
                                if record['overflow']>1:problems.append('Page horizontal overflow')
                                if record['titleCount']!=1:problems.append('Expected one visible page H1')
                                if not record['hamburger']:problems.append('Mobile menu button missing')
                                if record['scrollLocked']:problems.append('Residual background scroll lock')
                                if any(weight>500 for weight in record['weights']):problems.append('Heading exceeds medium weight')
                                gutter=12 if width<375 else 16 if width<=640 else 20 if width<=1024 else 24 if width<1440 else 32
                                if record['boundary'] and (float(record['boundary']['paddingLeft'][:-2])!=gutter or float(record['boundary']['paddingRight'][:-2])!=gutter):problems.append('Content gutter mismatch')
                                for control in record['controls']:
                                    if control['tag']!='TEXTAREA' and abs(control['height']-44)>1:problems.append('Control height: '+control['id'])
                                    if control['font']!=('16px' if width<=1024 else '14px'):problems.append('Control font: '+control['id'])
                                if any(card['height']<79 for card in record['kpis']):problems.append('KPI below compact minimum')
                            record['problems']=problems+errors
                            record['status']='blocked' if not record['teacher'] else 'failed' if record['problems'] else 'passed'
                            if width in [390,1440] or record['problems']:
                                name=path.replace('/','__')+f'-{width}.png'
                                page.screenshot(path=str(args.output/name))
                                record['screenshot']=name
                            if record['teacher']:summary['pages_tested']+=1
                        except Exception as error:record.update(status='blocked',reason=str(error))
                        finally:page.close()
                        summary['results'].append(record);save()
            finally:browser.close()
        states=[record['status'] for record in summary['results']]
        summary['status']='failed' if 'failed' in states else 'blocked' if 'blocked' in states else 'passed'
    except Exception as error:summary.update(status='blocked',reason=str(error))
    save();print(str(args.output/'results.json'))
    return 0 if summary['status']=='passed' else 1 if summary['status']=='failed' else 2


if __name__=='__main__':raise SystemExit(main())
