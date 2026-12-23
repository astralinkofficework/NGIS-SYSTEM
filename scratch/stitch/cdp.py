from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(800)
    cdp=pg.context.new_cdp_session(pg)
    cdp.send("DOM.enable"); cdp.send("CSS.enable")
    node=cdp.send("DOM.getDocument",{"depth":-1})
    nid=cdp.send("DOM.querySelector",{"nodeId":node["root"]["nodeId"],"selector":"#rosterClassFilter"})["nodeId"]
    st=cdp.send("CSS.getMatchedStylesForNode",{"nodeId":nid})
    for m in st.get("matchedCSSRules",[]):
        rl=m["rule"]["selectorList"]["text"]
        props={d["name"]:d["value"] for d in m["rule"]["style"]["cssProperties"] if d["name"] in ("background-color","background","border","border-radius","height","min-height")}
        if props: print(rl[:160], "=>", props)
    b.close()
