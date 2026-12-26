"""
NGIS-SYSTEM — Mobile Sidebar Responsiveness Regression Suite
===========================================================
Permanent gate protecting the centralized mobile drawer layout
(assets/css/mobile-shell.css §9 + assets/js/bottom-sheet-adapter.js sidebar
exclusion). Guards against the auto-bottom-sheet regression that tore
`.side-nav` out of the flex column and centered header/footer mid-drawer.

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_mobile_sidebar_responsive.py

Covers 320 / 360 / 375 / 390 / 430 / 768 / 1024px + short landscape across
Student, Teacher, Admin and Principal portals:
  - exact 100dvh fit with safe-area padding; header top, footer bottom
  - independently scrollable nav with bottom padding; no footer overlap
  - every nav item reachable by scrolling; footer actions always visible
  - close button visible / >=36px / actually closes the drawer
  - scrim dims main page below sidebar; dock hidden
  - no horizontal overflow; responsive widths/spacing/typography
  - NGIS fonts, colors and outlined icons preserved
"""
import os
import re
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 360, 375, 390, 430, 768, 1024]
PORTALS = [
    ("student", "pages/student/student.html"),
    ("teacher", "pages/teacher/teacher.html"),
    ("admin", "pages/admin/admin.html"),
    ("principal", "pages/principal/principal.html"),
]

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def wait_ready(pg, rel):
    for _ in range(3):
        resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
        pg.wait_for_timeout(450)
        if resp and resp.status == 429:
            pg.wait_for_timeout(4000)
            continue
        return
    raise RuntimeError("429 repeatedly for " + rel)


PROBE = r"""() => {
  const sb = document.querySelector('#sidebar');
  const brand = sb?.querySelector(':scope > .side-brand');
  const nav = sb?.querySelector(':scope > .side-nav');
  const foot = sb?.querySelector(':scope > .side-foot');
  const close = sb?.querySelector('.sidebar-close-btn');
  const scrim = document.querySelector('#scrim');
  const rect = e => { if (!e) return null; const b = e.getBoundingClientRect();
    return { x:+b.x.toFixed(2), y:+b.y.toFixed(2), w:+b.width.toFixed(2), h:+b.height.toFixed(2),
             top:+b.top.toFixed(2), bottom:+b.bottom.toFixed(2), right:+b.right.toFixed(2) }; };
  const cs = e => e ? getComputedStyle(e) : null;
  const navRect = rect(nav);
  const footRect = rect(foot);
  const navRows = nav ? [...nav.querySelectorAll('.nav-link, .nav-subgroup-label, .nav-group-label, .nav-nested-label')]
    .filter(a => a.getBoundingClientRect().height > 0) : [];
  const visibleRows = navRows.filter(a => {
    const b = a.getBoundingClientRect();
    return b.bottom > navRect.top + 0.5 && b.top < navRect.bottom - 0.5;
  });
  /* A row scrolled past the nav's bottom edge is clipped by the nav scroller;
     only the actually painted portion (intersected with the nav viewport) can
     overlap the footer. */
  const overlapFooter = visibleRows.filter(a => {
    const b = a.getBoundingClientRect();
    const visTop = Math.max(b.top, navRect.top);
    const visBottom = Math.min(b.bottom, navRect.bottom);
    return visBottom > visTop + 0.5 && visBottom > footRect.top + 0.5 &&
           visTop < footRect.bottom - 0.5;
  }).map(a => a.textContent.trim().slice(0, 40));
  const footLinks = foot ? [...foot.querySelectorAll('.nav-link')].map(a => ({
    text: a.textContent.trim(), rect: rect(a),
    visible: a.getBoundingClientRect().bottom <= footRect.bottom + 1 &&
             a.getBoundingClientRect().top >= footRect.top - 1
  })) : [];
  const active = nav?.querySelector('.nav-link.active');
  return {
    vw: innerWidth, vh: innerHeight,
    docScrollW: document.documentElement.scrollWidth,
    bodyScrollW: document.body.scrollWidth,
    shell: rect(sb), shellCS: cs(sb) ? {
      paddingTop: cs(sb).paddingTop, paddingBottom: cs(sb).paddingBottom,
      boxSizing: cs(sb).boxSizing, flexDirection: cs(sb).flexDirection,
      justifyContent: cs(sb).justifyContent, alignItems: cs(sb).alignItems,
      background: cs(sb).backgroundColor, zIndex: cs(sb).zIndex,
      fontFamily: cs(sb).fontFamily, overflowY: cs(sb).overflowY,
      scrollW: sb.scrollWidth, clientW: sb.clientWidth
    } : null,
    autoSheetCls: sb ? sb.classList.contains('ngis-auto-sheet') : null,
    autoCardCls: !!(nav && nav.classList.contains('ngis-auto-sheet-card')),
    autoHandle: !!sb?.querySelector('.ngis-auto-handle'),
    brand: rect(brand), brandCS: cs(brand) ? {
      flex: cs(brand).flex, height: cs(brand).height, borderBottom: cs(brand).borderBottomColor
    } : null,
    nav: navRect, navCS: cs(nav) ? {
      position: cs(nav).position, flex: cs(nav).flex, minHeight: cs(nav).minHeight,
      overflowY: cs(nav).overflowY, overflowX: cs(nav).overflowX,
      paddingBottom: cs(nav).paddingBottom, scrollPaddingBottom: cs(nav).scrollPaddingBottom,
      fontSize: cs(nav).fontSize, scrollH: nav.scrollHeight, clientH: nav.clientHeight,
      scrollTop: nav.scrollTop, scrollW: nav.scrollWidth, clientW: nav.clientWidth
    } : null,
    foot: footRect, footCS: cs(foot) ? {
      flex: cs(foot).flex, borderTop: cs(foot).borderTopColor, background: cs(foot).backgroundColor
    } : null,
    footLinks,
    close: rect(close), closeCS: cs(close) ? {
      display: cs(close).display, visibility: cs(close).visibility,
      pointerEvents: cs(close).pointerEvents
    } : null,
    scrim: scrim ? {
      cls: scrim.className, bg: cs(scrim).backgroundColor,
      opacity: cs(scrim).opacity, z: cs(scrim).zIndex, rect: rect(scrim)
    } : null,
    navRowCount: navRows.length,
    overlapFooter,
    activeBg: active ? getComputedStyle(active).backgroundColor : null,
    iconCount: sb ? sb.querySelectorAll('svg').length : 0
  };
}"""


