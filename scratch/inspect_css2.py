import asyncio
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
            sel = r["rule"]["selectorList"]["text"]
            if "inline-flex !important" in r["rule"]["style"].get("cssText",""):
                print("SELECTOR:", sel)
        await b.close()
asyncio.run(main())
