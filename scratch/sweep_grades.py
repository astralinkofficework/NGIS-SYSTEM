import asyncio
from playwright.async_api import async_playwright
BASE = "http://127.0.0.1:3000/pages/student/student-grades.html"
WIDTHS = [320,375,390,430,768,1024,1280,1440,1920]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w in WIDTHS:
            pg = await b.new_page(viewport={"width":w,"height":900})
            errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
            await pg.goto(BASE, wait_until="networkidle")
            await pg.wait_for_timeout(600)
            info = await pg.evaluate("""() => {
              const de=document.documentElement;
              const tabs=[...document.querySelectorAll('#srTabs button')];
              const tabRects=tabs.map(t=>{const r=t.getBoundingClientRect();return {x:Math.round(r.x),w:Math.round(r.width),vis:getComputedStyle(t).display!=='none'}});
              const rows=[...document.querySelectorAll('.sr-doc-row')];
              const rowRects=rows.map(r=>{const q=r.getBoundingClientRect();return {w:Math.round(q.width),h:Math.round(q.height)}});
              return {overflow:de.scrollWidth-de.clientWidth, tabs:tabRects, rows:rowRects,
                      titleSize:getComputedStyle(document.querySelector('.sr-page-title')).fontSize,
                      docTitleSize:getComputedStyle(document.querySelector('.sr-doc-title')).fontSize,
                      count:rows.length, srWidth:Math.round(document.getElementById('srPage').getBoundingClientRect().width)};
            }""")
            tab_ok = all(t['vis'] and t['w']>0 for t in info['tabs'])
            print(f"w={w:4} overflow={info['overflow']:3} tabsOK={tab_ok} rows={info['count']} title={info['titleSize']} doc={info['docTitleSize']} srW={info['srWidth']} errs={len(errs)}")
            if not tab_ok: print("   tabs:", info['tabs'])
            if errs: print("   errors:", errs[:3])
            if w in (320,390,768,1024):
                await pg.screenshot(path=f"scratch/grades-redesign/after-{w}.png", full_page=True)
            await pg.close()
        await b.close()
asyncio.run(main())
