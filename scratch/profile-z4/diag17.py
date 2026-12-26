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
      const kids = [...el.childNodes].map(n => {
        if (n.nodeType === 3) return { text: JSON.stringify(n.textContent) };
        const r = n.getBoundingClientRect(); const s = getComputedStyle(n);
        return { tag: n.tagName, cls: n.className, h: r.height, top: r.top, pos: s.position, disp: s.display, mt: s.marginTop, mb: s.marginBottom, pt: s.paddingTop, pb: s.paddingBottom, transform: s.transform };
      });
      const rect = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return { rect: { t: rect.top, h: rect.height }, kids, content: s.content, before: getComputedStyle(el, '::before').content, after: getComputedStyle(el, '::after').content, overflow: s.overflow, textIndent: s.textIndent, transform: s.transform, scale: s.scale };
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
