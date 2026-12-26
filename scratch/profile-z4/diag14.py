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
      const base = el.getBoundingClientRect().height;
      const res = [];
      const sheets = [...document.styleSheets];
      for (let i = 0; i < sheets.length; i++) {
        const s = sheets[i]; let prev;
        try { prev = s.disabled; s.disabled = true; } catch(e) { continue; }
        const h = el.getBoundingClientRect().height;
        s.disabled = prev;
        if (Math.abs(h - base) > 1) res.push({ idx: i, href: (s.href || 'inline').split('/').pop(), h: Math.round(h*100)/100 });
      }
      return { base, res, matches: el.matches('.stp-tabs:not(#__stp_a):not(#__stp_b):not(#__stp_c)') };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
