from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(1200)
    print(pg.evaluate("""() => {
      const w=document.querySelector('.roster-select-wrap');
      const sel=w.querySelector('select');
      const s=getComputedStyle(sel), ws=getComputedStyle(w);
      return {wrapHTML:w.outerHTML.slice(0,400), selBG:s.backgroundColor, selBorder:s.border, wrapBG:ws.backgroundColor, wrapBorder:ws.border,
        selRect:sel.getBoundingClientRect().toJSON(), wrapRect:w.getBoundingClientRect().toJSON(),
        overlays:[...w.querySelectorAll('*')].map(e=>e.className)};
    }"""))
    # screenshot again after 1.2s
    pg.locator(".roster-filter-bar").screenshot(path="scratch/stitch/filter_fixed2.png")
    b.close()
