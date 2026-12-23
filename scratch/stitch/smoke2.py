from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-incident-reports.html",wait_until="networkidle"); pg.wait_for_timeout(700)
    print("visible Create buttons:",pg.evaluate("""() => [...document.querySelectorAll('button')].filter(b=>/Create/i.test(b.textContent)&&b.getClientRects().length).map(b=>b.id+'|'+b.textContent.trim().slice(0,40))"""))
    v=pg.locator("button:visible:has-text('Create')").first
    if v.count():
        v.click(); pg.wait_for_timeout(400)
        print("incident modal visible:", pg.locator("#incCreateModal").is_visible())
    print("JS ERRORS:",errs[:3])
    b.close()
