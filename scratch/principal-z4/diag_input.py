import json
from playwright.sync_api import sync_playwright
USER={"id":"PRN-2024-001","firstName":"Dr. Ly","lastName":"Bunheng","role":"principal","portal":"principal"}
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"]); ctx=b.new_context(viewport={"width":1440,"height":1000})
    ctx.add_init_script("localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg=ctx.new_page()
    pg.goto("http://127.0.0.1:3000/pages/principal/principal-student-profiles.html", wait_until="domcontentloaded")
    pg.wait_for_selector("#dirBody tr[data-id]"); pg.wait_for_timeout(1000)
    print(pg.evaluate("""() => {
      const i = document.querySelector('#dirSearch'); const cs = getComputedStyle(i);
      const out = {h: cs.height, minH: cs.minHeight, pad: cs.padding, fs: cs.fontSize, r: i.getBoundingClientRect().toJSON()};
      out.rules = [];
      for (const sh of document.styleSheets) { let rs; try { rs = sh.cssRules; } catch(e){ continue; } if(!rs) continue;
        for (const r of rs) { if (r.selectorText && r.selectorText.includes('input') && r.cssText.includes('height')) { let m=false; try{m=i.matches(r.selectorText);}catch(e){} if(m) out.rules.push((sh.href||'').split('/').pop()+' :: '+r.selectorText.slice(0,120)); } }
      }
      return out;
    }"""))
    b.close()
