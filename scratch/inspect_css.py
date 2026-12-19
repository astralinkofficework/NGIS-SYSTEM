import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width":1440,"height":900})
        await pg.goto("http://127.0.0.1:3000/pages/student/student-grades.html", wait_until="networkidle")
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send("DOM.enable"); await cdp.send("CSS.enable")
        doc = await cdp.send("DOM.getDocument")
        node = await cdp.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#srViewerBack"})
        rules = await cdp.send("CSS.getMatchedStylesForNode", {"nodeId": node["nodeId"]})
        for r in rules.get("matchedCSSRules", []):
            style = r["rule"]["style"]
            props = {p["name"]: p["value"] for p in style.get("cssProperties", []) if p.get("name") in ("display","visibility")}
            if props:
                print(style.get("cssText", "")[:160], "|", props)
        await b.close()
asyncio.run(main())
