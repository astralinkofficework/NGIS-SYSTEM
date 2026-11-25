with open('pages/student/student-lost-found.html', 'r', encoding='utf-8') as f:
    content = f.read()

target = """  /* Modal overlay transitions */
  .lf-modal-overlay {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.12);
    backdrop-filter: none;
    -webkit-backdrop-filter: none;
    filter: none;
    z-index: 2000;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
  }
  .lf-modal-overlay:not(.show):not(.open) {
    display: none !important;
    pointer-events: none !important;
    opacity: 0 !important;
  }
  .lf-modal-overlay.show,
  .lf-modal-overlay.open {
    display: flex !important;
    opacity: 1 !important;
    pointer-events: auto !important;
  }
  .lf-modal {
    background: #ffffff !important;
    border: 1px solid #E1E9E3 !important;
    border-radius: 16px !important;
    box-shadow: 0 20px 48px -12px rgba(15, 23, 20, 0.18), 0 0 0 1px rgba(15, 23, 20, 0.04) !important;
    width: 100% !important;
    max-width: 680px !important;
    max-height: min(90vh, 780px) !important;
    max-height: min(90dvh, 780px) !important;
    overflow-y: auto !important;
    -webkit-overflow-scrolling: touch !important;
    position: relative !important;
    transform: scale(0.98) translateY(6px);
    opacity: 0;
    transition: transform 0.18s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.18s ease !important;
  }
  .lf-modal-overlay.show .lf-modal,
  .lf-modal-overlay.open .lf-modal {
    transform: scale(1) translateY(0) !important;
    opacity: 1 !important;
  }"""

replacement = """  /* Modal overlay transitions & frosted glass blur */
  .lf-modal-overlay {
    position: fixed;
    inset: 0;
    background: rgba(15, 23, 42, 0.48) !important;
    backdrop-filter: blur(8px) !important;
    -webkit-backdrop-filter: blur(8px) !important;
    z-index: 2000;
    opacity: 0;
    pointer-events: none;
    transition: opacity 220ms cubic-bezier(0.16, 1, 0.3, 1), backdrop-filter 220ms cubic-bezier(0.16, 1, 0.3, 1) !important;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
  }
  .lf-modal-overlay:not(.show):not(.open) {
    display: none !important;
    pointer-events: none !important;
    opacity: 0 !important;
  }
  .lf-modal-overlay.show,
  .lf-modal-overlay.open {
    display: flex !important;
    opacity: 1 !important;
    pointer-events: auto !important;
  }
  .lf-modal {
    background: #ffffff !important;
    border: 1px solid #E1E9E3 !important;
    border-radius: 16px !important;
    box-shadow: 0 24px 54px -12px rgba(15, 23, 42, 0.22), 0 0 0 1px rgba(15, 23, 42, 0.05) !important;
    width: 100% !important;
    max-width: 680px !important;
    max-height: min(90vh, 780px) !important;
    max-height: min(90dvh, 780px) !important;
    overflow-y: auto !important;
    -webkit-overflow-scrolling: touch !important;
    position: relative !important;
    transform: translateY(14px) scale(0.96);
    opacity: 0;
    transition: transform 240ms cubic-bezier(0.16, 1, 0.3, 1), opacity 240ms cubic-bezier(0.16, 1, 0.3, 1) !important;
  }
  .lf-modal-overlay.show .lf-modal,
  .lf-modal-overlay.open .lf-modal {
    transform: translateY(0) scale(1) !important;
    opacity: 1 !important;
  }"""

if target in content:
    new_content = content.replace(target, replacement, 1)
    with open('pages/student/student-lost-found.html', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated student-lost-found.html modal styles!")
else:
    content_norm = content.replace('\r\n', '\n')
    target_norm = target.replace('\r\n', '\n')
    if target_norm in content_norm:
        new_content = content_norm.replace(target_norm, replacement.replace('\r\n', '\n'), 1)
        with open('pages/student/student-lost-found.html', 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("SUCCESS: Updated student-lost-found.html with normalized newlines!")
    else:
        print("ERROR: Target not found in student-lost-found.html!")
