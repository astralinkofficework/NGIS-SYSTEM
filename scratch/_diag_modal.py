import asyncio
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:3000/pages/teacher/teacher-roster.html"

GEO = """() => {
  const m = document.getElementById('studentDetailModal');
  const c = m.querySelector(':scope > div');
  const r = c.getBoundingClientRect();
  const body = c.children[1] ? c.children[1].getBoundingClientRect() : null;
  const cs = getComputedStyle(c);
  return {
    viewport: [window.innerWidth, window.innerHeight],
    card: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) },
    cardMaxH: cs.maxHeight, cardRadius: cs.borderRadius, cardDisplay: cs.display,
    bodyH: body ? Math.round(body.height) : null,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    backdropDisplay: getComputedStyle(m).display,
    backdropAlign: getComputedStyle(m).alignItems,
    backdropPad: getComputedStyle(m).padding,
    cohortText: (document.getElementById('modalStudentCohort').innerText || '').replace(/\\n+/g, ' | ').slice(0, 160)
  };
}"""


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (1024, 800), (768, 900), (390, 844), (320, 720)):
            pg = await b.new_page(viewport={"width": w, "height": h})
            await pg.goto(BASE, wait_until="networkidle")
            await pg.wait_for_timeout(700)
            await pg.evaluate("window.openStudentModal('SID-demo-15')")
            await pg.wait_for_timeout(350)
            geo = await pg.evaluate(GEO)
            print(w, "x", h, "->", geo)
            await pg.screenshot(path=f"scratch/shot_modal_{w}.png")
            await pg.close()
        await b.close()

asyncio.run(main())
