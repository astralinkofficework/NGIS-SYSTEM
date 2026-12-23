from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    cdp=pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc=cdp.send("DOM.getDocument",{"depth":-1})
    rid=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":".roster-filter-bar .ngis-dd-trigger"})["nodeId"]
    ms=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":rid})
    for i,r in enumerate(ms.get("matchedCSSRules",[])):
        rule=r["rule"]; txt=rule["selectorList"]["text"]
        props={pr["name"]:pr["value"] for pr in rule["style"]["cssProperties"] if pr["name"] in ("background","background-color","border","border-radius")}
        if any("flat-input-bg" in str(v) or "box-bg" in str(v) for v in props.values()):
            print(i, "IMPORTANT" if "important" in str(props) else "", txt[:260])
    b.close()
