import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        pg = await browser.new_page(viewport={"width":390,"height":844})
        await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        await pg.wait_for_timeout(1500)
        r = await pg.evaluate("""() => {
          const q = s => document.querySelector(s);
          const rect = el => { const r = el.getBoundingClientRect(); return {x:r.x, w:r.width}; };
          const card = q('.ttw-card');
          const mtime = q('.ttw-m-time');
          const chipbar = q('.ttw-daybar');
          const page = q('.page');
          const nav = document.querySelector('.ngis-bottom-nav, .bottom-nav, [class*=bottom-nav]');
          const desktop = q('.ttw-desktop');
          return {
            page: rect(page), card: rect(card), mtime: rect(mtime), chipbar: rect(chipbar),
            desktopDisplay: getComputedStyle(desktop).display,
            mobileDisplay: getComputedStyle(q('.ttw-mobile')).display,
            nav: nav ? {cls: nav.className, h: nav.getBoundingClientRect().height, bottom: nav.getBoundingClientRect().bottom} : null,
            bodyScrollW: document.body.scrollWidth, winW: window.innerWidth
          };
        }""")
        print(r)
        await browser.close()

asyncio.run(main())
