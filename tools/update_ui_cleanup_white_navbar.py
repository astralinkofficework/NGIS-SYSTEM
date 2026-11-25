with open('assets/css/ui-cleanup.css', 'r', encoding='utf-8') as f:
    content = f.read()

import re

# Find the section "GLOBAL TOPBAR & HERO SEARCH BAR TRANSPARENCY"
pos = content.find("GLOBAL TOPBAR & HERO SEARCH BAR TRANSPARENCY")
if pos != -1:
    start = content.rfind("/* =", 0, pos)
    end = content.find("/* =", pos)
    print("Found block from", start, "to", end)
    old_block = content[start:end]
    
    new_block = """/* ==========================================================================
   GLOBAL ENTERPRISE WHITE TOPBAR & SEARCH BAR SYSTEM
   Solid white surface (#FFFFFF), crisp border-bottom (#E1E9E3), zero transparency bleed.
   Clean, responsive, modern school management header across all portals.
   ========================================================================== */
html body .ngis-navbar {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  background-image: none !important;
  border-bottom: 1px solid #E1E9E3 !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.04) !important;
}

[data-theme="dark"] html body .ngis-navbar {
  background: #18241E !important;
  background-color: #18241E !important;
  background-image: none !important;
  border-bottom: 1px solid #29352E !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.25) !important;
}

html body .ngis-navbar .ngis-nav-search-wrap {
  background: #F7F9F7 !important;
  background-color: #F7F9F7 !important;
  border: 1px solid #E1E9E3 !important;
  border-radius: 8px !important;
  box-shadow: none !important;
}

html body .ngis-navbar .ngis-nav-search-wrap:hover {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  border-color: #CBD5E1 !important;
}

html body .ngis-navbar .ngis-nav-search-wrap:focus-within {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  border-color: #176B45 !important;
  box-shadow: 0 0 0 3px rgba(23, 107, 69, 0.12) !important;
}

[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-wrap {
  background: #1F2E26 !important;
  background-color: #1F2E26 !important;
  border-color: #2D3A31 !important;
}

[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-wrap:hover,
[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-wrap:focus-within {
  background: #18241E !important;
  background-color: #18241E !important;
  border-color: #34D399 !important;
}

html body .ngis-navbar .ngis-nav-search-input {
  background: transparent !important;
  color: #29352E !important;
}

html body .ngis-navbar .ngis-nav-search-input::placeholder {
  color: #64748B !important;
}

[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-input {
  color: #F8FAFC !important;
}

[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-input::placeholder {
  color: #94A3B8 !important;
}

html body .ngis-navbar .ngis-nav-search-icon,
html body .ngis-navbar .ngis-nav-search-kbd {
  color: #64748B !important;
}

[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-icon,
[data-theme="dark"] html body .ngis-navbar .ngis-nav-search-kbd {
  color: #94A3B8 !important;
}

"""
    new_content = content[:start] + new_block + content[end:]
    with open('assets/css/ui-cleanup.css', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Replaced search transparency block in ui-cleanup.css!")
else:
    print("ERROR: Block not found in ui-cleanup.css!")
