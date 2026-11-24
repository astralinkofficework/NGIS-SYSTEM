import os

with open(r'assets/js/ux-system.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Locate the backdrop creation to end of cardHtml
idx_start = content.find('      // Backdrop container\n      var backdrop = document.createElement("div");')
if idx_start == -1:
    idx_start = content.find('      // Backdrop container\r\n      var backdrop = document.createElement("div");')

idx_end = content.find("        '</div>';\n\n      backdrop.innerHTML = cardHtml;")
if idx_end == -1:
    idx_end = content.find("        '</div>';\r\n\r\n      backdrop.innerHTML = cardHtml;")

if idx_start != -1 and idx_end != -1:
    idx_end += len("        '</div>';")
    target_block = content[idx_start:idx_end]
    
    replacement_block = '''      // Check if current context is Student Portal
      var isStudentPortal = Boolean(
        (opts && opts.portal === "student") ||
        (document.body && (
          document.body.dataset.portal === "student" ||
          document.body.dataset.role === "student" ||
          document.body.dataset.page === "student"
        )) ||
        (window.PAGE && (
          window.PAGE.role === "student" ||
          window.PAGE.portal === "student"
        )) ||
        (window.location.pathname && window.location.pathname.indexOf("/pages/student/") !== -1) ||
        (typeof URLSearchParams !== "undefined" && new URLSearchParams(window.location.search).get("portal") === "student")
      );

      // Backdrop container
      var backdrop = document.createElement("div");
      backdrop.id = "ngisUniversalDialogBackdrop";
      backdrop.className = "ngis-dialog-backdrop" + (isStudentPortal ? " ngis-dialog-backdrop--student" : "");
      backdrop.setAttribute("role", "dialog");
      backdrop.setAttribute("aria-modal", "true");
      backdrop.setAttribute("aria-labelledby", "ngisDialogTitle");
      backdrop.setAttribute("aria-describedby", "ngisDialogDesc");
      backdrop.style.zIndex = "100000";

      // Dialog Card Markup
      var cardHtml;
      if (isStudentPortal) {
        // Clean, modern, responsive dialog for Student Portal
        cardHtml =
          '<div class="ngis-dialog-card ngis-dialog-card--student' + (isDestructive ? ' ngis-dialog-card--destructive' : '') + '">' +
            // Header: Clean title + Close button ('X')
            '<div class="ngis-dialog-header ngis-dialog-header--student">' +
              '<h2 id="ngisDialogTitle" class="ngis-dialog-title ngis-dialog-title--student">' + esc(title) + '</h2>' +
              '<button type="button" class="ngis-dialog-close-btn" aria-label="Close dialog" data-action="cancel" title="' + esc(cancelLabel) + '">' +
                '<span data-ngis-icon="close" aria-hidden="true">&times;</span>' +
              '</button>' +
            '</div>' +

            // Body: Clean, concise description without empty icon badge, badge or consequence box
            '<div class="ngis-dialog-body ngis-dialog-body--student">' +
              '<p id="ngisDialogDesc" class="ngis-dialog-desc ngis-dialog-desc--student">' + esc(description) + '</p>' +
            '</div>' +

            // Footer: Neutral secondary action (Keep Editing) and destructive/primary confirm button (Discard Request)
            '<div class="ngis-dialog-footer ngis-dialog-footer--student">' +
              '<button type="button" class="ngis-btn ngis-dialog-cancel-btn ngis-dialog-cancel-btn--student" data-action="cancel">' +
                esc(cancelLabel) +
              '</button>' +
              '<button type="button" class="ngis-btn ' + (isDestructive ? 'ngis-btn-danger' : 'ngis-btn-primary') + ' ngis-dialog-confirm-btn ngis-dialog-confirm-btn--student" data-action="confirm">' +
                esc(confirmLabel) +
              '</button>' +
            '</div>' +
          '</div>';
      } else {
        // Rich badge & consequence layout for administrative & management portals
        cardHtml =
          '<div class="ngis-dialog-card' + (isDestructive ? ' ngis-dialog-card--destructive' : '') + '">' +
            // Header with functional close button
            '<div class="ngis-dialog-header">' +
              '<div class="ngis-dialog-title-group">' +
                '<div class="ngis-dialog-icon-badge ' + (isDestructive ? 'is-danger' : 'is-primary') + '">' +
                  '<span data-ngis-icon="' + esc(icon) + '" aria-hidden="true"></span>' +
                '</div>' +
                '<div class="min-w-0 flex-1">' +
                  '<h2 id="ngisDialogTitle" class="ngis-dialog-title">' + esc(title) + '</h2>' +
                  (isRecoverable
                    ? '<span class="ngis-dialog-badge is-recoverable">Action can be reversed</span>'
                    : '<span class="ngis-dialog-badge is-irreversible">Cannot be undone</span>') +
                '</div>' +
              '</div>' +
              '<button type="button" class="ngis-dialog-close-btn" aria-label="Close dialog" data-action="cancel">' +
                '<span data-ngis-icon="close" aria-hidden="true">&times;</span>' +
              '</button>' +
            '</div>' +

            // Body: Description and Real Impact Box
            '<div class="ngis-dialog-body">' +
              '<p id="ngisDialogDesc" class="ngis-dialog-desc">' + esc(description) + '</p>' +
              (consequence
                ? '<div class="ngis-dialog-consequence">' +
                    '<div class="ngis-dialog-consequence-title">What happens next:</div>' +
                    '<div class="ngis-dialog-consequence-body">' + esc(consequence) + '</div>' +
                  '</div>'
                : '') +
            '</div>' +

            // Footer: Action-oriented buttons
            '<div class="ngis-dialog-footer">' +
              '<button type="button" class="ngis-btn ngis-btn-ghost ngis-dialog-cancel-btn" data-action="cancel">' +
                esc(cancelLabel) +
              '</button>' +
              '<button type="button" class="ngis-btn ' + (isDestructive ? 'ngis-btn-danger' : 'ngis-btn-primary') + ' ngis-dialog-confirm-btn" data-action="confirm">' +
                esc(confirmLabel) +
              '</button>' +
            '</div>' +
          '</div>';
      }'''
    
    new_content = content[:idx_start] + replacement_block + content[idx_end:]
    with open(r'assets/js/ux-system.js', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("SUCCESS: Updated assets/js/ux-system.js")
else:
    print(f"FAILED to locate boundaries: idx_start={idx_start}, idx_end={idx_end}")
