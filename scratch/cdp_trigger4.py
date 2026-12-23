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
    for i in (77,78):
        rule=ms["matchedCSSRules"][i]["rule"]
        print("=== RULE",i,"===")
        print("SELECTOR:",rule["selectorList"]["text"])
        print("PROPS:",[ (p["name"],p["value"],p.get("important")) for p in rule["style"]["cssProperties"] if p["name"] in ("background","background-color","border","border-radius")])
    b.close()
