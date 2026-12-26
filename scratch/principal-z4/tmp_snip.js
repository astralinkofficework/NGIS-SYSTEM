  function pagerHtml(opts) {
    var total = opts.total, page = opts.page, pageSize = opts.pageSize;
    var totalPages = Math.max(1, Math.ceil(total / pageSize));
    var start = (page - 1) * pageSize;
    var range = total
      ? 'Showing ' + (start + 1) + '–' + Math.min(start + pageSize, total) + ' of ' + total
      : 'Showing 0 of 0';
    var btns = '';
    for (var p = 1; p <= totalPages; p++) {
      btns += '<button type="button" class="pe-op-pg' + (p === page ? ' is-active' : '') +
        '" data-pe-page="' + p + '" aria-label="Page ' + p + '">' + p + '</button>';
    }
    return '<div class="pe-op-pager" data-ngis-pag-skip>' +
      '<div class="pe-op-pager-left">' +
        '<span>Rows per page:</span>' +
        '<select data-pe-rows class="pe-op-pager-left select" aria-label="Rows per page">' +
          '<option value="5"' + (pageSize === 5 ? ' selected' : '') + '>5</option>' +
          '<option value="10"' + (pageSize === 10 ? ' selected' : '') + '>10</option>' +
          '<option value="20"' + (pageSize === 20 ? ' selected' : '') + '>20</option>' +
        '</select>' +
        '<span class="pe-op-pager-range">' + range + '</span>' +
      '</div>' +
      '<div class="pe-op-pager-ctrls">' +
        '<button type="button" class="pe-op-pg" data-pe-page="' + Math.max(1, page - 1) + '"' +
          (page === 1 ? ' disabled' : '') + ' aria-label="Previous page">‹</button>' +
        btns +
        '<button type="button" class="pe-op-pg" data-pe-page="' + Math.min(totalPages, page + 1) + '"' +
          (page === totalPages ? ' disabled' : '') + ' aria-label="Next page">›</button>' +
      '</div></div>';
  }