import json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
USER = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "email": "student@ngis.edu.kh", "role": "student", "portal": "student"}
OUT = "scratch/profile-z4"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.add_init_script("localStorage.setItem('ngis_token', 'mock-jwt-token-student'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_selector(".stp-id-card", timeout=10000)
    pg.wait_for_timeout(1200)

    def metrics():
        return pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const r = e => e ? e.getBoundingClientRect().toJSON() : null;
          const cs = e => e ? getComputedStyle(e) : null;
          const ind = q('.stp-tabs > .ngis-seg-indicator');
          return {
            vw: innerWidth, docW: document.documentElement.scrollWidth, bodyW: document.body.scrollWidth,
            h1: q('.stp-title') ? cs(q('.stp-title')).fontSize + '/' + cs(q('.stp-title')).lineHeight : null,
            card: q('.stp-id-card') ? [cs(q('.stp-id-card')).borderTopWidth, cs(q('.stp-id-card')).borderRadius, cs(q('.stp-id-card')).padding] : null,
            avatar: q('.stp-avatar') ? cs(q('.stp-avatar')).width : null,
            name: q('.stp-name') ? cs(q('.stp-name')).fontSize + '/' + cs(q('.stp-name')).lineHeight : null,
            sub: q('.stp-sub') ? q('.stp-sub').innerText.replace(/\\n/g,' ') + ' @' + cs(q('.stp-sub')).fontSize : null,
            pill: q('.stp-pill') ? [cs(q('.stp-pill')).backgroundColor, cs(q('.stp-pill')).color, cs(q('.stp-pill')).fontSize] : null,
            tabs: q('.stp-tabs') ? { rect: r(q('.stp-tabs')), bg: cs(q('.stp-tabs')).backgroundColor, radius: cs(q('.stp-tabs')).borderRadius } : null,
            indicator: ind ? { bg: cs(ind).backgroundColor, rect: r(ind), radius: cs(ind).borderRadius } : null,
            activeTab: q('.stp-tab.active') ? { color: cs(q('.stp-tab.active')).color, text: q('.stp-tab.active').innerText.trim(), rect: r(q('.stp-tab.active')) } : null,
            cards: [...document.querySelectorAll('.stp-info-card')].map(e => ({ t: e.querySelector('.stp-card-title').textContent, w: Math.round(r(e).width), h: Math.round(r(e).height), pad: cs(e).padding })),
            oc: q('.stp-oc') ? { h: Math.round(r(q('.stp-oc')).height), btnH: Math.round(r(q('.stp-oc-toggle')).height), meta: q('.stp-oc-meta').innerText.replace(/\\n/g,' '), open: q('.stp-oc-toggle').getAttribute('aria-expanded'), rows: [...document.querySelectorAll('.stp-oc-row')].map(e => e.innerText.replace(/\\n/g,' | ')) } : null,
            btn: q('.stp-change-photo') ? { w: Math.round(r(q('.stp-change-photo')).width), h: Math.round(r(q('.stp-change-photo')).height), fs: cs(q('.stp-change-photo')).fontSize, bg: cs(q('.stp-change-photo')).backgroundColor } : null,
            editBtn: q('.stp-edit-btn') ? { fs: cs(q('.stp-edit-btn')).fontSize, bg: cs(q('.stp-edit-btn')).backgroundColor } : null,
            rows: [...document.querySelectorAll('.stp-row')].slice(0,4).map(e => ({ dt: e.querySelector('dt').textContent, dd: e.querySelector('dd').innerText, disp: cs(e).display })),
          };
        }""")

    for name, w in [("desktop", 1440), ("tablet", 768), ("mobile", 390), ("small", 320)]:
        pg.set_viewport_size({"width": w, "height": 1000})
        pg.wait_for_timeout(700)
        pg.screenshot(path=f"{OUT}/v-{name}.png", full_page=True)
        print("==", name, "==")
        print(json.dumps(metrics(), indent=1))

    # Interaction: Other Classes toggle (at mobile width 390)
    pg.set_viewport_size({"width": 390, "height": 1000})
    pg.wait_for_timeout(400)
    pg.click("#stpOtherClassesBtn")
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/v-mobile-oc-open.png", full_page=True)
    print("OC OPEN:", pg.evaluate("() => ({ open: document.querySelector('#stpOtherClassesBtn').getAttribute('aria-expanded'), hidden: document.querySelector('#stpOtherClassesList').hasAttribute('hidden'), h: document.querySelector('.stp-oc').getBoundingClientRect().height })"))

    # Interaction: Activity Logs tab
    pg.click("#acTab-activity")
    pg.wait_for_timeout(1200)
    pg.screenshot(path=f"{OUT}/v-mobile-activity.png", full_page=True)
    print("ACTIVITY (mobile):", pg.evaluate("() => ({ sec: location.search, tab: document.querySelector('.stp-tab.active').innerText.trim(), items: document.querySelectorAll('.stp-activity-item').length, days: document.querySelectorAll('.stp-activity-day').length, h2: document.querySelector('.stp-panel-title') ? document.querySelector('.stp-panel-title').innerText.trim() : null, ind: document.querySelector('.stp-tabs > .ngis-seg-indicator') ? getComputedStyle(document.querySelector('.stp-tabs > .ngis-seg-indicator')).backgroundColor : null, indRect: document.querySelector('.stp-tabs > .ngis-seg-indicator') ? document.querySelector('.stp-tabs > .ngis-seg-indicator').getBoundingClientRect().toJSON() : null, activeRect: document.querySelector('.stp-tab.active').getBoundingClientRect().toJSON() })"))

    # Desktop activity
    pg.set_viewport_size({"width": 1440, "height": 1000})
    pg.wait_for_timeout(800)
    pg.screenshot(path=f"{OUT}/v-desktop-activity.png", full_page=True)
    print("ACTIVITY (desktop):", pg.evaluate("() => ({ h2: document.querySelector('.stp-panel-title').innerText.trim(), firstDay: document.querySelector('.stp-activity-date') ? document.querySelector('.stp-activity-date').innerText : null, firstItem: document.querySelector('.stp-activity-item') ? document.querySelector('.stp-activity-item').innerText.replace(/\\n/g,' | ') : null, timeFont: document.querySelector('.stp-activity-time') ? getComputedStyle(document.querySelector('.stp-activity-time')).fontFamily : null, refresh: document.querySelector('.stp-act-refresh') ? document.querySelector('.stp-act-refresh').innerText.trim() : null })"))

    # Back to personal, desktop with OC open
    pg.click("#acTab-personal")
    pg.wait_for_timeout(600)
    pg.click("#stpOtherClassesBtn")
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/v-desktop-oc-open.png", full_page=True)

    print("ERRORS:", errs[:8])
    ctx.close(); b.close()
