/**
 * ============================================================================
 * NGIS — Global Record Row / List Pagination Controller (v1.0, 2026-12-20)
 * Frontend-first. Reuses the canonical NGIS_PAGINATION component; no backend,
 * no duplicate requests, no page reload, no dummy records.
 *
 * Order of operations (AGENTS.md "Global Table, Row, List & Pagination"):
 *   dataset -> search -> filters -> sorting -> filtered count -> pagination -> render
 * Only the current page's rows are attached to the DOM; the rest are detached
 * (never thousands of CSS-hidden rows). Search/filters/sort always run against
 * the full captured dataset, and changing them resets/clamps the current page.
 *
 * Opt-in markup on the <table> or list container:
 *   data-ngis-row-limit="10"                 page size (default 10)
 *   data-ngis-row-pager="#pagerId"          mount point; its dead/static pager
 *                                          children are replaced by the canonical bar
 *   data-ngis-row-search="#searchId"        search input across the FULL dataset
 *   data-ngis-row-filters="#id1,#id2"       filter controls (page JS still owns
 *                                          filtering; we reset/clamp the page)
 *   data-ngis-row-filter-mode="text"         when the page has NO filtering
 *                                          logic of its own: filter the full
 *                                          captured dataset by control values
 *   data-ngis-row-sort="#sortId"            optional select: value|text|none
 *   data-ngis-row-sizes="5,10,20,50"        page-size options
 *   data-ngis-row-size-select="#id"         reuse an existing size select
 *   data-ngis-row-label="classes"           item label in the range summary
 *   data-ngis-row-selector="tbody tr"       row selector (advanced)
 *
 * JS API: NGIS_ROWS.create(options) / NGIS_ROWS.init(root) / NGIS_ROWS.instances
 * ============================================================================
 */
