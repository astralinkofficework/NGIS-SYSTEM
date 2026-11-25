with open('assets/css/navbar.css', 'r', encoding='utf-8') as f:
    text = f.read()

btn_hover_old = """.ngis-nav-btn:hover {
  background-color: transparent !important;
  background: transparent !important;
  opacity: 0.75 !important;
}

[data-theme="dark"] .ngis-nav-btn:hover {
  background-color: transparent !important;
  background: transparent !important;
  opacity: 0.8 !important;
}"""

btn_hover_new = """.ngis-nav-btn:hover {
  background-color: #F1F5F9 !important;
  background: #F1F5F9 !important;
  color: #176B45 !important;
  opacity: 1 !important;
}

[data-theme="dark"] .ngis-nav-btn:hover {
  background-color: rgba(255, 255, 255, 0.08) !important;
  background: rgba(255, 255, 255, 0.08) !important;
  color: #34D399 !important;
  opacity: 1 !important;
}"""

chip_hover_old = """.ngis-nav-profile-chip:hover {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  opacity: 0.82 !important;
}

[data-theme="dark"] .ngis-nav-profile-chip:hover {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  opacity: 0.82 !important;
}"""

chip_hover_new = """.ngis-nav-profile-chip:hover {
  background: #F1F5F9 !important;
  background-color: #F1F5F9 !important;
  border: none !important;
  opacity: 1 !important;
}

[data-theme="dark"] .ngis-nav-profile-chip:hover {
  background: rgba(255, 255, 255, 0.08) !important;
  background-color: rgba(255, 255, 255, 0.08) !important;
  border: none !important;
  opacity: 1 !important;
}"""

for old_s, new_s, label in [(btn_hover_old, btn_hover_new, "btn hover"), (chip_hover_old, chip_hover_new, "chip hover")]:
    if old_s in text:
        text = text.replace(old_s, new_s, 1)
        print(f"SUCCESS: Replaced {label}!")
    else:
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

print("Saved assets/css/navbar.css!")
