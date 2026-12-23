from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    checks={
      "tp-table-card":".tp-table-card",
      "tp-kpi-card":".tp-kpi-card",
      "status badge":".status-badge, .ngis-status-badge, .st-pill, [class*=status-pill]",
      "primary btn":".btn-primary, [class*=primary-btn], .grading-queue, button:has-text('Upload Assignment')",
      "pagination":".ngis-pag-btn, .ngis-pag-nav button",
      "table header":"thead, .tp-table thead",
    }
    for k,s in checks.items():
        el=pg.query_selector(s)
        print(k, "->", el.evaluate("e=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius}}") if el else "MISSING")
    b.close()
