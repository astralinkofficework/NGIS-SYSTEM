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
      const check = (rules, href) => {
        for (const rule of rules) {
          if (rule.cssRules) { try { check(rule.cssRules, href); } catch(e){} continue; }
          if (!rule.selectorText) continue;
          const st = rule.style;
          const keys = ['height','max-height','min-height','flex','flex-shrink','overflow','contain','content-visibility','display','aspect-ratio'];
          let has = false;
          for (const k of keys) if (st.getPropertyValue(k)) has = true;
          if (!has) continue;
          try { if (el.matches(rule.selectorText)) out.push({ href: (href||'').split('/').pop(), sel: rule.selectorText.slice(0,140), css: keys.map(k => k + ':' + st.getPropertyValue(k)).filter(x => !x.endsWith(':')).join('; ') }); } catch(e){}
        }
      };
      for (const s of document.styleSheets) { try { check(s.cssRules, s.href); } catch(e){} }
      const s = getComputedStyle(el);
      return { matched: out, h: s.height, maxH: s.maxHeight, minH: s.minHeight, flex: s.flex, alignSelf: s.alignSelf, contain: s.contain };
    }""")
    print(json.dumps(info, indent=1)[:4000])
    ctx.close(); b.close()
