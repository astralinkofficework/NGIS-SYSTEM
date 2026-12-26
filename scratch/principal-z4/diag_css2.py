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
      const targets = {toolbar: document.querySelector('.pe-toolbar'), th: document.querySelector('.pe-table thead th'), td: document.querySelector('.pe-table tbody td'), table: document.querySelector('.pe-table')};
      const res = {};
      for (const k in targets) {
        const el = targets[k];
        const rulesOut = [];
        for (const sheet of document.styleSheets) {
          let rules; try { rules = sheet.cssRules; } catch(e) { continue; }
          if (!rules) continue;
          const walk = (list) => {
            for (const r of list) {
              if (r.cssRules) { walk(r.cssRules); continue; }
              if (!r.selectorText) continue;
              let m = false;
              try { m = el.matches(r.selectorText); } catch(e) {}
              if (m && r.style && (r.cssText.includes('!important'))) {
                rulesOut.push((sheet.href||'inline').split('/').pop() + ' :: ' + r.selectorText.slice(0,140) + ' :: ' + r.cssText.replace(/\\s+/g,' ').slice(0,260));
              }
            }
          };
          walk(rules);
        }
        const c = cs(el);
        res[k] = {comp: {disp: c.display, dir: c.flexDirection, wrap: c.flexWrap, gap: c.gap, pad: c.padding, h: c.height, fs: c.fontSize, fw: c.fontWeight, tt: c.textTransform, bg: c.backgroundColor, m: c.margin}, rules: rulesOut.filter(s => !s.includes('principal-exec.css'))};
      }
      return res;
    }""")
    print(json.dumps(out, indent=1))
    b.close()
