import json, time
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    bad = []
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.on("requestfailed", lambda r: bad.append(("FAILED:" + str(r.failure), r.url)))
    r = ctx.request.post(BASE + "/api/auth/login", data=json.dumps({"email": "student@ngis.edu.kh", "password": "password123"}), headers={"Content-Type": "application/json"})
    print("login status:", r.status)
    d = r.json()["data"]
    pg.add_init_script("localStorage.setItem('ngis_token', %s); localStorage.setItem('ngis_user', %s);" % (json.dumps(d['token']), json.dumps(json.dumps(d['user']))))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(3000)
    print("BAD:", bad[:20])
    info = pg.evaluate("""() => {
      const links = [...document.head.querySelectorAll('link[rel=stylesheet]')].map(l => l.getAttribute('href'));
      const card = document.querySelector('.stp-card');
      const cs = card ? getComputedStyle(card) : null;
      const sheets = [...document.styleSheets].map(s => s.href).filter(Boolean);
      return {
        links,
        hasStitchLink: links.some(l => l && l.includes('student-stitch.css')),
        stitchSheetLoaded: sheets.some(s => s.includes('student-stitch.css')),
        cardBorder: cs ? cs.borderTopWidth + ' ' + cs.borderTopColor : null,
        cardRadius: cs ? cs.borderRadius : null,
        avatar: document.querySelector('.stp-avatar') ? getComputedStyle(document.querySelector('.stp-avatar')).width : null,
      };
    }""")
    print(json.dumps(info, indent=1))
    pg.screenshot(path="scratch/profile-z4/diag-desktop.png", full_page=True)
    ctx.close(); b.close()
