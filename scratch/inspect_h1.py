from playwright.sync_api import sync_playwright
import json

url = 'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student'
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 1440, 'height': 1000})
    pg = ctx.new_page()
    pg.goto(url, wait_until='networkidle')
    pg.wait_for_timeout(1000)
    data = pg.evaluate("""() => {
      const out = {};
      out.h1s = [...document.querySelectorAll('h1')].map(e => ({text:e.textContent.trim(), id:e.id, cls:e.className, rect:e.getBoundingClientRect().toJSON()}));
      out.stHub = (()=>{const e=document.getElementById('stHubTitle'); if(!e) return null; const r=e.getBoundingClientRect(); const c=getComputedStyle(e); return {text:e.textContent.trim(), rect:{x:r.x,y:r.y,w:r.width,h:r.height}, font:c.fontSize, weight:c.fontWeight, color:c.color};})();
      out.heroTitle = (()=>{const e=document.querySelector('.hero-title'); if(!e) return null; const r=e.getBoundingClientRect(); const c=getComputedStyle(e); return {text:e.textContent.trim(), rect:{x:r.x,y:r.y,w:r.width,h:r.height}, font:c.fontSize, weight:c.fontWeight, color:c.color};})();
      out.heroHtml = document.getElementById('heroBanner')?.innerHTML.slice(0,1000) || null;
      return out;
    }""")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    b.close()