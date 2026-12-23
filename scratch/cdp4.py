from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if ("fonts.google" in r.request.url or "fonts.gstatic" in r.request.url or "flat-surfaces.css" in r.request.url) else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    print("sheets:", pg.evaluate("[...document.styleSheets].map(s=>s.href||'INLINE').filter(x=>x.includes('flat')||x==='INLINE')"))
    cdp=pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc=cdp.send("DOM.getDocument",{"depth":-1})
    sel="#searchStudent"
    rid=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":sel})["nodeId"]
    ms=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":rid})
    for r in ms.get("matchedCSSRules",[]):
        rule=r["rule"]; txt=rule["selectorList"]["text"]
        props={pr["name"]:pr["value"] for pr in rule["style"]["cssProperties"] if pr["name"] in ("background","background-color","border","border-radius","border-bottom")}
        if props and ("flat" in txt or "stitch" in txt or "ngis-buttons" in str(rule.get("styleSheetId")) or "search" in txt):
            print("  ",txt[:110], props)
    b.close()
