from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/shared/announcements.html?portal=teacher", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)

    # 1. focus-visible outline on keyboard-focused tab & icon button
    pg.keyboard.press("Tab")
    for _ in range(6):
        pg.keyboard.press("Tab")
    fv = pg.evaluate("""(()=>{const e=document.activeElement;const c=getComputedStyle(e);
       return {tag:e.tagName,cls:(e.className||'').slice(0,50),outline:c.outline,ow:c.outlineWidth};})()""")
    print("focus-visible sample:", fv)
    # explicitly focus a flat control via keyboard simulation
    pg.evaluate("document.querySelector('.ann-cat-tab:not(.active)').focus()")
    pg.keyboard.press("Tab"); pg.keyboard.press("Shift+Tab")
    fv2 = pg.evaluate("""(()=>{const e=document.activeElement;const c=getComputedStyle(e);
       return {cls:(e.className||'').slice(0,50),outline:c.outline,ow:c.outlineWidth};})()""")
    print("ann-cat-tab focus-visible:", fv2)

    # 2. active indicator preserved on category tab
    act = pg.evaluate("""(()=>{const e=document.querySelector('.ann-cat-tab.active');const c=getComputedStyle(e);
       return {color:c.color,bb:c.borderBottom,weight:c.fontWeight};})()""")
    print("active tab:", act)

    # 3. preserved borders on cards / status badges / primary buttons / pagination
    pres = {}
    for sel in [".ann-lead-primary", ".status-badge", ".status-success", ".btn-primary", ".sidebar .nav-link.active"]:
        el=pg.query_selector(sel)
        pres[sel]= el.evaluate("e=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius}}") if el else "MISSING"
    print("preserved:", pres)

    # 4. functional: category tab click changes active
    pg.click(".ann-cat-tab[data-cat='academics']")
    pg.wait_for_timeout(200)
    print("clicked Academics active:", pg.eval_on_selector(".ann-cat-tab.active","e=>e.textContent.trim()"))
    b.close()
