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
      const btn = document.querySelector('.stp-oc-toggle');
      const sec = document.querySelector('.stp-oc');
      const g = e => { if(!e) return null; const s = getComputedStyle(e); const r = e.getBoundingClientRect(); return { tag:e.tagName, cls:e.className, text:(e.textContent||'').trim().slice(0,40), disp:s.display, vis:s.visibility, color:s.color, bg:s.backgroundColor, pad:s.padding, h:r.height, w:r.width, fs:s.fontSize, overflow:s.overflow, op:s.opacity, pos:s.position }; };
      return { sec: g(sec), btn: g(btn), title: g(document.querySelector('.stp-oc-title')), meta: g(document.querySelector('.stp-oc-meta')), list: g(document.querySelector('.stp-oc-list')), html: sec ? sec.outerHTML.slice(0,600) : null };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
