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
      const out = [];
      const sheet = [...document.styleSheets].find(s => (s.href||'').endsWith('app.css'));
      const walk = (rules) => {
        for (const rule of rules) {
          if (rule.cssRules) { walk(rule.cssRules); continue; }
          if (!rule.selectorText) continue;
          let m = false;
          try { m = el.matches(rule.selectorText); } catch(e) {}
          if (!m) continue;
          const st = rule.style;
          const decl = [];
          for (let i = 0; i < st.length; i++) { const p = st[i]; decl.push(p + ':' + st.getPropertyValue(p)); }
          out.push({ sel: rule.selectorText.slice(0, 200), decl: decl.join('; ').slice(0, 300) });
        }
      };
      walk(sheet.cssRules);
      return out;
    }""")
    print(json.dumps(info, indent=1)[:5000])
    ctx.close(); b.close()
