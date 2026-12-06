"""Render the real shared navigation against every shell page's local CSS.

No server, API mocking, user records or production writes. These are rendered
component/style tests; they do not certify complete application journeys.
"""
import argparse
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT=Path(__file__).resolve().parents[1]
VIEWPORTS=[(320,700),(375,812),(390,844),(430,932),(768,1024),(1024,768),(844,390),(1025,844)]
ROLES=['student','teacher','principal','admin','superadmin','staff']


def css_text(path,stack=()):
    path=path.resolve()
    if path in stack or not path.is_relative_to(ROOT) or not path.is_file():return ''
    source=path.read_text(encoding='utf-8')
    def imported(match):
        target=match.group(1)
        if target.startswith(('http:','https:','//','data:')):return ''
        local=ROOT/target.lstrip('/') if target.startswith('/') else path.parent/target.split('?')[0]
        return css_text(local,(*stack,path))
    return re.sub(r'@import\s+(?:url\(\s*)?[\'"]([^\'"]+)[\'"]\s*\)?\s*;',imported,source)


def page_css(page):
    source=page.read_text(encoding='utf-8');chunks=[]
    for match in re.finditer(r'<link\b[^>]*>|<style\b[^>]*>([\s\S]*?)</style>',source,re.I):
        if match.group(1) is not None:chunks.append(match.group(1));continue
        tag=match.group(0)
        if not re.search(r'rel=[\'"]stylesheet[\'"]',tag,re.I):continue
        href=re.search(r'href=[\'"]([^\'"]+)[\'"]',tag,re.I)
        if not href:continue
        ref=urlparse(href.group(1))
        if ref.scheme or ref.netloc:continue
        local=ROOT/unquote(ref.path).lstrip('/') if ref.path.startswith('/') else page.parent/unquote(ref.path)
        chunks.append(css_text(local))
    for name in ['mobile-shell.css','navbar.css','bottom-nav.css','ui-states.css','action-icons.css','teacher-portal.css','status-badges.css','compact-tables.css','sticky-layout.css']:
        chunks.append(css_text(ROOT/'assets/css'/name))
    return '\n'.join(chunks)


