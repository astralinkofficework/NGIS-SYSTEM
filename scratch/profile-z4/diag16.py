import json
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
USER = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "email": "student@ngis.edu.kh", "role": "student", "portal": "student"}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    pg.add_init_script("localStorage.setItem('ngis_token', 'mock-jwt-token-student'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    pg.goto(BASE + "/pages/student/student-profile.html", wait_until="domcontentloaded")
    pg.wait_for_selector(".stp-tabs", timeout=10000)
    pg.wait_for_timeout(1200)
    cdp = ctx.new_cdp_session(pg)
    cdp.send("DOM.enable"); cdp.send("CSS.enable")
    doc = cdp.send("DOM.getDocument")
    node = cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": ".stp-tabs"})
    styles = cdp.send("CSS.getMatchedStylesForNode", {"nodeId": node["nodeId"]})
    for m in styles.get("matchedCSSRules", []):
        rule = m["rule"]
        sel = rule["selectorList"]["text"]
        props = [p["name"] + ":" + p["value"] for p in rule["style"]["cssProperties"] if p.get("text")]
        joined = "; ".join(props)
        if any(k in joined for k in ["height", "padding", "align", "gap", "display"]):
            print("FILE:", rule.get("styleSheetId"), "|", sel[:110], "|", joined[:260])
    print("INLINE:", styles.get("inlineStyle"))
    ctx.close(); b.close()
