from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8933'
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    pg.goto(BASE+'/pages/admin/admin-users-students.html', wait_until='networkidle'); pg.wait_for_timeout(1200)
    cdp=ctx.new_cdp_session(pg)
    cdp.send('DOM.enable'); cdp.send('CSS.enable')
    doc=cdp.send('DOM.getDocument')
    node=cdp.send('DOM.querySelector', {'nodeId':doc['root']['nodeId'],'selector':'body'})
    st=cdp.send('CSS.getMatchedStylesForNode', {'nodeId':node['nodeId']})
    for m in st.get('matchedCSSRules',[]):
        props=[p_ for p_ in m['rule']['style']['cssProperties'] if p_['name']=='padding-bottom']
        if props:
            print(m['rule']['selectorList']['text'], '->', props[0].get('value'), 'imp', props[0].get('important'), '|', m['rule'].get('origin'), m['rule'].get('styleSheetId'))
    b.close()
