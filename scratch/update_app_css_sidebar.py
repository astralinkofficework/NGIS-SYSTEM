with open('assets/css/app.css', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Replace the legacy collapsed rail styling (lines 975 to 1180)
old_block_start = '  [data-theme="dark"] .sidebar.collapsed {\n    background-color: #141E18 !important;\n    border-right-color: rgba(255, 255, 255, 0.08) !important;\n  }'
assert old_block_start in content, "old_block_start not found"

# Find end of old block: right before '  /* Adjust Main Content Area */'
idx_start = content.index(old_block_start)
idx_end = content.index('  /* Adjust Main Content Area */', idx_start)

new_clean_block = """  [data-theme="dark"] .sidebar.collapsed {
    background-color: transparent !important;
    border-right-color: transparent !important;
  }

  /* Full Desktop Collapse - strictly 0px width, no icon rail, completely hidden */
  .sidebar.collapsed * {
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
  }

  .sidebar.collapsed .sidebar-expand-btn,
  body.sidebar-collapsed > .sidebar-expand-btn,
  .sidebar.collapsed ~ .sidebar-expand-btn {
    display: none !important;
    opacity: 0 !important;
    pointer-events: none !important;
  }
"""

content = content[:idx_start] + new_clean_block + content[idx_end:]

# 2. Replace lines 3467 to 3506 in the media query block
old_media_rail = '  html body #sidebar.sidebar.collapsed > .side-brand { padding: 0 8px !important; justify-content: center !important; }'
assert old_media_rail in content, "old_media_rail not found"

idx_m_start = content.index(old_media_rail)
idx_m_end = content.index('/* ── Tablet / mobile drawer ──', idx_m_start)

# Notice lines 3507 has '}' ending the @media block. Let's find where the @media ends.
# Let's inspect the exact lines between idx_m_start and idx_m_end
m_slice = content[idx_m_start:idx_m_end]
print("m_slice snippet:", m_slice[-100:])

# We want to replace all those html body #sidebar.sidebar.collapsed rules with nothing or a single rule:
# html body #sidebar.sidebar.collapsed * { visibility: hidden !important; pointer-events: none !important; }
new_m_block = """  html body #sidebar.sidebar.collapsed * {
    visibility: hidden !important;
    opacity: 0 !important;
    pointer-events: none !important;
  }
}

"""

# Let's find the closing brace before /* ── Tablet / mobile drawer ──
idx_brace = content.rfind('}', idx_m_start, idx_m_end)
content = content[:idx_m_start] + new_m_block + content[idx_m_end:]

with open('assets/css/app.css', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully updated assets/css/app.css!")
