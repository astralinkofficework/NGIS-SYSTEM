from playwright.sync_api import sync_playwright
import json

url = 'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student'
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in [('desktop', 1440, 1000), ('mobile', 390, 844)]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=w < 500, has_touch=w < 500)
        pg = ctx.new_page()
        pg.goto(url, wait_until='networkidle')
        pg.wait_for_timeout(1000)
        data = pg.evaluate("""() => {
          const sel = ['.st-ref-head', '.st-ref-head-text', '.st-ref-eyebrow', '#hub-search', '.subpage-container.page', '#hubCardsGrid', '#cardAnnouncements', '.dept-tab'];
          const out = {};
          for (const s of sel) {
            const e = document.querySelector(s);
            if (!e) { out[s] = null; continue; }
            const r = e.getBoundingClientRect();
            const c = getComputedStyle(e);
            out[s] = {text: e.innerText.slice(0, 300), rect: {x:r.x,y:r.y,w:r.width,h:r.height}, display: c.display, color: c.color, bg: c.backgroundColor, pad: c.padding, gap: c.gap, font: c.fontSize, weight: c.fontWeight};
          }
          out.tabs = [...document.querySelectorAll('.dept-tab')].map(e => ({text:e.textContent.trim(), rect:e.getBoundingClientRect().toJSON()}));
          out.searchInput = (()=>{const e=document.querySelector('#hub-search'); if(!e) return null; const r=e.getBoundingClientRect(); const c=getComputedStyle(e); return {rect:{x:r.x,y:r.y,w:r.width,h:r.height}, placeholder:e.placeholder, bg:c.backgroundColor, color:c.color, font:c.fontSize};})();
          return out;
        }""")
        print('\n===', name, '===')
        print(json.dumps(data, indent=2, ensure_ascii=False))
        ctx.close()
    b.close()