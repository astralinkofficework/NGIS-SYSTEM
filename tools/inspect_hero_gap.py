import asyncio
import json
from playwright.async_api import async_playwright

async def inspect_url(page, url):
    print(f"\n==================== INSPECTING: {url} ====================")
    await page.goto(url)
    await page.wait_for_load_state("domcontentloaded")
    await page.wait_for_timeout(1000)

    info = await page.evaluate('''() => {
        const hero = document.querySelector('.hero, header#heroBanner, #heroBanner');
        const heroBody = document.querySelector('.hero-body');
        const heroTopbar = document.querySelector('.hero-topbar');
        const main = document.querySelector('main');
        const nextSibling = hero ? hero.nextElementSibling : null;

        function getInfo(el, name) {
            if (!el) return { name, exists: false };
            const cs = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            return {
                name,
                exists: true,
                tagName: el.tagName,
                id: el.id,
                className: el.className,
                rect: { top: rect.top, bottom: rect.bottom, height: rect.height, width: rect.width },
                background: cs.background,
                backgroundColor: cs.backgroundColor,
                backgroundImage: cs.backgroundImage,
                color: cs.color,
                minHeight: cs.minHeight,
                height: cs.height,
                margin: cs.margin,
                marginTop: cs.marginTop,
                marginBottom: cs.marginBottom,
                padding: cs.padding,
                paddingTop: cs.paddingTop,
                paddingBottom: cs.paddingBottom,
                position: cs.position,
                zIndex: cs.zIndex
            };
        }

        return {
            hero: getInfo(hero, 'hero'),
            heroBody: getInfo(heroBody, 'heroBody'),
            heroTopbar: getInfo(heroTopbar, 'heroTopbar'),
            nextSibling: getInfo(nextSibling, 'nextSibling'),
            bodyTheme: document.documentElement.getAttribute('data-theme'),
            bodyRole: document.body.getAttribute('data-role')
        };
    }''')
    print(json.dumps(info, indent=2))
    
    # Take screenshot
    fname = url.split('/')[-1].replace('?', '_').replace('=', '_') + ".png"
    await page.screenshot(path=f"C:/Users/oudom/.gemini/antigravity/brain/f0e0db56-cd04-4f51-a7f8-40ba21b43536/{fname}")
    print(f"Screenshot saved to {fname}")

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await inspect_url(page, "http://127.0.0.1:3000/pages/shared/announcements.html?portal=student")
        await inspect_url(page, "http://127.0.0.1:3000/pages/student/student-calendar.html")
        await browser.close()

asyncio.run(main())
