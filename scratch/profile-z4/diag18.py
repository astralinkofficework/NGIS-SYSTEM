import json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
USER = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "email": "student@ngis.edu.kh", "role": "student", "portal": "student"}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 390, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script("localStorage.setItem('ngis_token', 'mock-jwt-token-student'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_selector(".stp-id-card", timeout=10000)
    pg.wait_for_timeout(1200)
    info = pg.evaluate("""() => {
      const rows = [...document.querySelectorAll('.stp-dl--3 .stp-row')];
      return rows.map(r => { const s = getComputedStyle(r); const dt = r.querySelector('dt'); const dd = r.querySelector('dd');
        return { cls: r.className, disp: s.display, fd: s.flexDirection, ai: s.alignItems, jc: s.justifyContent, ta: s.textAlign,
          dt: { t: dt.textContent, ta: getComputedStyle(dt).textAlign, w: dt.getBoundingClientRect().width, x: dt.getBoundingClientRect().x },
          dd: { t: dd.innerText, ta: getComputedStyle(dd).textAlign, w: dd.getBoundingClientRect().width, x: dd.getBoundingClientRect().x },
          rowRect: r.getBoundingClientRect().toJSON() };
      });
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
