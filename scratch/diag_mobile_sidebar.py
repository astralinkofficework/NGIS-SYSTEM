import json, os, sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
OUT = os.path.join(os.path.dirname(__file__), "sidebar-audit")
os.makedirs(OUT, exist_ok=True)

PAGES = [
    ("student", "/pages/student/student.html"),
    ("teacher", "/pages/teacher/teacher.html"),
    ("admin", "/pages/admin/admin.html"),
    ("principal", "/pages/principal/principal.html"),
]
WIDTHS = [320, 360, 375, 390, 430, 768, 1024]

DIAG = r"""() => {
  const sb = document.querySelector('#sidebar');
  const brand = sb?.querySelector('.side-brand');
  const nav = sb?.querySelector('.side-nav');
  const foot = sb?.querySelector('.side-foot');
  const close = sb?.querySelector('.sidebar-close-btn');
  const scrim = document.querySelector('#scrim');
  const r = e => { if(!e) return null; const b=e.getBoundingClientRect(); return {x:+b.x.toFixed(1),y:+b.y.toFixed(1),w:+b.width.toFixed(1),h:+b.height.toFixed(1),bottom:+b.bottom.toFixed(1),right:+b.right.toFixed(1)}; };
  const cs = e => { if(!e) return null; const c=getComputedStyle(e); return {display:c.display,position:c.position,overflowY:c.overflowY,scrollH:e.scrollHeight,clientH:e.clientHeight,paddingTop:c.paddingTop,paddingBottom:c.paddingBottom,height:c.height,flex:c.flex}; };
  const navLinks = sb ? [...sb.querySelectorAll('.side-nav .nav-link')] : [];
  const footLinks = sb ? [...sb.querySelectorAll('.side-foot .nav-link')] : [];
  const footRect = foot?.getBoundingClientRect();
  const overlap = navLinks.filter(a => { const b=a.getBoundingClientRect(); return footRect && b.bottom > footRect.top + 1 && b.top < footRect.bottom; }).map(a => a.textContent.trim());
  return {
    url: location.pathname, vw: innerWidth, vh: innerHeight,
    docScrollW: document.documentElement.scrollWidth,
    bodyScrollW: document.body.scrollWidth,
    bodyClass: document.body.className,
    sidebar: r(sb), sidebarCS: cs(sb),
    brand: r(brand), brandCS: cs(brand),
    nav: r(nav), navCS: cs(nav),
    foot: r(foot), footCS: cs(foot),
    close: r(close), closeCS: cs(close),
    scrim: scrim ? {cls: scrim.className, bg: getComputedStyle(scrim).backgroundColor, z: getComputedStyle(scrim).zIndex, rect: r(scrim)} : null,
    navCount: navLinks.length,
    navVisibleCount: navLinks.filter(a => { const b=a.getBoundingClientRect(); return b.width>0 && b.height>0; }).length,
    footLinks: footLinks.map(a => ({t:a.textContent.trim(), rect:r(a)})),
    overlapWithFooter: overlap,
    lastNavBottom: navLinks.length ? +navLinks[navLinks.length-1].getBoundingClientRect().bottom.toFixed(1) : null,
    navScrollHeight: nav ? nav.scrollHeight : null,
    navClientHeight: nav ? nav.clientHeight : null,
  };
}"""

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for portal, path in PAGES:
            for w in WIDTHS:
                ctx = browser.new_context(viewport={"width": w, "height": 780}, device_scale_factor=1, is_mobile=(w <= 430), has_touch=(w <= 430))
                page = ctx.new_page()
                try:
                    page.goto(BASE + path, wait_until="networkidle", timeout=30000)
                    page.wait_for_timeout(400)
                    # open sidebar
                    page.evaluate("""() => {
                      const btn = document.querySelector('[data-action="toggle-sidebar"]');
                      if (btn) btn.click();
                    }""")
                    page.wait_for_timeout(400)
                    d = page.evaluate(DIAG)
                    print(f"{portal:9s} {w:4d}px | sb={d['sidebar']} | nav={d['navCS']} | foot={d['foot']} | close={d['close']} | overlap={d['overlapWithFooter']} | navScroll={d['navScrollHeight']}/{d['navClientHeight']} | docSW={d['docScrollW']}")
                    if portal == "student" and w in (320, 375, 430, 768):
                        page.screenshot(path=os.path.join(OUT, f"student-{w}.png"))
                except Exception as e:
                    print(f"{portal} {w} ERROR: {e}")
                finally:
                    ctx.close()
        browser.close()

if __name__ == "__main__":
    main()
