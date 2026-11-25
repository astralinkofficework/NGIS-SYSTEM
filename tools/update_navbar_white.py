with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update Section 1 (.ngis-navbar container)
sec1_old = """.ngis-navbar {
  display: block;
  width: 100% !important;
  max-width: 100% !important;
  position: relative !important;
  top: auto !important;
  left: auto !important;
  right: auto !important;
  z-index: 50;
  background: transparent !important;
  background-color: transparent !important;
  background-image: none !important;
  border: none !important;
  border-bottom: none !important;
  box-shadow: none !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;"""

sec1_new = """.ngis-navbar {
  display: block;
  width: 100% !important;
  max-width: 100% !important;
  position: relative !important;
  top: auto !important;
  left: auto !important;
  right: auto !important;
  z-index: 50;
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  background-image: none !important;
  border: none !important;
  border-bottom: 1px solid #E1E9E3 !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.04) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;"""

# 2. Update dark theme navbar
dark_nav_old = """[data-theme="dark"] .ngis-navbar {
  background: transparent !important;
  background-color: transparent !important;
  background-image: none !important;
  border: none !important;
  border-bottom: none !important;
  box-shadow: none !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}"""

dark_nav_new = """[data-theme="dark"] .ngis-navbar {
  background: #18241E !important;
  background-color: #18241E !important;
  background-image: none !important;
  border: none !important;
  border-bottom: 1px solid #29352E !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.25) !important;
  backdrop-filter: none !important;
  -webkit-backdrop-filter: none !important;
}"""

# 3. Update search wrap
search_wrap_old = """.ngis-nav-search-wrap {
  position: relative !important;
  display: flex !important;
  align-items: center !important;
  flex: 1 1 480px !important;
  max-width: 580px !important;
  min-width: 220px !important;
  height: 46px !important;
  min-height: 46px !important;
  max-height: 46px !important;
  background: transparent !important;
  background-color: transparent !important;
  border: 1px solid var(--ngis-search-border, #E1E9E3) !important;
  border-radius: 8px !important;
  padding: 0 14px !important;
  box-sizing: border-box !important;
  cursor: pointer !important;
  box-shadow: none !important;
  transition: all 160ms cubic-bezier(0.16, 1, 0.3, 1) !important;
}

[data-theme="dark"] .ngis-nav-search-wrap {
  background: transparent !important;
  background-color: transparent !important;
  border-color: #29352E !important;
}

.ngis-nav-search-wrap:hover {
  border-color: #CBD5E1 !important;
}

.ngis-nav-search-wrap:focus-within {
  border-color: #176B45 !important;
  box-shadow: 0 0 0 3px rgba(23, 107, 69, 0.12) !important;
}

[data-theme="dark"] .ngis-nav-search-wrap:focus-within {
  border-color: #34D399 !important;
  box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.2) !important;
}"""

search_wrap_new = """.ngis-nav-search-wrap {
  position: relative !important;
  display: flex !important;
  align-items: center !important;
  flex: 1 1 480px !important;
  max-width: 580px !important;
  min-width: 220px !important;
  height: 46px !important;
  min-height: 46px !important;
  max-height: 46px !important;
  background: #F7F9F7 !important;
  background-color: #F7F9F7 !important;
  border: 1px solid #E1E9E3 !important;
  border-radius: 8px !important;
  padding: 0 14px !important;
  box-sizing: border-box !important;
  cursor: pointer !important;
  box-shadow: none !important;
  transition: all 160ms cubic-bezier(0.16, 1, 0.3, 1) !important;
}

[data-theme="dark"] .ngis-nav-search-wrap {
  background: #1F2E26 !important;
  background-color: #1F2E26 !important;
  border-color: #2D3A31 !important;
}

.ngis-nav-search-wrap:hover {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  border-color: #CBD5E1 !important;
}

.ngis-nav-search-wrap:focus-within {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  border-color: #176B45 !important;
  box-shadow: 0 0 0 3px rgba(23, 107, 69, 0.12) !important;
}

[data-theme="dark"] .ngis-nav-search-wrap:hover,
[data-theme="dark"] .ngis-nav-search-wrap:focus-within {
  background: #18241E !important;
  background-color: #18241E !important;
  border-color: #34D399 !important;
  box-shadow: 0 0 0 3px rgba(52, 211, 153, 0.2) !important;
}"""

# 4. Update section 6b
sec6b_start = text.find("/* ── 6b. Hero Surface Contrast Adaptation")
sec7_start = text.find("/* ── 7. Floating Dropdown Panels with Upward Caret Pointer")

if sec6b_start != -1 and sec7_start != -1:
    sec6b_new = """/* ── 6b. Global White Surface Navbar System (Solid #FFFFFF, crisp border, zero transparency bleed) ── */
.ngis-navbar {
  background: #FFFFFF !important;
  background-color: #FFFFFF !important;
  background-image: none !important;
  border-bottom: 1px solid #E1E9E3 !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.04) !important;
}

[data-theme="dark"] .ngis-navbar {
  background: #18241E !important;
  background-color: #18241E !important;
  background-image: none !important;
  border-bottom: 1px solid #29352E !important;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.25) !important;
}

"""
    text = text[:sec6b_start] + sec6b_new + text[sec7_start:]
    print("SUCCESS: Replaced section 6b!")
else:
    print("Warning: Section 6b or 7 markers not found!")

# Apply replacements 1, 2, 3
for old_s, new_s, label in [(sec1_old, sec1_new, "Section 1"), (dark_nav_old, dark_nav_new, "Dark Navbar"), (search_wrap_old, search_wrap_new, "Search Wrap")]:
    if old_s in text:
        text = text.replace(old_s, new_s, 1)
        print(f"SUCCESS: Replaced {label}!")
    else:
        # try newline normalization
        old_n = old_s.replace('\r\n', '\n')
        new_n = new_s.replace('\r\n', '\n')
        text_n = text.replace('\r\n', '\n')
        if old_n in text_n:
            text = text_n.replace(old_n, new_n, 1)
            print(f"SUCCESS (normalized): Replaced {label}!")
        else:
            print(f"ERROR: Could not find {label}!")

with open('assets/css/navbar.css', 'w', encoding='utf-8') as f:
    f.write(text)

print("Saved assets/css/navbar.css successfully!")