CHECK=r'''async ({short,desktop}) => {
 const settle=()=>new Promise(resolve=>{
   const frames=()=>requestAnimationFrame(()=>requestAnimationFrame(resolve));
   matchMedia('(prefers-reduced-motion: reduce)').matches?frames():setTimeout(frames,300);
 });
 await settle();
 const failures=[],checks=[];const check=(value,name)=>{checks.push(name);if(!value)failures.push(name)};
 const dock=document.getElementById('ngisChipDock');
 check(!!dock,'mounted');if(!dock)return {checks:checks.length,failures};
 const measure=()=>{const r=dock.getBoundingClientRect(),s=getComputedStyle(dock);return {r,s,hidden:s.display==='none'||s.visibility==='hidden'||+s.opacity===0}};
 let m=measure();
 if(short||desktop){check(m.hidden,'desktop/short landscape hidden');check(parseFloat(getComputedStyle(document.body).paddingBottom)===0,'hidden clearance released');return {checks:checks.length,failures};}
 check(!m.hidden,'mobile dock visible');
 const validate=label=>{
   const {r}=measure(),track=dock.firstElementChild.getBoundingClientRect();
   check(Math.abs(r.height-64)<.5,label+': dock 64px');
   check(r.left>=15.5&&r.right<=innerWidth-15.5,label+': 16px horizontal clearance');
   for(const a of dock.querySelectorAll('.ngis-chip-item')){
     const ar=a.getBoundingClientRect(),icon=a.querySelector('svg').getBoundingClientRect();
     check(Math.abs(ar.height-48)<.5,label+': item 48px');
     check(Math.abs(icon.width-24)<.5&&Math.abs(icon.height-24)<.5,label+': icon 24px');
     check(ar.left>=track.left-1&&ar.right<=track.right+1,label+': no item overflow');
     check(Math.abs((icon.top+12)-(r.top+32))<1,label+': icon vertically centered');
   }
 };
 validate('initial');
 check(Math.abs((innerHeight-m.r.bottom)-16)<.5,'16px bottom spacing');
 check(Math.abs(parseFloat(getComputedStyle(document.body).paddingBottom)-96)<.5,'body reserves dock once');
 for(const a of [...dock.querySelectorAll('.ngis-chip-item')]){a.click();await settle();validate('active '+a.dataset.id);}
 window.scrollTo(0,document.scrollingElement.scrollHeight);await settle();validate('scrolled');
 check(Math.abs((innerHeight-measure().r.bottom)-16)<.5,'fixed during scrolling');
 document.documentElement.style.setProperty('--ngis-sa-bottom','34px');
 await settle();
 check(Math.abs((innerHeight-measure().r.bottom)-50)<.5,'single safe-area offset');
 check(Math.abs(parseFloat(getComputedStyle(document.body).paddingBottom)-130)<.5,'single safe-area reservation');
 const safeDebug={padding:getComputedStyle(document.body).paddingBottom,rootClearance:getComputedStyle(document.documentElement).getPropertyValue('--ngis-dock-clearance'),bodyClearance:getComputedStyle(document.body).getPropertyValue('--ngis-dock-clearance')};
 const header=document.getElementById('ngisGlobalNavbar');
 for(const el of [header,...header.querySelectorAll('.ngis-nav-row')]){const s=getComputedStyle(el);check(s.filter==='none'&&s.backdropFilter==='none','header remains sharp');}
 const overlay=document.createElement('div');overlay.setAttribute('role','dialog');overlay.style.cssText='position:fixed;inset:0;background:white;z-index:999999';
 overlay.innerHTML='<section tabindex="-1">Navigation test</section>';document.body.append(overlay);
 const owner=NGIS_MODAL.adopt(overlay,{box:overlay.firstElementChild,autoFocus:false});
 await settle();
 check(measure().hidden,'shared popup hides dock');
 check(parseFloat(getComputedStyle(document.body).paddingBottom)===0,'popup releases clearance');
 const popupDebug={padding:getComputedStyle(document.body).paddingBottom,classes:document.body.className};
 owner.release();overlay.remove();
 await settle();
 check(!measure().hidden,'close restores dock despite retained modal.show');validate('restored');
 document.documentElement.style.removeProperty('--ngis-sa-bottom');
 await settle();
 check(Math.abs(parseFloat(getComputedStyle(document.body).paddingBottom)-96)<.5,'restored normal clearance');
 return {checks:checks.length,failures,diagnostic:failures.length?{safeDebug,popupDebug}:undefined};
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'scratch/navigation-style-browser')
    parser.add_argument('--limit',type=int,default=None,help='Diagnostic subset; never reports a full pass.')
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    pages=sorted(p for p in (ROOT/'pages').rglob('*.html') if 'layout.js' in p.read_text(encoding='utf-8'))
    fixtures=[]
    for page in pages:
        role=page.parent.name
        fixtures.extend((page,r) for r in (ROLES if role=='shared' else [role]))
    # The administrator shell also hosts these two supported roles.
    fixtures.extend((ROOT/'pages/admin/admin.html',r) for r in ['superadmin','staff'])
    requested=len(fixtures)
    if args.limit is not None:fixtures=fixtures[:args.limit]
    summary={'status':'running','scope':'rendered navigation components with real page CSS; no full-app journeys',
             'pages_discovered':len(pages),'fixtures_tested':0,'checks':0,'cases':[]}
    def save(): (args.output/'results.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    save()
    layout=(ROOT/'assets/js/layout.js').read_text(encoding='utf-8')
    lock=layout[layout.index('  var viewportScrollLock ='):layout.index('  /* Hard release on real navigation')]
    modal=(ROOT/'assets/js/modal-system.js').read_text(encoding='utf-8')
    chips=(ROOT/'assets/js/chip-nav.js').read_text(encoding='utf-8')
    try:
        from playwright.sync_api import sync_playwright
        from browser_support import launch_browser
        with sync_playwright() as runtime:
            browser=launch_browser(runtime)
            try:
                context=browser.new_context(reduced_motion='reduce',viewport={'width':390,'height':844})
                for index,(source,role) in enumerate(fixtures):
                    page=context.new_page()
                    page.set_viewport_size({'width':390,'height':844})
                    css=page_css(source).replace('</style','<\\/style')
                    fixture='<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>'+css+'</style><link rel="stylesheet" href="data:text/css,/*bottom-nav.css*/"></head><body data-role="'+escape(role)+'"><header id="ngisGlobalNavbar" class="ngis-navbar"><div class="ngis-nav-row" style="backdrop-filter:blur(9px)">Navigation test</div></header><main style="min-height:1800px">Navigation stylesheet verification</main><div class="modal show" style="display:none!important">Closed retained modal</div></body></html>'
                    try:
                        # A reserved test origin permits the component's normal language
                        # storage. Deliver only the fixture; no external requests leave Chrome.
                        page.route('**/*',lambda route,request,body=fixture: route.fulfill(status=200,content_type='text/html',body=body) if request.is_navigation_request() else route.fulfill(status=404,body=''))
                        page.goto('http://ngis-navigation.test/'+source.relative_to(ROOT).as_posix(),wait_until='load',timeout=10000)
                        page.evaluate("document.addEventListener('click',e=>e.preventDefault(),true)")
                        page.add_script_tag(content=lock);page.add_script_tag(content=modal);page.add_script_tag(content=chips)
                        page.wait_for_selector('#ngisChipDock',state='attached',timeout=5000)
                        dimensions=[(w,h,'reduce') for w,h in VIEWPORTS]
                        if source.name in ['student.html','teacher-roster.html','principal.html','admin.html']:
                            dimensions.append((390,844,'no-preference'))
                        for width,height,motion in dimensions:
                            page.emulate_media(reduced_motion=motion)
                            page.set_viewport_size({'width':width,'height':height})
                            # Existing runtime hides short viewports; real browser resize events are async.
                            page.evaluate("window.dispatchEvent(new Event('resize'))")
                            result=page.evaluate(CHECK,{'short':height<=480,'desktop':width>1024})
                            record={'page':source.relative_to(ROOT).as_posix(),'role':role,'width':width,'height':height,'motion':motion,**result}
                            summary['checks']+=result['checks'];summary['cases'].append(record)
                            if not result['failures'] and source.name in ['teacher-roster.html','student.html'] and width in [320,390]:
                                page.screenshot(path=str(args.output/f'verified-{role}-{width}.png'))
                            if result['failures'] and sum(bool(c.get('failures')) for c in summary['cases'])<=6:
                                page.screenshot(path=str(args.output/f'failure-{index}-{width}.png'))
                        summary['fixtures_tested']+=1
                    except Exception as error:
                        summary['cases'].append({'page':source.relative_to(ROOT).as_posix(),'role':role,'failures':[str(error)[:450]],'checks':0})
                    finally:page.close();save()
                    if index%10==0:print(f"Checked {index+1}/{len(fixtures)} page/role CSS fixtures",flush=True)
                context.close()
            finally:browser.close()
        summary['status']='failed' if not summary['cases'] or any(c.get('failures') for c in summary['cases']) else 'passed' if len(fixtures)==requested else 'partial'
    except Exception as error:summary.update(status='blocked',error=str(error)[:500])
    save();print(json.dumps({k:v for k,v in summary.items() if k!='cases'}),flush=True)
    return 0 if summary['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
