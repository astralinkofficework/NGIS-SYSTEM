(function(){

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 5 — School Announcements (feed + publish panel)
     ═══════════════════════════════════════════════════════════════════ */
  var ANN_CATS = [
    { key: 'all', label: 'All' },
    { key: 'general', label: 'School News' },
    { key: 'academic', label: 'Academics' },
    { key: 'events', label: 'Events' },
    { key: 'holidays', label: 'Holidays' },
    { key: 'exams', label: 'Exams' }
  ];

  var ANN_AUD = [
    { key: 'all', label: 'All Portals' },
    { key: 'parents', label: 'Students & Parents' },
    { key: 'staff', label: 'Teachers & Staff' },
    { key: 'students', label: 'Students Only' }
  ];

  function annCategory(r) {
    return String(r.category || 'general').toLowerCase();
  }

  function annCategoryLabel(cat) {
    return { general: 'School News', academic: 'Academics', events: 'Events', holidays: 'Holidays', exams: 'Exams', urgent: 'Urgent' }[cat] || titleCase(cat);
  }

  function annAudienceLabel(a) {
    return String(a || 'all');
  }

  function annAudienceText(a) {
    var map = {
      all: 'All (Students, Parents & Staff)',
      parents: 'Students & Parents',
      staff: 'Teachers & Staff',
      students: 'Students Only'
    };
    return map[annAudienceLabel(a)] || 'All (Students, Parents & Staff)';
  }

  function annBody(r) {
    return r.body || r.content || r.message || '';
  }

  function annExcerpt(r, max) {
    var t = String(annBody(r) || r.summary || '').replace(/\s+/g, ' ').trim();
    max = max || 180;
    return t.length > max ? t.slice(0, max).replace(/\s+\S*$/, '') + '…' : t;
  }

  function annCover(r) {
    var img = r.image || r.cover_image || r.thumbnail || '';
    return img || '';
  }

  function annIsPinned(r) {
    return !!(r.pinned || r.is_pinned || annCategory(r) === 'urgent');
  }

  function annDate(r) {
    return r.date || r.created_at || r.published_at || r.updated_at || '';
  }

  function annViews(r) {
    var v = parseInt(r.views, 10);
    return (isNaN(v) ? 0 : v).toLocaleString('en-US');
  }

  function annFilter() {
    var q = String(state.annQ || '').trim().toLowerCase();
    var cat = state.annCat || 'all';
    return (state.announcements || []).filter(function (r) {
      if (cat !== 'all' && annCategory(r) !== cat) return false;
      if (q) {
        var hay = [r.title, annExcerpt(r, 400), annCategoryLabel(annCategory(r)), r.audience]
          .map(function (v) { return String(v || '').toLowerCase(); }).join(' ');
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });
  }

  function annItem(r) {
    var pinned = annIsPinned(r);
    var cat = annCategory(r);
    var cover = annCover(r);
    var thumb = cover
      ? '<button type="button" class="pe-ann-thumb" data-pe-ann-open="' + esc(r.id) + '" aria-label="Open ' + esc(r.title || 'announcement') + '"><img src="' + esc(cover) + '" alt="" loading="lazy"></button>'
      : '';
    return '<article class="pe-ann-item" data-pe-ann-id="' + esc(r.id) + '">' +
      '<div class="pe-ann-body">' +
        '<div class="pe-ann-head">' +
          '<div class="pe-op-badges">' +
            (pinned ? '<span class="pe-op-badge pe-op-badge--warn">' + icon('warning', 14) + '<span>Important Notice</span></span>' : '') +
            '<span class="pe-op-badge pe-op-badge--ok">' + esc(annCategoryLabel(cat)) + '</span>' +
            '<span class="pe-op-muted">' + esc(annAudienceText(r.audience)) + '</span>' +
          '</div>' +
          '<button type="button" class="pe-op-act pe-op-act--danger" data-pe-ann-del="' + esc(r.id) + '" title="Delete announcement" aria-label="Delete ' + esc(r.title || 'announcement') + '">' + icon('trash', 16) + '</button>' +
        '</div>' +
        '<div class="pe-ann-mainrow">' + thumb +
          '<div class="min-w-0">' +
            '<h2 class="pe-ann-title">' + esc(r.title || 'Untitled announcement') + '</h2>' +
            '<p class="pe-ann-excerpt">' + esc(annExcerpt(r)) + '</p>' +
          '</div>' +
        '</div>' +
        '<div class="pe-ann-foot">' +
          '<span class="pe-ann-meta"><span>' + esc(fmtDate(annDate(r))) + '</span><span>' + annViews(r) + ' views</span></span>' +
          '<button type="button" class="pe-ann-view" data-pe-ann-open="' + esc(r.id) + '">View Detail' + icon('arrowRight', 16) + '</button>' +
        '</div>' +
      '</div>' +
    '</article>';
  }

  function renderAnnouncements() {
    var all = state.announcements || [];
    var items = annFilter();
    if (!state.annAud) state.annAud = 'all';

    var counts = { all: all.length };
    all.forEach(function (r) { var c = annCategory(r); counts[c] = (counts[c] || 0) + 1; });

    var catBtns = ANN_CATS.map(function (c) {
      return '<button type="button" class="pe-ann-cat' + (state.annCat === c.key ? ' is-active' : '') +
        '" data-pe-ann-cat="' + c.key + '">' + esc(c.label) + '</button>';
    }).join('');

    var audBtns = ANN_AUD.map(function (a) {
      return '<button type="button" class="pe-ann-aud-btn' + (state.annAud === a.key ? ' is-active' : '') +
        '" data-pe-ann-aud="' + a.key + '" aria-pressed="' + (state.annAud === a.key) + '">' + esc(a.label) + '</button>';
    }).join('');

    var catOpts = ['general', 'academic', 'events', 'holidays', 'exams'].map(function (c) {
      return '<option value="' + c + '"' + ((state.annCat !== 'all' && state.annCat === c) ? ' selected' : '') + '>' + esc(annCategoryLabel(c)) + '</option>';
    }).join('');

    var today = new Date();
    var monthNames = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    var dayNames = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    var eyebrow = dayNames[today.getDay()] + ', ' + monthNames[today.getMonth()] + ' ' + today.getDate() + ', ' + today.getFullYear() + ' · Office of the Principal';

    root.innerHTML =
      '<div class="pe-ann-grid">' +
        '<section class="pe-ann-main-col pe-ann-main" aria-label="Announcement feed">' +
          '<div>' +
            '<p class="pe-op-eyebrow">' + esc(eyebrow) + '</p>' +
            '<h1 class="pe-h1">School Announcements</h1>' +
          '</div>' +
          '<div class="pe-ann-searchbar">' + icon('search', 18) +
            '<input type="search" data-pe-ann-q autocomplete="off" placeholder="Search announcements, notices, or keywords..." aria-label="Search announcements" value="' + esc(state.annQ || '') + '">' +
            '<span class="pe-ann-count">' + items.length + ' announcement' + (items.length === 1 ? '' : 's') + '</span>' +
          '</div>' +
          '<div class="pe-ann-cats" role="tablist" aria-label="Announcement categories">' + catBtns + '</div>' +
          '<div class="pe-ann-feed" id="peAnnFeed">' +
            (items.length ? items.map(annItem).join('') :
              '<div class="pe-op-empty"><strong>No announcements found</strong>Try another category or clear the search.</div>') +
          '</div>' +
        '</section>' +
        '<aside class="pe-ann-side" aria-label="Publish announcement">' +
          '<section class="pe-panel pe-ann-publish">' +
            '<div class="pe-op-card-head"><div><h2>Publish News to All</h2></div><span class="pe-op-badge pe-op-badge--ok">Principal</span></div>' +
            '<p class="pe-op-muted">Broadcast immediately to selected portals.</p>' +
            '<div class="pe-op-field"><span class="pe-op-field-label">Target Audience</span>' +
              '<div class="pe-ann-audience">' + audBtns + '</div></div>' +
            '<div class="pe-op-field"><label for="peAnnCategory">Category</label>' +
              '<select id="peAnnCategory" class="pe-op-select" data-pe-ann-category>' + catOpts + '</select></div>' +
            '<div class="pe-op-field"><label for="peAnnTitle">Headline</label>' +
              '<input id="peAnnTitle" class="pe-op-input" type="text" data-pe-ann-title placeholder="eg., Term 1 Examination Schedule Released" maxlength="140"></div>' +
            '<div class="pe-op-field"><label for="peAnnBody">Announcement Details</label>' +
              '<textarea id="peAnnBody" class="pe-op-textarea" data-pe-ann-body rows="5" placeholder="Write clear details, dates, and instructions for the campus community..."></textarea></div>' +
            '<div class="pe-op-field"><span class="pe-op-field-label">Cover Photo or Attachment</span>' +
              '<label class="pe-ann-upload" for="peAnnFileInput">' +
                '<span class="pe-ann-upload-ic">' + icon('file', 18) + '</span>' +
                '<span class="min-w-0"><span class="pe-ann-check-title">Upload cover image or notice PDF</span>' +
                '<span class="pe-ann-check-sub" data-pe-ann-file>JPG, PNG, or PDF up to 10 MB</span></span>' +
                '<input id="peAnnFileInput" type="file" accept="image/png,image/jpeg,application/pdf" data-pe-ann-file-input hidden>' +
              '</label></div>' +
            '<label class="pe-ann-check"><input type="checkbox" data-pe-ann-pin>' +
              '<span><span class="pe-ann-check-title">Pin as Important Notice</span>' +
              '<span class="pe-ann-check-sub">Shows the Important Notice badge at the top of the feed.</span></span></label>' +
            '<button type="button" class="pe-btn pe-ann-publish-btn" data-pe-ann-publish>' + icon('megaphone', 18) + '<span>Publish to All</span></button>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 6 — Announcement Detail
     ═══════════════════════════════════════════════════════════════════ */
  function annParagraphs(r) {
    var body = String(annBody(r) || '').trim();
    if (!body) return '<p class="pe-op-muted">No details were included with this announcement.</p>';
    return body.split(/\n{2,}|\r?\n/).filter(function (p) { return p.trim(); }).map(function (p) {
      return '<p>' + esc(p.trim()) + '</p>';
    }).join('');
  }

  function renderAnnouncementDetail() {
    var r = state.announcement;
    if (!r) {
      root.innerHTML = pageHead({ title: 'Announcement' }) +
        '<div class="pe-panel"><div class="pe-op-empty"><strong>Announcement not found</strong>The announcement could not be loaded.</div></div>';
      hydrate(root);
      return;
    }
    var pinned = annIsPinned(r);
    var cat = annCategory(r);
    var cover = annCover(r);
    var atts = (r.attachments || []);
    var attHtml = atts.length ? '<div class="pe-ann-attachments">' + atts.map(function (a) {
      var name = a.name || a.filename || 'Attachment';
      var size = a.size ? Math.round(a.size / 1024) + ' KB' : '';
      return '<a class="pe-op-mini-item" href="' + esc(a.url || a.preview_url || '#') + '" target="_blank" rel="noopener">' +
        '<span class="min-w-0"><span class="pe-op-mini-title">' + esc(name) + '</span>' +
        '<span class="pe-op-mini-sub">' + esc(size || 'Download') + '</span></span>' + icon('download', 16) + '</a>';
    }).join('') + '</div>' : '';

    root.innerHTML =
      '<div class="pe-page-head">' +
        '<div class="pe-page-title">' +
          '<button type="button" class="pe-op-reset" data-pe-ann-back style="margin-bottom:10px">' + icon('back', 16) + '<span>Back to School Announcements</span></button>' +
          '<div class="pe-op-badges" style="margin-bottom:10px">' +
            (pinned ? '<span class="pe-op-badge pe-op-badge--warn" id="pinBadge">' + icon('warning', 14) + '<span>Important Notice</span></span>' : '') +
            '<span class="pe-op-badge pe-op-badge--ok">' + esc(annCategoryLabel(cat)) + '</span>' +
            '<span class="pe-op-badge pe-op-badge--muted">' + esc(annAudienceText(r.audience)) + '</span>' +
          '</div>' +
          '<h1 class="pe-h1">' + esc(r.title || 'Announcement') + '</h1>' +
        '</div>' +
        '<div class="pe-page-actions">' +
          '<button type="button" class="pe-btn pe-btn--secondary" data-pe-ann-share="' + esc(r.id) + '">' + icon('send', 18) + '<span>Share</span></button>' +
          '<button type="button" class="pe-btn" data-pe-ann-edit="' + esc(r.id) + '">' + icon('pencil', 18) + '<span>New Announcement</span></button>' +
        '</div>' +
      '</div>' +
      '<div class="pe-op-detail-grid">' +
        '<div class="pe-op-detail-main">' +
          '<section class="pe-op-card">' +
            (cover ? '<div class="pe-ann-detail-hero"><img src="' + esc(cover) + '" alt=""></div>' : '') +
            '<div class="pe-ann-detail-meta">' +
              '<div class="pe-ann-detail-meta-item">' + icon('calendar', 20) + '<div><div class="pe-ann-detail-meta-title">' + esc(fmtDate(annDate(r))) + '</div><div class="pe-ann-detail-meta-sub">Published</div></div></div>' +
              '<div class="pe-ann-detail-meta-item">' + icon('view', 20) + '<div><div class="pe-ann-detail-meta-title">' + annViews(r) + ' views</div><div class="pe-ann-detail-meta-sub">Audience reach</div></div></div>' +
              '<div class="pe-ann-detail-meta-item">' + icon('users', 20) + '<div><div class="pe-ann-detail-meta-title">' + esc(annAudienceText(r.audience)) + '</div><div class="pe-ann-detail-meta-sub">Target audience</div></div></div>' +
            '</div>' +
            '<div class="pe-ann-detail-body">' + annParagraphs(r) + '</div>' +
            attHtml +
          '</section>' +
        '</div>' +
        '<aside class="pe-op-detail-side">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Announcement Info</h2></div>' +
            '<div class="pe-op-kv-list">' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Category</span><span class="pe-op-kv-v">' + esc(annCategoryLabel(cat)) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Audience</span><span class="pe-op-kv-v">' + esc(annAudienceText(r.audience)) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Author</span><span class="pe-op-kv-v">' + esc(r.author_name || 'Office of the Principal') + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Published</span><span class="pe-op-kv-v pe-ex-tabular">' + esc(fmtDate(annDate(r))) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Views</span><span class="pe-op-kv-v pe-ex-tabular">' + annViews(r) + '</span></div>' +
              '<div class="pe-op-kv-row"><span class="pe-op-kv-k">Pinned</span><span class="pe-op-kv-v">' + (pinned ? 'Yes' : 'No') + '</span></div>' +
            '</div>' +
            '<div class="pe-ann-detail-actions">' +
              '<button type="button" class="pe-btn pe-btn--secondary" data-pe-ann-back>' + icon('back', 18) + '<span>Back to Feed</span></button>' +
              '<button type="button" class="pe-btn pe-btn--danger" data-pe-ann-del="' + esc(r.id) + '">' + icon('trash', 18) + '<span>Delete Announcement</span></button>' +
            '</div>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }

  /* ═══════════════════════════════════════════════════════════════════
     VIEW 7 — Publish Announcement (composer)
     ═══════════════════════════════════════════════════════════════════ */
  function renderPublishAnnouncement() {
    var draft = state.draft || {};
    var aud = draft.audience || 'all';
    var audBtns = ANN_AUD.filter(function (a) { return a.key !== 'parents'; }).map(function (a) {
      return '<button type="button" class="pe-ann-aud-btn' + (aud === a.key ? ' is-active' : '') + '" data-pe-pub-aud="' + a.key + '">' + esc(a.label) + '</button>';
    }).join('');
    var catOpts = ['general', 'academic', 'events', 'holidays', 'exams'].map(function (c) {
      return '<option value="' + c + '"' + ((draft.category || 'general') === c ? ' selected' : '') + '>' + esc(annCategoryLabel(c)) + '</option>';
    }).join('');

    root.innerHTML =
      '<div class="pe-page-head">' +
        '<div class="pe-page-title">' +
          '<button type="button" class="pe-op-reset" data-pe-pub-back style="margin-bottom:10px">' + icon('back', 16) + '<span>Back to School Announcements</span></button>' +
          '<h1 class="pe-h1">Publish Announcement</h1>' +
          '<p class="pe-page-sub">Compose and broadcast a notice to the campus community.</p>' +
        '</div>' +
        '<div class="pe-page-actions">' +
          '<button type="button" class="pe-btn pe-btn--secondary" data-pe-pub-cancel>Cancel</button>' +
          '<button type="button" class="pe-btn" data-pe-pub-publish>' + icon('megaphone', 18) + '<span>Publish Now</span></button>' +
        '</div>' +
      '</div>' +
      '<div class="pe-op-detail-grid">' +
        '<div class="pe-op-detail-main pe-stack">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Headline &amp; Content</h2></div>' +
            '<div class="pe-op-grid-3">' +
              '<div class="pe-op-field"><label for="pePubTitle">Headline</label>' +
                '<input id="pePubTitle" class="pe-op-input" type="text" data-pe-pub-title placeholder="eg., Term 1 Examination Schedule Released" value="' + esc(draft.title || '') + '" maxlength="140"></div>' +
              '<div class="pe-op-field"><label for="pePubCategory">Category</label>' +
                '<select id="pePubCategory" class="pe-op-select" data-pe-pub-category>' + catOpts + '</select></div>' +
            '</div>' +
            '<div class="pe-op-field"><label for="pePubBody">Announcement Details</label>' +
              '<textarea id="pePubBody" class="pe-op-textarea" data-pe-pub-body rows="8" placeholder="Write clear details, dates, and instructions for the campus community...">' + esc(draft.body || '') + '</textarea></div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Cover Photo</h2><span class="pe-op-muted">Optional · JPG or PNG up to 10 MB</span></div>' +
            '<label class="pe-ann-upload" for="pePubCover">' +
              '<span class="pe-ann-upload-ic">' + icon('file', 18) + '</span>' +
              '<span class="min-w-0"><span class="pe-ann-check-title">Upload cover image</span>' +
              '<span class="pe-ann-check-sub">Recommended 16:7 ratio for the announcement detail view.</span></span>' +
              '<input id="pePubCover" type="file" accept="image/png,image/jpeg" hidden data-pe-pub-cover>' +
            '</label>' +
          '</section>' +
        '</div>' +
        '<aside class="pe-op-detail-side pe-stack">' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Audience</h2></div>' +
            '<div class="pe-op-field"><div class="pe-ann-audience pe-ann-audience--stack">' + audBtns + '</div></div>' +
          '</section>' +
          '<section class="pe-op-card">' +
            '<div class="pe-op-card-head"><h2>Delivery</h2></div>' +
            '<label class="pe-ann-check"><input type="checkbox" data-pe-pub-pin' + (draft.pinned ? ' checked' : '') + '>' +
              '<span><span class="pe-ann-check-title">Pin as Important Notice</span>' +
              '<span class="pe-ann-check-sub">Highlights the notice at the top of every portal feed.</span></span></label>' +
            '<label class="pe-ann-check"><input type="checkbox" data-pe-pub-notify' + (draft.notify ? ' checked' : '') + '>' +
              '<span><span class="pe-ann-check-title">Send notification</span>' +
              '<span class="pe-ann-check-sub">Alerts the selected audience in their portal.</span></span></label>' +
          '</section>' +
        '</aside>' +
      '</div>';
    hydrate(root);
  }
  function dummy(){}
})();
