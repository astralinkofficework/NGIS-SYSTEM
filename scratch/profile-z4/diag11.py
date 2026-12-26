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
    pg.wait_for_selector(".stp-tabs", timeout=10000)
    pg.wait_for_timeout(1200)
    info = pg.evaluate("""() => {
      const el = document.querySelector('.stp-tabs');
      const out = [];
      const walk = (rules, href) => {
        for (const rule of rules) {
          if (rule.styleSheet) { try { walk(rule.styleSheet.cssRules, rule.styleSheet.href || href); } catch(e){} continue; }
          if (rule.cssRules) { walk(rule.cssRules, href); continue; }
          if (!rule.selectorText) continue;
          let m = false;
          try { m = el.matches(rule.selectorText); } catch(e) {}
          if (!m) continue;
          const st = rule.style; const decl = [];
          for (let i = 0; i < st.length; i++) { const p = st[i]; decl.push(p + ':' + st.getPropertyValue(p)); }
          const joined = decl.join('; ');
          if (/height|padding|gap|align/.test(joined)) out.push({ href: (href||'').split('/').pop(), sel: rule.selectorText.slice(0, 120), decl: joined.slice(0, 200) });
        }
      };
      for (const s of document.styleSheets) { try { walk(s.cssRules, s.href); } catch(e){} }
      return { inline: el.getAttribute('style'), out };
    }""")
    print(json.dumps(info, indent=1)[:4000])
    ctx.close(); b.close()
