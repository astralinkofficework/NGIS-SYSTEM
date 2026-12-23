from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))

    # Announcements category tab click
    pg.goto(BASE+"/pages/shared/announcements.html?portal=teacher", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    pg.click(".ann-cat-tab[data-cat='academic']")
    pg.wait_for_timeout(200)
    print("announcements category active:", pg.eval_on_selector(".ann-cat-tab.active","e=>e.textContent.trim()"))

    # Submissions tab switching
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    tabs=pg.eval_on_selector_all("#submissionTabs > [role=tab]","els=>els.map(e=>e.textContent.trim())")
    print("submission tabs:", tabs)
    pg.click("#submissionTabs > [role=tab]:nth-child(3)")
    pg.wait_for_timeout(200)
    print("submission active after click:", pg.eval_on_selector("#submissionTabs > [role=tab].active","e=>e.textContent.trim()"))

    # Reports tab switching
    pg.goto(BASE+"/pages/teacher/teacher-reports.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    pg.click("#reportTabs > [role=tab]:nth-of-type(2)")
    pg.wait_for_timeout(200)
    print("reports active after click:", pg.eval_on_selector("#reportTabs > [role=tab].active","e=>e.textContent.trim()"))

    # Roster search
    pg.goto(BASE+"/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    before=pg.eval_on_selector_all("#rosterTable tbody tr","els=>els.length") if pg.query_selector("#rosterTable tbody tr") else -1
    pg.fill("#rosterSearchInput","Sophea")
    pg.wait_for_timeout(300)
    after=pg.eval_on_selector_all("#rosterTable tbody tr","els=>els.length") if pg.query_selector("#rosterTable tbody tr") else -1
    print("roster search rows:", before,"->",after)

    print("JS ERRORS:", errs)
    b.close()
