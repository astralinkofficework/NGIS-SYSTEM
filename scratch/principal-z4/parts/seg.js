    if (!body) { toast('Add announcement details before publishing.', true); return; }
    api('/api/announcements', { method: 'POST', body: {
      title: title, message: body, category: d.category || 'general',
      audience: d.audience || 'all', pinned: !!d.pinned
    } }).then(function () {
      toast('Announcement published.');
      state.draft = null;
      window.location.href = 'principal-announcements.html';
    }).catch(function (e) { toast(e.message || 'Unable to publish announcement.', true); });
  }

  PEZip.__inc = { filter: incFilter, tone: incTone, label: incStatusLabel };
  PEZip.__sr = { normalise: srNormalise, tone: srTone, label: srStatusLabel, categoryLabel: srCategoryLabel };
  PEZip.__ann = { filter: annFilter, categoryLabel: annCategoryLabel, audienceText: annAudienceText, isPinned: annIsPinned };
  PEZip.__helpers = { esc: esc, api: api, toast: toast, hydrate: hydrate, icon: icon, fmtDate: fmtDate, fmtDateTime: fmtDateTime, fmtTime: fmtTime, initialsOf: initialsOf, titleCase: titleCase, pagerHtml: pagerHtml, pageHead: pageHead, toIso: toIso, todayIso: todayIso };

  PEZip.state = state;
  PEZip.setRoot = function (r) { root = typeof r === 'string' ? document.querySelector(r) : r; };
  PEZip.getRoot = function () { return root; };
  PEZip.on = on;
  PEZip.emit = emit;
  PEZip.renderIncidentReports = renderIncidentReports;
  PEZip.renderIncidentDetail = renderIncidentDetail;
  PEZip.renderServiceRequests = renderServiceRequests;
  PEZip.renderServiceDetail = renderServiceDetail;
  PEZip.renderAnnouncements = renderAnnouncements;
  PEZip.renderAnnouncementDetail = renderAnnouncementDetail;
  PEZip.renderPublishAnnouncement = renderPublishAnnouncement;
  PEZip.setView = function (v) { currentView = v; };
  PEZip.getView = function () { return currentView; };
})(window, document);
