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
    pg.wait_for_timeout(2500)
    info = pg.evaluate("""() => {
      const out = [];
      let el = document.querySelector('.stp-oc');
      while (el && el !== document.documentElement) {
        const s = getComputedStyle(el); const r = el.getBoundingClientRect();
        out.push({ tag: el.tagName, cls: (el.className||'').toString().slice(0,40), id: el.id, h: Math.round(r.height), scrollH: el.scrollHeight, display: s.display, fd: s.flexDirection, height: s.height, maxH: s.maxHeight, minH: s.minHeight, flex: s.flex, overflow: s.overflowY, align: s.alignItems, justify: s.justifyContent });
        el = el.parentElement;
      }
      return out;
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
