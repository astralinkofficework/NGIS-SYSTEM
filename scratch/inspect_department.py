from playwright.sync_api import sync_playwright
import json

url = 'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student'
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in [('desktop', 1440, 1000), ('mobile', 390, 844)]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=w < 500, has_touch=w < 500)
        pg = ctx.new_page()
        pg.goto(url, wait_until='networkidle')
        pg.wait_for_timeout(1200)
        data = pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const cs = e => e ? getComputedStyle(e) : null;
          const h1 = q('main h1, .main h1');
          const cards = [...document.querySelectorAll('.hub-card')];
          return {
            title: document.title,
            bodyBg: cs(document.body).backgroundColor,
            bodyFont: cs(document.body).fontFamily,
            h1: h1 ? {text: h1.textContent.trim(), rect: h1.getBoundingClientRect().toJSON(), font: cs(h1).fontSize, weight: cs(h1).fontWeight} : null,
            hero: q('#heroBanner') ? {html: q('#heroBanner').innerHTML.slice(0, 500), rect: q('#heroBanner').getBoundingClientRect().toJSON()} : null,
            cards: cards.map(c => ({text: c.innerText.replace(/\\n/g, ' | ').slice(0, 300), rect: c.getBoundingClientRect().toJSON(), bg: cs(c).backgroundColor, border: cs(c).borderTopWidth + ' ' + cs(c).borderTopColor, radius: cs(c).borderRadius, pad: cs(c).padding})),
            hScroll: document.documentElement.scrollWidth - innerWidth,
            bodyScrollW: document.body.scrollWidth - innerWidth,
          };
        }""")
        print('\n===', name, '===')
        print(json.dumps(data, indent=2, ensure_ascii=False))
        ctx.close()
    b.close()