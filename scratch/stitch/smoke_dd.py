from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    trig=pg.locator(".roster-filter-bar .ngis-dd-trigger").first
    trig.click(); pg.wait_for_timeout(300)
    print("dropdown opened:", pg.locator(".ngis-dd-menu:visible, .ngis-dd-panel:visible, .ngis-dd-list:visible").count()>0 or pg.evaluate("!!document.querySelector('.ngis-dd.open, .ngis-dd.is-open')"))
    # choose an option via keyboard
    pg.keyboard.press("Escape")
    print("errs",errs[:3])
    b.close()
