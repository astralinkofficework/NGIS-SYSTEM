from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    for name,sel in [("teacher-roster",".roster-filter-bar .ngis-dd-trigger"),("teacher-lessons",".tp-filter-bar .ngis-dd-trigger")]:
        pg.goto(BASE+"/pages/teacher/"+name+".html", wait_until="domcontentloaded")
        pg.wait_for_timeout(500)
        cdp=pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
        doc=cdp.send("DOM.getDocument",{"depth":-1})
        rid=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":sel})["nodeId"]
        ms=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":rid})
        print("===",name,"===")
        for r in ms.get("matchedCSSRules",[]):
            rule=r["rule"]; txt=rule["selectorList"]["text"]
            props={pr["name"]:pr["value"] for pr in rule["style"]["cssProperties"] if pr["name"] in ("background","background-color","border","border-radius")}
            if props and ("flat" in txt or "box" in txt or "ngis-dd-trigger" in txt or "ui-select-trigger" in txt or "stitch" in txt):
                print("  ",txt[:130],props)
    b.close()
