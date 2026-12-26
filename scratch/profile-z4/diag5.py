import json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    r = ctx.request.post(BASE + "/api/auth/login", data=json.dumps({"email": "student@ngis.edu.kh", "password": "password123"}), headers={"Content-Type": "application/json"})
    d = r.json()["data"]
    pg.add_init_script("localStorage.setItem('ngis_token', %s); localStorage.setItem('ngis_user', %s);" % (json.dumps(d['token']), json.dumps(json.dumps(d['user']))))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(2500)
    info = pg.evaluate("""() => {
      const el = document.querySelector('.stp-oc');
      const btn = el.querySelector('.stp-oc-toggle');
      const sr = el.getBoundingClientRect(), br = btn.getBoundingClientRect();
      const s = getComputedStyle(el), bs = getComputedStyle(btn);
      return {
        sectionRect: { t: sr.top, b: sr.bottom, h: sr.height },
        btnRect: { t: br.top, b: br.bottom, h: br.height },
        section: { lineHeight: s.lineHeight, fs: s.fontSize, height: s.height, display: s.display, overflow: s.overflow, borderTop: s.borderTopWidth, scrollH: el.scrollHeight, clientH: el.clientHeight, boxSizing: s.boxSizing, maxH: s.maxHeight, gridArea: s.gridArea, columns: s.columnCount },
        btn: { margin: bs.margin, top: bs.top, pos: bs.position, transform: bs.transform, alignSelf: bs.alignSelf, h: bs.height, minH: bs.minHeight, maxH: bs.maxHeight, boxSizing: bs.boxSizing },
      };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
