with open(r'assets/js/layout.js', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update closeModalElement
target1 = '''  function closeModalElement(modal) {
    if (!modal) return;
    try {
      if (window.NGIS_MODAL && typeof window.NGIS_MODAL.close === "function" && modal.classList.contains("ngis-modal-backdrop-root")) {
        window.NGIS_MODAL.close(modal, true);
      }
    } catch (_) {}'''

replacement1 = '''  function closeModalElement(modal) {
    if (!modal) return;
    if (modal.id === "mobileNewRequestModal" && typeof window.closeNewRequestModal === "function" && window.srvIsDirty) {
      window.closeNewRequestModal();
      return;
    }
    try {
      if (window.NGIS_MODAL && typeof window.NGIS_MODAL.close === "function" && modal.classList.contains("ngis-modal-backdrop-root")) {
        window.NGIS_MODAL.close(modal, true);
      }
    } catch (_) {}'''

# 2. Update Escape handler
target2 = '''  // Global Escape key handler for open modals
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const logoutM = document.getElementById("ngisLogoutModal");
      if (logoutM) {
        logoutM.remove();
        document.body.classList.remove("modal-open");
        document.body.style.overflow = "";
        return;
      }
      const visibleModal = document.querySelector(
        ".modal-overlay.show, .modal-overlay.open, .lf-modal-overlay.show, .lf-modal-overlay.open, " +
        ".fixed.inset-0:not(.hidden):not([style*='display: none']):not([style*='display:none'])"
      );
      if (visibleModal) {
        closeModalElement(visibleModal);
      }
    }
  });'''

replacement2 = '''  // Global Escape key handler for open modals
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (document.getElementById("ngisUniversalDialogBackdrop")) {
        // Universal dialog handles its own Escape dismissal; do not close underlying page modals
        return;
      }
      const logoutM = document.getElementById("ngisLogoutModal");
      if (logoutM) {
        logoutM.remove();
        document.body.classList.remove("modal-open");
        document.body.style.overflow = "";
        return;
      }
      const visibleModal = document.querySelector(
        ".modal-overlay.show, .modal-overlay.open, .lf-modal-overlay.show, .lf-modal-overlay.open, " +
        ".fixed.inset-0:not(.hidden):not([style*='display: none']):not([style*='display:none'])"
      );
      if (visibleModal) {
        if (visibleModal.id === "mobileNewRequestModal" && typeof window.closeNewRequestModal === "function") {
          window.closeNewRequestModal();
          return;
        }
        closeModalElement(visibleModal);
      }
    }
  });'''

assert target1 in code, "target1 not found in layout.js"
assert target2 in code, "target2 not found in layout.js"

code = code.replace(target1, replacement1, 1)
code = code.replace(target2, replacement2, 1)

with open(r'assets/js/layout.js', 'w', encoding='utf-8') as f:
    f.write(code)

print("SUCCESS: Updated assets/js/layout.js")
