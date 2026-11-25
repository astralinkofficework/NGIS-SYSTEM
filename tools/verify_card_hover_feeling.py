import os
from playwright.sync_api import sync_playwright

output_dir = r"C:\Users\oudom\.gemini\antigravity\brain\f0e0db56-cd04-4f51-a7f8-40ba21b43536"
os.makedirs(output_dir, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    
    # 1. Test department.html (Reference Hub Card)
    page_hub = browser.new_page(viewport={'width': 1280, 'height': 900})
    page_hub.goto('http://127.0.0.1:3000/pages/shared/department.html?id=english&portal=student')
    page_hub.wait_for_timeout(600)
    
    hub_card = page_hub.query_selector('.hub-card')
    hub_normal = page_hub.evaluate('''el => ({
        transform: getComputedStyle(el).transform,
        shadow: getComputedStyle(el).boxShadow,
        border: getComputedStyle(el).borderColor,
        cursor: getComputedStyle(el).cursor
    })''', hub_card)
    
    hub_card.hover()
    page_hub.wait_for_timeout(300)
    hub_hover = page_hub.evaluate('''el => ({
        transform: getComputedStyle(el).transform,
        shadow: getComputedStyle(el).boxShadow,
        border: getComputedStyle(el).borderColor,
        cursor: getComputedStyle(el).cursor
    })''', hub_card)
    
    page_hub.screenshot(path=os.path.join(output_dir, "hover_feel_reference_hub_card.png"))
    
    # 2. Test departments.html (Target Department Card)
    page_dept = browser.new_page(viewport={'width': 1280, 'height': 900})
    page_dept.goto('http://127.0.0.1:3000/pages/shared/departments.html?portal=student')
    page_dept.wait_for_timeout(600)
    
    dept_card = page_dept.query_selector('.dept-card')
    dept_normal = page_dept.evaluate('''el => ({
        transform: getComputedStyle(el).transform,
        shadow: getComputedStyle(el).boxShadow,
        border: getComputedStyle(el).borderColor,
        cursor: getComputedStyle(el).cursor
    })''', dept_card)
    
    dept_card.hover()
    page_dept.wait_for_timeout(300)
    dept_hover = page_dept.evaluate('''el => ({
        transform: getComputedStyle(el).transform,
        shadow: getComputedStyle(el).boxShadow,
        border: getComputedStyle(el).borderColor,
        cursor: getComputedStyle(el).cursor
    })''', dept_card)
    
    page_dept.screenshot(path=os.path.join(output_dir, "hover_feel_departments_card.png"))
    
    # Close browser
    browser.close()

print("="*60)
print("CARD HOVER TACTILE COMPARISON:")
print("Reference Hub Card (department.html):")
print("  Normal:", hub_normal)
print("  Hover: ", hub_hover)
print("\nTarget Department Card (departments.html):")
print("  Normal:", dept_normal)
print("  Hover: ", dept_hover)
print("="*60)
