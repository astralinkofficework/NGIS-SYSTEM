// Mark this page for dashboard dock suppression
document.body.classList.add('teacher-dashboard');

// Promo Slideshow
(function () {
  var track  = document.getElementById('promoTrack');
  var dots   = document.querySelectorAll('#promoDots .promo-dot');
  var slides = document.querySelectorAll('.promo-slide');
  var total  = slides.length;
  var cur    = 0, timer;

  if (!track || total === 0) return;

  function goTo(n) {
    cur = (n + total) % total;
    track.style.transform = 'translateX(-' + cur * 100 + '%)';
    dots.forEach(function(d, i) { d.classList.toggle('active', i === cur); });
  }

  function start() { timer = setInterval(function() { goTo(cur + 1); }, 6000); }
  function reset() { clearInterval(timer); start(); }

  var nextBtn = document.getElementById('promoNext');
  var prevBtn = document.getElementById('promoPrev');

  if (nextBtn) nextBtn.addEventListener('click', function() { goTo(cur + 1); reset(); });
  if (prevBtn) prevBtn.addEventListener('click', function() { goTo(cur - 1); reset(); });
  dots.forEach(function(d) {
    d.addEventListener('click', function() { goTo(+this.dataset.i); reset(); });
  });

  start();
})();
