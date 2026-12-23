from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    ctx=b.new_context(viewport={"width":1280,"height":900})
    pg=ctx.new_page()
    cdp=ctx.new_cdp_session(pg); cdp.send("Network.enable"); cdp.send("Network.setCacheDisabled",{"cacheDisabled":True})
    def route(r):
        u=r.request.url
        if "fonts.google" in u or "fonts.gstatic" in u: return r.abort()
        if "flat-surfaces.css" in u: return r.fulfill(status=200, content_type="text/css", body="/* disabled */")
        return r.continue_()
    pg.route("**/*", route)
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    print("flat sheets:", pg.evaluate("[...document.styleSheets].filter(s=>s.href&&s.href.includes('flat-surfaces')).map(s=>{try{return s.cssRules.length}catch(e){return 'X'}})"))
    print("flat cssRules sample:", pg.evaluate("[...document.styleSheets].filter(s=>s.href&&s.href.includes('flat-surfaces')).map(s=>{try{return [...s.cssRules].slice(0,1).map(r=>r.cssText.slice(0,120))}catch(e){return 'X'}})"))
    cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc=cdp.send("DOM.getDocument",{"depth":-1})
    rid=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":"#searchStudent"})["nodeId"]
    ms=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":rid})
    for r in ms.get("matchedCSSRules",[]):
        rule=r["rule"]; txt=rule["selectorList"]["text"]
        props={pr["name"]:pr["value"] for pr in rule["style"]["cssProperties"] if pr["name"] in ("background-color","border-radius","border")}
        if "flat" in txt or "--st-surface-low" in str(props) or "var(--st-surface-low)" in str(props):
            print("  MATCH",txt[:130],props)
    b.close()
