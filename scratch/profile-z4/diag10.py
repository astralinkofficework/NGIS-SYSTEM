import json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
USER = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "email": "student@ngis.edu.kh", "role": "student", "portal": "student"}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    pg.add_init_script("localStorage.setItem('ngis_token', 'mock-jwt-token-student'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_selector(".stp-id-card", timeout=10000)
    pg.wait_for_timeout(1200)
    info = pg.evaluate("""() => {
      const g = s => { const e = document.querySelector(s); if(!e) return null; const c = getComputedStyle(e); const r = e.getBoundingClientRect(); return { h: Math.round(r.height*100)/100, w: Math.round(r.width), top: Math.round(r.top*100)/100, display: c.display, pad: c.padding, margin: c.margin, minH: c.minHeight, height: c.height, gap: c.gap, rowGap: c.rowGap, gridRows: c.gridTemplateRows, alignContent: c.alignContent, alignItems: c.alignItems, boxSizing: c.boxSizing, lh: c.lineHeight, fs: c.fontSize, flex: c.flex, aspect: c.aspectRatio, overflow: c.overflow }; };
      return { wrap: g('.stp-tabs-wrap'), tabs: g('.stp-tabs'), tab1: g('.stp-tab'), ind: g('.stp-tabs > .ngis-seg-indicator'), wide: g('.stp-info-card--wide') };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
