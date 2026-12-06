"""Rendered shared-dock gate for every shell page. Needs a running app/browser.

Optional NGIS_QA_STORAGE_DIR contains per-role Playwright storage files. This
probe reads real pages and changes only temporary UI/viewport state, never data.
"""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
MEASURE = r'''() => {
 const dock=document.getElementById('ngisChipDock'), header=document.getElementById('ngisGlobalNavbar');
 if(!dock)return {missing:true};
 const r=dock.getBoundingClientRect(),cs=getComputedStyle(dock);
 return {height:r.height,left:r.left,right:r.right,bottom:innerHeight-r.bottom,
  hidden:cs.display==='none'||cs.visibility==='hidden'||Number(cs.opacity)===0,
  padding:parseFloat(getComputedStyle(document.body).paddingBottom),
  items:[...dock.querySelectorAll('.ngis-chip-item')].map(e=>e.getBoundingClientRect().height),
  icons:[...dock.querySelectorAll('.ngis-chip-icon svg')].map(e=>e.getBoundingClientRect().width),
  overflow:document.documentElement.scrollWidth-innerWidth,
  header:header?{filter:getComputedStyle(header).filter,backdrop:getComputedStyle(header).backdropFilter,bg:getComputedStyle(header).backgroundColor}:null};
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='http://127.0.0.1:3000')
    parser.add_argument('--output', type=Path, default=ROOT/'scratch/mobile-navigation-browser.json')
    parser.add_argument('--run-id', default=None)
    parser.add_argument('--fail-fast', action='store_true', help='Stop at the first failed or dependency-blocked case.')
    args=parser.parse_args()
    pages=[p for p in (ROOT/'pages').rglob('*.html') if 'layout.js' in p.read_text(encoding='utf-8')]
    summary={'run_id':args.run_id,'status':'running','pages_discovered':len(pages),'pages_tested':0,'cases':[],
             'physical_ios_android_pwa':'not_tested'}
    def save(): args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(summary,indent=2),encoding='utf-8')
    save()
    try:
        from playwright.sync_api import sync_playwright
        from browser_support import launch_browser
        with sync_playwright() as runtime:
            browser=launch_browser(runtime)
            try:
                for relative in pages:
                    role=relative.parts[-2]
                    storage=Path(os.environ.get('NGIS_QA_STORAGE_DIR',''))/(role+'.json')
                    context=browser.new_context(**({'storage_state':str(storage)} if storage.is_file() else {}))
                    page=context.new_page()
                    runtime_errors=[]
                    blocked_dependencies=set()
                    page.on('pageerror',lambda error:runtime_errors.append(str(error).splitlines()[0][:200]))
                    def dependency_failed(request):
                        url=urlparse(request.url)
                        if request.resource_type in ('script','stylesheet','font') and url.netloc!=urlparse(args.base).netloc:
                            blocked_dependencies.add(url.scheme+'://'+url.netloc+url.path)
                    page.on('requestfailed',dependency_failed)
                    path=relative.relative_to(ROOT).as_posix()
                    for width,height in [(320,700),(375,812),(390,844),(430,932),(768,1024),(1024,768),(844,390),(1025,844)]:
                        record={'page':path,'width':width,'height':height,'checks':0}
                        runtime_errors.clear();blocked_dependencies.clear()
                        try:
                            page.set_viewport_size({'width':width,'height':height})
                            page.goto(args.base+'/'+path,wait_until='domcontentloaded',timeout=15000)
                            page.wait_for_function("window.NGISChipNav && window.NGIS_MODAL && document.getElementById('ngisChipDock')",timeout=10000)
                            page.wait_for_timeout(300)
                            def verify(condition,message):
                                if not condition:raise AssertionError(message)
                                record['checks']+=1
                            def measure():return page.evaluate(MEASURE)
                            m=measure()
                            verify(not m.get('missing'),'Shared dock missing')
                            if width>1024 or height<=480:
                                verify(m['hidden'],'Dock should be hidden on desktop/short landscape')
                            else:
                                verify(not m['hidden'],'Dock unexpectedly hidden')
                                verify(abs(m['height']-64)<1,'Dock height differs from 64px')
                                verify(all(abs(h-48)<1 for h in m['items']),'Item height differs from 48px')
                                verify(all(abs(w-24)<1 for w in m['icons']),'Icon size differs from 24px')
                                verify(m['left']>=15 and m['right']<=width-15,'Dock crosses 16px margin')
                                verify(m['overflow']<=1,'Page horizontal overflow')
                                verify(m['padding']>=m['height']+m['bottom']+15,'Insufficient content clearance')
                                if m['header']:
                                    verify(m['header']['filter']=='none' and m['header']['backdrop']=='none','Mobile header has a filter')
                                for index in range(len(m['items'])):
                                    # Exercise each real route state without invoking page navigation or writes.
                                    page.evaluate('''index => {
                                      const original=location.href;
                                      const target=document.querySelectorAll('#ngisChipDock .ngis-chip-item')[index].href;
                                      history.replaceState(history.state,'',target);
                                      NGISChipNav.syncRoute(target);
                                      history.replaceState(history.state,'',original);
                                    }''',index)
                                    page.wait_for_timeout(300)
                                    verify(abs(measure()['height']-64)<1,'Active destination resized dock')
                                page.evaluate('window.scrollTo(0,document.scrollingElement.scrollHeight)')
                                page.wait_for_timeout(150)
                                verify(abs(measure()['bottom']-m['bottom'])<1,'Scrolling moved the fixed dock')
                                page.evaluate("document.documentElement.style.setProperty('--ngis-sa-bottom','34px')")
                                page.wait_for_timeout(150)
                                verify(abs(measure()['bottom']-50)<1,'Safe area is missing or duplicated')
                                verify(abs(measure()['padding']-130)<1,'Body safe-area clearance is not applied once')
                                page.evaluate('''() => {
                                  const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;z-index:999999;background:white';
                                  overlay.setAttribute('role','dialog');overlay.innerHTML='<section tabindex="-1">Navigation QA popup</section>';
                                  document.body.appendChild(overlay);
                                  window.__navQA={overlay,handle:NGIS_MODAL.adopt(overlay,{box:overlay.firstElementChild,autoFocus:false})};
                                }''')
                                page.wait_for_timeout(300)
                                verify(measure()['hidden'],'Shared popup did not hide dock')
                                page.evaluate("__navQA.handle.release();__navQA.overlay.remove();document.documentElement.style.removeProperty('--ngis-sa-bottom')")
                                page.wait_for_timeout(300)
                                verify(not measure()['hidden'] and abs(measure()['height']-64)<1,'Closing popup did not restore compact dock')
                            record['status']='passed'
                        except Exception as error:
                            record.update(status='failed',error=str(error)[:500])
                        record['runtimeErrors']=list(runtime_errors)
                        record['blockedDependencies']=sorted(blocked_dependencies)
                        if record['status']=='passed' and (runtime_errors or blocked_dependencies):
                            record.update(status='blocked' if blocked_dependencies else 'failed',error='Runtime/dependency checks did not pass.')
                        summary['cases'].append(record);save()
                        if args.fail_fast and record['status']!='passed':break
                    summary['pages_tested']+=1;save();context.close()
                    if args.fail_fast and summary['cases'][-1]['status']!='passed':break
            finally:browser.close()
        states=[c['status'] for c in summary['cases']]
        summary['status']='failed' if not states or 'failed' in states else 'blocked' if 'blocked' in states else 'passed'
    except Exception as error:
        summary.update(status='blocked',error=str(error)[:500])
    save()
    print(json.dumps({k:v for k,v in summary.items() if k!='cases'}))
    return 0 if summary['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
