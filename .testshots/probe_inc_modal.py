import json, sys
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:3000'
URL = BASE + '/pages/teacher/teacher-incident-reports.html?probe=modal'
VPS = [(320,568),(375,667),(390,844),(430,932),(768,1024),(1024,768),(1280,800),(1440,900),(1920,1080),(390,480)]

results = []
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for w,h in VPS:
        ctx = browser.new_context(viewport={'width':w,'height':h})
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(URL, wait_until='networkidle', timeout=30000)
        page.wait_for_selector('.inc-card', timeout=15000)
        page.click('#btnCreateIncidentReport')
        page.wait_for_timeout(500)
        data = page.evaluate('''() => {
          const o = document.getElementById('incCreateModal');
          const c = o.querySelector('.inc-modal-card');
          const head = o.querySelector('.inc-modal-head');
          const body = o.querySelector('.inc-modal-body');
          const foot = o.querySelector('.inc-modal-foot');
          const scrim = o.querySelector('.inc-modal-backdrop');
          const r = (el) => { const b = el.getBoundingClientRect(); return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),bottom:Math.round(b.bottom)}; };
          const cs = getComputedStyle(c), fs = getComputedStyle(foot), ss = getComputedStyle(scrim);
          const dock = document.getElementById('ngisChipDock');
          const db = dock ? dock.getBoundingClientRect() : null;
          return {
            open: o.classList.contains('is-open') && o.classList.contains('is-visible'),
            opacity: cs.opacity, radius: cs.borderRadius, maxW: cs.maxWidth,
            overlay: r(o), card: r(c), head: r(head), body: r(body), foot: r(foot),
            scrim: {w:Math.round(scrim.getBoundingClientRect().width), h:Math.round(scrim.getBoundingClientRect().height), op:ss.opacity, bg:ss.backgroundColor},
            bodyScrolls: body.scrollHeight > body.clientHeight,
            footPadBottom: fs.paddingBottom,
            dockVisible: db ? (db.width > 0 && getComputedStyle(dock).display !== 'none') : false,
            dockRect: db ? {y:Math.round(db.y), h:Math.round(db.height)} : null,
            scrollLocked: getComputedStyle(document.body).overflow,
            bodyCls: document.body.className,
            overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
            inputFont: getComputedStyle(o.querySelector('#incFieldTitle')).fontSize,
            vw: window.innerWidth, vh: window.innerHeight,
          };
        }''')
        data['vp'] = f'{w}x{h}'
        data['errors'] = errs
        results.append(data)
        ctx.close()
    browser.close()
print(json.dumps(results, indent=1))