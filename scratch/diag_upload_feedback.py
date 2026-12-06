"""Diagnose responsiveness of the shared upload feedback dialog (ngis-upload-*)."""
import asyncio
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:3000"

TRIGGER = """() => {
  const origST = window.setTimeout;
  window.__origST = origST;
  window.setTimeout = function (fn, ms, ...a) {
    if (ms === 800 || ms === 350) return origST(function(){}, 600000); // freeze auto-close
    return origST(fn, ms, ...a);
  };
  window.NGIS_UPLOAD.begin({files: [{name: 'Screenshot 2026-11-29 221609.png', size: 209715}]});
}"""


async def probe(width, height, page):
    await page.goto(BASE + "/pages/teacher/teacher-reports.html", wait_until="load")
    await page.wait_for_timeout(600)
    has_component = await page.evaluate("typeof window.NGIS_UPLOAD === 'object'")
    if not has_component:
        print(f"w={width}: NGIS_UPLOAD missing!")
        return
    await page.evaluate(TRIGGER)
    await page.wait_for_timeout(700)
    info = await page.evaluate("""() => {
      const root = document.querySelector('.ngis-upload-feedback');
      const card = document.querySelector('.ngis-upload-card');
      if (!root || !card) return {missing: true};
      const r = card.getBoundingClientRect();
      const rr = root.getBoundingClientRect();
      const state = root.dataset.state;
      const de = document.documentElement;
      // any child overflowing the card horizontally?
      let clip = null;
      const cardStyle = getComputedStyle(card);
      const h2 = card.querySelector('h2');
      const detail = card.querySelector('.ngis-upload-detail');
      const h2r = h2.getBoundingClientRect();
      return {
        missing: false, state,
        rootRect: {x: Math.round(rr.x), y: Math.round(rr.y), w: Math.round(rr.width), h: Math.round(rr.height)},
        card: {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)},
        viewport: {w: de.clientWidth, h: de.clientHeight},
        overflowX: de.scrollWidth - de.clientWidth,
        cardHorizCentered: Math.abs((r.x + r.width / 2) - rr.width / 2) < 2,
        cardVertCentered: Math.abs((r.y + r.height / 2) - rr.height / 2) < 8,
        h2Width: Math.round(h2r.width),
        cardOverflowY: card.scrollHeight - card.clientHeight,
        rootFixed: getComputedStyle(root).position,
        backdropBlur: getComputedStyle(root).backdropFilter,
      };
    }""")
    print(f"\n=== w={width} h={height} ===")
    for k, v in info.items():
        print(f"  {k}: {v}")
    await page.screenshot(path=f"scratch/uploadfb_w{width}.png")
    return info


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 1080, "height": 780})
        page = await ctx.new_page()
        for width, height in [(320, 700), (375, 812), (390, 844), (768, 1024), (1080, 780)]:
            await probe(width, height, page)
        # landscape short viewport
        await page.set_viewport_size({"width": 844, "height": 390})
        await page.reload(wait_until="load")
        await page.wait_for_timeout(600)
        await page.evaluate(TRIGGER)
        await page.wait_for_timeout(700)
        info = await page.evaluate("""() => {
          const card = document.querySelector('.ngis-upload-card');
          const r = card.getBoundingClientRect();
          return {cardH: Math.round(r.height), vpH: innerHeight,
                  overflowY: card.scrollHeight - card.clientHeight,
                  fits: r.height <= innerHeight - 32};
        }""")
        print("\n=== landscape 844x390 ===")
        for k, v in info.items():
            print(f"  {k}: {v}")
        await page.screenshot(path="scratch/uploadfb_landscape.png")
        await browser.close()

asyncio.run(main())
