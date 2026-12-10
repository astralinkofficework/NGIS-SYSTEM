/* Canonical Lost & Found view: photo-first marketplace catalog, details and
   upload form shared across Student and Teacher portals. Role changes only the
   surrounding page header and authorized action buttons. */
(function () {
  'use strict';
  var mount = document.querySelector('[data-ngis-lost-found-view]');
  if (!mount) return;
  var template = document.createElement('template');
  template.innerHTML = "<main class=\"main\">\n" +
    "  <header id=\"heroBanner\" role=\"banner\"></header>\n" +
    "  <div class=\"lf-shell\">\n" +
    "    <!-- Photo-Based Marketplace Hero Banner -->\n" +
    "    <section class=\"lf-hero-banner\" aria-label=\"Report lost or found items\">\n" +
    "      <div class=\"lf-hero-copy\">\n" +
    "        <h2 class=\"lf-hero-heading\">Lost something? Found something?</h2>\n" +
    "        <p class=\"lf-hero-sub\">Help return items to their owners.</p>\n" +
    "        <button type=\"button\" class=\"lf-hero-cta\" data-lf-report=\"found\">\n" +
    "          <span data-ngis-icon=\"add\" aria-hidden=\"true\"></span>\n" +
    "          <span>Report an Item</span>\n" +
    "        </button>\n" +
    "      </div>\n" +
    "      <div class=\"lf-hero-collage\" aria-hidden=\"true\">\n" +
    "        <img class=\"lf-hero-img lf-hero-img-1\" src=\"https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=400&q=80\" alt=\"\" loading=\"lazy\">\n" +
    "        <img class=\"lf-hero-img lf-hero-img-2\" src=\"https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?auto=format&fit=crop&w=400&q=80\" alt=\"\" loading=\"lazy\">\n" +
    "        <img class=\"lf-hero-img lf-hero-img-3\" src=\"https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=400&q=80\" alt=\"\" loading=\"lazy\">\n" +
    "      </div>\n" +
    "    </section>\n" +
    "    <!-- Visual Category Navigation -->\n" +
    "    <nav class=\"lf-category-strip\" id=\"lfCategoryStrip\" aria-label=\"Item categories\">\n" +
    "      <button type=\"button\" class=\"lf-cat-chip is-active\" data-cat=\"all\" aria-pressed=\"true\">\n" +
    "        <span class=\"lf-cat-icon\" aria-hidden=\"true\"><span data-ngis-icon=\"grid\"></span></span>\n" +
    "        <span>All Items</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"electronics\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1600294037681-c80b4cb5b434?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Electronics</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"books\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Books &amp; Stationery</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"bottles\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1602143407151-7111542de6e8?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Bottles</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"bags\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Bags</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"clothing\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1556905055-8f358a7a47b2?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Clothing</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"supplies\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1586281380349-632531db7ed4?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>IDs &amp; Badges</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"jewelry\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1572635196237-14b3f281503f?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Accessories</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"keys\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1582139329536-e7284fece509?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Keys</span>\n" +
    "      </button>\n" +
    "      <button type=\"button\" class=\"lf-cat-chip\" data-cat=\"sports\" aria-pressed=\"false\">\n" +
    "        <img class=\"lf-cat-thumb\" src=\"https://images.unsplash.com/photo-1519861531473-9200262188bf?auto=format&fit=crop&w=160&q=80\" alt=\"\" loading=\"lazy\" onerror=\"this.style.display='none'\">\n" +
    "        <span>Sports</span>\n" +
    "      </button>\n" +
    "    </nav>\n" +
    "    <!-- Filter & Search Controls Card -->\n" +
    "    <section class=\"lf-controls-card\" aria-label=\"Search and filter lost and found items\">\n" +
    "      <div class=\"lf-controls-top\">\n" +
    "        <div class=\"lf-search-wrap\">\n" +
    "          <span class=\"lf-search-icon\" aria-hidden=\"true\"><span data-ngis-icon=\"search\"></span></span>\n" +
    "          <input type=\"text\" id=\"lfSearchInput\" data-ngis-search-skip=\"true\" class=\"lf-search-input\" placeholder=\"Search item name or location…\" aria-label=\"Search lost and found items\">\n" +
    "          <button type=\"button\" id=\"lfClearSearchBtn\" class=\"lf-search-clear\" aria-label=\"Clear search\">\n" +
    "            <span data-ngis-icon=\"close\"></span>\n" +
    "          </button>\n" +
    "        </div>\n" +
    "        <select id=\"lfCampusSelect\" class=\"lf-select\" aria-label=\"Filter by campus\">\n" +
    "          <option value=\"all\">All Campuses</option>\n" +
    "          <option value=\"Sensok\">Sensok Campus</option>\n" +
    "          <option value=\"TK\">Toul Kork (TK)</option>\n" +
    "          <option value=\"Chroy Changvar\">Chroy Changvar</option>\n" +
    "        </select>\n" +
    "        <select id=\"lfSortSelect\" class=\"lf-select\" aria-label=\"Sort items\">\n" +
    "          <option value=\"newest\">Newest First</option>\n" +
    "          <option value=\"oldest\">Oldest First</option>\n" +
    "          <option value=\"title\">Name (A–Z)</option>\n" +
    "        </select>\n" +
    "        <select id=\"lfCategorySelect\" class=\"lf-select lf-cat-select-hidden\" aria-label=\"Filter by category\" hidden>\n" +
    "          <option value=\"all\">All Categories</option>\n" +
    "          <option value=\"electronics\">Electronics</option>\n" +
    "          <option value=\"books\">Books &amp; Stationery</option>\n" +
    "          <option value=\"bottles\">Water Bottles &amp; Flasks</option>\n" +
    "          <option value=\"clothing\">Clothing &amp; Uniforms</option>\n" +
    "          <option value=\"supplies\">ID Cards &amp; Badges</option>\n" +
    "          <option value=\"bags\">Bags &amp; Backpacks</option>\n" +
    "          <option value=\"sports\">Sports Equipment</option>\n" +
    "          <option value=\"jewelry\">Jewelry &amp; Accessories</option>\n" +
    "          <option value=\"keys\">Keys</option>\n" +
    "          <option value=\"other\">Other</option>\n" +
    "        </select>\n" +
    "      </div>\n" +
    "      <div class=\"lf-controls-bottom\">\n" +
    "        <div class=\"lf-tabs\" role=\"tablist\" aria-label=\"Item Status Tabs\">\n" +
    "          <button type=\"button\" class=\"lf-tab-btn is-active\" data-type=\"all\" aria-pressed=\"true\">\n" +
    "            <span>All Items</span>\n" +
    "            <span class=\"lf-tab-count\" id=\"tabCountAll\">0</span>\n" +
    "          </button>\n" +
    "          <button type=\"button\" class=\"lf-tab-btn\" data-type=\"found\" aria-pressed=\"false\">\n" +
    "            <span>Found</span>\n" +
    "            <span class=\"lf-tab-count\" id=\"tabCountFound\">0</span>\n" +
    "          </button>\n" +
    "          <button type=\"button\" class=\"lf-tab-btn\" data-type=\"lost\" aria-pressed=\"false\">\n" +
    "            <span>Lost</span>\n" +
    "            <span class=\"lf-tab-count\" id=\"tabCountLost\">0</span>\n" +
    "          </button>\n" +
    "        </div>\n" +
    "        <div class=\"lf-right-meta\">\n" +
    "          <span class=\"lf-result-count\" id=\"lfResultCount\">Loading…</span>\n" +
    "          <div class=\"lf-view-toggle\" role=\"group\" aria-label=\"Layout view mode\">\n" +
    "            <button type=\"button\" id=\"lfViewGridBtn\" class=\"lf-view-btn is-active\" aria-label=\"Grid view\">\n" +
    "              <span data-ngis-icon=\"dashboard\"></span>\n" +
    "            </button>\n" +
    "            <button type=\"button\" id=\"lfViewListBtn\" class=\"lf-view-btn\" aria-label=\"List view\">\n" +
    "              <span data-ngis-icon=\"documents\"></span>\n" +
    "            </button>\n" +
    "          </div>\n" +
    "        </div>\n" +
    "      </div>\n" +
    "    </section>\n" +
    "    <!-- Photo-First Marketplace Grid -->\n" +
    "    <section id=\"lfGridContainer\" class=\"lf-grid\" aria-label=\"Lost and Found Marketplace\"></section>\n" +
    "    <div id=\"lfPaginationContainer\" class=\"lf-pagination\"></div>\n" +
    "  </div>\n" +
    "</main>\n" +
    "<div class=\"lf-detail-overlay\" id=\"detailModal\" role=\"dialog\" aria-modal=\"true\" aria-labelledby=\"lfDialogTitle\">\n" +
    "  <div class=\"lf-detail-dialog\">\n" +
    "    <div class=\"lf-dialog-photo-col\" id=\"lfDialogPhotoCol\"></div>\n" +
    "    <div class=\"lf-dialog-info-col\">\n" +
    "      <div class=\"lf-dialog-header\">\n" +
    "        <div class=\"lf-dialog-title-wrap\">\n" +
    "          <span class=\"lf-status-tag\" id=\"lfDialogStatusTag\">Found</span>\n" +
    "          <h2 class=\"lf-dialog-title\" id=\"lfDialogTitle\">Item Name</h2>\n" +
    "        </div>\n" +
    "        <button type=\"button\" class=\"lf-dialog-close-x\" id=\"lfDialogCloseX\" aria-label=\"Close item details\">\n" +
    "          <span data-ngis-icon=\"close\"></span>\n" +
    "        </button>\n" +
    "      </div>\n" +
    "      <div class=\"lf-dialog-scroll\" id=\"lfDialogScroll\">\n" +
    "        <div>\n" +
    "          <div class=\"lf-section-label\">Description</div>\n" +
    "          <p class=\"lf-dialog-desc\" id=\"lfDialogDesc\"></p>\n" +
    "        </div>\n" +
    "        <div class=\"lf-facts-grid\" id=\"lfDialogFacts\"></div>\n" +
    "        <div class=\"lf-instructions-box\">\n" +
    "          <span class=\"lf-instructions-icon\" aria-hidden=\"true\"><span data-ngis-icon=\"info\"></span></span>\n" +
    "          <div>\n" +
    "            <div class=\"lf-section-label\" id=\"lfDialogInstrLabel\">Collection Instructions</div>\n" +
    "            <p class=\"lf-instructions-text\" id=\"lfDialogInstrText\"></p>\n" +
    "          </div>\n" +
    "        </div>\n" +
    "      </div>\n" +
    "      <div class=\"lf-dialog-footer\">\n" +
    "        <button type=\"button\" class=\"lf-dialog-close-btn\" id=\"lfDialogCloseBtn\">Close</button>\n" +
    "      </div>\n" +
    "    </div>\n" +
    "  </div>\n" +
    "</div>\n" +
    "<div class=\"lf-detail-overlay\" id=\"lfUploadModal\" role=\"dialog\" aria-modal=\"true\" aria-labelledby=\"lfUploadTitle\">\n" +
    "  <form class=\"lf-upload-dialog\" id=\"lfUploadForm\" novalidate>\n" +
    "    <div class=\"lf-dialog-header\">\n" +
    "      <div class=\"lf-dialog-title-wrap\">\n" +
    "        <h2 class=\"lf-dialog-title\" id=\"lfUploadTitle\" style=\"margin:0;\">Report Lost or Found Item</h2>\n" +
    "      </div>\n" +
    "      <button type=\"button\" class=\"lf-dialog-close-x\" id=\"lfUploadCloseX\" aria-label=\"Close upload dialog\">\n" +
    "        <span data-ngis-icon=\"close\"></span>\n" +
    "      </button>\n" +
    "    </div>\n" +
    "    <div class=\"lf-dialog-scroll\">\n" +
    "      <div class=\"lf-up-grid\">\n" +
    "        <label class=\"lf-up-field\">\n" +
    "          <span>Status</span>\n" +
    "          <select id=\"lfUpType\" required>\n" +
    "            <option value=\"lost\">Lost Item</option>\n" +
    "            <option value=\"found\">Found Item</option>\n" +
    "          </select>\n" +
    "        </label>\n" +
    "        <label class=\"lf-up-field\">\n" +
    "          <span>Campus</span>\n" +
    "          <select id=\"lfUpCampus\" required>\n" +
    "            <option value=\"Sensok\">Sensok Campus</option>\n" +
    "            <option value=\"TK\">Toul Kork (TK)</option>\n" +
    "            <option value=\"Chroy Changvar\">Chroy Changvar</option>\n" +
    "          </select>\n" +
    "        </label>\n" +
    "        <label class=\"lf-up-field is-full\">\n" +
    "          <span>Item Name</span>\n" +
    "          <input type=\"text\" id=\"lfUpTitle\" required maxlength=\"100\" placeholder=\"e.g., Blue Hydro Flask, Calculator\">\n" +
    "        </label>\n" +
    "        <label class=\"lf-up-field\">\n" +
    "          <span>Category</span>\n" +
    "          <select id=\"lfUpCategory\" required>\n" +
    "            <option value=\"electronics\">Electronics</option>\n" +
    "            <option value=\"books\">Books &amp; Stationery</option>\n" +
    "            <option value=\"bottles\">Water Bottles &amp; Flasks</option>\n" +
    "            <option value=\"clothing\">Clothing &amp; Uniforms</option>\n" +
    "            <option value=\"supplies\">ID Cards &amp; Badges</option>\n" +
    "            <option value=\"bags\">Bags &amp; Backpacks</option>\n" +
    "            <option value=\"sports\">Sports Equipment</option>\n" +
    "            <option value=\"jewelry\">Jewelry &amp; Accessories</option>\n" +
    "            <option value=\"keys\">Keys</option>\n" +
    "            <option value=\"other\">Other</option>\n" +
    "          </select>\n" +
    "        </label>\n" +
    "        <label class=\"lf-up-field\">\n" +
    "          <span>Location</span>\n" +
    "          <input type=\"text\" id=\"lfUpLocation\" required maxlength=\"120\" placeholder=\"e.g., Library 2F, Canteen\">\n" +
    "        </label>\n" +
    "        <div class=\"lf-up-field is-full\">\n" +
    "          <span>Photograph (Optional, 1 image)</span>\n" +
    "          <div class=\"lf-up-dropzone\" id=\"lfUpDropzone\">\n" +
    "            <input type=\"file\" id=\"lfUpFile\" accept=\"image/png,image/jpeg,image/webp\" class=\"lf-up-file-input\">\n" +
    "            <div class=\"lf-up-drop-empty\" id=\"lfUpDropEmpty\">\n" +
    "              <span data-ngis-icon=\"upload\"></span>\n" +
    "              <span>Choose a photo (JPG, PNG, WebP)</span>\n" +
    "            </div>\n" +
    "            <div class=\"lf-up-preview-wrap\" id=\"lfUpPreviewWrap\" hidden>\n" +
    "              <img id=\"lfUpPreviewImg\" src=\"\" alt=\"Selected item preview\">\n" +
    "              <button type=\"button\" class=\"lf-up-remove-photo\" id=\"lfUpRemovePhoto\" aria-label=\"Remove selected photo\">\n" +
    "                <span data-ngis-icon=\"close\"></span>\n" +
    "              </button>\n" +
    "            </div>\n" +
    "          </div>\n" +
    "        </div>\n" +
    "        <label class=\"lf-up-field is-full\">\n" +
    "          <span>Description</span>\n" +
    "          <textarea id=\"lfUpDesc\" rows=\"3\" required maxlength=\"500\" placeholder=\"Describe color, brand, or distinguishing marks...\"></textarea>\n" +
    "        </label>\n" +
    "      </div>\n" +
    "      <p class=\"lf-up-error\" id=\"lfUpError\" hidden></p>\n" +
    "    </div>\n" +
    "    <div class=\"lf-dialog-footer lf-up-footer\">\n" +
    "      <button type=\"button\" class=\"lf-dialog-close-btn\" id=\"lfUploadCancelBtn\">Cancel</button>\n" +
    "      <button type=\"submit\" class=\"lf-upload-submit-btn\" id=\"lfUploadSubmitBtn\">Submit Report</button>\n" +
    "    </div>\n" +
    "  </form>\n" +
    "</div>";

  if (document.body.dataset.role === 'teacher') {
    var header = template.content.querySelector('#heroBanner');
    header.outerHTML =
      '<div class="tp-page-header">' +
        '<div class="tp-page-heading">' +
          '<div class="tp-title-row">' +
            '<span class="tp-title-icon" data-ngis-icon="lostFound" aria-hidden="true"></span>' +
            '<h1 class="tp-page-title">Lost &amp; Found</h1>' +
          '</div>' +
        '</div>' +
        '<div class="tp-page-actions">' +
          '<button type="button" class="tp-btn-secondary" id="lfReportLostBtn" data-lf-report="lost">' +
            '<span data-ngis-icon="add" aria-hidden="true"></span>' +
            '<span>Report Lost Item</span>' +
          '</button>' +
          '<button type="button" class="tp-btn-primary" id="lfOpenUploadBtn" data-lf-report="found">' +
            '<span data-ngis-icon="add" aria-hidden="true"></span>' +
            '<span>Report Found Item</span>' +
          '</button>' +
        '</div>' +
      '</div>';
  }
  template.content.querySelectorAll('input, select, textarea').forEach(function (field) {
    field.setAttribute('data-tp-control-skip', 'true');
  });
  mount.replaceWith(template.content);
})();
