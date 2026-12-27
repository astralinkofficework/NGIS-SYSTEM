import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/student/student-grades.html"
OUT = r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM\scratch\grades-zip"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    for w in [1440, 768, 390, 320]:
        ctx = b.new_context(viewport={"width": w, "height": 900}, is_mobile=w <= 430, has_touch=w <= 430)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until="domcontentloaded")
        pg.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
        pg.wait_for_timeout(1300)
        info = pg.evaluate("""() => ({
          docScrollW: document.documentElement.scrollWidth,
          bodyScrollW: document.body.scrollWidth,
          vw: innerWidth,
          cards: document.querySelectorAll('.gr-report-card').length,
          h1: document.querySelector('main h1')?.textContent,
          h1Size: getComputedStyle(document.querySelector('main h1')).fontSize,
          bodyBg: getComputedStyle(document.body).backgroundColor,
          panel: getComputedStyle(document.querySelector('.gr-filter-panel')).display,
          mobileBar: getComputedStyle(document.querySelector('.gr-mobile-bar')).display,
          tabsD: getComputedStyle(document.querySelector('.gr-tabs-desktop')).display,
          tabsM: getComputedStyle(document.querySelector('.gr-tabs-mobile')).display,
          count: document.getElementById('srCountLabel').textContent,
          pager: document.getElementById('srPageInfo').textContent,
          hamburger: [...document.querySelectorAll('[data-action="toggle-sidebar"]')].some(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0}),
          firstCard: document.querySelector('.gr-card-title')?.textContent,
          firstDate: document.querySelector('.gr-card-date')?.textContent
        })""")
        print("FEED", w, info, "ERRS", errs)
        pg.screenshot(path=os.path.join(OUT, f"feed_{w}.png"), full_page=True)
        pg.locator('.gr-view-btn').first.click()
        pg.wait_for_timeout(900)
        dinfo = pg.evaluate("""() => ({
          viewerHidden: document.getElementById('srViewer').hidden,
          docScrollW: document.documentElement.scrollWidth,
          vw: innerWidth,
          title: document.getElementById('srViewerTitle').textContent,
          sub: document.getElementById('srViewerMeta').textContent,
          note: document.getElementById('srDetNoteQuote').textContent,
          avatar: document.getElementById('srDetNoteAvatar').textContent,
          docMeta: document.getElementById('srDocMeta').textContent,
          stageChildren: document.getElementById('srCanvasStage').children.length,
          appbar: getComputedStyle(document.querySelector('.gr-det-appbar')).display,
          fsMob: getComputedStyle(document.getElementById('srFsTriggerMobile')).display,
          fsDsk: getComputedStyle(document.getElementById('srFsTriggerDesktop')).display
        })""")
        print("DETAILS", w, dinfo, "ERRS", errs)
        pg.screenshot(path=os.path.join(OUT, f"details_{w}.png"), full_page=w >= 768)
        ctx.close()
    b.close()
