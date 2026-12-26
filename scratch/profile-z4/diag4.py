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
      const panel = el.parentElement;
      const g = e => { const s = getComputedStyle(e); const r = e.getBoundingClientRect(); return { tag:e.tagName, cls:(e.className||'').toString().slice(0,60), disp:s.display, h:Math.round(r.height*100)/100, w:Math.round(r.width), fs:s.flex, fd:s.flexDirection, pos:s.position, anim:(e.getAnimations? e.getAnimations().length : -1), style:e.getAttribute('style') }; };
      return { el: g(el), panel: g(panel), parent: g(panel.parentElement), kids: [...el.children].map(g), panelKids: [...panel.children].map(g), root: g(document.getElementById('accountSettingsRoot')) };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
