import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"

def login(ctx):
    r = ctx.request.post(BASE + "/api/auth/login", data=json.dumps({"email": "student@ngis.edu.kh", "password": "password123"}), headers={"Content-Type": "application/json"})
    return r.json()["data"]

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    for name, w, h, mobile in [("desktop", 1440, 1000, False), ("tablet", 768, 1000, False), ("mobile", 390, 844, True)]:
        ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=mobile, has_touch=mobile)
        pg = ctx.new_page()
        errors = []
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        d = login(ctx)
        pg.goto(BASE + "/index.html", wait_until="domcontentloaded")
        pg.evaluate("(d) => { localStorage.setItem('ngis_token', d.token); localStorage.setItem('ngis_user', JSON.stringify(d.user)); }", d)
        pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=f"scratch/profile-z4/after-{name}.png", full_page=True)
        info = pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const r = e => e ? e.getBoundingClientRect().toJSON() : null;
          const cs = e => e ? getComputedStyle(e) : null;
          const root = q('#accountSettingsRoot');
          return {
            scrollW: document.documentElement.scrollWidth, vw: innerWidth,
            h1: q('.stp-title') ? { t: q('.stp-title').textContent, fs: cs(q('.stp-title')).fontSize, lh: cs(q('.stp-title')).lineHeight, ff: cs(q('.stp-title')).fontFamily } : null,
            idCard: r(q('.stp-id-card')),
            avatar: r(q('.stp-avatar')),
            name: q('.stp-name') ? { t: q('.stp-name').textContent, fs: cs(q('.stp-name')).fontSize } : null,
            sub: q('.stp-sub') ? { t: q('.stp-sub').innerText, fs: cs(q('.stp-sub')).fontSize } : null,
            pill: q('.stp-pill') ? { bg: cs(q('.stp-pill')).backgroundColor, c: cs(q('.stp-pill')).color, r: r(q('.stp-pill')) } : null,
            tabs: q('.stp-tabs') ? { r: r(q('.stp-tabs')), ind: q('.ngis-seg-indicator') ? { bg: cs(q('.ngis-seg-indicator')).backgroundColor, r: r(q('.ngis-seg-indicator')) } : null } : null,
            cards: [...document.querySelectorAll('.stp-info-card')].map(e => ({ t: e.querySelector('.stp-card-title')?.textContent, r: r(e) })),
            oc: q('.stp-oc') ? { r: r(q('.stp-oc')), rows: [...document.querySelectorAll('.stp-oc-row')].map(e => e.innerText.replace(/\\n/g,' | ')) } : null,
            btn: q('.stp-change-photo') ? { r: r(q('.stp-change-photo')), fs: cs(q('.stp-change-photo')).fontSize, bg: cs(q('.stp-change-photo')).backgroundColor } : null,
            rootHTMLlen: root ? root.innerHTML.length : 0,
          };
        }""")
        print("==", name, "==")
        print(json.dumps(info, indent=1)[:2600])
        print("ERRORS:", errors[:5])
        ctx.close()
    b.close()
