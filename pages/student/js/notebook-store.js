/**
 * NGIS Student Notebook — Frontend-Only Local Persistence Store (v2.0)
 * Provides zero-backend demonstration data + full CRUD persistence using:
 *   - localStorage (ngis_student_notebook_v2) for folders, documents, revisions & preferences
 *   - IndexedDB (ngis_student_notebook_blobs_v1) for locally uploaded binary/text files
 * Preserves existing user-created documents and exposes a unified api(url, opts) adapter
 * consumed by notebook-drive.js, notebook-editor.js, and notebook-preview.js.
 */
(function (window, document) {
  "use strict";

  var STORAGE_KEY = "ngis_student_notebook_v2";
  var IDB_NAME = "ngis_student_notebook_blobs_v1";
  var IDB_STORE = "blobs";
  var QUOTA_BYTES = 100 * 1024 * 1024; // 100 MB local demo workspace quota

  var _idbPromise = null;

  function openIdb() {
    if (_idbPromise) return _idbPromise;
    _idbPromise = new Promise(function (resolve) {
      if (!window.indexedDB) { resolve(null); return; }
      try {
        var req = window.indexedDB.open(IDB_NAME, 1);
        req.onupgradeneeded = function () {
          var db = req.result;
          if (!db.objectStoreNames.contains(IDB_STORE)) {
            db.createObjectStore(IDB_STORE);
          }
        };
        req.onsuccess = function () { resolve(req.result); };
        req.onerror = function () { resolve(null); };
      } catch (_) {
        resolve(null);
      }
    });
    return _idbPromise;
  }

  async function saveBlob(id, blob) {
    var db = await openIdb();
    if (!db) return false;
    return new Promise(function (resolve) {
      try {
        var tx = db.transaction(IDB_STORE, "readwrite");
        tx.objectStore(IDB_STORE).put(blob, id);
        tx.oncomplete = function () { resolve(true); };
        tx.onerror = function () { resolve(false); };
      } catch (_) {
        resolve(false);
      }
    });
  }

  async function loadBlob(id) {
    var db = await openIdb();
    if (!db) return null;
    return new Promise(function (resolve) {
      try {
        var tx = db.transaction(IDB_STORE, "readonly");
        var req = tx.objectStore(IDB_STORE).get(id);
        req.onsuccess = function () { resolve(req.result || null); };
        req.onerror = function () { resolve(null); };
      } catch (_) {
        resolve(null);
      }
    });
  }

  async function deleteBlob(id) {
    var db = await openIdb();
    if (!db) return;
    return new Promise(function (resolve) {
      try {
        var tx = db.transaction(IDB_STORE, "readwrite");
        tx.objectStore(IDB_STORE).delete(id);
        tx.oncomplete = function () { resolve(); };
        tx.onerror = function () { resolve(); };
      } catch (_) {
        resolve();
      }
    });
  }

  function uid(prefix) {
    return (prefix || "nb") + "-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 7);
  }

  function hoursAgo(h) {
    return new Date(Date.now() - h * 3600 * 1000).toISOString();
  }

  function daysAgo(d) {
    return new Date(Date.now() - d * 86400 * 1000).toISOString();
  }

  function stripHtml(html) {
    var spaced = String(html || "").replace(/<\/(h[1-6]|p|li|div|tr|td|th|blockquote|pre)>/gi, " ");
    var tmp = document.createElement("div");
    tmp.innerHTML = spaced;
    return (tmp.textContent || tmp.innerText || "").replace(/\s+/g, " ").trim();
  }

  function byteLen(str) {
    try {
      return new Blob([String(str || "")]).size;
    } catch (_) {
      return String(str || "").length;
    }
  }

  function makeMinimalPdfBlob(title, lines) {
    function pdfEsc(s) {
      return String(s || "").replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
    }
    var streamLines = ["BT", "/F1 16 Tf", "54 740 Td", "(" + pdfEsc(title) + ") Tj", "/F1 11 Tf", "0 -26 Td"];
    (lines || []).forEach(function (ln, idx) {
      if (idx > 0) streamLines.push("0 -18 Td");
      streamLines.push("(" + pdfEsc(ln) + ") Tj");
    });
    streamLines.push("ET");
    var stream = streamLines.join("\n");
    var objs = [
      "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
      "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
      "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
      "4 0 obj << /Length " + stream.length + " >> stream\n" + stream + "\nendstream endobj\n",
      "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
    ];
    var pdf = "%PDF-1.4\n";
    var offsets = [0];
    objs.forEach(function (o) {
      offsets.push(pdf.length);
      pdf += o;
    });
    var xrefPos = pdf.length;
    pdf += "xref\n0 " + (objs.length + 1) + "\n0000000000 65535 f \n";
    for (var i = 1; i < offsets.length; i++) {
      pdf += String(offsets[i]).padStart(10, "0") + " 00000 n \n";
    }
    pdf += "trailer << /Size " + (objs.length + 1) + " /Root 1 0 R >>\nstartxref\n" + xrefPos + "\n%%EOF";
    return new Blob([pdf], { type: "application/pdf" });
  }

  /* ── Authentic Grade 10A Seeded Academic Workspace ──────────────────── */
  function createSeedState() {
    var subjects = [
      { id: "nb-bio", name: "Biology", subject_key: "biology", department: "Science & STEM", icon_key: "microscope" },
      { id: "nb-math", name: "Mathematics", subject_key: "mathematics", department: "Mathematics", icon_key: "calculator" },
      { id: "nb-eng", name: "English Literature", subject_key: "english-literature", department: "English Department", icon_key: "open-book" },
      { id: "nb-chem", name: "Chemistry", subject_key: "chemistry", department: "Science & STEM", icon_key: "physics" },
      { id: "nb-khm", name: "Khmer Literature", subject_key: "khmer-literature", department: "Khmer Studies Department", icon_key: "books" },
      { id: "nb-chi", name: "Chinese Language", subject_key: "chinese-language", department: "Chinese Language", icon_key: "graduation-cap" },
      { id: "nb-phy", name: "Physics", subject_key: "physics", department: "Science & STEM", icon_key: "compass" },
      { id: "nb-his", name: "World History", subject_key: "world-history", department: "Social Studies", icon_key: "notepad" }
    ];

    var folders = subjects.map(function (s, idx) {
      return {
        id: s.id,
        name: s.name,
        parent_id: null,
        kind: "subject_notebook",
        subject_key: s.subject_key,
        department: s.department,
        icon_key: s.icon_key,
        is_starred: idx < 2,
        is_trashed: false,
        created_at: daysAgo(30 - idx),
        updated_at: hoursAgo(idx * 5 + 2)
      };
    });

    // Nested academic folder inside Biology for real folder navigation testing
    folders.push({
      id: "fld-bio-labs",
      name: "Lab Reports & Diagrams",
      parent_id: "nb-bio",
      kind: "folder",
      subject_key: "biology",
      department: "Science & STEM",
      icon_key: "documents",
      is_starred: false,
      is_trashed: false,
      created_at: daysAgo(12),
      updated_at: hoursAgo(6)
    });

    folders.push({
      id: "fld-math-rev",
      name: "Exam Revision Sets",
      parent_id: "nb-math",
      kind: "folder",
      subject_key: "mathematics",
      department: "Mathematics",
      icon_key: "documents",
      is_starred: false,
      is_trashed: false,
      created_at: daysAgo(10),
      updated_at: hoursAgo(14)
    });

    var docs = [
      {
        id: "doc-bio-cells",
        title: "Biology — Cell Structure Notes",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-bio",
        subject_key: "biology",
        is_starred: true,
        is_trashed: false,
        page_mode: "page",
        revision: 3,
        created_at: daysAgo(6),
        updated_at: hoursAgo(2),
        content_html:
          "<h1>Eukaryotic Cell Structure &amp; Organelles</h1>" +
          "<p>Comparison of plant and animal cells prepared for Grade 10A Term 2 unit review.</p>" +
          "<h2>Key Organelles</h2>" +
          "<ul>" +
            "<li><strong>Nucleus</strong>: Stores genetic material (DNA) and coordinates transcription.</li>" +
            "<li><strong>Mitochondria</strong>: Site of aerobic respiration and ATP synthesis.</li>" +
            "<li><strong>Ribosomes</strong>: Translate mRNA transcripts into polypeptide chains.</li>" +
            "<li><strong>Chloroplasts</strong>: Conduct photosynthesis in plant cells using chlorophyll.</li>" +
          "</ul>" +
          "<h2>Microscopy Checklist</h2>" +
          "<div class=\"nb-checklist-row\"><input type=\"checkbox\" class=\"ngis-check-box\" checked><span>Label onion epidermis diagram</span></div>" +
          "<div class=\"nb-checklist-row\"><input type=\"checkbox\" class=\"ngis-check-box\"><span>Calculate magnification (I = A × M)</span></div>"
      },
      {
        id: "doc-math-integration",
        title: "Mathematics — Integration Revision",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-math",
        subject_key: "mathematics",
        is_starred: true,
        is_trashed: false,
        page_mode: "page",
        revision: 4,
        created_at: daysAgo(5),
        updated_at: hoursAgo(4),
        content_html:
          "<h1>Definite &amp; Indefinite Integration Review</h1>" +
          "<p>Core antiderivative rules and area-under-curve worked examples for upcoming quiz.</p>" +
          "<h2>Power Rule &amp; Substitution</h2>" +
          "<p>For any n &ne; -1, the integral of x<sup>n</sup> dx equals x<sup>n+1</sup> / (n + 1) + C.</p>" +
          "<ul>" +
            "<li>Check u-substitution when the derivative of the inner function appears as a factor.</li>" +
            "<li>Update definite limits immediately after substituting u = g(x).</li>" +
          "</ul>"
      },
      {
        id: "doc-eng-essay",
        title: "English Literature — Essay Outline",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-eng",
        subject_key: "english-literature",
        is_starred: false,
        is_trashed: false,
        page_mode: "page",
        revision: 2,
        created_at: daysAgo(4),
        updated_at: hoursAgo(9),
        content_html:
          "<h1>Comparative Essay Outline: Ambition &amp; Consequence</h1>" +
          "<h2>Thesis Statement</h2>" +
          "<p>Unchecked ambition reshapes moral judgment, transforming internal loyalty into public conflict across Acts II and III.</p>" +
          "<h2>Body Paragraphs</h2>" +
          "<ol>" +
            "<li>Opening symbolism and foreshadowing in Act I.</li>" +
            "<li>Turning point dialogue and shifting tone.</li>" +
            "<li>Resolution and textual evidence synthesis.</li>" +
          "</ol>"
      },
      {
        id: "doc-chem-lab",
        title: "Chemistry — Laboratory Report",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-chem",
        subject_key: "chemistry",
        is_starred: true,
        is_trashed: false,
        page_mode: "page",
        revision: 2,
        created_at: daysAgo(3),
        updated_at: hoursAgo(15),
        content_html:
          "<h1>Acid–Base Titration Laboratory Report</h1>" +
          "<p>Objective: Determine the molar concentration of unknown HCl using standardized 0.10 M NaOH and phenolphthalein indicator.</p>" +
          "<h2>Trial Measurements</h2>" +
          "<table><thead><tr><th>Trial</th><th>Initial (mL)</th><th>Final (mL)</th><th>Titre (mL)</th></tr></thead>" +
          "<tbody><tr><td>Trial 1</td><td>0.20</td><td>24.65</td><td>24.45</td></tr><tr><td>Trial 2</td><td>0.10</td><td>24.50</td><td>24.40</td></tr></tbody></table>"
      },
      {
        id: "doc-khm-tumteav",
        title: "Khmer Literature — Tum Teav Analysis",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-khm",
        subject_key: "khmer-literature",
        is_starred: false,
        is_trashed: false,
        page_mode: "page",
        revision: 2,
        created_at: daysAgo(7),
        updated_at: daysAgo(1),
        content_html:
          "<h1>Tum Teav — Thematic &amp; Literary Analysis</h1>" +
          "<p>Key classical poetic motifs, social duty vs. personal devotion, and historical context in 16th-century Lovek.</p>" +
          "<h2>Literary Devices</h2>" +
          "<ul><li>Nature imagery mirroring emotional transitions.</li><li>Classical stanza rhythm and moral commentary.</li></ul>"
      },
      {
        id: "doc-chi-vocab",
        title: "Chinese Language — Unit 4 Vocabulary Sheet",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-chi",
        subject_key: "chinese-language",
        is_starred: false,
        is_trashed: false,
        page_mode: "page",
        revision: 1,
        created_at: daysAgo(8),
        updated_at: daysAgo(2),
        content_html:
          "<h1>Unit 4: Campus Life &amp; Study Habits</h1>" +
          "<p>Core vocabulary, tone pairs, and practice dialogue phrases for oral assessment.</p>" +
          "<ul><li>图书馆 (túshūguǎn) — Library</li><li>复习 (fùxí) — Review / Revise</li><li>作业 (zuòyè) — Homework</li></ul>"
      },
      {
        id: "doc-phy-newton",
        title: "Physics — Newton's Laws Summary",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-phy",
        subject_key: "physics",
        is_starred: false,
        is_trashed: false,
        page_mode: "page",
        revision: 1,
        created_at: daysAgo(9),
        updated_at: daysAgo(3),
        content_html:
          "<h1>Mechanics: Newton's Three Laws of Motion</h1>" +
          "<p>Free-body diagrams, equilibrium conditions, and net force equations (F = ma) on inclined planes.</p>"
      },
      {
        id: "doc-his-industrial",
        title: "World History — Industrial Revolution Timeline",
        item_type: "document",
        file_ext: "doc",
        folder_id: "nb-his",
        subject_key: "world-history",
        is_starred: false,
        is_trashed: false,
        page_mode: "page",
        revision: 1,
        created_at: daysAgo(11),
        updated_at: daysAgo(4),
        content_html:
          "<h1>Industrial Revolution Key Milestones (1760–1840)</h1>" +
          "<p>Steam power, mechanized textile production, urban migration, and global trade expansion.</p>"
      },
      {
        id: "file-bio-mitosis-txt",
        title: "Mitosis Lab Observations.txt",
        item_type: "file",
        file_ext: "txt",
        mime_type: "text/plain",
        folder_id: "fld-bio-labs",
        subject_key: "biology",
        is_starred: false,
        is_trashed: false,
        created_at: daysAgo(2),
        updated_at: hoursAgo(11),
        inline_text:
          "Grade 10A Biology — Onion Root Tip Mitosis Lab\n" +
          "=============================================\n" +
          "Prophase: Chromatin condenses into visible sister chromatids.\n" +
          "Metaphase: Chromosomes align cleanly along the equatorial plate.\n" +
          "Anaphase: Spindle fibers shorten and pull chromatids to opposite poles.\n" +
          "Telophase: Nuclear membranes reform around two daughter nuclei.\n"
      },
      {
        id: "file-chem-safety-pdf",
        title: "Chemistry Lab Safety Guide.pdf",
        item_type: "file",
        file_ext: "pdf",
        mime_type: "application/pdf",
        folder_id: "nb-chem",
        subject_key: "chemistry",
        is_starred: false,
        is_trashed: false,
        created_at: daysAgo(6),
        updated_at: daysAgo(2),
        seed_pdf_lines: [
          "NGIS Science Department — Grade 10A Laboratory Safety Reference",
          "1. Wear protective goggles and lab coats during all titration work.",
          "2. Label every beaker and flask clearly before pouring reagents.",
          "3. Dispose of neutralized aqueous waste in designated containers.",
          "4. Report any broken glassware immediately to the supervising teacher."
        ]
      },
      {
        id: "file-math-formulas-txt",
        title: "Calculus Formula Sheet.txt",
        item_type: "file",
        file_ext: "txt",
        mime_type: "text/plain",
        folder_id: "fld-math-rev",
        subject_key: "mathematics",
        is_starred: false,
        is_trashed: false,
        created_at: daysAgo(5),
        updated_at: daysAgo(1),
        inline_text:
          "Grade 10A Mathematics — Quick Formula Sheet\n" +
          "-------------------------------------------\n" +
          "d/dx [x^n] = n * x^(n-1)\n" +
          "d/dx [sin(x)] = cos(x)\n" +
          "d/dx [cos(x)] = -sin(x)\n" +
          "Integral [x^n dx] = x^(n+1)/(n+1) + C  (n != -1)\n" +
          "Quadratic Formula: x = (-b +/- sqrt(b^2 - 4ac)) / 2a\n"
      },
      {
        id: "file-eng-rubric-docx",
        title: "Literature Essay Rubric.docx",
        item_type: "file",
        file_ext: "docx",
        mime_type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        folder_id: "nb-eng",
        subject_key: "english-literature",
        is_starred: false,
        is_trashed: false,
        created_at: daysAgo(7),
        updated_at: daysAgo(3),
        size_bytes: 28450,
        inline_text: "NGIS English Literature Essay Rubric — Thesis (25%), Evidence (30%), Analysis (30%), Mechanics (15%)."
      }
    ];

    var items = docs.map(function (d) {
      var excerpt = d.item_type === "document" ? stripHtml(d.content_html).slice(0, 180) : (d.inline_text || "").slice(0, 140);
      var size = d.size_bytes || byteLen(d.content_html || d.inline_text || d.title) + (d.item_type === "file" ? 4200 : 1200);
      return Object.assign({
        excerpt: excerpt,
        size_bytes: size,
        tabs: d.item_type === "document" ? [{ id: "tab-1", title: "Notes", content_html: d.content_html }] : null,
        active_tab_id: "tab-1",
        revisions: d.item_type === "document" ? [{
          id: "rev-init-" + d.id,
          revision: d.revision || 1,
          title: d.title,
          created_at: d.updated_at,
          content_html: d.content_html
        }] : []
      }, d);
    });

    return {
      version: 2,
      student: {
        name: "Seila Meas",
        class_name: "Grade 10A",
        department: "Khmer Studies Department",
        subjects: subjects
      },
      preferences: {
        view_mode: "grid",
        sort_by: "updated_at",
        sort_dir: "desc",
        per_page: 12
      },
      folders: folders,
      items: items
    };
  }

  function loadState() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        var parsed = JSON.parse(raw);
        if (parsed && Array.isArray(parsed.folders) && Array.isArray(parsed.items)) {
          return parsed;
        }
      }
    } catch (_) {}
    var seeded = createSeedState();
    saveState(seeded);
    return seeded;
  }

  function saveState(st) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(st));
    } catch (_) {}
  }

  function folderMap(st) {
    var map = {};
    st.folders.forEach(function (f) { map[f.id] = f; });
    return map;
  }

  function countItemsInFolder(st, folderId) {
    var ids = {};
    ids[folderId] = true;
    var added = true;
    while (added) {
      added = false;
      st.folders.forEach(function (f) {
        if (!f.is_trashed && f.parent_id && ids[f.parent_id] && !ids[f.id]) {
          ids[f.id] = true;
          added = true;
        }
      });
    }
    var count = 0;
    st.items.forEach(function (it) {
      if (!it.is_trashed && it.folder_id && ids[it.folder_id]) count += 1;
    });
    return count;
  }

  function enrichFolder(st, f) {
    return Object.assign({}, f, {
      doc_count: countItemsInFolder(st, f.id)
    });
  }

  function enrichItem(st, it, fmap) {
    var folder = it.folder_id ? fmap[it.folder_id] : null;
    var subjectKey = it.subject_key || (folder && folder.subject_key) || "";
    var excerpt = it.item_type === "document"
      ? stripHtml(it.content_html).slice(0, 200)
      : (it.excerpt || "");
    return Object.assign({}, it, {
      folder_name: folder ? folder.name : "My Drive",
      subject_key: subjectKey,
      excerpt: excerpt
    });
  }

  function buildBreadcrumbs(st, folderId) {
    if (!folderId) return [];
    var fmap = folderMap(st);
    var trail = [];
    var cur = fmap[folderId];
    var guard = 0;
    while (cur && guard < 12) {
      trail.unshift({ id: cur.id, name: cur.name, kind: cur.kind });
      cur = cur.parent_id ? fmap[cur.parent_id] : null;
      guard += 1;
    }
    return trail;
  }

  function matchType(it, filterType) {
    if (!filterType) return true;
    if (filterType === "document") return it.item_type === "document";
    var ext = String(it.file_ext || "").toLowerCase();
    if (filterType === "pdf") return ext === "pdf";
    if (filterType === "image") return ["png", "jpg", "jpeg", "webp", "gif"].indexOf(ext) !== -1;
    if (filterType === "txt") return ext === "txt";
    if (filterType === "office") return ["docx", "pptx", "xlsx"].indexOf(ext) !== -1;
    return true;
  }

  function matchDate(it, dateRange) {
    if (!dateRange) return true;
    var t = new Date(it.updated_at || 0).getTime();
    var diff = Date.now() - t;
    if (dateRange === "today") return diff <= 86400 * 1000;
    if (dateRange === "7d") return diff <= 7 * 86400 * 1000;
    if (dateRange === "30d") return diff <= 30 * 86400 * 1000;
    return true;
  }

  function sortItems(list, sortBy, sortDir) {
    var mul = sortDir === "asc" ? 1 : -1;
    return list.slice().sort(function (a, b) {
      if (sortBy === "name") {
        return String(a.title || "").localeCompare(String(b.title || "")) * mul;
      }
      if (sortBy === "size") {
        return (Number(a.size_bytes || 0) - Number(b.size_bytes || 0)) * mul;
      }
      if (sortBy === "type") {
        return String(a.file_ext || a.item_type || "").localeCompare(String(b.file_ext || b.item_type || "")) * mul;
      }
      var ta = new Date(a.updated_at || 0).getTime();
      var tb = new Date(b.updated_at || 0).getTime();
      return (ta - tb) * mul;
    });
  }

  function getBootstrapData() {
    var st = loadState();
    var activeItems = st.items.filter(function (i) { return !i.is_trashed; });
    var activeFolders = st.folders.filter(function (f) { return !f.is_trashed; });
    var notebooks = activeFolders
      .filter(function (f) { return f.kind === "subject_notebook" || f.kind === "personal_notebook"; })
      .map(function (f) { return enrichFolder(st, f); });
    var starredCount = activeItems.filter(function (i) { return i.is_starred; }).length +
      activeFolders.filter(function (f) { return f.is_starred && f.kind === "folder"; }).length;
    var trashCount = st.items.filter(function (i) { return i.is_trashed; }).length +
      st.folders.filter(function (f) { return f.is_trashed; }).length;
    var usedBytes = st.items.reduce(function (acc, it) { return acc + Number(it.size_bytes || 0); }, 0);

    return {
      student: st.student,
      preferences: st.preferences,
      notebooks: notebooks,
      counts: {
        active: activeItems.length,
        notebooks: notebooks.length,
        starred: starredCount,
        trash: trashCount
      },
      storage: {
        used_bytes: usedBytes,
        quota_bytes: QUOTA_BYTES,
        percent: Math.min(100, (usedBytes / QUOTA_BYTES) * 100)
      }
    };
  }

  function getBrowseData(params) {
    var st = loadState();
    var fmap = folderMap(st);
    var view = params.get("view") || "home";
    var folderId = params.get("folder_id") || "";
    var q = (params.get("q") || "").trim().toLowerCase();
    var fType = params.get("type") || "";
    var fSubj = params.get("subject") || "";
    var fDate = params.get("date_range") || "";
    var sortBy = params.get("sort") || "updated_at";
    var sortDir = params.get("dir") || "desc";
    var pageNum = Math.max(1, Number(params.get("page") || 1) || 1);
    var rawPerPage = Number(params.get("per_page") || 0);
    var perPage = rawPerPage > 0 ? rawPerPage : 0;

    var folders = [];
    var items = [];

    if (view === "trash") {
      folders = st.folders.filter(function (f) { return f.is_trashed; });
      items = st.items.filter(function (i) { return i.is_trashed; });
    } else if (folderId) {
      folders = st.folders.filter(function (f) { return !f.is_trashed && f.parent_id === folderId; });
      items = st.items.filter(function (i) { return !i.is_trashed && i.folder_id === folderId; });
    } else if (view === "notebooks") {
      folders = st.folders.filter(function (f) {
        return !f.is_trashed && (f.kind === "subject_notebook" || f.kind === "personal_notebook");
      });
      items = q ? st.items.filter(function (i) { return !i.is_trashed; }) : [];
    } else if (view === "drive") {
      folders = st.folders.filter(function (f) { return !f.is_trashed && !f.parent_id; });
      items = st.items.filter(function (i) { return !i.is_trashed; });
    } else if (view === "starred") {
      folders = st.folders.filter(function (f) { return !f.is_trashed && f.is_starred && f.kind === "folder"; });
      items = st.items.filter(function (i) { return !i.is_trashed && i.is_starred; });
    } else {
      // home or recent
      folders = [];
      items = st.items.filter(function (i) { return !i.is_trashed; });
    }

    var enrichedItems = items.map(function (it) { return enrichItem(st, it, fmap); });
    var enrichedFolders = folders.map(function (f) { return enrichFolder(st, f); });

    if (q) {
      enrichedFolders = enrichedFolders.filter(function (f) {
        return (f.name || "").toLowerCase().indexOf(q) !== -1 ||
          (f.department || "").toLowerCase().indexOf(q) !== -1;
      });
      enrichedItems = enrichedItems.filter(function (it) {
        return (it.title || "").toLowerCase().indexOf(q) !== -1 ||
          (it.excerpt || "").toLowerCase().indexOf(q) !== -1 ||
          (it.folder_name || "").toLowerCase().indexOf(q) !== -1 ||
          (it.file_ext || "").toLowerCase().indexOf(q) !== -1;
      });
    }
    if (fType) {
      enrichedItems = enrichedItems.filter(function (it) { return matchType(it, fType); });
    }
    if (fSubj) {
      enrichedItems = enrichedItems.filter(function (it) { return it.subject_key === fSubj; });
      enrichedFolders = enrichedFolders.filter(function (f) { return f.subject_key === fSubj; });
    }
    if (fDate) {
      enrichedItems = enrichedItems.filter(function (it) { return matchDate(it, fDate); });
    }

    enrichedItems = sortItems(enrichedItems, sortBy, sortDir);

    var pagination = null;
    if (perPage > 0) {
      var total = enrichedItems.length;
      var pagesTotal = Math.max(1, Math.ceil(total / perPage));
      pageNum = Math.min(pageNum, pagesTotal);
      var start = (pageNum - 1) * perPage;
      pagination = {
        page: pageNum,
        per_page: perPage,
        total: total,
        pages_total: pagesTotal
      };
      enrichedItems = enrichedItems.slice(start, start + perPage);
    }

    var folderTree = st.folders
      .filter(function (f) { return !f.is_trashed; })
      .map(function (f) { return { id: f.id, name: f.name, parent_id: f.parent_id, kind: f.kind }; });

    return {
      view: view,
      current_folder: folderId && fmap[folderId] ? enrichFolder(st, fmap[folderId]) : null,
      breadcrumbs: buildBreadcrumbs(st, folderId),
      folders: enrichedFolders,
      items: enrichedItems,
      folder_tree: folderTree,
      pagination: pagination
    };
  }

  function parseBody(opts) {
    if (!opts || !opts.body) return {};
    if (typeof opts.body === "string") {
      try { return JSON.parse(opts.body); } catch (_) { return {}; }
    }
    return opts.body;
  }

  /* ── Unified Local API Adapter (/api/notebook/*) ────────────────────── */
  async function handleApi(url, opts) {
    opts = opts || {};
    var method = String(opts.method || "GET").toUpperCase();
    var u = new URL(url, window.location.origin);
    var path = u.pathname;
    var st = loadState();
    var fmap = folderMap(st);
    var now = new Date().toISOString();

    if (path === "/api/notebook/bootstrap" && method === "GET") {
      return { success: true, data: getBootstrapData() };
    }

    if (path === "/api/notebook/browse" && method === "GET") {
      return { success: true, data: getBrowseData(u.searchParams) };
    }

    if (path === "/api/notebook/preferences" && method === "PATCH") {
      var patchPrefs = parseBody(opts);
      st.preferences = Object.assign({}, st.preferences, patchPrefs);
      saveState(st);
      return { success: true, data: st.preferences };
    }

    // Create Document
    if (path === "/api/notebook/items" && method === "POST") {
      var b = parseBody(opts);
      var folder = b.folder_id ? fmap[b.folder_id] : null;
      var doc = {
        id: uid("doc"),
        title: (b.title || "Untitled Document").trim(),
        item_type: "document",
        file_ext: "doc",
        folder_id: b.folder_id || null,
        subject_key: (folder && folder.subject_key) || "",
        is_starred: false,
        is_trashed: false,
        page_mode: "page",
        revision: 1,
        created_at: now,
        updated_at: now,
        content_html: b.content_html || "<p><br></p>",
        tabs: [{ id: "tab-1", title: "Notes", content_html: b.content_html || "<p><br></p>" }],
        active_tab_id: "tab-1",
        excerpt: stripHtml(b.content_html || ""),
        size_bytes: 1024,
        revisions: []
      };
      st.items.unshift(doc);
      saveState(st);
      return { success: true, data: enrichItem(st, doc, fmap) };
    }

    // Duplicate Document / File
    var dupMatch = path.match(/^\/api\/notebook\/items\/([^/]+)\/duplicate$/);
    if (dupMatch && method === "POST") {
      var origId = decodeURIComponent(dupMatch[1]);
      var orig = st.items.find(function (x) { return x.id === origId; });
      if (!orig) throw new Error("Item not found.");
      var copy = JSON.parse(JSON.stringify(orig));
      copy.id = uid(orig.item_type === "document" ? "doc" : "file");
      copy.title = orig.title + " (Copy)";
      copy.created_at = now;
      copy.updated_at = now;
      copy.is_trashed = false;
      st.items.unshift(copy);
      saveState(st);
      if (orig.item_type === "file") {
        var existingBlob = await loadBlob(orig.id);
        if (existingBlob) await saveBlob(copy.id, existingBlob);
      }
      return { success: true, data: enrichItem(st, copy, fmap) };
    }

    // Restore Item
    var restItemMatch = path.match(/^\/api\/notebook\/items\/([^/]+)\/restore$/);
    if (restItemMatch && method === "POST") {
      var riId = decodeURIComponent(restItemMatch[1]);
      var ri = st.items.find(function (x) { return x.id === riId; });
      if (!ri) throw new Error("Item not found.");
      ri.is_trashed = false;
      ri.updated_at = now;
      saveState(st);
      return { success: true, data: enrichItem(st, ri, fmap) };
    }

    // Restore specific revision
    var revRestoreMatch = path.match(/^\/api\/notebook\/items\/([^/]+)\/revisions\/([^/]+)\/restore$/);
    if (revRestoreMatch && method === "POST") {
      var rrDocId = decodeURIComponent(revRestoreMatch[1]);
      var rrRevId = decodeURIComponent(revRestoreMatch[2]);
      var rrDoc = st.items.find(function (x) { return x.id === rrDocId; });
      if (!rrDoc) throw new Error("Document not found.");
      var targetRev = (rrDoc.revisions || []).find(function (r) { return r.id === rrRevId; });
      if (!targetRev) throw new Error("Revision not found.");
      rrDoc.content_html = targetRev.content_html;
      rrDoc.title = targetRev.title || rrDoc.title;
      rrDoc.revision = Number(rrDoc.revision || 1) + 1;
      rrDoc.updated_at = now;
      saveState(st);
      return { success: true, data: enrichItem(st, rrDoc, fmap) };
    }

    // Revisions List
    var revListMatch = path.match(/^\/api\/notebook\/items\/([^/]+)\/revisions$/);
    if (revListMatch && method === "GET") {
      var rId = decodeURIComponent(revListMatch[1]);
      var rDoc = st.items.find(function (x) { return x.id === rId; });
      var revArr = (rDoc && rDoc.revisions) || [];
      return { success: true, data: { revisions: revArr.map(function (rv) {
        return Object.assign({ excerpt: stripHtml(rv.content_html).slice(0, 120) }, rv);
      }) } };
    }

    // Single Item GET / PATCH / PUT / DELETE
    var itemMatch = path.match(/^\/api\/notebook\/items\/([^/]+)$/);
    if (itemMatch) {
      var itId = decodeURIComponent(itemMatch[1]);
      var idx = st.items.findIndex(function (x) { return x.id === itId; });
      if (idx === -1) throw new Error("Document not found.");
      var it = st.items[idx];

      if (method === "GET") {
        return { success: true, data: enrichItem(st, it, fmap) };
      }
      if (method === "PATCH" || method === "PUT") {
        var upd = parseBody(opts);
        if (upd.title !== undefined) it.title = String(upd.title).trim() || it.title;
        if (upd.folder_id !== undefined) {
          it.folder_id = upd.folder_id || null;
          var tf = it.folder_id ? fmap[it.folder_id] : null;
          it.subject_key = (tf && tf.subject_key) || "";
        }
        if (upd.is_starred !== undefined) it.is_starred = Boolean(upd.is_starred);
        if (upd.page_mode !== undefined) it.page_mode = upd.page_mode;
        if (upd.tabs !== undefined) it.tabs = upd.tabs;
        if (upd.active_tab_id !== undefined) it.active_tab_id = upd.active_tab_id;
        if (upd.content_html !== undefined) {
          it.content_html = upd.content_html;
          it.excerpt = stripHtml(upd.content_html).slice(0, 200);
          it.size_bytes = Math.max(512, byteLen(upd.content_html));
          it.revision = Number(it.revision || 1) + 1;
          it.revisions = Array.isArray(it.revisions) ? it.revisions : [];
          if (upd.create_revision || upd.create_checkpoint || !it.revisions.length) {
            it.revisions.unshift({
              id: uid("rev"),
              revision: it.revision,
              title: it.title,
              created_at: now,
              content_html: it.content_html
            });
            if (it.revisions.length > 15) it.revisions.length = 15;
          }
        }
        it.updated_at = now;
        saveState(st);
        return { success: true, data: enrichItem(st, it, fmap) };
      }
      if (method === "DELETE") {
        if (u.searchParams.get("permanent") === "1") {
          st.items.splice(idx, 1);
          await deleteBlob(itId);
        } else {
          it.is_trashed = true;
          it.updated_at = now;
        }
        saveState(st);
        return { success: true };
      }
    }

    // Create Folder / Notebook
    if (path === "/api/notebook/folders" && method === "POST") {
      var fb = parseBody(opts);
      var parent = fb.parent_id ? fmap[fb.parent_id] : null;
      var folderObj = {
        id: uid(fb.kind === "folder" ? "fld" : "nb"),
        name: (fb.name || "Untitled Folder").trim(),
        parent_id: fb.parent_id || null,
        kind: fb.kind || "folder",
        subject_key: fb.subject_key || (parent && parent.subject_key) || "",
        department: fb.department || (parent && parent.department) || "Personal Workspace",
        icon_key: fb.icon_key || "notepad",
        is_starred: false,
        is_trashed: false,
        created_at: now,
        updated_at: now
      };
      st.folders.push(folderObj);
      saveState(st);
      return { success: true, data: enrichFolder(st, folderObj) };
    }

    // Restore Folder
    var restFolderMatch = path.match(/^\/api\/notebook\/folders\/([^/]+)\/restore$/);
    if (restFolderMatch && method === "POST") {
      var rfId = decodeURIComponent(restFolderMatch[1]);
      var rf = st.folders.find(function (x) { return x.id === rfId; });
      if (!rf) throw new Error("Folder not found.");
      rf.is_trashed = false;
      rf.updated_at = now;
      saveState(st);
      return { success: true, data: enrichFolder(st, rf) };
    }

    // Folder PATCH / DELETE
    var folderMatch = path.match(/^\/api\/notebook\/folders\/([^/]+)$/);
    if (folderMatch) {
      var fId = decodeURIComponent(folderMatch[1]);
      var fIdx = st.folders.findIndex(function (x) { return x.id === fId; });
      if (fIdx === -1) throw new Error("Folder not found.");
      var fObj = st.folders[fIdx];
      if (method === "PATCH") {
        var fUpd = parseBody(opts);
        if (fUpd.name !== undefined) fObj.name = String(fUpd.name).trim() || fObj.name;
        if (fUpd.parent_id !== undefined) fObj.parent_id = fUpd.parent_id || null;
        if (fUpd.is_starred !== undefined) fObj.is_starred = Boolean(fUpd.is_starred);
        fObj.updated_at = now;
        saveState(st);
        return { success: true, data: enrichFolder(st, fObj) };
      }
      if (method === "DELETE") {
        if (u.searchParams.get("permanent") === "1") {
          st.folders.splice(fIdx, 1);
          st.items = st.items.filter(function (x) { return x.folder_id !== fId; });
        } else {
          fObj.is_trashed = true;
          fObj.updated_at = now;
        }
        saveState(st);
        return { success: true };
      }
    }

    // Empty Trash
    if (path === "/api/notebook/trash/empty" && method === "POST") {
      var toRemove = st.items.filter(function (x) { return x.is_trashed; }).map(function (x) { return x.id; });
      st.items = st.items.filter(function (x) { return !x.is_trashed; });
      st.folders = st.folders.filter(function (x) { return !x.is_trashed; });
      saveState(st);
      for (var i = 0; i < toRemove.length; i++) await deleteBlob(toRemove[i]);
      return { success: true };
    }

    return { success: true, data: null };
  }

  /* ── Local File Upload (IndexedDB + Metadata) ───────────────────────── */
  async function uploadLocalFile(file, folderId, onProgress) {
    if (!file) throw new Error("No file selected.");
    var st = loadState();
    var fmap = folderMap(st);
    var folder = folderId ? fmap[folderId] : null;
    var name = file.name || "Uploaded File";
    var parts = name.split(".");
    var ext = parts.length > 1 ? parts.pop().toLowerCase() : "file";
    var id = uid("file");
    var now = new Date().toISOString();

    if (typeof onProgress === "function") onProgress(35);
    await saveBlob(id, file);
    if (typeof onProgress === "function") onProgress(85);

    var inlineText = "";
    if (ext === "txt" && file.size <= 250000) {
      try { inlineText = await file.text(); } catch (_) {}
    }

    var item = {
      id: id,
      title: name,
      item_type: "file",
      file_ext: ext,
      mime_type: file.type || "application/octet-stream",
      folder_id: folderId || null,
      subject_key: (folder && folder.subject_key) || "",
      is_starred: false,
      is_trashed: false,
      created_at: now,
      updated_at: now,
      size_bytes: Number(file.size || 0),
      inline_text: inlineText,
      excerpt: inlineText ? inlineText.slice(0, 160) : ""
    };
    st.items.unshift(item);
    saveState(st);
    if (typeof onProgress === "function") onProgress(100);
    return enrichItem(st, item, fmap);
  }

  /* ── Retrieve Local File Blob for Preview / Download ────────────────── */
  async function getFileBlob(itemId) {
    var stored = await loadBlob(itemId);
    if (stored) return stored;

    var st = loadState();
    var it = st.items.find(function (x) { return x.id === itemId; });
    if (!it) return null;

    if (it.item_type === "document") {
      return new Blob([stripHtml(it.content_html)], { type: "text/plain;charset=utf-8" });
    }
    if (it.file_ext === "pdf") {
      return makeMinimalPdfBlob(it.title, it.seed_pdf_lines || [it.title, "Stored locally in NGIS Student Notebook."]);
    }
    if (it.inline_text) {
      return new Blob([it.inline_text], { type: it.mime_type || "text/plain;charset=utf-8" });
    }
    return new Blob([it.title + "\n\nLocal demonstration file in NGIS Student Notebook."], {
      type: it.mime_type || "application/octet-stream"
    });
  }

  async function exportLocalDocument(itemId, title, format) {
    var st = loadState();
    var it = st.items.find(function (x) { return x.id === itemId; });
    if (!it) throw new Error("Document not found.");
    var cleanTitle = (title || it.title || "document").replace(/[\\/:*?"<>|]/g, "-");
    var text = stripHtml(it.content_html || "");
    var blob;
    if (format === "pdf") {
      var lines = text ? text.match(/.{1,78}(\s|$)/g) || [text] : ["(Empty document)"];
      blob = makeMinimalPdfBlob(cleanTitle, lines.slice(0, 32));
    } else if (format === "docx") {
      var htmlDoc = "<!doctype html><html><head><meta charset='utf-8'><title>" + cleanTitle + "</title></head><body>" +
        (it.content_html || "") + "</body></html>";
      blob = new Blob([htmlDoc], { type: "application/msword;charset=utf-8" });
    } else {
      blob = new Blob([cleanTitle + "\n\n" + text], { type: "text/plain;charset=utf-8" });
    }
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = cleanTitle + "." + (format || "txt");
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 2500);
  }

  window.NGISNotebookStore = {
    version: "2.0",
    api: handleApi,
    uploadLocalFile: uploadLocalFile,
    getFileBlob: getFileBlob,
    exportLocalDocument: exportLocalDocument,
    getItemSync: function (id) {
      var st = loadState();
      return st.items.find(function (x) { return x.id === id; }) || null;
    }
  };
})(window, document);
