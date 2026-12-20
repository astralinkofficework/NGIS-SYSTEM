import os
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
OUT = os.path.join(os.path.dirname(__file__), "button-audit")
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script("""() => {
      localStorage.setItem('ngis_token','mock-jwt-token-teacher');
      localStorage.setItem('ngis_demo_mode','0');
      localStorage.setItem('ngis_user', JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));
    }""")
    pg = ctx.new_page()
    pg.goto(BASE + "/pages/teacher/teacher-exams.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(900)
    for label, disable in (("with-system", False), ("without-system", True)):
        pg.goto(BASE + "/pages/teacher/teacher-exams.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(900)
        if disable:
            pg.evaluate("""() => document.querySelectorAll('link[href*="ngis-buttons.css"]').forEach(l=>l.disabled=true)""")
            pg.wait_for_timeout(200)
        info = pg.evaluate("""() => {
          const els=[...document.querySelectorAll('*')].filter(e=>(e.textContent||'').trim()==='Next Page' &&
            e.children.length===0);
          return els.map(e=>{const r=e.getBoundingClientRect(); const s=getComputedStyle(e);
            return {tag:e.tagName, cls:e.className, x:r.x, y:r.y, w:r.width, h:r.height,
                    color:s.color, opacity:s.opacity, display:s.display};});
        }""")
        print(label, info)
        pg.screenshot(path=os.path.join(OUT, "diagnostic-" + label + ".png"))
    ctx.close(); b.close()
