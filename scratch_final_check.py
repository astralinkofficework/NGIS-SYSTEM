import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        # Mobile: chip appearance + day switch to Wednesday (has lesson)
        pg = await browser.new_page(viewport={"width":390,"height":844}, device_scale_factor=2)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        await pg.wait_for_timeout(1400)
        chipbg = await pg.evaluate("getComputedStyle(document.querySelector('.ttw-day-chip.active')).backgroundColor")
        await pg.evaluate("selectMobileDay('\\u1796\\u17bb\\u1792')")
        await pg.wait_for_timeout(500)
        lessons = await pg.evaluate("document.querySelectorAll('.ttw-mobile .ttw-lesson').length")
        await pg.eval_on_selector(".ttw-daybar", "el => el.scrollIntoView({block:'start'})")
        await pg.wait_for_timeout(300)
        await pg.screenshot(path="tt_after_mobile_wed.png")
        print("active chip bg:", chipbg, "| wed lessons in mobile pane:", lessons, "| errors:", errs)
        await pg.close()

        # Tablet 768/1024
        for w,h in [(768,1024),(1024,768)]:
            pg = await browser.new_page(viewport={"width":w,"height":h})
            await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
            await pg.wait_for_timeout(1200)
            ov = await pg.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            desktopVisible = await pg.evaluate("getComputedStyle(document.querySelector('.ttw-desktop')).display")
            await pg.screenshot(path=f"tt_after_{w}.png", full_page=True)
            print(f"{w}: overflow={ov} desktop-pane={desktopVisible}")
            await pg.close()

        # Print emulation (desktop)
        pg = await browser.new_page(viewport={"width":1280,"height":900})
        await pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-calendar.html", wait_until="networkidle")
        await pg.wait_for_timeout(1200)
        await pg.emulate_media(media="print")
        hidden = await pg.evaluate("getComputedStyle(document.getElementById('heroBanner')).display")
        await pg.pdf(path="tt_print_preview.pdf", format="A4", landscape=True, print_background=True)
        print("print: heroBanner display =", hidden)
        await browser.close()

asyncio.run(main())
