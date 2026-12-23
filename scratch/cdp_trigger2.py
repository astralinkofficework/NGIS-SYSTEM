from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url or "fonts.gstatic" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-roster.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(500)
    print("box vars:", pg.evaluate("(()=>{const c=getComputedStyle(document.documentElement);return {bg:c.getPropertyValue('--box-bg'),bd:c.getPropertyValue('--box-border'),r:c.getPropertyValue('--box-radius')}})()"))
    print("trigger computed:", pg.evaluate("(()=>{const e=document.querySelector('.roster-filter-bar .ngis-dd-trigger');const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius}})()"))
    cdp=pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc=cdp.send("DOM.getDocument",{"depth":-1})
    rid=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":".roster-filter-bar .ngis-dd-trigger"})["nodeId"]
    ms=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":rid})
    for r in ms.get("matchedCSSRules",[]):
        rule=r["rule"]; txt=rule["selectorList"]["text"]
        if "--box-bg" in str(rule["style"]["cssProperties"]) or "flat-input-bg" in str(rule["style"]["cssProperties"]):
            print("SPEC",r.get("matchingSelectors"),"|",txt[:100])
    b.close()
