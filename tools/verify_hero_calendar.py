import asyncio
import json
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"

VIEWPORTS = [
    {"name": "desktop_1440", "width": 1440, "height": 900},
    {"name": "tablet_1024", "width": 1024, "height": 800},
    {"name": "tablet_768", "width": 768, "height": 1024},
    {"name": "mobile_375", "width": 375, "height": 812}
]

PAGES = [
    {"name": "student-calendar", "url": "http://127.0.0.1:3000/pages/student/student-calendar.html", "content_sel": ".cal-workspace, .cal-workspace > div"},
    {"name": "announcements-student", "url": "http://127.0.0.1:3000/pages/shared/announcements.html?portal=student", "content_sel": "#annPortal, .ann-search-bar"}
]

async def test_page_viewport(browser, page_info, vp):
    page = await browser.new_page(viewport={"width": vp["width"], "height": vp["height"]})
    await page.goto(page_info["url"])
    await page.wait_for_load_state("domcontentloaded")
    await page.wait_for_timeout(1000)

    data = await page.evaluate('''() => {
        const hero = document.querySelector('header.hero');
        const heroBody = document.querySelector('.hero-body');
        const heroText = document.querySelector('.hero-text');
        const title = document.querySelector('.hero-title');
        const date = document.querySelector('.hero-date');
        const greeting = document.querySelector('.hero-greeting');
        const content = document.querySelector('.cal-workspace, #annPortal, .subpage-container');
        const firstCard = content ? (content.querySelector('.ann-search-bar') || content.firstElementChild) : null;
        const hamburger = document.querySelector('.hamburger-btn, #htbHamburger, [data-action="toggle-sidebar"]');

        function rectOf(el) {
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return { top: Math.round(r.top), bottom: Math.round(r.bottom), height: Math.round(r.height), width: Math.round(r.width) };
        }

        const heroBg = hero ? window.getComputedStyle(hero).backgroundColor : null;
        const titleColor = title ? window.getComputedStyle(title).color : null;
        const dateText = date ? date.innerText.trim() : null;
        const titleText = title ? title.innerText.trim() : null;
        const greetingText = greeting ? greeting.innerText.trim() : null;

        const hRect = rectOf(hero);
        const tRect = rectOf(heroText);
        const cRect = rectOf(firstCard);

        const overlap = (hRect && cRect) ? (hRect.bottom - cRect.top) : null;
        const clearance = (tRect && cRect) ? (cRect.top - tRect.bottom) : null;

        return {
            heroVisible: !!hero && window.getComputedStyle(hero).display !== 'none',
            heroBg,
            titleColor,
            dateText,
            titleText,
            greetingText,
            hRect,
            tRect,
            cRect,
            overlap,
            clearance,
            hamburgerVisible: !!hamburger && window.getComputedStyle(hamburger).display !== 'none'
        };
    }''')

    print(f"\n[{page_info['name']} @ {vp['name']}]")
    print(f"  Hero visible: {data['heroVisible']}, BG: {data['heroBg']}, TitleColor: {data['titleColor']}")
    print(f"  Date: '{data['dateText']}', Title: '{data['titleText']}'")
    print(f"  Hero Height: {data['hRect']['height']}px, Content Overlap: {data['overlap']}px, Text Clearance: {data['clearance']}px")
    print(f"  Hamburger visible: {data['hamburgerVisible']}")

    # Save screenshot
    shot_path = os.path.join(ARTIFACT_DIR, f"{page_info['name']}_{vp['name']}.png")
    await page.screenshot(path=shot_path)
    print(f"  Screenshot saved: {shot_path}")

    await page.close()
    return data

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for p_info in PAGES:
            for vp in VIEWPORTS:
                await test_page_viewport(browser, p_info, vp)
        await browser.close()

asyncio.run(main())