def open_sidebar(pg):
    pg.evaluate("() => document.querySelector('[data-action=\"toggle-sidebar\"]')?.click()")
    # layout.js restores the active sidebar scroll position on delayed timers
    # (immediate + rAF + 50ms + 160ms); let them settle before probing.
    pg.wait_for_timeout(550)


def main():
    global PASSED, FAILED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])
        for width in WIDTHS:
            is_mobile = width <= 430
            for portal, rel in PORTALS:
                ctx = browser.new_context(
                    viewport={"width": width, "height": 780},
                    device_scale_factor=1, is_mobile=is_mobile, has_touch=is_mobile
                )
                pg = ctx.new_page()
                tag = f"{portal}/{width}"
                try:
                    wait_ready(pg, rel)
                    open_sidebar(pg)
                    d = pg.evaluate(PROBE)
                    sb, nav, foot, brand, close = d["shell"], d["nav"], d["foot"], d["brand"], d["close"]
                    scrim = d["scrim"]

                    # 1. Exact viewport fit + safe-area padding
                    check(f"{tag}.height_fit", abs(sb["h"] - d["vh"]) <= 1.5 and abs(sb["top"]) <= 0.5, str(sb))
                    check(f"{tag}.safe_area_padding", d["shellCS"]["boxSizing"] == "border-box", str(d["shellCS"]))
                    check(f"{tag}.flex_column", d["shellCS"]["flexDirection"] == "column" and d["shellCS"]["justifyContent"] == "flex-start", str(d["shellCS"]))

                    # 2. No bottom-sheet auto-adoption artifacts
                    check(f"{tag}.no_auto_sheet", not d["autoSheetCls"] and not d["autoCardCls"] and not d["autoHandle"],
                          f"sheet={d['autoSheetCls']} card={d['autoCardCls']} handle={d['autoHandle']}")

                    # 3. Header pinned top, full width, close button visible & tappable
                    check(f"{tag}.header_top", abs(brand["top"] - sb["top"]) <= 1.0 and brand["w"] >= sb["w"] - 2, str(brand))
                    check(f"{tag}.header_fixed", d["brandCS"]["flex"].startswith("0 0"), str(d["brandCS"]))
                    check(f"{tag}.close_visible", close["w"] >= 36 and close["h"] >= 36 and
                          close["top"] >= brand["top"] - 1 and close["bottom"] <= brand["bottom"] + 1 and
                          d["closeCS"]["visibility"] == "visible" and d["closeCS"]["pointerEvents"] == "auto",
                          str(close) + " " + str(d["closeCS"]))
                    if portal == "student":
                        pg.click("#sidebarCloseBtn")
                        pg.wait_for_timeout(260)
                        closed = pg.evaluate("() => !document.querySelector('#sidebar').classList.contains('open')")
                        check(f"{tag}.close_works", closed)
                        open_sidebar(pg)
                        d = pg.evaluate(PROBE)
                        nav, foot, brand, close = d["nav"], d["foot"], d["brand"], d["close"]

                    # 4. Nav independently scrollable + bottom padding
                    check(f"{tag}.nav_in_flow", d["navCS"]["position"] == "static" and d["navCS"]["overflowY"] == "auto",
                          str(d["navCS"]))
                    pad_b = float(d["navCS"]["paddingBottom"].replace("px", "") or 0)
                    check(f"{tag}.nav_bottom_padding", pad_b >= 16, d["navCS"]["paddingBottom"])
                    check(f"{tag}.nav_between_zones", nav["top"] >= brand["bottom"] - 1 and nav["bottom"] <= foot["top"] + 1,
                          f"nav={nav} brandBottom={brand['bottom']} footTop={foot['top']}")

                    # 5. Footer pinned bottom & all footer actions visible
                    check(f"{tag}.footer_bottom", abs(foot["bottom"] - sb["bottom"]) <= 1.5 and foot["w"] >= sb["w"] - 2, str(foot))
                    check(f"{tag}.footer_fixed", d["footCS"]["flex"].startswith("0 0"), str(d["footCS"]))
                    texts = [f["text"] for f in d["footLinks"]]
                    check(f"{tag}.footer_actions", any("Help" in t for t in texts) and any("Log out" in t for t in texts), str(texts))
                    check(f"{tag}.footer_links_visible", len(d["footLinks"]) >= 2 and all(f["visible"] for f in d["footLinks"]), str(d["footLinks"]))

                    # 6. No visible nav row overlaps footer
                    check(f"{tag}.no_footer_overlap", not d["overlapFooter"], str(d["overlapFooter"]))

                    # 7. Every nav item reachable by scrolling the nav only
                    reach = pg.evaluate(r"""() => {
                      const n = document.querySelector('#sidebar > .side-nav');
                      n.scrollTop = n.scrollHeight;
                      const nr = n.getBoundingClientRect();
                      const rows = [...n.querySelectorAll('.nav-link, .nav-subgroup-label, .nav-group-label, .nav-nested-label')]
                        .filter(a => a.getBoundingClientRect().height > 0);
                      const last = rows[rows.length - 1];
                      const lb = last.getBoundingClientRect();
                      const foot = document.querySelector('#sidebar > .side-foot').getBoundingClientRect();
                      return {count: rows.length, lastBottom: +lb.bottom.toFixed(1), navBottom: +nr.bottom.toFixed(1),
                              footTop: +foot.top.toFixed(1), reachable: lb.bottom <= nr.bottom + 1 && lb.top >= nr.top - 1,
                              scrollTop: n.scrollTop, scrollH: n.scrollHeight, clientH: n.clientHeight};
                    }""")
                    check(f"{tag}.last_item_reachable", reach["reachable"] and reach["lastBottom"] <= reach["footTop"] + 1, str(reach))

                    # 8. Main page dimmed by scrim; floating dock hidden
                    bg = scrim["bg"] if scrim else ""
                    m = re.search(r"rgba?\([^)]*?,\s*([\d.]+)\s*\)", bg)
                    alpha = float(m.group(1)) if m else (1.0 if bg.startswith("rgb(") else 0.0)
                    check(f"{tag}.scrim_dim", "show" in scrim["cls"] and alpha >= 0.2 and
                          int(scrim["z"]) < int(d["shellCS"]["zIndex"]) and scrim["rect"]["w"] >= d["vw"] - 1,
                          str(scrim))
                    dock_hidden = pg.evaluate("() => { const d=document.querySelector('#ngisChipDock'); return !d || getComputedStyle(d).display==='none' || getComputedStyle(d).visibility==='hidden'; }")
                    check(f"{tag}.dock_hidden", dock_hidden)

                    # 9. No horizontal overflow anywhere
                    check(f"{tag}.no_h_scroll", d["docScrollW"] <= d["vw"] + 1 and d["shellCS"]["scrollW"] <= d["shellCS"]["clientW"] + 1 and
                          d["navCS"]["scrollW"] <= d["navCS"]["clientW"] + 1,
                          f"doc={d['docScrollW']}/{d['vw']} sb={d['shellCS']['scrollW']}/{d['shellCS']['clientW']} nav={d['navCS']['scrollW']}/{d['navCS']['clientW']}")

                    # 10. Preserve NGIS visual design (font, green active fill, outlined icons)
                    check(f"{tag}.ngis_font",
                          ("Instrument Sans" in d["shellCS"]["fontFamily"] or
                           "Plus Jakarta Sans" in d["shellCS"]["fontFamily"]),
                          d["shellCS"]["fontFamily"])
                    check(f"{tag}.ngis_icons", d["iconCount"] >= 8, d["iconCount"])
                    # Student/Admin/Principal use NGIS green #176B45; Teacher
                    # portal uses Stitch secondary container #E9F4E9.
                    check(f"{tag}.ngis_active_green",
                          d["activeBg"] in ("rgb(23, 107, 69)", "rgb(233, 244, 233)"),
                          str(d["activeBg"]))
                except Exception as e:
                    check(f"{tag}.exception", False, repr(e))
                finally:
                    ctx.close()

        # 11. Responsive variation across phone/tablet sizes (not a single fixed shrink)
        ctx = browser.new_context(viewport={"width": 320, "height": 780}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        metrics = {}
        for w in [320, 375, 430, 768]:
            pg.set_viewport_size({"width": w, "height": 780})
            if w == 320:
                wait_ready(pg, "pages/student/student.html")
            open_sidebar(pg)
            metrics[w] = pg.evaluate("""() => {
              const sb=document.querySelector('#sidebar'), nav=sb.querySelector(':scope > .side-nav');
              const close=sb.querySelector('.sidebar-close-btn');
              return {w:+sb.getBoundingClientRect().width.toFixed(1),
                      close:+close.getBoundingClientRect().width.toFixed(1),
                      row:+(nav.querySelector('.nav-link')?.getBoundingClientRect().height||0).toFixed(1),
                      font:getComputedStyle(nav.querySelector('.nav-link')).fontSize};
            }""")
        check("responsive.width_scales", metrics[320]["w"] < metrics[375]["w"] < metrics[768]["w"], str(metrics))
        check("responsive.tap_scales", metrics[320]["close"] < metrics[375]["close"] < metrics[768]["close"], str(metrics))
        check("responsive.row_scales", metrics[320]["row"] < metrics[375]["row"] < metrics[768]["row"], str(metrics))
        ctx.close()

        # 12. Short landscape phone (667x375) — all three zones still fit
        ctx = browser.new_context(viewport={"width": 667, "height": 375}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        wait_ready(pg, "pages/student/student.html")
        open_sidebar(pg)
        land = pg.evaluate(PROBE)
        check("landscape.height_fit", abs(land["shell"]["h"] - 375) <= 1.5, str(land["shell"]))
        check("landscape.header_top", abs(land["brand"]["top"]) <= 1, str(land["brand"]))
        check("landscape.footer_bottom", abs(land["foot"]["bottom"] - 375) <= 1.5, str(land["foot"]))
        check("landscape.no_overlap", not land["overlapFooter"], str(land["overlapFooter"]))
        check("landscape.nav_scrollable", land["navCS"]["scrollH"] > land["navCS"]["clientH"] and land["navCS"]["overflowY"] == "auto", str(land["navCS"]))
        ctx.close()

        browser.close()

    print(f"\nMobile sidebar responsive: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
