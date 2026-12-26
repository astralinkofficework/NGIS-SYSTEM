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
      const out = {};
      out.before = el.getBoundingClientRect().height;
      const ind = el.querySelector('.ngis-seg-indicator');
      ind.remove();
      out.withoutIndicator = el.getBoundingClientRect().height;
      el.appendChild(ind);
      out.withIndicator = el.getBoundingClientRect().height;
      out.scrollH = el.scrollHeight; out.clientH = el.clientHeight;
      const btn = el.querySelector('.stp-tab');
      out.btn = { h: btn.getBoundingClientRect().height, offsetTop: btn.offsetTop, offsetH: btn.offsetHeight };
      out.tabsOffsetTop = el.offsetTop;
      const s = getComputedStyle(el);
      out.styles = { height: s.height, paddingTop: s.paddingTop, paddingBottom: s.paddingBottom, alignItems: s.alignItems, flexWrap: s.flexWrap, lineHeight: s.lineHeight, rowGap: s.rowGap, minHeight: s.minHeight, boxSizing: s.boxSizing, gridAutoRows: s.gridAutoRows };
      out.indStyle = ind ? getComputedStyle(ind).position : null;
      return out;
    }""")
    print(json.dumps(info, indent=1))
    ctx.close(); b.close()
