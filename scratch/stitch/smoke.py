from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000/"
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={"width":1280,"height":900})
    errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))

    # Roster search + filter
    pg.goto(BASE+"pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(700)
    before=pg.locator("#rosterTableBody tr").count()
    pg.fill("#rosterSearchInput","Bopha")
    pg.wait_for_timeout(400)
    after=pg.locator("#rosterTableBody tr").count()
    print("roster search rows:",before,"->",after)
    pg.fill("#rosterSearchInput",""); pg.wait_for_timeout(300)

    # Roster modal quick view
    pg.locator("#rosterTableBody .action-icon-btn").first.click()
    pg.wait_for_timeout(400)
    print("roster modal visible:", pg.locator("#studentDetailModal").is_visible())

    # Submissions tabs
    pg.goto(BASE+"pages/teacher/teacher-submissions.html",wait_until="networkidle"); pg.wait_for_timeout(700)
    tabs=pg.locator("[role='tab']")
    print("submissions tabs:",tabs.count())
    if tabs.count()>=2:
        tabs.nth(1).click(); pg.wait_for_timeout(300)
        print("submissions tab 2 selected:",tabs.nth(1).get_attribute("aria-selected"))

    # Reports tabs
    pg.goto(BASE+"pages/teacher/teacher-reports.html",wait_until="networkidle"); pg.wait_for_timeout(700)
    rtabs=pg.locator("[role='tab']")
    print("reports tabs:",rtabs.count())
    if rtabs.count()>=2:
        rtabs.nth(1).click(); pg.wait_for_timeout(300)
        print("reports tab 2 selected:",rtabs.nth(1).get_attribute("aria-selected"))

    # Notifications mark-all / filter
    pg.goto(BASE+"pages/teacher/teacher-notifications.html",wait_until="networkidle"); pg.wait_for_timeout(700)
    unread=pg.locator(".ngis-notification-card-dot").count()
    print("notification cards:",unread)

    # Incident create modal
    pg.goto(BASE+"pages/teacher/teacher-incident-reports.html",wait_until="networkidle"); pg.wait_for_timeout(700)
    btn=pg.locator("button:has-text('Create')").first
    if btn.count():
        btn.click(); pg.wait_for_timeout(400)
        print("incident modal visible:", pg.locator("#incCreateModal").is_visible())

    print("JS ERRORS:",errs[:5])
    b.close()
