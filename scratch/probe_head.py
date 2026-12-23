from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    print(pg.evaluate("""(()=>[...document.head.children].slice(-14).map(n=>n.tagName+'#'+(n.id||'')+'['+(n.getAttribute('href')||'').slice(-40)+']'))()"""))
    b.close()
