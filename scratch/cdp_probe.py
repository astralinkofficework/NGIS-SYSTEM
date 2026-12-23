from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    cdp=pg.context.new_cdp_session(pg)
    cdp.send("DOM.enable"); cdp.send("CSS.enable")
    for sel in ["#submissionTabs > [role=tab]:not(.active)", "#submissionTabs > [role=tab].active", "#searchStudent"]:
        node=pg.query_selector(sel)
        if not node: continue
        obj=cdp.send("DOM.requestNode",{"objectId":node.evaluate_handle("e=>e")._impl_obj._remote_object_id}) if False else None
        # use evaluate to get matched rules via CSS.getMatchedStylesForNode
        doc=cdp.send("DOM.getDocument",{"depth":-1})
        # simpler: use querySelector via DOM.querySelector
        rid=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":sel})["nodeId"]
        ms=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":rid})
        print("\n===",sel,"===")
        for r in ms.get("matchedCSSRules",[]):
            rule=r["rule"]
            txt=rule["selectorList"]["text"]
            props={p["name"]:p["value"] for p in rule["style"]["cssProperties"] if p["name"] in ("background","background-color","border","border-radius","border-bottom","color")}
            if props:
                print("  ", rule["origin"], txt[:120], props)
    b.close()
