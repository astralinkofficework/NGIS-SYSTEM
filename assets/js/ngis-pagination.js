/**
 * ============================================================================
 * NGIS ERP — Global Standardized Pagination Component & Animation Controller
 * Universal Previous / Indicators / Next system with GSAP directional transitions,
 * state preservation, keyboard navigation, and responsive touch targets.
 * ============================================================================
 */

(function (window, document) {
  "use strict";

  // Escape helper
  function esc(str) {
    return String(str == null ? "" : str).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  // Detect reduced motion
  function isReducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  // Thin outlined chevron icons (canonical pagination design — no icon-font dependency)
  var CHEV_LEFT_SVG =
    '<svg class="ngis-pag-chevron" viewBox="0 0 24 24" width="14" height="14" fill="none" ' +
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" ' +
    'aria-hidden="true" focusable="false"><path d="M15 18l-6-6 6-6"/></svg>';
  var CHEV_RIGHT_SVG =
    '<svg class="ngis-pag-chevron" viewBox="0 0 24 24" width="14" height="14" fill="none" ' +
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" ' +
    'aria-hidden="true" focusable="false"><path d="M9 18l6-6-6-6"/></svg>';

  /**
   * Helper to compute windowed page array with ellipses
   * e.g. [1, "...", 4, 5, 6, "...", 20]
   */
  function computePageWindow(current, totalPages) {
    if (totalPages <= 7) {
      var arr = [];
      for (var i = 1; i <= totalPages; i++) arr.push(i);
      return arr;
    }
    var out = [1];
    var left = Math.max(2, current - 1);
    var right = Math.min(totalPages - 1, current + 1);

    if (current <= 3) {
      left = 2;
      right = 4;
    } else if (current >= totalPages - 2) {
      left = totalPages - 3;
      right = totalPages - 1;
    }

    if (left > 2) out.push("...");
    for (var p = left; p <= right; p++) out.push(p);
    if (right < totalPages - 1) out.push("...");
    out.push(totalPages);
    return out;
  }

  /**
   * Universal Pagination Instance
   */
  function PaginationController(options) {
    this.container = typeof options.container === "string"
      ? document.querySelector(options.container)
      : options.container;

    this.contentContainer = typeof options.contentContainer === "string"
      ? document.querySelector(options.contentContainer)
      : options.contentContainer;

    this.totalItems = Number(options.totalItems) || 0;
    this.pageSize = Math.max(1, Number(options.pageSize) || 10);
    this.currentPage = Math.max(1, Number(options.currentPage) || 1);
    this.mode = options.mode === "dots" ? "dots" : "numbers"; // "numbers" or "dots"
    this.showSummary = options.showSummary !== false;
    this.itemLabel = options.itemLabel || "records"; // e.g. "classes", "assignments", "accounts"
    this.onPageChange = typeof options.onPageChange === "function" ? options.onPageChange : null;
    this.isLoading = false;

    this.init();
  }

  PaginationController.prototype = {
    init: function () {
      if (!this.container) return;
      this.render();
      this.bindEvents();
    },

    getTotalPages: function () {
      return Math.max(1, Math.ceil(this.totalItems / this.pageSize));
    },

    /**
     * Update pagination state (e.g., when search filter changes)
     */
    update: function (data) {
      data = data || {};
      if (data.totalItems != null) this.totalItems = Math.max(0, Number(data.totalItems));
      if (data.pageSize != null) this.pageSize = Math.max(1, Number(data.pageSize));
      if (data.currentPage != null) {
        this.currentPage = Math.max(1, Number(data.currentPage));
      }

      var maxPages = this.getTotalPages();
      if (this.currentPage > maxPages) {
        this.currentPage = maxPages;
      }

      this.render();
    },

    /**
     * Reset to page 1 (call whenever user types a search query or switches filters)
     */
    reset: function (newTotalItems) {
      if (newTotalItems != null) {
        this.totalItems = Math.max(0, Number(newTotalItems));
      }
      this.currentPage = 1;
      this.render();
    },

    /**
     * Go to a specific page with directional animation
     */
    goToPage: function (targetPage) {
      var totalPages = this.getTotalPages();
      targetPage = Math.max(1, Math.min(totalPages, Number(targetPage) || 1));

      if (targetPage === this.currentPage && !this.isLoading) return;
      if (this.isLoading) return;

      var direction = targetPage > this.currentPage ? "forward" : "backward";
      var oldPage = this.currentPage;
      this.currentPage = targetPage;

      // Animate directional content transition
      this.animateContentTransition(direction);

      // Re-render controls
      this.render();

      // Trigger callback
      if (this.onPageChange) {
        this.isLoading = true;
        try {
          var res = this.onPageChange(this.currentPage, {
            pageSize: this.pageSize,
            direction: direction,
            oldPage: oldPage
          });
          if (res && typeof res.then === "function") {
            var self = this;
            res.finally(function () { self.isLoading = false; });
          } else {
            this.isLoading = false;
          }
        } catch (err) {
          this.isLoading = false;
          console.error("[NGIS Pagination] Error in onPageChange:", err);
        }
      }
    },

    nextPage: function () {
      if (this.currentPage < this.getTotalPages()) {
        this.goToPage(this.currentPage + 1);
      }
    },

    prevPage: function () {
      if (this.currentPage > 1) {
        this.goToPage(this.currentPage - 1);
      }
    },

    /**
     * GSAP Directional Transition on Content
     */
    animateContentTransition: function (direction) {
      if (!this.contentContainer || isReducedMotion()) return;

      var el = this.contentContainer;
      var offset = direction === "forward" ? 18 : -18;

      if (typeof gsap !== "undefined" && typeof gsap.fromTo === "function") {
        gsap.fromTo(el,
          { opacity: 0.2, x: offset },
          { opacity: 1, x: 0, duration: 0.22, ease: "power2.out", clearProps: "transform,opacity" }
        );
      } else {
        // CSS fallback
        el.style.transition = "transform 0.18s ease-out, opacity 0.18s ease-out";
        el.style.transform = "translateX(" + offset + "px)";
        el.style.opacity = "0.3";
        requestAnimationFrame(function () {
          el.style.transform = "translateX(0)";
          el.style.opacity = "1";
        });
      }
    },

    /**
     * Render the pagination bar HTML
     */
    render: function () {
      if (!this.container) return;

      var totalPages = this.getTotalPages();
      var isFirst = this.currentPage <= 1;
      var isLast = this.currentPage >= totalPages;

      // Calculate record range
      var startRecord = this.totalItems === 0 ? 0 : (this.currentPage - 1) * this.pageSize + 1;
      var endRecord = Math.min(this.totalItems, this.currentPage * this.pageSize);

      var summaryHtml = "";
      if (this.showSummary) {
        summaryHtml =
          '<div class="ngis-pagination-summary">' +
            (this.totalItems === 0
              ? 'No ' + esc(this.itemLabel) + ' found'
              : 'Showing <span class="font-medium">' + startRecord + '</span> to <span class="font-medium">' + endRecord + '</span> of <span class="font-medium">' + this.totalItems + '</span> ' + esc(this.itemLabel)) +
          '</div>';
      }

      // Middle controls: Numbers or Dots
      var middleHtml = "";
      if (this.mode === "dots") {
        // Progress Dots Mode (for 2–6 step flows)
        var dots = [];
        for (var d = 1; d <= totalPages; d++) {
          var isCurDot = d === this.currentPage;
          dots.push(
            '<button type="button" class="ngis-pag-dot' + (isCurDot ? ' is-active' : '') + '" ' +
                    'data-page="' + d + '" ' +
                    'aria-label="Step ' + d + ' of ' + totalPages + '" ' +
                    'aria-current="' + (isCurDot ? 'step' : 'false') + '">' +
            '</button>'
          );
        }
        middleHtml = '<div class="ngis-pagination-dots" role="tablist">' + dots.join("") + '</div>';
      } else {
        // Numerical Indicators Mode
        var pagesWindow = computePageWindow(this.currentPage, totalPages);
        var pageBtns = pagesWindow.map(function (p) {
          if (p === "...") {
            return '<span class="ngis-pag-ellipsis" aria-hidden="true">&hellip;</span>';
          }
          var isCur = p === this.currentPage;
          return (
            '<button type="button" class="ngis-pag-btn ngis-pag-number' + (isCur ? ' is-active' : '') + '" ' +
                    'data-page="' + p + '" ' +
                    'aria-label="Page ' + p + '" ' +
                    'aria-current="' + (isCur ? 'page' : 'false') + '">' +
              p +
            '</button>'
          );
        }.bind(this));
        middleHtml = '<div class="ngis-pagination-numbers" role="navigation" aria-label="Page selection">' + pageBtns.join("") + '</div>';
      }

      // Complete Component Shell
      this.container.innerHTML =
        '<div class="ngis-pagination-wrapper">' +
          summaryHtml +
          '<div class="ngis-pagination-controls" role="group" aria-label="Pagination">' +
            // 1. Previous Button (Neutral/White on left)
            '<button type="button" class="ngis-pag-btn ngis-pag-prev' + (isFirst ? ' is-disabled' : '') + '" ' +
                    'data-action="prev" ' +
                    (isFirst ? 'disabled aria-disabled="true"' : '') + ' ' +
                    'aria-label="Previous page">' +
              '<span class="ngis-pag-icon" aria-hidden="true">' + CHEV_LEFT_SVG + '</span>' +
              '<span class="ngis-pag-text">Previous</span>' +
            '</button>' +

            // 2. Middle Indicators
            middleHtml +

            // 3. Next Button (NGIS Primary Green on right)
            '<button type="button" class="ngis-pag-btn ngis-pag-next' + (isLast ? ' is-disabled' : '') + '" ' +
                    'data-action="next" ' +
                    (isLast ? 'disabled aria-disabled="true"' : '') + ' ' +
                    'aria-label="Next page">' +
              '<span class="ngis-pag-text">Next Page</span>' +
              '<span class="ngis-pag-icon" aria-hidden="true">' + CHEV_RIGHT_SVG + '</span>' +
            '</button>' +
          '</div>' +
        '</div>';

      // Hydrate official Bootstrap icons
      if (window.NGIS && typeof window.NGIS.hydrateIcons === "function") {
        window.NGIS.hydrateIcons(this.container);
      }
    },

    /**
     * Wire click and keyboard events
     */
    bindEvents: function () {
      var self = this;

      this.container.addEventListener("click", function (e) {
        var prevBtn = e.target.closest('[data-action="prev"]');
        if (prevBtn && !prevBtn.disabled) {
          e.preventDefault();
          self.prevPage();
          return;
        }

        var nextBtn = e.target.closest('[data-action="next"]');
        if (nextBtn && !nextBtn.disabled) {
          e.preventDefault();
          self.nextPage();
          return;
        }

        var pageBtn = e.target.closest("[data-page]");
        if (pageBtn) {
          e.preventDefault();
          var p = Number(pageBtn.getAttribute("data-page"));
          if (p) self.goToPage(p);
        }
      });

      // Keyboard navigation when container has focus
      this.container.addEventListener("keydown", function (e) {
        if (e.key === "ArrowLeft") {
          e.preventDefault();
          self.prevPage();
        } else if (e.key === "ArrowRight") {
          e.preventDefault();
          self.nextPage();
        }
      });
    }
  };

  /* ── FACTORY API ── */
  var PaginationEngine = {
    /**
     * Create a new pagination instance
     * @param {Object} options
     * @returns {PaginationController}
     */
    create: function (options) {
      return new PaginationController(options);
    },

    /**
     * Animate a directional transition on any container
     */
    animateTransition: function (container, direction) {
      if (!container || isReducedMotion()) return;
      var offset = direction === "forward" ? 18 : -18;
      if (typeof gsap !== "undefined" && typeof gsap.fromTo === "function") {
        gsap.fromTo(container,
          { opacity: 0.2, x: offset },
          { opacity: 1, x: 0, duration: 0.22, ease: "power2.out", clearProps: "transform,opacity" }
        );
      }
    }
  };

  window.NGIS_PAGINATION = PaginationEngine;
  if (!window.NGIS) window.NGIS = {};
  window.NGIS.pagination = PaginationEngine;

  /* ════════════════════════════════════════════════════════════════════
     GLOBAL PAGINATION NORMALIZER
     This script is auto-loaded by layout.js on every app page. It scans
     the DOM for hand-rolled pagination bars and restyles them to the
     canonical NGIS design (design-system.css ".ngis-pag-*" block):
       • gray pill "Previous" with left chevron
       • gray square page numbers, active = green #176B45
       • gray pill "Next Page" with right chevron
     Idempotent, safe to re-run, watches for dynamic re-renders.
     Escape hatch: wrap a bar in [data-ngis-pag-skip] to opt out.
     ════════════════════════════════════════════════════════════════════ */

  // Words that mark a button as content navigation (NOT pagination) —
  // e.g. "Next lesson", "Previous article", wizard "Next step".
  var NON_PAGINATION_RE =
    /lesson|article|chapter|module|topic|question|step\b|unit|slide|section|story|post|comment|view|read|more|load|photo|image|student\s+profile/i;

  function pagText(btn) {
    return String(btn.textContent || "").replace(/\s+/g, " ").trim();
  }

  function hasInlineChevron(btn) {
    return !!btn.querySelector("svg.ngis-pag-chevron");
  }

  function pagClassify(btn) {
    // Never touch topbar / hero controls (notification badges etc.)
    if (btn.closest && btn.closest(".hero-topbar")) return null;
    // Content navigation (calendar month switchers) is NOT pagination.
    // AGENTS.md Pagination Design Standard rule 3: such controls keep their
    // own labels and are never restyled. Structural discovery can otherwise
    // mistake the icon-only prev/next pair for a pagination bar and inject
    // "Previous" / "Next Page" text into 36px icon buttons, which then
    // overflows and overlaps the month/year label on every viewport.
    if (btn.closest && btn.closest(".exam-month-switcher, .calendar-nav, .cal-nav-btn, .cal-month-nav")) return null;
    var t = pagText(btn);
    if (!t) {
      // Textless control — decide by aria-label, then by icon glyph
      var aria = String(btn.getAttribute("aria-label") || btn.title || "").toLowerCase();
      if (/^previous(\s+page)?$/.test(aria) || /\bprev\b/.test(aria)) return "prev";
      if (/^next(\s+page)?$/.test(aria) || /\bnext\b/.test(aria)) return "next";
      var icon = btn.querySelector(
        "svg, i, [data-ngis-icon], .material-symbols-outlined, .material-icons"
      );
      if (!icon) return null;
      var mark =
        (icon.getAttribute("data-ngis-icon") || "") + " " +
        (icon.getAttribute("class") || "") + " " +
        (icon.textContent || "") + " " +
        (icon.tagName === "svg"
          ? Array.prototype.map.call(icon.querySelectorAll("path"), function (pth) {
              return pth.getAttribute("d") || "";
            }).join(" ")
          : "");
      if (/chevron-?left|angle-?left|arrow-?left|caret-?left|chevron_left|chevron_right_back|M15 1[89]|‹|«|&lsaquo;/i.test(mark)) return "prev";
      if (/chevron-?right|angle-?right|arrow-?right|caret-?right|chevron_right|M9 [45]|›|»|&rsaquo;/i.test(mark)) return "next";
      return null;
    }
    if (/^[.…]+$/.test(t)) return "ellipsis";
    if (/^\d{1,4}$/.test(t)) return "number";
    var low = t.toLowerCase();
    if (NON_PAGINATION_RE.test(low)) return null;
    if (/^(prev(ious)?(\s+page)?|page\s+prev|‹|«)$/.test(low)) return "prev";
    if (/^(next(\s+page)?|page\s+next|›|»)$/.test(low)) return "next";
    if (/^(first|last)(\s+page)?$/.test(low)) return "edge";
    return null;
  }

  function isPagActive(btn) {
    if (btn.getAttribute("aria-current") === "page") return true;
    var cls = " " + String(btn.className || "") + " ";
    // NOTE: the result is only trusted for number buttons — prev/next
    // always pass active=false regardless.
    if (/[\s-](is-active|active|current|selected|primary)([\s-]|$)/i.test(cls)) return true;
    // Colored-background markers: bg-primary / bg-emerald-* / arbitrary bg-[#...]
    // (pages mark the current page with a filled background class)
    if (/(^|\s)(bg-primary|bg-emerald|bg-green|bg-ngis|bg-\[#)/i.test(cls)) return true;
    // Bootstrap-style wrapper: <li class="page-item active"><a class="page-link">
    if (btn.closest && btn.closest(".page-item.active, [aria-current='page']")) return true;
    return false;
  }

  function isPagDisabled(btn) {
    if (btn.disabled) return true;
    // Only trust aria-disabled if the PAGE set it (we never write it — see
    // the aria-current feedback-loop note in normalizePagButton)
    if (btn.getAttribute("aria-disabled") === "true") return true;
    var cls = " " + String(btn.className || "") + " ";
    // NOTE: "is-disabled" is OUR token and deliberately excluded here
    if (/ (disabled|pagination-disabled) /i.test(cls)) return true;
    if (btn.closest && btn.closest(".page-item.disabled")) return true;
    return false;
  }

  function applyPagClasses(btn, roleClass, active, disabled) {
    btn.classList.add("ngis-pag-btn");
    if (roleClass) btn.classList.add(roleClass);
    if (active) btn.classList.add("is-active");
    else btn.classList.remove("is-active");
    if (disabled) {
      btn.classList.add("is-disabled");
    } else {
      btn.classList.remove("is-disabled");
      if (btn.getAttribute("aria-disabled") === "true") btn.removeAttribute("aria-disabled");
    }
  }

  function setPagLabel(btn, kind) {
    var expected = kind === "prev" ? "Previous" : "Next Page";
    var already =
      pagText(btn) === expected &&
      hasInlineChevron(btn) &&
      (kind === "prev" ? btn.innerHTML.indexOf("M15 18l-6-6 6-6") !== -1
                       : btn.innerHTML.indexOf("M9 18l6-6-6-6") !== -1);
    if (already) return;
    btn.innerHTML =
      kind === "prev"
        ? CHEV_LEFT_SVG + '<span class="ngis-pag-text">Previous</span>'
        : '<span class="ngis-pag-text">Next Page</span>' + CHEV_RIGHT_SVG;
    btn.setAttribute("aria-label", kind === "prev" ? "Previous page" : "Next page");
    // Strip stale icon-font glyph classes left on the button itself
    btn.className = btn.className.replace(/\b(fa|fas|far|fal|material-icons|ph|ph-bold|bi)\b[\w-]*/gi, "").trim();
  }

  function normalizePagButton(btn) {
    var kind = pagClassify(btn);
    if (!kind) return;
    if (kind === "ellipsis") {
      btn.classList.add("ngis-pag-ellipsis");
      btn.setAttribute("aria-hidden", "true");
      return;
    }
    var active = isPagActive(btn);
    var disabled = isPagDisabled(btn);
    if (kind === "number") {
      applyPagClasses(btn, "ngis-pag-number", active, disabled);
      // Clean up a stale aria-current left from an earlier state, but never
      // SET one ourselves — reading our own write back would pin the active
      // page forever (feedback loop on pages that rewrite className).
      if (!active && btn.getAttribute("aria-current") === "page") {
        btn.removeAttribute("aria-current");
      }
    } else if (kind === "prev" || kind === "next") {
      applyPagClasses(btn, kind === "prev" ? "ngis-pag-prev" : "ngis-pag-next", false, disabled);
      setPagLabel(btn, kind);
    } else if (kind === "edge") {
      applyPagClasses(btn, "", false, disabled);
    }
  }

  function isOurOwnPagination(el) {
    return el.closest && (el.closest(".ngis-pagination-wrapper") || el.closest("[data-ngis-pag-skip]"));
  }

  var PAG_CONTROL_SELECTOR =
    "button, a, [role='button'], [class*='page-btn' i], [class*='page-link' i], [class*='page-num' i]";

  var PAG_CONTROL_SELECTOR_TEST = /page-btn|page-link|page-num|pag-btn|pag-num|pagination/i;

  function normalizePaginationIn(root) {
    if (!root || !root.querySelectorAll) return;

    var candidates = [];
    var i;

    // 1) Explicit pagination containers
    var explicit = root.querySelectorAll(
      '[class*="pagination" i], [id*="agination" i], .pager, nav[aria-label*="pag" i]'
    );
    for (i = 0; i < explicit.length; i++) candidates.push({ el: explicit[i], explicit: true });

    // 2) Structural discovery — any parent holding a page-number or
    //    prev/next control (catches bars without "pagination" in the name)
    var controls = root.querySelectorAll(PAG_CONTROL_SELECTOR);
    for (i = 0; i < controls.length; i++) {
      var kind = pagClassify(controls[i]);
      if (kind === "number" || kind === "prev" || kind === "next") {
        if (controls[i].parentElement) {
          candidates.push({ el: controls[i].parentElement, explicit: false });
        }
      }
    }

    for (i = 0; i < candidates.length; i++) {
      var c = candidates[i].el;
      if (!c || isOurOwnPagination(c)) continue;

      var btns = c.querySelectorAll(PAG_CONTROL_SELECTOR);
      var total = 0, hasNum = false, hasNav = false, j, kd;
      var pagButtons = [];
      for (j = 0; j < btns.length; j++) {
        if (isOurOwnPagination(btns[j])) continue;
        kd = pagClassify(btns[j]);
        if (!kd) continue;
        total++;
        pagButtons.push(btns[j]);
        if (kd === "number") hasNum = true;
        if (kd === "prev" || kd === "next") hasNav = true;
      }
      if (!total) continue;

      // Real pagination requires either page numbers or a prev+next pair;
      // lone "Next" links (articles, wizards) must stay untouched.
      if (!candidates[i].explicit) {
        var isPair = hasNav && total >= 2;
        if (!(hasNum || isPair)) continue;
        if (btns.length > total + 2) continue; // container holds unrelated controls
      }

      for (j = 0; j < pagButtons.length; j++) normalizePagButton(pagButtons[j]);

      // Ellipsis + static active-page spans inside the group
      var isExplicitContainer = candidates[i].explicit;
      var spans = c.querySelectorAll("span, div, li");
      for (j = 0; j < spans.length; j++) {
        if (isOurOwnPagination(spans[j])) continue;
        if (spans[j].querySelector("button, a, svg, [role='button']")) continue;
        var st = pagText(spans[j]);
        if (/^[.…]+$/.test(st)) {
          spans[j].classList.add("ngis-pag-ellipsis");
          spans[j].setAttribute("aria-hidden", "true");
        } else if (isExplicitContainer && /^\d{1,4}$/.test(st)) {
          // Active page rendered as a static span instead of a button
          spans[j].classList.add("ngis-pag-btn", "ngis-pag-number", "is-active");
          spans[j].setAttribute("aria-current", "page");
        }
      }
    }
  }

  function runPagNormalize() {
    try {
      normalizePaginationIn(document);
    } catch (err) {
      // Never break a page over cosmetic normalization
      if (window.console && console.warn) console.warn("[NGIS Pagination] normalize failed:", err);
    }
  }

  PaginationEngine.normalize = runPagNormalize;

  // Debounced observer for dynamically re-rendered pagination
  // (filter tabs, search, infinite re-renders re-create the buttons)
  var pagNormalizeTimer = null;
  function schedulePagNormalize() {
    if (pagNormalizeTimer) return;
    pagNormalizeTimer = setTimeout(function () {
      pagNormalizeTimer = null;
      runPagNormalize();
    }, 150);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", runPagNormalize);
  } else {
    runPagNormalize();
  }

  if (window.MutationObserver) {
    var pagMO = new MutationObserver(function (records) {
      for (var i = 0; i < records.length; i++) {
        var r = records[i];
        if (r.addedNodes.length || r.removedNodes.length) {
          schedulePagNormalize();
          return;
        }
        // Pages may rewrite className wholesale (e.g. demo handlers setting
        // btn.className = "..."), dropping the canonical classes — re-tag.
        if (r.type === "attributes" && r.target &&
            !isOurOwnPagination(r.target) &&
            r.target.classList &&
            (r.target.classList.contains("ngis-pag-btn") ||
             PAG_CONTROL_SELECTOR_TEST.test(" " + (r.target.className || "") + " "))) {
          schedulePagNormalize();
          return;
        }
      }
    });
    pagMO.observe(document.documentElement, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["class"]
    });
  }

})(window, document);
