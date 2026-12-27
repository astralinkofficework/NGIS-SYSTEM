import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000/pages/student/student-assignments.html"
OUT = r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM\scratch\classwork-portal-zip"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    for w in [1440, 768, 390, 320]:
        ctx = b.new_context(viewport={"width": w, "height": 900}, is_mobile=w <= 430, has_touch=w <= 430)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE, wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        info = pg.evaluate("""() => ({
          docScrollW: document.documentElement.scrollWidth,
          bodyScrollW: document.body.scrollWidth,
          vw: innerWidth,
          tiles: document.querySelectorAll('.cw-tile').length,
          h1: document.querySelector('main h1')?.textContent,
          h1Font: getComputedStyle(document.querySelector('main h1')).fontFamily,
          bodyFont: getComputedStyle(document.body).fontFamily,
          bodyBg: getComputedStyle(document.body).backgroundColor,
          heroBg: getComputedStyle(document.querySelector('.cw-hero')).backgroundColor,
          tabs: [...document.querySelectorAll('#cwMainTabs .cw-tab')].map(e => ({t:e.textContent, sel:e.getAttribute('aria-selected')})),
          ind: (()=>{const i=document.querySelector('#cwMainTabs .ngis-seg-indicator'); return i?{bg:getComputedStyle(i).backgroundColor, r:i.getBoundingClientRect().toJSON()}:null})(),
          pagerHidden: document.getElementById('cwPager').hidden,
          panelOpen: document.getElementById('cwFilterPanel').classList.contains('is-open'),
          statD: document.getElementById('cwStatTotalD').textContent,
          pctD: document.getElementById('cwPctDesktop').textContent
        })""")
        print("FEED", w, info, "ERRS", errs)
        pg.screenshot(path=os.path.join(OUT, f"feed_{w}.png"), full_page=True)
        # open details on first tile
        pg.locator('.cw-tile [data-action="open-details"]').first.click()
        pg.wait_for_timeout(600)
        dinfo = pg.evaluate("""() => ({
          detailsHidden: document.getElementById('cwDetails').hidden,
          feedHidden: document.getElementById('cwFeed').hidden,
          docScrollW: document.documentElement.scrollWidth,
          vw: innerWidth,
          title: document.querySelector('.cw-detail-title')?.textContent,
          panels: document.querySelectorAll('#cwDetails .cw-panel').length,
          accs: document.querySelectorAll('#cwDetails .cw-acc').length,
          dropzone: !!document.getElementById('cwDetailDropzone'),
          appbar: getComputedStyle(document.querySelector('.cw-detail-appbar')).display,
          bottomBar: getComputedStyle(document.querySelector('.cw-mobile-bottom-bar')).display,
          hamburger: [...document.querySelectorAll('[data-action="toggle-sidebar"]')].some(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0})
        })""")
        print("DETAILS", w, dinfo, "ERRS", errs)
        pg.screenshot(path=os.path.join(OUT, f"details_{w}.png"), full_page=True)
        ctx.close()
    b.close()
