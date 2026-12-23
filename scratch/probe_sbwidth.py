from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    cdp=pg.context.new_cdp_session(pg)
    cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc=cdp.send("DOM.getDocument")
    node=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":"#sidebar"})
    mats=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":node["nodeId"]})
    for m in mats.get("matchedCSSRules",[]):
        for pty in m["rule"]["style"]["cssProperties"]:
            if pty["name"] in ("width","min-width","--sidebar-w"):
                print(m["rule"]["selectorList"]["text"], "=>", pty["name"], pty["value"], "imp" if pty.get("important") else "")
    print("COMPUTED --sidebar-w on #sidebar:", pg.evaluate("getComputedStyle(document.querySelector('#sidebar')).getPropertyValue('--sidebar-w')"))
    b.close()
