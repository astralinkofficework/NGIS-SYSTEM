import json
from playwright.sync_api import sync_playwright
USER={"id":"PRN-2024-001","firstName":"Dr. Ly","lastName":"Bunheng","role":"principal","portal":"principal"}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    for w in (375, 1440):
        ctx=b.new_context(viewport={"width":w,"height":900})
        ctx.add_init_script("localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
        pg=ctx.new_page()
        pg.goto("http://127.0.0.1:3000/pages/principal/principal-student-profiles.html", wait_until="domcontentloaded")
        pg.wait_for_selector("#dirBody tr[data-id]", state="attached"); pg.wait_for_timeout(800)
        print(w, json.dumps(pg.evaluate("""() => {
          const el = document.querySelector('#deptPills'); const cs = getComputedStyle(el);
          const btn = el.querySelector('button'); const bcs = getComputedStyle(btn);
          const out = {h: cs.height, mh: cs.maxHeight, disp: cs.display, flex: cs.flex, pos: cs.position, ov: cs.overflow, vis: cs.visibility,
            btnH: bcs.height, btnDisp: bcs.display, btnPos: bcs.position, btnCount: el.children.length, elR: el.getBoundingClientRect().toJSON(), bR: btn.getBoundingClientRect().toJSON(), rules: []};
          for (const sh of document.styleSheets) { let rs; try { rs = sh.cssRules; } catch(e){ continue; } if(!rs) continue;
            const walk = (list, inMedia) => { for (const r of list) { if (r.cssRules) { walk(r.cssRules, true); continue; }
              if (r.selectorText && (r.cssText.includes('height') || r.cssText.includes('overflow'))) { let m=false; try{m=el.matches(r.selectorText);}catch(e){}
                if (m) out.rules.push((sh.href||'inline').split('/').pop()+' :: '+r.selectorText.slice(0,110)+' :: '+r.style.cssText.slice(0,140)); } } };
            walk(rs, false);
          }
          return out;
        }"""), indent=1))
        ctx.close()
    b.close()
