from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    print(pg.evaluate("""(()=>{const e=document.querySelector('.ngis-nav-desktop-row .ngis-nav-brand-wrap');
      return {disp:getComputedStyle(e).display, bodyCls:document.body.className, sideCls:document.querySelector('#sidebar').className,
        matches: e.matches('html body:not(.sidebar-collapsed):not(:has(#sidebar.collapsed)) .ngis-nav-desktop-row .ngis-nav-brand-wrap')};})()"""))
    cdp=pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc=cdp.send("DOM.getDocument"); node=cdp.send("DOM.querySelector",{"nodeId":doc["root"]["nodeId"],"selector":".ngis-nav-desktop-row .ngis-nav-brand-wrap"})
    mats=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":node["nodeId"]})
    for m in mats.get("matchedCSSRules",[]):
        for pty in m["rule"]["style"]["cssProperties"]:
            if pty["name"]=="display" and "none" in pty["value"]:
                print("HIDE:", m["rule"]["selectorList"]["text"][:150], "=>", pty["value"])
    b.close()
