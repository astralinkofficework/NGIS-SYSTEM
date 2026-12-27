from playwright.sync_api import sync_playwright
import json

url = 'http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student'

with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h in [('desktop', 1440, 1000), ('mobile', 390, 844), ('tablet', 820, 1180)]:
        ctx = b.new_context(viewport={'width': w, 'height': h}, is_mobile=w < 500, has_touch=w < 500)
        pg = ctx.new_page()
        errors = []
        pg.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)
        pg.on('pageerror', lambda exc: errors.append(str(exc)))
        pg.goto(url, wait_until='networkidle')
        pg.wait_for_timeout(900)
        data = pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const cs = e => e ? getComputedStyle(e) : null;
          const box = e => { const r = e.getBoundingClientRect(); return {x:r.x,y:r.y,w:r.width,h:r.height,display:cs(e).display,bg:cs(e).backgroundColor,border:cs(e).borderTopWidth+' '+cs(e).borderTopColor,radius:cs(e).borderRadius,pad:cs(e).padding,gap:cs(e).gap,font:cs(e).fontSize,weight:cs(e).fontWeight,color:cs(e).color}; };
          const card = q('#cardAnnouncements');
          return {
            scrollW: document.documentElement.scrollWidth - innerWidth,
            bodyScrollW: document.body.scrollWidth - innerWidth,
            shell: box(q('#hubSearchShell')),
            searchWrap: box(q('#hubSearchShell .ngis-search')),
            searchInput: box(q('#hub-search')),
            mobileMeta: {text: (q('#stHubMobileMeta')||{}).textContent, rect: (q('#stHubMobileMeta')||{getBoundingClientRect:()=>({})}).getBoundingClientRect ? box(q('#stHubMobileMeta')) : null, display: cs(q('#stHubMobileMeta')).display},
            desktopMeta: {text: (q('#hubMetaText')||{}).textContent, display: cs(q('#hubMeta')).display, rect: box(q('#hubMeta'))},
            h1: box(q('#stHubTitle')),
            card: box(card),
            body: box(card.querySelector('.hub-card-body')),
            main: box(card.querySelector('.hub-card-main')),
            meta: box(card.querySelector('.hub-card-meta')),
            badge: box(card.querySelector('.hub-card-badge')),
            link: box(card.querySelector('.hub-card-link')),
            arrow: box(card.querySelector('.hub-card-arrow')),
            cardH2: box(card.querySelector('.hub-card-title')),
            cards: [...document.querySelectorAll('.hub-card')].map(c => box(c)),
          };
        }""")
        print('\n===', name, '===')
        print(json.dumps(data, indent=2, ensure_ascii=False))
        print('ERRORS:', errors[:5])
        ctx.close()
    b.close()