(function (window, document) {
  "use strict";

  var instances = [];
  var DEFAULT_SIZES = [5, 10, 20, 50];

  function el(ref, scope) {
    if (!ref) return null;
    if (typeof ref !== "string") return ref;
    return (scope || document).querySelector(ref);
  }
  function allRefs(ref) {
    if (!ref) return [];
    return String(ref).split(",").map(function (s) { return document.querySelector(s.trim()); })
      .filter(Boolean);
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function isDataRow(row) {
    return !row.matches(".ngis-rows-empty, .ngis-rows-skeleton, [data-ngis-row-skip]") &&
           !row.querySelector("[data-ngis-row-loading], ngis-skeleton");
  }
  function isEmptyStateRow(row) {
    if (row.matches(".ngis-rows-empty, .empty-row, [data-empty-state]")) return true;
    var cells = row.children;
    if (cells.length === 1 && (cells[0].getAttribute("colspan") || "") > 1) return true;
    return /^(no |nothing |there are no )/i.test((row.textContent || "").trim()) &&
           cells.length <= 1;
  }
  function textOf(row) {
    return row.getAttribute("data-ngis-row-search") ||
           ((row.textContent || "").replace(/\s+/g, " ").trim().toLowerCase());
  }

  function RowList(options) {
    this.root = el(options.root);
    if (!this.root) return;
    var root = this.root;
    this.isTable = this.root.tagName === "TABLE";
    this.host = options.host ? el(options.host) :
      (this.isTable ? (this.root.tBodies[0] || this.root) : this.root);
    this.selector = options.rowsSelector ||
      (this.isTable ? "tbody tr, tr" : ":scope > *");
    this.limit = Math.max(1, Number(options.limit || root.getAttribute("data-ngis-row-limit")) || 10);
    this.label = options.label || root.getAttribute("data-ngis-row-label") || "records";
    this.emptyText = options.emptyText || "No matching records";
    this.page = Math.max(1, Number(options.currentPage) || 1);
    this.query = "";
    this.filterMode = options.filterMode || root.getAttribute("data-ngis-row-filter-mode") || "external";
    this.sortMode = options.sort || "none";
    this.rows = [];
    this.applying = false;
    this.disposed = false;

    this.pagerMount = el(options.pager || root.getAttribute("data-ngis-row-pager"));
    // An existing page-size <select> is reused, never duplicated.
    this.sizeSelect = el(options.sizeSelect || root.getAttribute("data-ngis-row-size-select"));
    this.existingSizeSelect = this.sizeSelect;
    this.searchInput = el(options.search || root.getAttribute("data-ngis-row-search"));
    this.filterControls = options.filters
      ? (Array.isArray(options.filters) ? options.filters : allRefs(options.filters))
      : allRefs(root.getAttribute("data-ngis-row-filters"));
    this.sortSelect = el(options.sortSelect || root.getAttribute("data-ngis-row-sort"));
    this.sizes = options.sizes || (root.getAttribute("data-ngis-row-sizes") || DEFAULT_SIZES.join(","))
      .split(",").map(function (s) { return parseInt(s.trim(), 10); }).filter(function (n) { return n > 0; });
    if (!this.sizes.length) this.sizes = DEFAULT_SIZES.slice();
    if (this.sizes.indexOf(this.limit) === -1) this.sizes.push(this.limit);
    this.sizes.sort(function (a, b) { return a - b; });

    this.mount();
    this.capture();
    this.bind();
    this.apply();
    instances.push(this);
  }

  RowList.prototype = {
    /** Build the canonical pager + optional page-size selector. */
    mount: function () {
      if (!this.pagerMount) {
        this.autoFooter = true;
        this.pagerMount = document.createElement("div");
        this.pagerMount.className = "ngis-rows-footer";
        this.pagerMount.setAttribute("data-ngis-rows-footer", "");
        var anchor = this.isTable
          ? (this.root.closest(".overflow-x-auto, .ngis-table-scroll, [data-purpose]") || this.root)
          : this.root;
        if (anchor.parentNode) anchor.parentNode.insertBefore(this.pagerMount, anchor.nextSibling);
      }
      // A static/dead pagination bar is replaced, never duplicated.
      Array.prototype.slice.call(this.pagerMount.children).forEach(function (c) {
        if (this.sizeSelect && (c === this.sizeSelect || c.contains(this.sizeSelect))) return;
        if (c.parentNode) c.parentNode.removeChild(c);
      }, this);
      this.pagerContainer = document.createElement("div");
      this.pagerMount.appendChild(this.pagerContainer);

      this.sizeSelect = this.existingSizeSelect || null;
      if (!this.sizeSelect && this.sizes.length > 1) {
        var wrap = document.createElement("label");
        wrap.className = "ngis-rows-size-wrap";
        wrap.innerHTML = '<span>Rows per page</span><select class="ngis-rows-size" aria-label="Rows per page">' +
          this.sizes.map(function (n) {
            return '<option value="' + n + '"' + (n === this.limit ? ' selected' : '') + '>' + n + '</option>';
          }.bind(this)).join("") + '</select>';
        this.pagerMount.insertBefore(wrap, this.pagerContainer);
        this.sizeSelect = wrap.querySelector("select");
      }

      var self = this;
      var tries = 0;
      var boot = function () {
        if (self.disposed) return;
        if (!window.NGIS_PAGINATION || typeof window.NGIS_PAGINATION.create !== "function") {
          if (tries++ < 60) { setTimeout(boot, 50); return; }
          return; // canonical component unavailable: never fake pagination
        }
        self.paginator = window.NGIS_PAGINATION.create({
          container: self.pagerContainer,
          totalItems: self.rows.length,
          pageSize: self.limit,
          currentPage: self.page,
          itemLabel: self.label,
          onPageChange: function (p) { self.page = p; self.apply(); }
        });
      };
      boot();
    },

    /** Capture every real data row; external renders are detected by MutationObserver. */
    capture: function () {
      var found = Array.prototype.slice.call(this.host.querySelectorAll(this.selector))
        .filter(function (r) { return r.parentNode === this.host && isDataRow(r); }, this);
      // A page controller may replace the body with a single "no matching
      // records" row. That is an EMPTY STATE, not a new 1-row dataset: keep
      // the captured full dataset so clearing the search restores every row.
      if (found.length && !found.every(isEmptyStateRow)) {
        // Stable identity lets regression tests prove no record is duplicated
        // or lost between pages (text can legitimately repeat in log data).
        found.forEach(function (r, i) { r.setAttribute("data-ngis-row-uid", String(i)); });
        this.rows = found;
      }
    },

    bind: function () {
      var self = this;
      this.onSearch = function () {
        self.query = String(self.searchInput.value || "").trim().toLowerCase();
        self.page = 1;
        self.apply();
      };
      if (this.searchInput) {
        this.searchInput.addEventListener("input", this.onSearch);
        this.searchInput.addEventListener("change", this.onSearch);
      }
      this.onFilter = function () {
        // Page controllers do their own filtering and re-render the rows;
        // the observer recaptures that dataset. Pagination must reset/clamp.
        self.page = 1;
        setTimeout(function () {
          // In text mode this controller owns the full dataset; a page render
          // must not replace it with the current page's attached rows.
          if (self.filterMode !== "text") self.capture();
          self.apply();
        }, 0);
      };
      this.filterControls.forEach(function (c) {
        c.addEventListener("change", self.onFilter);
        if (self.filterMode === "text" && c.tagName === "INPUT") c.addEventListener("input", self.onFilter);
      });
      if (this.sortSelect) {
        this.onSort = function () { self.page = 1; self.apply(); };
        this.sortSelect.addEventListener("change", this.onSort);
      }
      if (this.sizeSelect) {
        if (this.existingSizeSelect) {
          var v = parseInt(this.sizeSelect.value, 10);
          if (v > 0) this.limit = v;
        }
        this.onSize = function () {
          self.limit = Math.max(1, parseInt(self.sizeSelect.value, 10) || 10);
          self.page = 1;
          self.apply();
        };
        this.sizeSelect.addEventListener("change", this.onSize);
      }
      if (this.autoFooter) {
        this.syncFooterVisibility = function () {
          if (!self.pagerMount || self.disposed) return;
          // A portal may keep both a desktop table and a mobile record list in
          // the DOM. Its pager must be hidden together with its own list.
          self.pagerMount.hidden = !(self.root.getClientRects().length > 0);
        };
        window.addEventListener("resize", this.syncFooterVisibility);
        this.syncFooterVisibility();
      }
      if (window.MutationObserver) {
        this.observer = new MutationObserver(function (recs) {
          if (self.applying || self.disposed) return;
          if (recs.some(function (r) { return r.type === "childList"; })) {
            self.capture();
          }
          self.apply();
        });
        this.observer.observe(this.host, { childList: true, attributes: true,
          attributeFilter: ["aria-busy"] });
      }
    },

    /** dataset -> search -> filters -> sorting -> count -> pagination -> render */
    apply: function () {
      if (this.disposed || !this.host) return;
      var self = this;
      var list = this.rows.slice();

      // Loading: skeleton rows matching the chosen page size, no stale data.
      var loading = this.host.getAttribute("aria-busy") === "true" ||
                    !!this.host.querySelector("[data-ngis-row-loading], ngis-skeleton");
      if (loading) {
        if (this.pagerMount) this.pagerMount.hidden = true;
        this.replaceChildren([]);
        for (var s = 0; s < Math.min(this.limit, 10); s++) {
          var sk = this.isTable ? document.createElement("tr") : document.createElement("div");
          sk.className = "ngis-rows-skeleton";
          sk.setAttribute("data-ngis-row-skip", "");
          if (this.isTable) {
            var td = document.createElement("td");
            td.colSpan = this.columnCount();
            td.style.height = "52px";
            sk.appendChild(td);
          }
          this.host.appendChild(sk);
        }
        return;
      }
      if (this.pagerMount && !this.autoFooter) this.pagerMount.hidden = false;

      if (this.query) {
        list = list.filter(function (r) { return textOf(r).indexOf(self.query) !== -1; });
      }
      // Text-mode filters run against the FULL dataset, before pagination.
      if (this.filterMode === "text") {
        var values = this.filterControls.map(function (c) {
          return String(c.value || "").trim().toLowerCase();
        }).filter(function (v) { return v && v !== "all"; });
        if (values.length) {
          list = list.filter(function (r) {
            var t = textOf(r);
            return values.every(function (v) { return t.indexOf(v) !== -1; });
          });
        }
      }
      var mode = this.sortSelect ? String(this.sortSelect.value || this.sortMode) : this.sortMode;
      if (mode && mode !== "none") {
        var key = mode === "value" ? "data-ngis-row-sort-value" : null;
        list.sort(function (a, b) {
          var av = key ? (a.getAttribute(key) || "") : textOf(a);
          var bv = key ? (b.getAttribute(key) || "") : textOf(b);
          var an = parseFloat(av), bn = parseFloat(bv);
          if (!isNaN(an) && !isNaN(bn) && String(an) === String(av).trim() && String(bn) === String(bv).trim()) return an - bn;
          return String(av).localeCompare(String(bv));
        });
      }

      var total = list.length;
      var pages = Math.max(1, Math.ceil(total / this.limit));
      if (this.page > pages) this.page = pages;      // later-page filter correction
      if (this.page < 1) this.page = 1;
      var start = (this.page - 1) * this.limit;
      var visible = list.slice(start, start + this.limit);

      this.applying = true;
      this.replaceChildren(visible);
      if (!visible.length) this.renderEmpty();
      if (this.observer) this.observer.takeRecords();
      this.applying = false;

      this.root.setAttribute("data-ngis-rows-total", String(total));
      this.root.setAttribute("data-ngis-rows-page", String(this.page));
      this.root.setAttribute("data-ngis-rows-range", total
        ? (start + 1) + "-" + Math.min(total, start + this.limit) : "0-0");
      if (this.paginator) this.paginator.update({ totalItems: total, pageSize: this.limit, currentPage: this.page });
    },

    columnCount: function () {
      var head = this.root.querySelector("thead tr");
      return head ? Math.max(1, head.children.length) : 4;
    },
    replaceChildren: function (visible) {
      Array.prototype.slice.call(this.host.children).forEach(function (c) {
        if (c.parentNode === this.host) this.host.removeChild(c);
      }, this);
      visible.forEach(function (r) { this.host.appendChild(r); }, this);
    },
    renderEmpty: function () {
      var e;
      if (this.isTable) {
        e = document.createElement("tr");
        var td = document.createElement("td");
        td.colSpan = this.columnCount();
        td.textContent = this.emptyText;
        e.appendChild(td);
      } else {
        e = document.createElement("div");
        e.textContent = this.emptyText;
      }
      e.className = "ngis-rows-empty";
      e.setAttribute("data-ngis-row-skip", "");
      this.host.appendChild(e);
    },
    destroy: function () {
      this.disposed = true;
      if (this.observer) this.observer.disconnect();
      if (this.syncFooterVisibility) window.removeEventListener("resize", this.syncFooterVisibility);
    }
  };

  // Keep an existing page-size <select> when the page already declares one.
  function create(options) {
    return new RowList(options || {});
  }

  function init(scope) {
    var nodes = (scope || document).querySelectorAll("[data-ngis-row-limit]");
    Array.prototype.forEach.call(nodes, function (n) {
      if (n.__ngisRows) return;
      n.__ngisRows = true;
      n.__ngisRowsInstance = new RowList({ root: n });
    });
    return instances.length;
  }

  window.NGIS_ROWS = { create: create, init: init, instances: instances };

  function boot() {
    init();
    // Pages that render after DOMContentLoaded are covered by the row observer
    // on the host; a second pass catches containers injected later by shell JS.
    document.addEventListener("ngis:content-loaded", function () { init(); });
    setTimeout(function () { init(); }, 1200);
    // Some portals generate their table templates from shared JS after load or
    // on tab changes. A single document-level observer only checks added nodes
    // for the opt-in attribute, so no per-page wiring or repeated listeners.
    if (window.MutationObserver) {
      new MutationObserver(function (recs) {
        var added = [];
        recs.forEach(function (r) {
          Array.prototype.forEach.call(r.addedNodes || [], function (n) {
            if (n.nodeType !== 1) return;
            if (n.matches && n.matches("[data-ngis-row-limit]")) added.push(n);
            if (n.querySelectorAll) {
              Array.prototype.push.apply(added, n.querySelectorAll("[data-ngis-row-limit]"));
            }
          });
        });
        if (added.length) init();
        instances.forEach(function (i) {
          if (i.root && !document.contains(i.root)) i.destroy();
        });
      }).observe(document.body || document.documentElement, { childList: true, subtree: true });
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})(window, document);
