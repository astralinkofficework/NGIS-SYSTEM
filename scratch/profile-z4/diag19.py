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
    pg.click("#stpOtherClassesBtn")
    pg.wait_for_timeout(600)
    print(json.dumps(pg.evaluate("""() => {
      const oc = document.querySelector('.stp-oc'); const list = document.querySelector('.stp-oc-list'); const btn = document.querySelector('#stpOtherClassesBtn');
      const r = e => { const b = e.getBoundingClientRect(); const s = getComputedStyle(e); return { h: b.height, top: b.top, disp: s.display, pos: s.position, vis: s.visibility, op: s.opacity, flex: s.flex, maxH: s.maxHeight, overflow: s.overflow }; };
      return { oc: r(oc), list: r(list), btn: r(btn), open: btn.getAttribute('aria-expanded'), hidden: list.hasAttribute('hidden'), rows: list.children.length, listStyle: list.getAttribute('style') };
    }"""), indent=1))
    pg.screenshot(path="scratch/profile-z4/diag-desktop-oc.png", full_page=True)
    ctx.close(); b.close()
