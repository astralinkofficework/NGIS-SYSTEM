from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    print("tables:", pg.eval_on_selector_all("table","els=>els.map(e=>e.id||e.className)"))
    sel="tbody tr"
    before=pg.eval_on_selector_all(sel,"els=>els.length")
    pg.fill("#rosterSearchInput","Sophea"); pg.wait_for_timeout(400)
    after=pg.eval_on_selector_all(sel,"els=>els.length")
    print("roster search rows:", before,"->",after)
    b.close()
