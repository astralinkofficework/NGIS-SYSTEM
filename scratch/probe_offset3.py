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
    node=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":".main"})
    mats=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":node["nodeId"]})
    i=0
    for m in mats.get("matchedCSSRules",[]):
        i+=1
        sel=m["rule"]["selectorList"]["text"]
        for pty in m["rule"]["style"]["cssProperties"]:
            if pty["name"]=="margin-left" and "256" in pty["value"]:
                print(i, sel[:180], "=>", pty["value"])
    print("COMPUTED", pg.evaluate("getComputedStyle(document.querySelector('.main')).marginLeft"))
    b.close()
