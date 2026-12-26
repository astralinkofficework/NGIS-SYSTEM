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
      const base = el.getBoundingClientRect().height;
      const res = [];
      const sheets = [...document.styleSheets];
      for (let i = 0; i < sheets.length; i++) {
        const s = sheets[i];
        let prev;
        try { prev = s.disabled; s.disabled = true; } catch(e) { continue; }
        const h = el.getBoundingClientRect().height;
        s.disabled = prev;
        if (Math.abs(h - base) > 1) res.push({ idx: i, href: (s.href || 'inline').split('/').pop(), h: Math.round(h*100)/100 });
      }
      return { base, res };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
