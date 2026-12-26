import json
from playwright.sync_api import sync_playwright
USER={"id":"PRN-2024-001","firstName":"Dr. Ly","lastName":"Bunheng","role":"principal","portal":"principal"}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"]); ctx=b.new_context(viewport={"width":1440,"height":1000})
    ctx.add_init_script("localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg=ctx.new_page()
    pg.goto("http://127.0.0.1:3000/pages/principal/principal-student-profiles.html", wait_until="domcontentloaded")
    pg.wait_for_selector("#dirBody tr[data-id]"); pg.wait_for_timeout(1200)
    out = pg.evaluate("""() => {
      const cs = e => getComputedStyle(e);
      const tb = document.querySelector('.pe-toolbar');
      const pills = document.querySelector('.pe-pills');
      const s = document.querySelector('.pe-search');
      const th = document.querySelector('.pe-table thead th');
      const matched = [];
      for (const sheet of document.styleSheets) {
        let rules; try { rules = sheet.cssRules; } catch(e) { continue; }
        if (!rules) continue;
        for (const r of rules) {
          if (r.selectorText && th.matches(r.selectorText) && /text-transform|font-size/.test(r.cssText)) matched.push(r.selectorText + ' => ' + r.style.cssText.slice(0,120) + ' [' + (sheet.href||'inline').split('/').pop() + ']');
          if (r.selectorText && tb.matches(r.selectorText) && /flex-direction|flex-wrap/.test(r.cssText)) matched.push('TOOLBAR ' + r.selectorText + ' => ' + r.style.cssText.slice(0,120) + ' [' + (sheet.href||'inline').split('/').pop() + ']');
        }
      }
      return {tbDir: cs(tb).flexDirection, tbWrap: cs(tb).flexWrap, tbDisplay: cs(tb).display,
        pillsW: Math.round(pills.getBoundingClientRect().width), searchW: Math.round(s.getBoundingClientRect().width), searchX: Math.round(s.getBoundingClientRect().x), tbW: Math.round(tb.getBoundingClientRect().width),
        thText: cs(th).textTransform, thFs: cs(th).fontSize, matched};
    }""")
    print(json.dumps(out, indent=1))
    b.close()
