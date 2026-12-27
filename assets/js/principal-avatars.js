/* Principal Portal ZIP avatar helper — maps ZIP portrait assets to people.
   Source: stitch_modern_responsive_ui_redesign ZIP (image_1..image_6.png),
   optimized to assets/images/pe-avatar-N.jpg. Local assets only; no external URLs. */
(function (window, document) {
  'use strict';
  var BASE = '../../assets/images/';
  var BY_NAME = {
    'Dr. Sarah Jenkins': 1,
    'Mr. Dara Chan': 1,
    'Dr. Ly Bunheng': 1,
    'Vannak Meas': 1,
    'Kosal Rith Mony': 1,
    'Phalla Lay': 1,
    'Dr. Pov Sophea': 2,
    'Ms. Elena Vance': 2,
    'Nrinphouneta Hok': 2,
    'Ms. Rin Lina': 3,
    'Mr. Visal Keo': 3,
    'Sophea Chan': 3,
    'Dara Seng': 4,
    'Virak Heng': 4,
    'Mr. Rithy Sok': 5,
    'Sreylin Vuth': 5,
    'Dr. Bopha Lim': 6
  };
  function hash(s) {
    var h = 0;
    for (var i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
    return Math.abs(h);
  }
  function num(name) {
    var key = String(name || '').trim();
    if (BY_NAME[key]) return BY_NAME[key];
    var low = key.toLowerCase();
    if (low.indexOf('sarah') >= 0 || low.indexOf('dara chan') >= 0 || low.indexOf('bunheng') >= 0) return 1;
    if (low.indexOf('sophea') >= 0 || low.indexOf('elena') >= 0) return 2;
    if (low.indexOf('lina') >= 0 || low.indexOf('visal') >= 0) return 3;
    if (low.indexOf('dara seng') >= 0 || low.indexOf('virak') >= 0) return 4;
    if (low.indexOf('rithy') >= 0 || low.indexOf('sreylin') >= 0) return 5;
    if (low.indexOf('bopha') >= 0) return 6;
    return (hash(key) % 6) + 1;
  }
  function url(name) {
    return BASE + 'pe-avatar-' + num(name) + '.jpg';
  }
  function esc(s) {
    return String(s || '').replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function img(name, cls, size, initials) {
    var s = size || 32;
    var c = cls || 'pe-avatar-img';
    if (!name) {
      return '<span class="' + esc(c) + ' pe-avatar-fallback" style="width:' + s + 'px;height:' + s + 'px">' + esc(initials || '?') + '</span>';
    }
    return '<img class="' + esc(c) + '" src="' + url(name) + '" alt="' + esc(name) + '" width="' + s + '" height="' + s + '" loading="lazy">';
  }
  window.PEAvatar = { url: url, img: img, num: num };
})(window, document);
