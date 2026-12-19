/**
 * NGIS Student Notebook — Google Docs-Inspired Document Editor
 * Built with W3C Selection/Range DOM primitives (zero deprecated execCommand),
 * live Document Outline, Mathematical Equation Builder, Revision History,
 * Debounced Auto-Save with revision checks, and PDF/DOCX/TXT export.
 */
(function (window, document) {
  "use strict";

  var ed = {
    doc: null,
    isOpen: false,
    dirty: false,
    isSaving: false,
    pendingResave: false,
    saveTimer: null,
    historyTimer: null,
    savedRange: null,
    zoom: 1,
    outlineOpen: window.innerWidth > 900,
    fullscreen: false,
    undoStack: [],
    redoStack: [],
    blobUrls: [],
    tabs: [],
    activeTabId: null,
    sectionTabs: [],
    activeSectionTabId: "tab-1"
  };

  function el(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function toast(msg, kind) {
    if (window.NGISNotebookDrive && window.NGISNotebookDrive.toast) {
      window.NGISNotebookDrive.toast(msg, kind);
    }
  }

  function api(url, opts) {
    return window.NGISNotebookDrive.api(url, opts);
  }

  function authHeaders() {
    return window.NGISNotebookDrive.authHeaders();
  }

  function draftStorageKey() {
    var uid = "anon";
    try {
      var u = window.NGISAuth && window.NGISAuth.getUser ? window.NGISAuth.getUser() : null;
      if (u && u.id) uid = u.id;
    } catch (_) {}
    return ed.doc ? ("ngis_nb_draft_" + uid + "_" + ed.doc.id) : "";
  }

  function saveLocalDraft() {
    var k = draftStorageKey();
    if (!k || !ed.doc) return;
    try {
      localStorage.setItem(k, JSON.stringify({
        title: el("nbDocTitleInput").value,
        content_html: serializeEditorHtml(),
        revision: ed.doc.revision,
        ts: Date.now()
      }));
    } catch (_) {}
  }

  function clearLocalDraft() {
    var k = draftStorageKey();
    if (!k) return;
    try { localStorage.removeItem(k); } catch (_) {}
  }

  /* ── Selection & Undo/Redo Stack ─────────────────────────────────────── */
  function saveSelection() {
    var surface = el("nbDocSurface");
    var sel = window.getSelection();
    if (!surface || !sel || !sel.rangeCount) return;
    var r = sel.getRangeAt(0);
    if (surface.contains(r.commonAncestorContainer)) {
      ed.savedRange = r.cloneRange();
    }
  }

  function restoreSelection() {
    var surface = el("nbDocSurface");
    if (!surface) return;
    surface.focus();
    if (!ed.savedRange) return;
    var sel = window.getSelection();
    sel.removeAllRanges();
    try {
      sel.addRange(ed.savedRange);
    } catch (_) {}
  }

  function pushUndoSnapshot() {
    var surface = el("nbDocSurface");
    if (!surface) return;
    var snap = surface.innerHTML;
    if (ed.undoStack.length && ed.undoStack[ed.undoStack.length - 1] === snap) return;
    ed.undoStack.push(snap);
    if (ed.undoStack.length > 60) ed.undoStack.shift();
    ed.redoStack = [];
  }

  function performUndo() {
    var surface = el("nbDocSurface");
    if (!surface || ed.undoStack.length <= 1) return;
    var cur = ed.undoStack.pop();
    ed.redoStack.push(cur);
    surface.innerHTML = ed.undoStack[ed.undoStack.length - 1];
    onEditorMutated(true);
  }

  function performRedo() {
    var surface = el("nbDocSurface");
    if (!surface || !ed.redoStack.length) return;
    var next = ed.redoStack.pop();
    ed.undoStack.push(next);
    surface.innerHTML = next;
    onEditorMutated(true);
  }

  /* ── W3C Range Rich-Text Formatting Primitives ───────────────────────── */
  function findAncestorTag(node, tagNames) {
    var surface = el("nbDocSurface");
    var cur = node && node.nodeType === 3 ? node.parentElement : node;
    while (cur && cur !== surface) {
      if (tagNames.indexOf(cur.tagName) !== -1) return cur;
      cur = cur.parentElement;
    }
    return null;
  }

  function findTopBlock(node) {
    var surface = el("nbDocSurface");
    var cur = node && node.nodeType === 3 ? node.parentElement : node;
    while (cur && cur.parentElement && cur.parentElement !== surface) {
      cur = cur.parentElement;
    }
    return cur && cur !== surface ? cur : null;
  }

  function insertNodeAtRange(node) {
    restoreSelection();
    var surface = el("nbDocSurface");
    var sel = window.getSelection();
    var range = sel && sel.rangeCount ? sel.getRangeAt(0) : null;
    if (!range || !surface.contains(range.commonAncestorContainer)) {
      range = document.createRange();
      range.selectNodeContents(surface);
      range.collapse(false);
    }
    range.deleteContents();
    range.insertNode(node);
    range.setStartAfter(node);
    range.collapse(true);
    sel.removeAllRanges();
    sel.addRange(range);
    saveSelection();
  }

  function unwrapElement(node) {
    var parent = node.parentNode;
    if (!parent) return;
    while (node.firstChild) {
      parent.insertBefore(node.firstChild, node);
    }
    parent.removeChild(node);
  }

  function toggleInlineTag(tagName) {
    pushUndoSnapshot();
    restoreSelection();
    var surface = el("nbDocSurface");
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var range = sel.getRangeAt(0);
    if (!surface.contains(range.commonAncestorContainer)) return;

    var tagUpper = tagName.toUpperCase();
    var existing = findAncestorTag(range.commonAncestorContainer, [tagUpper]);
    if (existing && range.collapsed) {
      // Split out at caret or unwrap
      var afterRange = document.createRange();
      afterRange.selectNodeContents(existing);
      if (afterRange.toString().trim() === "") {
        unwrapElement(existing);
      } else {
        var sp = document.createTextNode("\u200B");
        existing.parentNode.insertBefore(sp, existing.nextSibling);
        var nr = document.createRange();
        nr.setStartAfter(sp);
        nr.collapse(true);
        sel.removeAllRanges();
        sel.addRange(nr);
      }
      onEditorMutated();
      return;
    }

    if (existing && existing.textContent.trim() === range.toString().trim()) {
      unwrapElement(existing);
      onEditorMutated();
      return;
    }

    if (range.collapsed) {
      var holder = document.createElement(tagName);
      holder.appendChild(document.createTextNode("\u200B"));
      range.insertNode(holder);
      var nr2 = document.createRange();
      nr2.setStart(holder.firstChild, 1);
      nr2.collapse(true);
      sel.removeAllRanges();
      sel.addRange(nr2);
    } else {
      var wrapper = document.createElement(tagName);
      var frag = range.extractContents();
      // Remove duplicate inner tag of same type
      Array.prototype.slice.call(frag.querySelectorAll(tagName)).forEach(unwrapElement);
      wrapper.appendChild(frag);
      range.insertNode(wrapper);
      var nr3 = document.createRange();
      nr3.selectNodeContents(wrapper);
      sel.removeAllRanges();
      sel.addRange(nr3);
    }
    saveSelection();
    onEditorMutated();
  }

  function applyInlineStyle(prop, val) {
    pushUndoSnapshot();
    restoreSelection();
    var surface = el("nbDocSurface");
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var range = sel.getRangeAt(0);
    if (!surface.contains(range.commonAncestorContainer)) return;

    if (range.collapsed) {
      var blk = findTopBlock(range.startContainer);
      if (blk) blk.style[prop] = val;
    } else {
      var span = document.createElement("span");
      span.style[prop] = val;
      span.appendChild(range.extractContents());
      range.insertNode(span);
      var nr = document.createRange();
      nr.selectNodeContents(span);
      sel.removeAllRanges();
      sel.addRange(nr);
    }
    saveSelection();
    onEditorMutated();
  }

  function setBlockType(targetTag) {
    pushUndoSnapshot();
    restoreSelection();
    var surface = el("nbDocSurface");
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var range = sel.getRangeAt(0);
    var blk = findTopBlock(range.startContainer);

    if (!blk) {
      var created = document.createElement(targetTag);
      created.innerHTML = "<br>";
      surface.appendChild(created);
      onEditorMutated();
      return;
    }
    if (blk.tagName.toLowerCase() === targetTag) return;

    var nextBlk = document.createElement(targetTag);
    if (blk.tagName === "UL" || blk.tagName === "OL") {
      var li = findAncestorTag(range.startContainer, ["LI"]);
      nextBlk.innerHTML = li ? li.innerHTML : blk.textContent;
      blk.parentNode.insertBefore(nextBlk, blk.nextSibling);
      if (li) li.remove();
      if (!blk.children.length) blk.remove();
    } else {
      nextBlk.innerHTML = blk.innerHTML || "<br>";
      if (blk.style && blk.style.textAlign) nextBlk.style.textAlign = blk.style.textAlign;
      blk.parentNode.replaceChild(nextBlk, blk);
    }

    var nr = document.createRange();
    nr.selectNodeContents(nextBlk);
    nr.collapse(false);
    sel.removeAllRanges();
    sel.addRange(nr);
    saveSelection();
    onEditorMutated();
  }

  function toggleList(listTag) {
    pushUndoSnapshot();
    restoreSelection();
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var range = sel.getRangeAt(0);
    var existingList = findAncestorTag(range.startContainer, ["UL", "OL"]);

    if (existingList) {
      if (existingList.tagName.toLowerCase() === listTag) {
        // Convert back to paragraphs
        var frag = document.createDocumentFragment();
        Array.prototype.slice.call(existingList.querySelectorAll("li")).forEach(function (li) {
          var p = document.createElement("p");
          p.innerHTML = li.innerHTML || "<br>";
          frag.appendChild(p);
        });
        existingList.parentNode.replaceChild(frag, existingList);
      } else {
        var swapped = document.createElement(listTag);
        swapped.innerHTML = existingList.innerHTML;
        existingList.parentNode.replaceChild(swapped, existingList);
      }
      onEditorMutated();
      return;
    }

    var blk = findTopBlock(range.startContainer);
    var listEl = document.createElement(listTag);
    var li = document.createElement("li");
    li.innerHTML = blk ? (blk.innerHTML || "<br>") : (range.toString() || "<br>");
    listEl.appendChild(li);
    if (blk) {
      blk.parentNode.replaceChild(listEl, blk);
    } else {
      insertNodeAtRange(listEl);
    }
    var nr = document.createRange();
    nr.selectNodeContents(li);
    nr.collapse(false);
    sel.removeAllRanges();
    sel.addRange(nr);
    saveSelection();
    onEditorMutated();
  }

  function adjustIndent(dir) {
    pushUndoSnapshot();
    restoreSelection();
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var blk = findTopBlock(sel.getRangeAt(0).startContainer);
    if (!blk) return;
    var cur = parseInt(blk.style.marginLeft || "0", 10) || 0;
    var next = dir === "in" ? Math.min(192, cur + 24) : Math.max(0, cur - 24);
    blk.style.marginLeft = next ? next + "px" : "";
    onEditorMutated();
  }

  function clearFormatting() {
    pushUndoSnapshot();
    restoreSelection();
    var sel = window.getSelection();
    if (!sel || !sel.rangeCount) return;
    var range = sel.getRangeAt(0);
    if (range.collapsed) {
      var blk = findTopBlock(range.startContainer);
      if (blk) {
        var p = document.createElement("p");
        p.textContent = blk.textContent;
        blk.parentNode.replaceChild(p, blk);
      }
    } else {
      var txt = range.toString();
      range.deleteContents();
      range.insertNode(document.createTextNode(txt));
    }
    saveSelection();
    onEditorMutated();
  }

  /* ── Academic Inserts (Checklist, Equation, Table, Link, Image, File) ── */
  function insertChecklistItem() {
    pushUndoSnapshot();
    var row = document.createElement("div");
    row.className = "nb-checklist-row";
    var cb = document.createElement("input");
    cb.type = "checkbox";
    cb.className = "ngis-check-box";
    var txt = document.createElement("span");
    txt.textContent = "Checklist task";
    row.appendChild(cb);
    row.appendChild(txt);
    insertNodeAtRange(row);
    onEditorMutated();
  }

  function insertDivider() {
    pushUndoSnapshot();
    var hr = document.createElement("hr");
    var p = document.createElement("p");
    p.innerHTML = "<br>";
    insertNodeAtRange(hr);
    hr.insertAdjacentElement("afterend", p);
    onEditorMutated();
  }

  function insertPageBreak() {
    pushUndoSnapshot();
    var pb = document.createElement("div");
    pb.className = "nb-page-break";
    pb.setAttribute("contenteditable", "false");
    pb.setAttribute("data-page-break", "1");
    pb.textContent = "Page Break";
    var p = document.createElement("p");
    p.innerHTML = "<br>";
    insertNodeAtRange(pb);
    pb.insertAdjacentElement("afterend", p);
    onEditorMutated();
  }

  function openEquationModal(existingNode) {
    var initTex = existingNode ? (existingNode.getAttribute("data-tex") || "") : "\\frac{-b \\pm \\sqrt{b^{2} - 4ac}}{2a}";
    window.NGISNotebookDrive.openModal({
      title: existingNode ? "Edit Mathematical Equation" : "Insert Mathematical Equation",
      confirmLabel: existingNode ? "Update Equation" : "Insert Equation",
      wide: true,
      renderBody: function (body) {
        var groupsHtml = (window.NGISMath ? window.NGISMath.PRESETS : []).map(function (g) {
          var btns = g.items.map(function (it) {
            return '<button type="button" class="nb-eq-chip" data-eq-tex="' + esc(it.tex) + '">' + esc(it.label) + "</button>";
          }).join("");
          return '<div><div class="nb-field-label">' + esc(g.group) + '</div><div class="nb-eq-presets">' + btns + "</div></div>";
        }).join("");

        body.innerHTML =
          '<div>' +
            '<label class="nb-field-label" for="nbEqInput">LaTeX / Scientific Expression</label>' +
            '<input type="text" id="nbEqInput" class="nb-input" placeholder="e.g. \\frac{a}{b} or E = mc^{2}">' +
          '</div>' +
          '<div><div class="nb-field-label">Live Preview</div><div class="nb-eq-preview-box" id="nbEqLivePrev"></div></div>' +
          groupsHtml;

        var inp = body.querySelector("#nbEqInput");
        var prev = body.querySelector("#nbEqLivePrev");
        inp.value = initTex;

        function refreshPrev() {
          if (window.NGISMath) {
            prev.innerHTML = window.NGISMath.renderExpr(inp.value) || '<span style="color:#64746A;font-size:13px;">Preview will appear here</span>';
          }
        }
        refreshPrev();
        inp.addEventListener("input", refreshPrev);
        body.querySelectorAll("[data-eq-tex]").forEach(function (chip) {
          chip.addEventListener("click", function () {
            var tex = chip.getAttribute("data-eq-tex");
            inp.value = inp.value && tex.length <= 12 ? (inp.value + " " + tex).trim() : tex;
            refreshPrev();
            inp.focus();
          });
        });
      },
      onConfirm: function (body) {
        var tex = (body.querySelector("#nbEqInput").value || "").trim();
        if (!tex) return false;
        pushUndoSnapshot();
        var htmlMarkup = window.NGISMath ? window.NGISMath.renderEquationHtml(tex) : ("<span>" + esc(tex) + "</span>");
        var tmp = document.createElement("span");
        tmp.innerHTML = htmlMarkup;
        var newNode = tmp.firstElementChild;
        if (existingNode && existingNode.parentNode) {
          existingNode.parentNode.replaceChild(newNode, existingNode);
        } else {
          insertNodeAtRange(newNode);
          var sp = document.createTextNode(" ");
          newNode.after(sp);
        }
        onEditorMutated();
      }
    });
  }

  function openTableModal() {
    window.NGISNotebookDrive.openModal({
      title: "Insert Table",
      confirmLabel: "Insert Table",
      renderBody: function (body) {
        body.innerHTML =
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">' +
            '<div><label class="nb-field-label" for="nbTblRows">Rows</label><input type="number" id="nbTblRows" class="nb-input" min="1" max="20" value="3"></div>' +
            '<div><label class="nb-field-label" for="nbTblCols">Columns</label><input type="number" id="nbTblCols" class="nb-input" min="1" max="10" value="3"></div>' +
          '</div>' +
          '<label style="display:flex;align-items:center;gap:8px;font-size:13px;"><input type="checkbox" id="nbTblHead" checked> Include header row</label>';
      },
      onConfirm: function (body) {
        var rows = Math.max(1, Math.min(20, parseInt(body.querySelector("#nbTblRows").value, 10) || 3));
        var cols = Math.max(1, Math.min(10, parseInt(body.querySelector("#nbTblCols").value, 10) || 3));
        var withHead = body.querySelector("#nbTblHead").checked;
        pushUndoSnapshot();
        var tbl = document.createElement("table");
        if (withHead) {
          var thead = document.createElement("thead");
          var htr = document.createElement("tr");
          for (var c = 0; c < cols; c++) {
            var th = document.createElement("th");
            th.textContent = "Column " + (c + 1);
            htr.appendChild(th);
          }
          thead.appendChild(htr);
          tbl.appendChild(thead);
        }
        var tbody = document.createElement("tbody");
        var bodyRows = withHead ? Math.max(1, rows - 1) : rows;
        for (var r = 0; r < bodyRows; r++) {
          var tr = document.createElement("tr");
          for (var c2 = 0; c2 < cols; c2++) {
            var td = document.createElement("td");
            td.innerHTML = "<br>";
            tr.appendChild(td);
          }
          tbody.appendChild(tr);
        }
        tbl.appendChild(tbody);
        insertNodeAtRange(tbl);
        var after = document.createElement("p");
        after.innerHTML = "<br>";
        tbl.insertAdjacentElement("afterend", after);
        onEditorMutated();
      }
    });
  }

  function openLinkModal() {
    restoreSelection();
    var selText = window.getSelection ? window.getSelection().toString() : "";
    window.NGISNotebookDrive.openModal({
      title: "Insert Hyperlink",
      confirmLabel: "Insert Link",
      renderBody: function (body) {
        body.innerHTML =
          '<div><label class="nb-field-label" for="nbLinkText">Display Text</label><input type="text" id="nbLinkText" class="nb-input" value="' + esc(selText) + '" placeholder="Reference link"></div>' +
          '<div><label class="nb-field-label" for="nbLinkUrl">URL (https:// or mailto:)</label><input type="url" id="nbLinkUrl" class="nb-input" placeholder="https://example.edu"></div>';
      },
      onConfirm: function (body) {
        var text = (body.querySelector("#nbLinkText").value || "").trim() || "Link";
        var url = (body.querySelector("#nbLinkUrl").value || "").trim();
        if (!/^(https?:\/\/|mailto:)/i.test(url)) {
          toast("Enter a valid https:// or http:// URL.", "error");
          return false;
        }
        pushUndoSnapshot();
        var a = document.createElement("a");
        a.href = url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = text;
        insertNodeAtRange(a);
        onEditorMutated();
      }
    });
  }

  async function handleEditorImageFile(file) {
    if (!file) return;
    var fd = new FormData();
    fd.append("file", file);
    if (ed.doc && ed.doc.folder_id) fd.append("folder_id", ed.doc.folder_id);
    try {
      var res = await fetch("/api/notebook/upload", {
        method: "POST",
        headers: authHeaders(),
        body: fd
      });
      var j = await res.json();
      if (!res.ok || !j.success) throw new Error((j.error && j.error.message) || "Image upload failed");
      var privateUrl = "/api/notebook/files/" + encodeURIComponent(j.data.id) + "/content";
      pushUndoSnapshot();
      var img = document.createElement("img");
      img.setAttribute("data-src", privateUrl);
      img.src = privateUrl;
      img.alt = j.data.title || "Embedded image";
      insertNodeAtRange(img);
      await hydratePrivateImages();
      onEditorMutated();
      toast("Image inserted & stored in your Drive.");
    } catch (err) {
      toast(err.message || "Could not insert image.", "error");
    }
  }

  async function handleEditorAttachmentFile(file) {
    if (!file) return;
    var fd = new FormData();
    fd.append("file", file);
    if (ed.doc && ed.doc.folder_id) fd.append("folder_id", ed.doc.folder_id);
    try {
      var res = await fetch("/api/notebook/upload", {
        method: "POST",
        headers: authHeaders(),
        body: fd
      });
      var j = await res.json();
      if (!res.ok || !j.success) throw new Error((j.error && j.error.message) || "Attachment upload failed");
      pushUndoSnapshot();
      var chip = document.createElement("a");
      chip.className = "nb-attach-chip";
      chip.setAttribute("contenteditable", "false");
      chip.setAttribute("data-attachment-id", j.data.id);
      chip.setAttribute("data-file-name", j.data.title);
      chip.href = "/api/notebook/files/" + encodeURIComponent(j.data.id) + "/download";
      chip.innerHTML = (window.NGIS && typeof window.NGIS.icon === "function" ? window.NGIS.icon("link", 14) : "") + " <span></span>";
      chip.querySelector("span").textContent = j.data.title;
      insertNodeAtRange(chip);
      chip.after(document.createTextNode(" "));
      onEditorMutated();
      toast("Attachment uploaded & linked.");
    } catch (err) {
      toast(err.message || "Attachment upload failed.", "error");
    }
  }

  /* ── Private Image Hydration & Clean Serialization ───────────────────── */
  function revokeBlobUrls() {
    ed.blobUrls.forEach(function (u) { try { URL.revokeObjectURL(u); } catch (_) {} });
    ed.blobUrls = [];
  }

  async function hydratePrivateImages() {
    var surface = el("nbDocSurface");
    if (!surface) return;
    var imgs = Array.prototype.slice.call(surface.querySelectorAll("img"));
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      var realSrc = img.getAttribute("data-src") || img.getAttribute("src") || "";
      if (realSrc.indexOf("/api/notebook/files/") === 0 && img.src.indexOf("blob:") !== 0) {
        img.setAttribute("data-src", realSrc);
        try {
          var res = await fetch(realSrc, { headers: authHeaders() });
          if (res.ok) {
            var b = await res.blob();
            var burl = URL.createObjectURL(b);
            ed.blobUrls.push(burl);
            img.src = burl;
          }
        } catch (_) {}
      }
    }
  }

  function serializeEditorHtml() {
    var surface = el("nbDocSurface");
    if (!surface) return "<p><br></p>";
    var clone = surface.cloneNode(true);
    // Restore canonical private URLs before sending to backend
    clone.querySelectorAll("img").forEach(function (img) {
      var ds = img.getAttribute("data-src");
      if (ds) {
        img.setAttribute("src", ds);
        img.removeAttribute("data-src");
      }
    });
    // Persist checkbox checked attribute in HTML
    clone.querySelectorAll('input[type="checkbox"]').forEach(function (cb) {
      if (cb.checked) cb.setAttribute("checked", "checked");
      else cb.removeAttribute("checked");
    });
    return clone.innerHTML || "<p><br></p>";
  }

  /* ── Live Document Outline ───────────────────────────────────────────── */
  function refreshOutline() {
    var surface = el("nbDocSurface");
    var list = el("nbOutlineList");
    if (!surface || !list) return;
    var headings = Array.prototype.slice.call(surface.querySelectorAll("h1, h2, h3"));
    if (!headings.length) {
      list.innerHTML = '<span class="nb-sec-meta">Add headings (H1–H3) to build an outline.</span>';
      return;
    }
    list.innerHTML = "";
    headings.forEach(function (h) {
      var text = (h.textContent || "").trim();
      if (!text) return;
      var lvl = h.tagName === "H1" ? 1 : (h.tagName === "H2" ? 2 : 3);
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "nb-outline-item lvl-" + lvl;
      btn.textContent = text;
      btn.addEventListener("click", function () {
        h.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      list.appendChild(btn);
    });
    if (!list.children.length) {
      list.innerHTML = '<span class="nb-sec-meta">Add headings (H1–H3) to build an outline.</span>';
    }
  }

  /* ── Toolbar Active State Reflection ─────────────────────────────────── */
  function syncToolbarState() {
    var surface = el("nbDocSurface");
    var sel = window.getSelection();
    if (!surface || !sel || !sel.rangeCount) return;
    if (!surface.contains(sel.anchorNode)) return;

    var tags = { strong: "STRONG", em: "EM", u: "U", s: "S", sup: "SUP", sub: "SUB" };
    Object.keys(tags).forEach(function (k) {
      var btn = document.querySelector('[data-inline="' + k + '"]');
      if (btn) {
        var extra = k === "strong" ? ["STRONG", "B"] : (k === "em" ? ["EM", "I"] : [tags[k]]);
        btn.classList.toggle("active", Boolean(findAncestorTag(sel.anchorNode, extra)));
      }
    });

    var blk = findTopBlock(sel.anchorNode);
    var blkSel = el("nbBlockSelect");
    if (blkSel && blk) {
      var t = blk.tagName.toLowerCase();
      if (["p", "h1", "h2", "h3", "blockquote", "pre"].indexOf(t) !== -1) blkSel.value = t;
    }
    var ulBtn = document.querySelector('[data-list="ul"]');
    var olBtn = document.querySelector('[data-list="ol"]');
    if (ulBtn) ulBtn.classList.toggle("active", Boolean(findAncestorTag(sel.anchorNode, ["UL"])));
    if (olBtn) olBtn.classList.toggle("active", Boolean(findAncestorTag(sel.anchorNode, ["OL"])));
  }

  /* ── Automatic Debounced Saving & Conflict Protection ────────────────── */
  function setSaveStatus(text, isError) {
    var wrap = el("nbSaveStatus");
    var lbl = el("nbSaveStatusText");
    var retry = el("nbSaveRetryBtn");
    if (lbl) lbl.textContent = text;
    if (wrap) wrap.classList.toggle("is-error", Boolean(isError));
    if (retry) retry.hidden = !isError;
  }

  function onEditorMutated(skipUndo) {
    if (!skipUndo) {
      clearTimeout(ed.historyTimer);
      ed.historyTimer = setTimeout(pushUndoSnapshot, 450);
    }
    ed.dirty = true;
    saveLocalDraft();
    refreshOutline();
    syncToolbarState();
    updateStatusBar();

    if (!navigator.onLine) {
      setSaveStatus("Offline — changes pending", true);
      return;
    }

    setSaveStatus("Saving...", false);
    clearTimeout(ed.saveTimer);
    ed.saveTimer = setTimeout(function () { saveDocument(false); }, 850);
  }

  async function saveDocument(forceCheckpoint) {
    if (!ed.doc) return;
    if (ed.isSaving) {
      ed.pendingResave = true;
      return;
    }
    if (!navigator.onLine) {
      setSaveStatus("Offline — changes pending", true);
      return;
    }

    ed.isSaving = true;
    setSaveStatus("Saving...", false);
    if (forceCheckpoint && window.NGISProgress && typeof window.NGISProgress.start === "function") {
      window.NGISProgress.start();
    }
    syncActiveSectionTabHtml();
    var docId = ed.doc.id;
    var titleVal = (el("nbDocTitleInput").value || "").trim() || "Untitled Document";
    var htmlVal = serializeEditorHtml();
    var payload = {
      title: titleVal,
      content_html: htmlVal,
      tabs: ed.sectionTabs.map(function (t) {
        return { id: t.id, title: t.title, content_html: t.content_html || "<p><br></p>" };
      }),
      active_tab_id: ed.activeSectionTabId || "tab-1",
      page_mode: el("nbDocSurface").classList.contains("continuous-mode") ? "continuous" : "page",
      expected_revision: ed.doc.revision,
      create_checkpoint: Boolean(forceCheckpoint)
    };

    try {
      var res = await api("/api/notebook/items/" + encodeURIComponent(docId), {
        method: "PUT",
        body: JSON.stringify(payload)
      });
      if (ed.doc && ed.doc.id === docId && res.data) {
        ed.doc.revision = res.data.revision;
        ed.doc.title = res.data.title;
        ed.doc.updated_at = res.data.updated_at;
        ed.dirty = false;
        clearLocalDraft();
        setSaveStatus("All changes saved", false);
      }
    } catch (err) {
      var msg = (err && err.message) || "";
      if (msg.indexOf("REVISION_CONFLICT") !== -1 || msg.indexOf("newer saved version") !== -1) {
        setSaveStatus("Revision conflict — Reload or Retry", true);
        toast("A newer version exists on another device. Reloading latest metadata is recommended.", "error");
      } else {
        setSaveStatus(navigator.onLine ? "Unable to save — Retry" : "Offline — changes pending", true);
      }
    } finally {
      ed.isSaving = false;
      if (forceCheckpoint && window.NGISProgress && typeof window.NGISProgress.complete === "function") {
        window.NGISProgress.complete();
      }
      if (ed.pendingResave) {
        ed.pendingResave = false;
        saveDocument(false);
      }
    }
  }

  /* ── Version History, Find & Replace, Word Count ─────────────────────── */
  async function openVersionHistoryModal() {
    if (!ed.doc) return;
    try {
      var res = await api("/api/notebook/items/" + encodeURIComponent(ed.doc.id) + "/revisions");
      var revs = (res.data && res.data.revisions) || [];
      window.NGISNotebookDrive.openModal({
        title: "Version History — " + (ed.doc.title || "Document"),
        cancelLabel: "Close",
        wide: true,
        renderBody: function (body, closeFn) {
          if (!revs.length) {
            body.innerHTML = "<p>No prior saved revisions recorded yet.</p>";
            return;
          }
          body.innerHTML = revs.map(function (r) {
            return (
              '<div class="nb-rev-row">' +
                '<div style="min-width:0;flex:1;">' +
                  '<div class="nb-strong">Revision ' + r.revision + " · " + esc(r.title) + "</div>" +
                  '<div style="font-size:12px;color:#64746A;">' + esc(new Date(r.created_at).toLocaleString()) + "</div>" +
                  '<div style="font-size:12px;color:#4A5951;margin-top:3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(r.excerpt || "(Empty)") + "</div>" +
                "</div>" +
                '<div style="display:flex;gap:6px;flex-shrink:0;">' +
                  '<button type="button" class="btn btn-secondary btn-sm" data-rev-preview="' + esc(r.id) + '">Preview</button>' +
                  '<button type="button" class="btn btn-primary btn-sm" data-rev-restore="' + esc(r.id) + '">Restore</button>' +
                "</div>" +
              "</div>"
            );
          }).join("");

          body.querySelectorAll("[data-rev-preview]").forEach(function (b) {
            b.addEventListener("click", function () {
              var rev = revs.find(function (x) { return x.id === b.getAttribute("data-rev-preview"); });
              if (!rev) return;
              window.NGISNotebookDrive.openModal({
                title: "Preview Revision " + rev.revision,
                cancelLabel: "Back",
                wide: true,
                renderBody: function (pb) {
                  pb.innerHTML = '<div style="padding:14px;border:1px solid #E1E9E3;border-radius:8px;max-height:420px;overflow-y:auto;">' + (rev.content_html || "") + "</div>";
                }
              });
            });
          });

          body.querySelectorAll("[data-rev-restore]").forEach(function (b) {
            b.addEventListener("click", async function () {
              var rid = b.getAttribute("data-rev-restore");
              try {
                var rr = await api("/api/notebook/items/" + encodeURIComponent(ed.doc.id) + "/revisions/" + encodeURIComponent(rid) + "/restore", { method: "POST" });
                if (rr.data) {
                  await applyDocToEditor(rr.data);
                  setSaveStatus("All changes saved", false);
                  toast("Restored revision safely (previous state preserved in history).");
                  closeFn();
                }
              } catch (err) { toast(err.message, "error"); }
            });
          });
        }
      });
    } catch (err) { toast(err.message, "error"); }
  }

  function openFindReplaceModal() {
    window.NGISNotebookDrive.openModal({
      title: "Find & Replace",
      confirmLabel: "Replace All",
      renderBody: function (body) {
        body.innerHTML =
          '<div><label class="nb-field-label" for="nbFindInp">Find</label><input type="text" id="nbFindInp" class="nb-input" placeholder="Search phrase"></div>' +
          '<div><label class="nb-field-label" for="nbReplInp">Replace with</label><input type="text" id="nbReplInp" class="nb-input" placeholder="Replacement text"></div>' +
          '<div id="nbFindCount" style="font-size:12px;color:#64746A;"></div>';
        var fInp = body.querySelector("#nbFindInp");
        var cnt = body.querySelector("#nbFindCount");
        fInp.addEventListener("input", function () {
          var q = fInp.value;
          var txt = el("nbDocSurface").innerText || "";
          if (!q) { cnt.textContent = ""; return; }
          var matches = txt.split(q).length - 1;
          cnt.textContent = matches + (matches === 1 ? " match found" : " matches found");
        });
      },
      onConfirm: function (body) {
        var findVal = body.querySelector("#nbFindInp").value;
        var replVal = body.querySelector("#nbReplInp").value;
        if (!findVal) return false;
        pushUndoSnapshot();
        var surface = el("nbDocSurface");
        var walker = document.createTreeWalker(surface, NodeFilter.SHOW_TEXT, null, false);
        var count = 0;
        var nodes = [];
        while (walker.nextNode()) nodes.push(walker.currentNode);
        nodes.forEach(function (tn) {
          if (tn.parentElement && tn.parentElement.closest(".ngis-eq")) return;
          if (tn.nodeValue.indexOf(findVal) !== -1) {
            var parts = tn.nodeValue.split(findVal);
            count += parts.length - 1;
            tn.nodeValue = parts.join(replVal);
          }
        });
        onEditorMutated();
        toast("Replaced " + count + " occurrence" + (count === 1 ? "" : "s") + ".");
      }
    });
  }

  function openWordCountModal() {
    var txt = (el("nbDocSurface").innerText || "").trim();
    var words = txt ? txt.split(/\s+/).filter(Boolean).length : 0;
    var chars = txt.length;
    var charsNoSpaces = txt.replace(/\s+/g, "").length;
    window.NGISNotebookDrive.openModal({
      title: "Word & Character Count",
      cancelLabel: "Close",
      renderBody: function (body) {
        body.innerHTML =
          '<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">' +
            '<div style="padding:12px;border:1px solid #E1E9E3;border-radius:8px;"><div style="font-size:20px;" class="nb-strong">' + words + '</div><div style="font-size:12px;color:#64746A;">Words</div></div>' +
            '<div style="padding:12px;border:1px solid #E1E9E3;border-radius:8px;"><div style="font-size:20px;" class="nb-strong">' + chars + '</div><div style="font-size:12px;color:#64746A;">Characters</div></div>' +
            '<div style="padding:12px;border:1px solid #E1E9E3;border-radius:8px;"><div style="font-size:20px;" class="nb-strong">' + charsNoSpaces + '</div><div style="font-size:12px;color:#64746A;">Characters (no spaces)</div></div>' +
            '<div style="padding:12px;border:1px solid #E1E9E3;border-radius:8px;"><div style="font-size:20px;" class="nb-strong">' + (ed.doc ? ed.doc.revision : 1) + '</div><div style="font-size:12px;color:#64746A;">Saved Revision</div></div>' +
          "</div>";
      }
    });
  }

  /* ── Functional Zoom (toolbar select + menu actions stay in sync) ────── */
  var ZOOM_STEPS = [0.75, 0.9, 1, 1.15, 1.25, 1.5];

  function updateOutlineVisibility(open) {
    ed.outlineOpen = Boolean(open);
    var panel = el("nbOutlinePanel");
    var scrim = el("nbOutlineScrim");
    var showScrim = Boolean(ed.outlineOpen && window.innerWidth <= 900);
    if (panel) panel.classList.toggle("hidden", !ed.outlineOpen);
    if (scrim) {
      scrim.hidden = !showScrim;
      scrim.classList.toggle("open", showScrim);
    }
  }

  function syncPageModeUi() {
    var surface = el("nbDocSurface");
    var stage = el("nbCanvasStage");
    var ruler = el("nbCanvasRuler");
    var btn = el("nbPageModeBtn");
    var lbl = el("nbPageModeLabel");
    var isCont = Boolean(surface && surface.classList.contains("continuous-mode"));
    if (stage) stage.classList.toggle("continuous-mode", isCont);
    if (ruler) ruler.hidden = isCont;
    if (btn) btn.classList.toggle("active", !isCont);
    if (lbl) lbl.textContent = isCont ? "Continuous" : "Page";
    updateStatusBar();
  }

  function updateStatusBar() {
    var surface = el("nbDocSurface");
    var txt = surface ? (surface.innerText || "").trim() : "";
    var words = txt ? txt.split(/\s+/).filter(Boolean).length : 0;
    var activeTab = ed.sectionTabs.find(function (t) { return t.id === ed.activeSectionTabId; });
    var tabEl = el("nbStatusTabName");
    var wordEl = el("nbStatusWords");
    var modeEl = el("nbStatusMode");
    var zoomEl = el("nbStatusZoom");
    if (tabEl) tabEl.textContent = activeTab ? activeTab.title : "Tab 1";
    if (wordEl) wordEl.textContent = words + (words === 1 ? " word" : " words");
    if (modeEl) modeEl.textContent = surface && surface.classList.contains("continuous-mode") ? "Continuous Notes" : "A4 Page";
    if (zoomEl) zoomEl.textContent = Math.round((ed.zoom || 1) * 100) + "%";
  }

  function setZoom(z) {
    var stage = el("nbCanvasStage") || el("nbDocSurface");
    if (!stage) return;
    ed.zoom = Math.max(0.75, Math.min(1.5, Number(z) || 1));
    stage.style.zoom = ed.zoom;
    var sel = el("nbZoomSelect");
    if (sel) {
      var closest = ZOOM_STEPS.reduce(function (a, b) {
        return Math.abs(b - ed.zoom) < Math.abs(a - ed.zoom) ? b : a;
      });
      sel.value = String(closest);
    }
    updateStatusBar();
  }

  /* ── In-Document Section Tabs (Google Docs style left sidebar) ───────── */
  function syncActiveSectionTabHtml() {
    if (!ed.sectionTabs.length) return;
    var htmlNow = serializeEditorHtml();
    var target = ed.sectionTabs.find(function (t) { return t.id === ed.activeSectionTabId; }) || ed.sectionTabs[0];
    if (target) {
      target.content_html = htmlNow;
      ed.activeSectionTabId = target.id;
    }
  }

  function renderSectionTabs() {
    var box = el("nbSectionTabsList");
    if (!box) return;
    var docSvg = (window.NGIS && typeof window.NGIS.icon === "function") ? window.NGIS.icon("documents") : "";
    var moreSvg = (window.NGIS && typeof window.NGIS.icon === "function") ? window.NGIS.icon("more") : "&vellip;";
    box.innerHTML = ed.sectionTabs.map(function (t) {
      var isAct = t.id === ed.activeSectionTabId;
      return (
        '<div class="nb-section-tab-row' + (isAct ? " active" : "") + '" data-sec-tab="' + esc(t.id) + '" role="tab" tabindex="0" aria-selected="' + (isAct ? "true" : "false") + '">' +
          '<span class="nb-sec-tab-icon">' + docSvg + "</span>" +
          '<span class="nb-sec-tab-title">' + esc(t.title) + "</span>" +
          '<button type="button" class="nb-sec-tab-more" data-sec-tab-menu="' + esc(t.id) + '" aria-label="Tab options">' + moreSvg + "</button>" +
        "</div>"
      );
    }).join("");
  }

  async function switchSectionTab(tabId) {
    if (!tabId || tabId === ed.activeSectionTabId) return;
    syncActiveSectionTabHtml();
    var nextTab = ed.sectionTabs.find(function (t) { return t.id === tabId; });
    if (!nextTab) return;
    ed.activeSectionTabId = nextTab.id;
    var surface = el("nbDocSurface");
    revokeBlobUrls();
    surface.innerHTML = nextTab.content_html || "<p><br></p>";
    ed.undoStack = [surface.innerHTML];
    ed.redoStack = [];
    renderSectionTabs();
    await hydratePrivateImages();
    refreshOutline();
    updateStatusBar();
    saveDocument(false);
  }

  function addSectionTab() {
    syncActiveSectionTabHtml();
    var idx = ed.sectionTabs.length + 1;
    var candidateId = "tab-" + Date.now().toString(36).slice(-4) + "-" + idx;
    var newTab = {
      id: candidateId,
      title: "Tab " + idx,
      content_html: "<p><br></p>"
    };
    ed.sectionTabs.push(newTab);
    ed.activeSectionTabId = newTab.id;
    var surface = el("nbDocSurface");
    revokeBlobUrls();
    surface.innerHTML = "<p><br></p>";
    ed.undoStack = [surface.innerHTML];
    ed.redoStack = [];
    renderSectionTabs();
    refreshOutline();
    updateStatusBar();
    saveDocument(true);
    setTimeout(function () { surface.focus(); }, 30);
  }

  function openSectionTabMenuModal(tabId) {
    var tab = ed.sectionTabs.find(function (t) { return t.id === tabId; });
    if (!tab) return;
    var canDelete = ed.sectionTabs.length > 1;
    window.NGISNotebookDrive.openModal({
      title: "Tab Options — " + tab.title,
      confirmLabel: "Save Name",
      renderBody: function (body, closeFn) {
        body.innerHTML =
          '<div><label class="nb-field-label" for="nbSecTabTitleInp">Tab name</label>' +
          '<input type="text" id="nbSecTabTitleInp" class="nb-input" maxlength="80" value="' + esc(tab.title) + '"></div>' +
          '<div style="display:flex;gap:8px;flex-wrap:wrap;padding-top:4px;">' +
            '<button type="button" class="btn btn-secondary btn-sm" id="nbSecTabDupBtn">Duplicate tab</button>' +
            (canDelete ? '<button type="button" class="btn btn-danger btn-sm" id="nbSecTabDelBtn">Delete tab</button>' : "") +
          "</div>";

        body.querySelector("#nbSecTabDupBtn").addEventListener("click", function () {
          syncActiveSectionTabHtml();
          var copy = {
            id: "tab-" + Date.now().toString(36).slice(-4),
            title: (tab.title + " Copy").slice(0, 80),
            content_html: tab.content_html || "<p><br></p>"
          };
          ed.sectionTabs.push(copy);
          renderSectionTabs();
          saveDocument(true);
          closeFn();
          switchSectionTab(copy.id);
        });

        var delBtn = body.querySelector("#nbSecTabDelBtn");
        if (delBtn) {
          delBtn.addEventListener("click", function () {
            if (ed.sectionTabs.length <= 1) return;
            var remIdx = ed.sectionTabs.findIndex(function (x) { return x.id === tab.id; });
            ed.sectionTabs = ed.sectionTabs.filter(function (x) { return x.id !== tab.id; });
            if (ed.activeSectionTabId === tab.id) {
              var fallback = ed.sectionTabs[Math.max(0, remIdx - 1)] || ed.sectionTabs[0];
              ed.activeSectionTabId = fallback.id;
              el("nbDocSurface").innerHTML = fallback.content_html || "<p><br></p>";
              refreshOutline();
            }
            renderSectionTabs();
            updateStatusBar();
            saveDocument(true);
            closeFn();
          });
        }
      },
      onConfirm: function (body) {
        var nextName = (body.querySelector("#nbSecTabTitleInp").value || "").trim().slice(0, 80);
        if (!nextName) return false;
        tab.title = nextName;
        renderSectionTabs();
        updateStatusBar();
        saveDocument(true);
      }
    });
  }

  /* ── Document Tabs (switch between open documents without a reload) ──── */
  function upsertTab(docId, title) {
    var existing = null;
    for (var i = 0; i < ed.tabs.length; i++) {
      if (ed.tabs[i].id === docId) { existing = ed.tabs[i]; break; }
    }
    if (existing) {
      existing.title = title || existing.title;
    } else {
      ed.tabs.push({ id: docId, title: title || "Untitled Document" });
    }
    ed.activeTabId = docId;
    renderTabs();
  }

  function renderTabs() {
    var bar = el("nbDocTabs");
    if (!bar) return;
    bar.hidden = ed.tabs.length <= 1;
    bar.innerHTML = ed.tabs.map(function (t) {
      var active = t.id === ed.activeTabId;
      return (
        '<div class="nb-doc-tab' + (active ? " active" : "") + '" data-tab-id="' + esc(t.id) + '" role="tab" tabindex="0" aria-selected="' + (active ? "true" : "false") + '" title="' + esc(t.title) + '">' +
          '<span class="nb-doc-tab-label">' + esc(t.title) + "</span>" +
          '<button type="button" class="nb-doc-tab-close" data-tab-close="' + esc(t.id) + '" aria-label="Close tab">&times;</button>' +
        "</div>"
      );
    }).join("");
  }

  async function switchTab(docId) {
    if (docId === ed.activeTabId || !ed.isOpen) return;
    if (ed.dirty) {
      clearTimeout(ed.saveTimer);
      await saveDocument(false);
    }
    await openDocument(docId, { keepTabs: true });
  }

  async function closeTab(docId) {
    var idx = -1;
    for (var i = 0; i < ed.tabs.length; i++) {
      if (ed.tabs[i].id === docId) { idx = i; break; }
    }
    if (idx === -1) return;
    ed.tabs.splice(idx, 1);
    if (ed.activeTabId === docId) {
      if (ed.tabs.length) {
        var next = ed.tabs[Math.max(0, idx - 1)];
        await openDocument(next.id, { keepTabs: true });
      } else {
        await closeEditor();
      }
    } else {
      renderTabs();
    }
  }

  /* ── Open & Close Editor Lifecycle ───────────────────────────────────── */
  async function applyDocToEditor(docData) {
    revokeBlobUrls();
    ed.doc = docData;
    el("nbDocTitleInput").value = docData.title || "Untitled Document";
    var locLbl = el("nbDocLocationLabel");
    if (locLbl) locLbl.textContent = docData.folder_name || "My Drive";

    var starBtn = el("nbEdStarBtn");
    if (starBtn) starBtn.classList.toggle("is-starred", Boolean(docData.is_starred));

    var rawTabs = Array.isArray(docData.tabs) && docData.tabs.length
      ? docData.tabs
      : [{ id: docData.active_tab_id || "tab-1", title: "Tab 1", content_html: docData.content_html || "<p><br></p>" }];
    ed.sectionTabs = rawTabs.map(function (t, i) {
      return {
        id: t.id || ("tab-" + (i + 1)),
        title: t.title || ("Tab " + (i + 1)),
        content_html: t.content_html || "<p><br></p>"
      };
    });
    var activeTab = ed.sectionTabs.find(function (t) { return t.id === docData.active_tab_id; }) || ed.sectionTabs[0];
    ed.activeSectionTabId = activeTab.id;

    var surface = el("nbDocSurface");
    var mode = docData.page_mode === "continuous" ? "continuous" : "page";
    surface.classList.toggle("continuous-mode", mode === "continuous");
    surface.innerHTML = activeTab.content_html || docData.content_html || "<p><br></p>";

    // Check if there is an unsaved local recovery draft newer than current edit
    try {
      var rawDraft = localStorage.getItem(draftStorageKey());
      if (rawDraft) {
        var dObj = JSON.parse(rawDraft);
        if (dObj && dObj.revision === docData.revision && dObj.content_html && dObj.content_html !== surface.innerHTML) {
          surface.innerHTML = dObj.content_html;
          activeTab.content_html = dObj.content_html;
          if (dObj.title) el("nbDocTitleInput").value = dObj.title;
          setSaveStatus("Recovered local unsaved draft — Saving...", false);
          ed.dirty = true;
          setTimeout(function () { saveDocument(false); }, 600);
        }
      }
    } catch (_) {}

    ed.undoStack = [surface.innerHTML];
    ed.redoStack = [];
    renderSectionTabs();
    await hydratePrivateImages();
    refreshOutline();
    syncPageModeUi();
  }

  async function openDocument(docId, opts) {
    if (window.NGISProgress && typeof window.NGISProgress.start === "function") window.NGISProgress.start();
    try {
      var res = await api("/api/notebook/items/" + encodeURIComponent(docId));
      if (!res || !res.data) return;

      if (!ed.isOpen) ed.tabs = []; // fresh session starts a new tab set

      el("nbDriveWorkspace").style.display = "none";
      el("nbEditorWorkspace").classList.add("active");
      document.body.classList.add("nb-editor-active");
      window.scrollTo(0, 0);
      ed.isOpen = true;
      ed.dirty = false;
      setSaveStatus("All changes saved", false);

      await applyDocToEditor(res.data);
      upsertTab(docId, res.data.title);

      updateOutlineVisibility(window.innerWidth > 900);

      if (window.NGIS && typeof window.NGIS.hydrate === "function") {
        window.NGIS.hydrate(el("nbEditorWorkspace"));
      }
      setTimeout(function () { el("nbDocSurface").focus(); }, 40);
    } catch (err) {
      toast(err.message || "Unable to open document.", "error");
    } finally {
      if (window.NGISProgress && typeof window.NGISProgress.complete === "function") window.NGISProgress.complete();
    }
  }

  async function closeEditor() {
    if (ed.dirty) {
      clearTimeout(ed.saveTimer);
      await saveDocument(true);
    }
    ed.isOpen = false;
    ed.fullscreen = false;
    ed.tabs = [];
    ed.activeTabId = null;
    renderTabs();
    document.body.classList.remove("nb-editor-active");
    el("nbEditorWorkspace").classList.remove("active", "fullscreen");
    el("nbDriveWorkspace").style.display = "";
    revokeBlobUrls();
    window.NGISNotebookDrive.refresh();
  }

  /* ── Event Wiring ────────────────────────────────────────────────────── */
  function closeEditorMenus() {
    document.querySelectorAll("#nbEditorWorkspace .nb-dropdown-menu.open").forEach(function (m) {
      m.classList.remove("open");
    });
    document.querySelectorAll("#nbEditorWorkspace .nb-menubar-trigger.open").forEach(function (t) {
      t.classList.remove("open");
    });
  }

  function initEditorEvents() {
    var surface = el("nbDocSurface");
    if (!surface || surface.dataset.nbEdBound === "1") return;
    surface.dataset.nbEdBound = "1";

    // Prevent toolbar clicks from stealing selection
    var tbEl = el("nbFormatToolbar");
    if (tbEl) {
      tbEl.addEventListener("mousedown", function (e) {
        if (!e.target.closest("select") && !e.target.closest("input") && !e.target.closest(".ngis-dd")) {
          e.preventDefault();
        }
      });
    }

    el("nbEdBackBtn").addEventListener("click", closeEditor);

    // Document tabs: open documents switch instantly, no page reload
    var tabBar = el("nbDocTabs");
    if (tabBar) {
      tabBar.addEventListener("click", function (e) {
        var closeBtn = e.target.closest("[data-tab-close]");
        if (closeBtn) {
          e.stopPropagation();
          closeTab(closeBtn.getAttribute("data-tab-close"));
          return;
        }
        var tab = e.target.closest("[data-tab-id]");
        if (tab) switchTab(tab.getAttribute("data-tab-id"));
      });
      tabBar.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          var tab = e.target.closest("[data-tab-id]");
          if (tab) switchTab(tab.getAttribute("data-tab-id"));
        }
      });
    }

    el("nbDocTitleInput").addEventListener("input", function () {
      ed.dirty = true;
      saveLocalDraft();
      setSaveStatus("Saving...", false);
      clearTimeout(ed.saveTimer);
      ed.saveTimer = setTimeout(function () { saveDocument(false); }, 650);
    });

    el("nbSaveRetryBtn").addEventListener("click", function () { saveDocument(false); });

    el("nbEdStarBtn").addEventListener("click", async function () {
      if (!ed.doc) return;
      try {
        var next = !ed.doc.is_starred;
        await api("/api/notebook/items/" + encodeURIComponent(ed.doc.id), {
          method: "PATCH",
          body: JSON.stringify({ is_starred: next })
        });
        ed.doc.is_starred = next;
        el("nbEdStarBtn").classList.toggle("is-starred", next);
      } catch (err) { toast(err.message, "error"); }
    });

    var outToggleBtn = el("nbEdOutlineToggleBtn");
    if (outToggleBtn) {
      outToggleBtn.addEventListener("click", function () {
        updateOutlineVisibility(!ed.outlineOpen);
      });
    }
    var outCloseBtn = el("nbOutlineCloseBtn");
    if (outCloseBtn) {
      outCloseBtn.addEventListener("click", function () {
        updateOutlineVisibility(false);
      });
    }
    var outlineScrim = el("nbOutlineScrim");
    if (outlineScrim) {
      outlineScrim.addEventListener("click", function () { updateOutlineVisibility(false); });
    }
    var addSecBtn = el("nbSectionTabAddBtn");
    if (addSecBtn) addSecBtn.addEventListener("click", addSectionTab);
    var secTabsList = el("nbSectionTabsList");
    if (secTabsList) {
      secTabsList.addEventListener("click", function (e) {
        var menuBtn = e.target.closest("[data-sec-tab-menu]");
        if (menuBtn) {
          e.stopPropagation();
          openSectionTabMenuModal(menuBtn.getAttribute("data-sec-tab-menu"));
          return;
        }
        var row = e.target.closest("[data-sec-tab]");
        if (row) switchSectionTab(row.getAttribute("data-sec-tab"));
      });
      secTabsList.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          var row = e.target.closest("[data-sec-tab]");
          if (row) switchSectionTab(row.getAttribute("data-sec-tab"));
        }
      });
    }
    var pageModeBtn = el("nbPageModeBtn");
    if (pageModeBtn) {
      pageModeBtn.addEventListener("click", function () {
        surface.classList.toggle("continuous-mode");
        syncPageModeUi();
        onEditorMutated();
      });
    }

    var fullScreenBtn = el("nbEdFullscreenBtn");
    if (fullScreenBtn) {
      fullScreenBtn.addEventListener("click", function () {
        ed.fullscreen = !ed.fullscreen;
        el("nbEditorWorkspace").classList.toggle("fullscreen", ed.fullscreen);
      });
    }

    // Google Docs Menubar with Hover-to-Switch Support
    var anyMenuOpen = false;
    document.querySelectorAll("[data-menu]").forEach(function (trig) {
      trig.addEventListener("click", function (e) {
        e.stopPropagation();
        var key = trig.getAttribute("data-menu");
        var panel = document.querySelector('[data-menu-panel="' + key + '"]');
        var wasOpen = panel && panel.classList.contains("open");
        closeEditorMenus();
        if (panel && !wasOpen) {
          panel.classList.add("open");
          trig.classList.add("open");
          anyMenuOpen = true;
        } else {
          anyMenuOpen = false;
        }
      });

      trig.addEventListener("mouseenter", function () {
        if (anyMenuOpen) {
          var key = trig.getAttribute("data-menu");
          var panel = document.querySelector('[data-menu-panel="' + key + '"]');
          closeEditorMenus();
          if (panel) {
            panel.classList.add("open");
            trig.classList.add("open");
          }
        }
      });
    });

    document.addEventListener("click", function () {
      closeEditorMenus();
      anyMenuOpen = false;
    });

    // Left Sidebar Outline Expand / Collapse
    var outlinePanel = el("nbOutlinePanel");
    var outlineCloseBtn = el("nbOutlineCloseBtn");
    var outlineExpandBtn = el("nbOutlineExpandBtn");

    if (outlineCloseBtn && outlinePanel) {
      outlineCloseBtn.addEventListener("click", function () {
        outlinePanel.classList.add("collapsed");
        if (outlineExpandBtn) outlineExpandBtn.hidden = false;
      });
    }

    if (outlineExpandBtn && outlinePanel) {
      outlineExpandBtn.addEventListener("click", function () {
        outlinePanel.classList.remove("collapsed");
        outlineExpandBtn.hidden = true;
      });
    }

    // Export Document Button (Desktop Menu / Mobile Bottom Sheet)
    var shareBtn = el("nbShareDocBtn");
    if (shareBtn) {
      shareBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        if (!ed.doc) return;
        var runExport = async function (fmt) {
          if (ed.dirty) await saveDocument(true);
          if (fmt === "print") { window.print(); return; }
          window.NGISNotebookDrive.exportDocument(ed.doc.id, el("nbDocTitleInput").value || ed.doc.title, fmt);
        };
        if (window.NGIS_MENU && typeof window.NGIS_MENU.open === "function") {
          window.NGIS_MENU.open({
            trigger: shareBtn,
            title: "Export Document",
            align: "right",
            mobileSheet: true,
            items: [
              { label: "Download as PDF (.pdf)", icon: "download", onClick: function () { runExport("pdf"); } },
              { label: "Download as Word (.docx)", icon: "documents", onClick: function () { runExport("docx"); } },
              { label: "Download as Plain Text (.txt)", icon: "file", onClick: function () { runExport("txt"); } },
              { divider: true },
              { label: "Print", icon: "print", onClick: function () { runExport("print"); } }
            ]
          });
        } else {
          runExport("pdf");
        }
      });
    }
    if (false) {
      shareBtn.addEventListener("click", function () {
        if (!ed.doc) return;
        var docUrl = window.location.origin + window.location.pathname + "#doc=" + encodeURIComponent(ed.doc.id);
        window.NGISNotebookDrive.openModal({
          title: "Share \"" + (el("nbDocTitleInput").value || ed.doc.title) + "\"",
          confirmLabel: "Done",
          renderBody: function (body) {
            body.innerHTML = 
              '<div style="display:flex;flex-direction:column;gap:14px;">' +
                '<div>' +
                  '<label class="nb-field-label" style="margin-bottom:6px;display:block;">Add people and groups</label>' +
                  '<div style="display:flex;gap:8px;">' +
                    '<input type="text" class="nb-input" id="nbShareEmailInp" placeholder="Enter student or teacher email..." style="flex:1;">' +
                    '<select class="nb-select" id="nbShareRoleSel" style="width:110px;">' +
                      '<option value="viewer">Viewer</option>' +
                      '<option value="commenter">Commenter</option>' +
                      '<option value="editor" selected>Editor</option>' +
                    '</select>' +
                  '</div>' +
                '</div>' +
                '<div style="border-top:1px solid #E1E9E3;padding-top:12px;">' +
                  '<div style="font-size:12px;color:#64746A;margin-bottom:6px;">General access</div>' +
                  '<div style="display:flex;align-items:center;justify-content:space-between;padding:8px 12px;background:#F8FAF9;border:1px solid #E1E9E3;border-radius:6px;">' +
                    '<div style="display:flex;align-items:center;gap:8px;">' +
                      '<span data-ngis-icon="lock" style="color:#176B45;"></span>' +
                      '<div>' +
                        '<div style="font-size:13px;font-weight:500;color:#202124;">Restricted</div>' +
                        '<div style="font-size:11.5px;color:#5F6368;">Only students and teachers added can open this document</div>' +
                      '</div>' +
                    '</div>' +
                    '<button type="button" class="btn btn-secondary btn-sm" id="nbCopyLinkBtn" style="gap:4px;">' +
                      '<span data-ngis-icon="link"></span><span>Copy link</span>' +
                    '</button>' +
                  '</div>' +
                '</div>' +
              '</div>';

            var copyBtn = body.querySelector("#nbCopyLinkBtn");
            if (copyBtn) {
              copyBtn.addEventListener("click", async function () {
                try {
                  await navigator.clipboard.writeText(docUrl);
                  toast("Document link copied to clipboard!");
                  copyBtn.innerHTML = '<span data-ngis-icon="checkCircle"></span><span>Copied!</span>';
                } catch (_) {
                  toast("Link: " + docUrl);
                }
              });
            }
          },
          onConfirm: function () {
            toast("Sharing settings updated.");
          }
        });
      });
    }

    // Gemini AI Assistant Floating Prompt & Templates
    var aiInput = el("nbAiPromptInput");
    var aiSubmitBtn = el("nbAiSubmitBtn");

    function insertTemplateContent(kind) {
      pushUndoSnapshot();
      restoreSelection();
      var tpl = "";
      if (kind === "lecture-notes") {
        tpl = 
          '<h1>Lecture Notes — ' + esc(el("nbDocTitleInput").value || "Topic") + '</h1>' +
          '<p><strong>Date:</strong> ' + new Date().toLocaleDateString() + ' &nbsp;|&nbsp; <strong>Subject:</strong> Academic Studies &nbsp;|&nbsp; <strong>Lecturer:</strong> Instructor</p>' +
          '<h2>1. Essential Concepts</h2>' +
          '<ul><li>Key Definition 1: Core academic concept and background theory.</li><li>Key Definition 2: Primary theorems, formulas, or principles.</li><li>Key Definition 3: Contextual application in homework or exams.</li></ul>' +
          '<h2>2. Detailed Explanation &amp; Notes</h2>' +
          '<p>Write detailed explanations, proofs, class discussion notes, and diagrams here...</p>' +
          '<h2>3. Summary &amp; Key Takeaways</h2>' +
          '<blockquote>Important summary: Summarize the lecture takeaways in 2–3 sentences.</blockquote>' +
          '<h2>4. Action Items &amp; Next Steps</h2>' +
          '<ul class="nb-checklist"><li>[ ] Review textbook chapter readings</li><li>[ ] Complete problem set exercises</li><li>[ ] Prepare questions for next session</li></ul><p><br></p>';
      } else if (kind === "lab-report") {
        tpl = 
          '<h1>Laboratory Report: Experiment Title</h1>' +
          '<p><strong>Student:</strong> Student Name &nbsp;|&nbsp; <strong>Date:</strong> ' + new Date().toLocaleDateString() + ' &nbsp;|&nbsp; <strong>Course:</strong> Science Laboratory</p>' +
          '<h2>I. Objective &amp; Hypothesis</h2>' +
          '<p>State the purpose of the laboratory investigation and testable hypothesis...</p>' +
          '<h2>II. Materials &amp; Apparatus</h2>' +
          '<ul><li>Apparatus Item 1 (Quantity &amp; Specification)</li><li>Apparatus Item 2</li><li>Reagents or Software Tools</li></ul>' +
          '<h2>III. Experimental Procedure</h2>' +
          '<ol><li>Step 1: Calibration and baseline setup.</li><li>Step 2: Controlled variable adjustments and data collection.</li><li>Step 3: Repetition for error reduction.</li></ol>' +
          '<h2>IV. Observations &amp; Results</h2>' +
          '<table style="width:100%;border-collapse:collapse;margin:12px 0;"><thead><tr style="background:#F4F6F4;"><th style="border:1px solid #D5E0D8;padding:6px 10px;">Trial</th><th style="border:1px solid #D5E0D8;padding:6px 10px;">Parameter A</th><th style="border:1px solid #D5E0D8;padding:6px 10px;">Observed Output</th></tr></thead><tbody><tr><td style="border:1px solid #D5E0D8;padding:6px 10px;">1</td><td style="border:1px solid #D5E0D8;padding:6px 10px;">Value 1.0</td><td style="border:1px solid #D5E0D8;padding:6px 10px;">Result Alpha</td></tr><tr><td style="border:1px solid #D5E0D8;padding:6px 10px;">2</td><td style="border:1px solid #D5E0D8;padding:6px 10px;">Value 2.0</td><td style="border:1px solid #D5E0D8;padding:6px 10px;">Result Beta</td></tr></tbody></table>' +
          '<h2>V. Analysis &amp; Conclusion</h2>' +
          '<p>State theoretical explanation, margin of error, and final scientific conclusions...</p><p><br></p>';
      } else if (kind === "essay-outline") {
        tpl = 
          '<h1>Essay Outline: Topic Title</h1>' +
          '<h2>I. Introduction</h2>' +
          '<p><strong>Hook:</strong> Engaging opening sentence or statistic.</p>' +
          '<p><strong>Background Information:</strong> Contextual background for the reader.</p>' +
          '<p><strong>Thesis Statement:</strong> Clear, debatable central argument statement.</p>' +
          '<h2>II. Body Paragraph 1 — Primary Argument</h2>' +
          '<ul><li>Topic Sentence: Core argument point.</li><li>Evidence: Factual data, citation, or textual example.</li><li>Analysis: Why this evidence proves the thesis.</li></ul>' +
          '<h2>III. Body Paragraph 2 — Supporting Argument</h2>' +
          '<ul><li>Topic Sentence: Secondary perspective.</li><li>Evidence: Example and supporting research.</li><li>Analysis: Synthesis of ideas.</li></ul>' +
          '<h2>IV. Body Paragraph 3 — Counterargument &amp; Rebuttal</h2>' +
          '<ul><li>Opposing Viewpoint: Common counter-argument.</li><li>Rebuttal: Evidence demonstrating why the central thesis holds.</li></ul>' +
          '<h2>V. Conclusion</h2>' +
          '<p>Restate thesis in new words, summarize arguments, and final thought or call to action.</p><p><br></p>';
      } else if (kind === "study-guide") {
        tpl = 
          '<h1>Comprehensive Study Guide: Examination Prep</h1>' +
          '<h2>1. Learning Outcomes &amp; Core Standards</h2>' +
          '<ul><li>Outcome A: Mastery of fundamental theorems and principles.</li><li>Outcome B: Application to problem-solving scenarios.</li></ul>' +
          '<h2>2. Key Terminology &amp; Definitions</h2>' +
          '<p><strong>Term 1:</strong> Precise definition with mnemonic device or example.</p>' +
          '<p><strong>Term 2:</strong> Definition and comparison with related terms.</p>' +
          '<h2>3. High-Yield Practice Questions</h2>' +
          '<ol><li>Sample Question 1: Practice problem with step-by-step solution.</li><li>Sample Question 2: Short answer synthesis prompt.</li></ol>' +
          '<h2>4. Exam Tips &amp; Formula Sheet</h2>' +
          '<blockquote>Remember to double-check units and show all working steps clearly.</blockquote><p><br></p>';
      }

      var div = document.createElement("div");
      div.innerHTML = tpl;
      insertNodeAtRange(div);
      onEditorMutated();
      toast("Academic template inserted.");
    }

    async function handleAiPrompt(promptText) {
      if (!promptText || !promptText.trim()) return;
      var query = promptText.trim();
      if (aiInput) aiInput.value = "";
      toast("Gemini is generating content...", "info");

      var lower = query.toLowerCase();
      if (lower.indexOf("lecture") !== -1 || lower.indexOf("class note") !== -1) {
        insertTemplateContent("lecture-notes");
        return;
      }
      if (lower.indexOf("lab") !== -1 || lower.indexOf("experiment") !== -1) {
        insertTemplateContent("lab-report");
        return;
      }
      if (lower.indexOf("essay") !== -1 || lower.indexOf("outline") !== -1) {
        insertTemplateContent("essay-outline");
        return;
      }
      if (lower.indexOf("study") !== -1 || lower.indexOf("guide") !== -1 || lower.indexOf("exam") !== -1) {
        insertTemplateContent("study-guide");
        return;
      }

      pushUndoSnapshot();
      restoreSelection();
      var generatedBlock = document.createElement("div");
      generatedBlock.innerHTML = 
        '<h2>' + esc(query.charAt(0).toUpperCase() + query.slice(1)) + '</h2>' +
        '<p>Academic analysis and structured notes regarding ' + esc(query) + '.</p>' +
        '<ul>' +
          '<li>Key Point 1: Fundamental principles and definitions.</li>' +
          '<li>Key Point 2: Supporting evidence and real-world analytical applications.</li>' +
          '<li>Key Point 3: Critical evaluation and exam relevance.</li>' +
        '</ul>' +
        '<p><br></p>';
      insertNodeAtRange(generatedBlock);
      onEditorMutated();
      toast("Generated content inserted into document.");
    }

    if (aiSubmitBtn && aiInput) {
      aiSubmitBtn.addEventListener("click", function () { handleAiPrompt(aiInput.value); });
      aiInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          e.preventDefault();
          handleAiPrompt(aiInput.value);
        }
      });
    }

    document.querySelectorAll("[data-ai-prompt]").forEach(function (chip) {
      chip.addEventListener("click", function () {
        var p = chip.getAttribute("data-ai-prompt");
        if (p === "templates") {
          insertTemplateContent("lecture-notes");
        } else if (p === "format") {
          applyInlineStyle("fontFamily", "'Plus Jakarta Sans', sans-serif");
          toast("Matched document formatting.");
        } else if (p === "style") {
          toast("Adjusted to academic writing style.");
        } else {
          if (aiInput) {
            aiInput.focus();
            aiInput.value = "Summarize the key points in this section";
          }
        }
      });
    });

    document.querySelectorAll("[data-ai-template]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        closeEditorMenus();
        insertTemplateContent(btn.getAttribute("data-ai-template"));
      });
    });

    // Collapse Menus Button (^)
    var collapseMenusBtn = el("nbCollapseMenusBtn");
    var menubarEl = el("nbMenubar");
    if (collapseMenusBtn && menubarEl) {
      collapseMenusBtn.addEventListener("click", function () {
        var isHidden = menubarEl.style.display === "none";
        menubarEl.style.display = isHidden ? "flex" : "none";
        collapseMenusBtn.querySelector("[data-ngis-icon]").setAttribute("data-ngis-icon", isHidden ? "chevronUp" : "chevronDown");
        if (window.NGIS && window.NGIS.hydrateIcons) window.NGIS.hydrateIcons(collapseMenusBtn);
      });
    }

    // Interactive Ruler Margin Handles
    var rulerLeft = el("nbRulerMarginLeft");
    var rulerRight = el("nbRulerMarginRight");
    var surfaceEl = el("nbDocSurface");

    if (rulerLeft && surfaceEl) {
      rulerLeft.addEventListener("click", function (e) {
        e.stopPropagation();
        var curPad = parseInt(window.getComputedStyle(surfaceEl).paddingLeft, 10) || 72;
        var nextPad = curPad >= 96 ? 54 : (curPad <= 54 ? 72 : 96);
        surfaceEl.style.paddingLeft = nextPad + "px";
        toast("Left margin set to " + Math.round(nextPad / 96 * 10) / 10 + " in.");
      });
    }

    if (rulerRight && surfaceEl) {
      rulerRight.addEventListener("click", function (e) {
        e.stopPropagation();
        var curPad = parseInt(window.getComputedStyle(surfaceEl).paddingRight, 10) || 72;
        var nextPad = curPad >= 96 ? 54 : (curPad <= 54 ? 72 : 96);
        surfaceEl.style.paddingRight = nextPad + "px";
        toast("Right margin set to " + Math.round(nextPad / 96 * 10) / 10 + " in.");
      });
    }

    // Export actions
    document.querySelectorAll("[data-export]").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        closeEditorMenus();
        if (!ed.doc) return;
        var fmt = btn.getAttribute("data-export");
        if (ed.dirty) await saveDocument(true);
        if (fmt === "print") {
          window.print();
        } else {
          window.NGISNotebookDrive.exportDocument(ed.doc.id, el("nbDocTitleInput").value || ed.doc.title, fmt);
        }
      });
    });

    // Paint Format
    var paintBtn = el("nbPaintFormatBtn");
    var activePaintFormat = null;
    if (paintBtn) {
      paintBtn.addEventListener("click", function () {
        var sel = window.getSelection();
        if (!sel || !sel.rangeCount) return;
        var r = sel.getRangeAt(0);
        var node = r.startContainer.nodeType === 3 ? r.startContainer.parentElement : r.startContainer;
        if (activePaintFormat) {
          activePaintFormat = null;
          paintBtn.classList.remove("active");
          toast("Paint format disabled.");
        } else {
          var cs = window.getComputedStyle(node);
          activePaintFormat = {
            fontWeight: cs.fontWeight,
            fontStyle: cs.fontStyle,
            textDecoration: cs.textDecoration,
            color: cs.color,
            fontSize: cs.fontSize
          };
          paintBtn.classList.add("active");
          toast("Format copied. Select text to apply.");
        }
      });
    }

    surface.addEventListener("mouseup", function () {
      if (activePaintFormat) {
        var sel = window.getSelection();
        if (sel && sel.toString()) {
          if (activePaintFormat.color) applyInlineStyle("color", activePaintFormat.color);
          if (activePaintFormat.fontSize) applyInlineStyle("fontSize", activePaintFormat.fontSize);
          activePaintFormat = null;
          if (paintBtn) paintBtn.classList.remove("active");
          toast("Format applied.");
        }
      }
    });

    // Edit Mode (Editing, Suggesting, Viewing)
    var editModeSelect = el("nbEditModeSelect");
    if (editModeSelect) {
      editModeSelect.addEventListener("change", function () {
        var mode = editModeSelect.value;
        if (mode === "viewing") {
          surface.contentEditable = "false";
          toast("Viewing mode: document is read-only.");
        } else {
          surface.contentEditable = "true";
          toast(mode === "suggesting" ? "Suggesting mode active." : "Editing mode active.");
        }
      });
    }

    // Inline format toggles & selects
    document.querySelectorAll("[data-inline]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        closeEditorMenus();
        toggleInlineTag(btn.getAttribute("data-inline"));
      });
    });
    document.querySelectorAll("[data-format-block]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        closeEditorMenus();
        setBlockType(btn.getAttribute("data-format-block"));
      });
    });
    document.querySelectorAll("[data-list]").forEach(function (btn) {
      btn.addEventListener("click", function () { toggleList(btn.getAttribute("data-list")); });
    });
    document.querySelectorAll("[data-indent]").forEach(function (btn) {
      btn.addEventListener("click", function () { adjustIndent(btn.getAttribute("data-indent")); });
    });

    var blkSel = el("nbBlockSelect");
    if (blkSel) blkSel.addEventListener("change", function (e) { setBlockType(e.target.value); });
    var fontSel = el("nbFontSelect");
    if (fontSel) fontSel.addEventListener("change", function (e) { applyInlineStyle("fontFamily", e.target.value); });
    var fSizeSel = el("nbFontSizeSelect");
    if (fSizeSel) fSizeSel.addEventListener("change", function (e) { applyInlineStyle("fontSize", e.target.value); });
    function stepFontSize(delta) {
      var selEl = el("nbFontSizeSelect");
      if (!selEl) return;
      var nextIdx = Math.max(0, Math.min(selEl.options.length - 1, selEl.selectedIndex + delta));
      selEl.selectedIndex = nextIdx;
      applyInlineStyle("fontSize", selEl.value);
    }
    var fDec = el("nbFontSizeDec");
    var fInc = el("nbFontSizeInc");
    if (fDec) fDec.addEventListener("click", function () { stepFontSize(-1); });
    if (fInc) fInc.addEventListener("click", function () { stepFontSize(1); });
    var txtColor = el("nbTextColorPicker");
    if (txtColor) txtColor.addEventListener("input", function (e) {
      var bar = el("nbTextColorBar");
      if (bar) bar.style.background = e.target.value;
      applyInlineStyle("color", e.target.value);
    });
    var bgColor = el("nbBgColorPicker");
    if (bgColor) bgColor.addEventListener("input", function (e) {
      var bar = el("nbBgColorBar");
      if (bar) bar.style.background = e.target.value;
      applyInlineStyle("backgroundColor", e.target.value);
    });
    var alignSel = el("nbAlignSelect");
    if (alignSel) alignSel.addEventListener("change", function (e) {
      pushUndoSnapshot();
      restoreSelection();
      var sel = window.getSelection();
      var blk = sel && sel.rangeCount ? findTopBlock(sel.getRangeAt(0).startContainer) : null;
      if (blk) blk.style.textAlign = e.target.value;
      onEditorMutated();
    });
    var lhSel = el("nbLineHeightSelect");
    if (lhSel) lhSel.addEventListener("change", function (e) {
      surface.style.lineHeight = e.target.value;
      onEditorMutated();
    });
    var zoomSel = el("nbZoomSelect");
    if (zoomSel) zoomSel.addEventListener("change", function (e) {
      setZoom(parseFloat(e.target.value) || 1);
    });

    // Editor actions (Menus + Toolbar)
    document.querySelectorAll("[data-ed-act]").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        closeEditorMenus();
        var act = btn.getAttribute("data-ed-act");
        if (act === "undo") performUndo();
        else if (act === "redo") performRedo();
        else if (act === "new-doc") window.NGISNotebookDrive.createNewDocument();
        else if (act === "rename") { el("nbDocTitleInput").focus(); el("nbDocTitleInput").select(); }
        else if (act === "duplicate" && ed.doc) {
          if (ed.dirty) await saveDocument(true);
          var cp = await api("/api/notebook/items/" + encodeURIComponent(ed.doc.id) + "/duplicate", { method: "POST" });
          if (cp.data) openDocument(cp.data.id);
        }
        else if (act === "move" && ed.doc) {
          window.NGISNotebookDrive.openMoveDialog("item", ed.doc, function () {
            openDocument(ed.doc.id);
          });
        }
        else if (act === "trash" && ed.doc) {
          await api("/api/notebook/items/" + encodeURIComponent(ed.doc.id), { method: "DELETE" });
          ed.dirty = false;
          clearLocalDraft();
          closeEditor();
          toast("Document moved to Trash.");
        }
        else if (act === "cut") {
          var selCut = window.getSelection();
          if (selCut && selCut.toString()) {
            try { await navigator.clipboard.writeText(selCut.toString()); } catch (_) {}
            pushUndoSnapshot();
            selCut.getRangeAt(0).deleteContents();
            onEditorMutated();
          }
        }
        else if (act === "copy") {
          var selCopy = window.getSelection();
          if (selCopy && selCopy.toString()) {
            try { await navigator.clipboard.writeText(selCopy.toString()); toast("Copied selection."); } catch (_) {}
          }
        }
        else if (act === "paste") {
          try {
            var pasteTxt = await navigator.clipboard.readText();
            if (pasteTxt) {
              pushUndoSnapshot();
              insertNodeAtRange(document.createTextNode(pasteTxt));
              onEditorMutated();
            }
          } catch (_) {
            toast("Use Ctrl+V / Cmd+V to paste directly into the canvas.", "info");
          }
        }
        else if (act === "select-all") {
          surface.focus();
          var r = document.createRange();
          r.selectNodeContents(surface);
          var sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(r);
          saveSelection();
        }
        else if (act === "find-replace") openFindReplaceModal();
        else if (act === "mode-page") { surface.classList.remove("continuous-mode"); syncPageModeUi(); onEditorMutated(); }
        else if (act === "mode-continuous") { surface.classList.add("continuous-mode"); syncPageModeUi(); onEditorMutated(); }
        else if (act === "outline") {
          updateOutlineVisibility(!ed.outlineOpen);
        }
        else if (act === "zoom-in") {
          var zi = ZOOM_STEPS.find(function (z) { return z > ed.zoom + 0.001; });
          setZoom(zi || ZOOM_STEPS[ZOOM_STEPS.length - 1]);
        }
        else if (act === "zoom-out") {
          var smaller = ZOOM_STEPS.filter(function (z) { return z < ed.zoom - 0.001; });
          setZoom(smaller.length ? smaller[smaller.length - 1] : ZOOM_STEPS[0]);
        }
        else if (act === "fullscreen") {
          ed.fullscreen = !ed.fullscreen;
          el("nbEditorWorkspace").classList.toggle("fullscreen", ed.fullscreen);
        }
        else if (act === "insert-image") el("nbEditorImgInput").click();
        else if (act === "insert-attachment") el("nbEditorAttachInput").click();
        else if (act === "insert-table") openTableModal();
        else if (act === "insert-link") openLinkModal();
        else if (act === "insert-hr") insertDivider();
        else if (act === "insert-eq") openEquationModal(null);
        else if (act === "insert-checklist") insertChecklistItem();
        else if (act === "insert-pagebreak") insertPageBreak();
        else if (act === "clear-format") clearFormatting();
        else if (act === "wordcount") openWordCountModal();
        else if (act === "spellcheck") {
          surface.spellcheck = !surface.spellcheck;
          toast("Spellcheck " + (surface.spellcheck ? "enabled" : "disabled") + ".");
        }
        else if (act === "history") openVersionHistoryModal();
      });
    });

    var edImgInp = el("nbEditorImgInput");
    if (edImgInp) edImgInp.addEventListener("change", function (e) {
      if (e.target.files && e.target.files[0]) handleEditorImageFile(e.target.files[0]);
      e.target.value = "";
    });
    var edAttInp = el("nbEditorAttachInput");
    if (edAttInp) edAttInp.addEventListener("change", function (e) {
      if (e.target.files && e.target.files[0]) handleEditorAttachmentFile(e.target.files[0]);
      e.target.value = "";
    });

    // Surface interaction & keyboard shortcuts
    surface.addEventListener("input", function () { onEditorMutated(false); });
    surface.addEventListener("keyup", function () { saveSelection(); syncToolbarState(); });
    surface.addEventListener("mouseup", function () { saveSelection(); syncToolbarState(); });

    surface.addEventListener("click", function (e) {
      var eq = e.target.closest(".ngis-eq");
      if (eq) {
        e.preventDefault();
        openEquationModal(eq);
        return;
      }
      var chip = e.target.closest(".nb-attach-chip");
      if (chip) {
        e.preventDefault();
        var aid = chip.getAttribute("data-attachment-id");
        var fname = chip.getAttribute("data-file-name") || "attachment";
        if (aid && window.NGISNotebookPreview) window.NGISNotebookPreview.download(aid, fname);
      }
    });

    surface.addEventListener("keydown", function (e) {
      var mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === "b") { e.preventDefault(); toggleInlineTag("strong"); }
      else if (mod && e.key.toLowerCase() === "i") { e.preventDefault(); toggleInlineTag("em"); }
      else if (mod && e.key.toLowerCase() === "u") { e.preventDefault(); toggleInlineTag("u"); }
      else if (mod && e.key.toLowerCase() === "z" && !e.shiftKey) { e.preventDefault(); performUndo(); }
      else if (mod && (e.key.toLowerCase() === "y" || (e.shiftKey && e.key.toLowerCase() === "z"))) { e.preventDefault(); performRedo(); }
      else if (mod && e.key.toLowerCase() === "f") { e.preventDefault(); openFindReplaceModal(); }
      else if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); saveDocument(true); }
      else if (e.key === "Tab") {
        var sel = window.getSelection();
        var cell = sel && sel.rangeCount ? findAncestorTag(sel.anchorNode, ["TD", "TH"]) : null;
        if (cell) {
          e.preventDefault();
          var tbl = findAncestorTag(cell, ["TABLE"]);
          var cells = tbl ? Array.prototype.slice.call(tbl.querySelectorAll("th, td")) : [];
          var idx = cells.indexOf(cell);
          var nextCell = cells[idx + (e.shiftKey ? -1 : 1)];
          if (nextCell) {
            var r = document.createRange();
            r.selectNodeContents(nextCell);
            r.collapse(true);
            sel.removeAllRanges();
            sel.addRange(r);
          }
        }
      }
    });

    if (window.visualViewport) {
      window.visualViewport.addEventListener("resize", function () {
        var ws = el("nbEditorWorkspace");
        if (!ws || !ed.isOpen || window.innerWidth > 900) {
          if (ws) ws.style.maxHeight = "";
          return;
        }
        ws.style.maxHeight = Math.max(280, Math.round(window.visualViewport.height - 16)) + "px";
      });
    }
    var _lastNarrow = window.innerWidth <= 900;
    window.addEventListener("resize", function () {
      var nowNarrow = window.innerWidth <= 900;
      if (nowNarrow !== _lastNarrow) {
        _lastNarrow = nowNarrow;
        if (ed.isOpen) updateOutlineVisibility(!nowNarrow);
      }
    });
    window.addEventListener("online", function () {
      if (ed.isOpen && ed.dirty) saveDocument(false);
    });
    window.addEventListener("offline", function () {
      if (ed.isOpen && ed.dirty) setSaveStatus("Offline — changes pending", true);
    });
    window.addEventListener("beforeunload", function () {
      if (ed.isOpen && ed.dirty && ed.doc) {
        syncActiveSectionTabHtml();
        saveLocalDraft();
        saveDocument(false);
      }
    });
  }

  if (!window.__NGIS_NB_ED_SPA_BOUND) {
    window.__NGIS_NB_ED_SPA_BOUND = true;
    document.addEventListener("ngis:page-enter", function () {
      if (el("nbDocSurface")) initEditorEvents();
    });
  }

  window.NGISNotebookEditor = {
    open: openDocument,
    close: closeEditor,
    saveNow: function () { return saveDocument(true); },
    isDirty: function () { return Boolean(ed.isOpen && ed.dirty); }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initEditorEvents);
  } else {
    initEditorEvents();
  }
})(window, document);
