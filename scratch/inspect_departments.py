from playwright.sync_api import sync_playwright
import json

url = 'http://127.0.0.1:3000/pages/shared/departments.html?portal=student'
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in [('desktop', 1440, 1000), ('mobile', 390, 844)]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=w < 500, has_touch=w < 500)
        pg = ctx.new_page()
        pg.goto(url, wait_until='networkidle')
        pg.wait_for_timeout(1000)
        data = pg.evaluate("""() => {
          const cards = [...document.querySelectorAll('.dept-card')];
          return {
            h1: document.querySelector('h1')?.textContent.trim(),
            count: cards.length,
            cards: cards.slice(0, 3).map(c => {
              const r = c.getBoundingClientRect();
              const s = getComputedStyle(c);
              return {text: c.innerText.replace(/\\n/g,' | ').slice(0,200), rect:{x:r.x,y:r.y,w:r.width,h:r.height}, bg:s.backgroundColor, border:s.borderTopWidth+' '+s.borderTopColor, radius:s.borderRadius, pad:s.padding};
            }),
            hScroll: document.documentElement.scrollWidth - innerWidth,
            bodyScrollW: document.body.scrollWidth - innerWidth,
          };
        }""")
        print('\n===', name, '===')
        print(json.dumps(data, indent=2, ensure_ascii=True))
        ctx.close()
    b.close()