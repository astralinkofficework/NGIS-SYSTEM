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

// Digital Faculty ID Modal
(function() {
  function getModal() { return document.getElementById('idModal'); }
  function getCardWrap() { return document.getElementById('idCardWrap'); }

  function openModal() {
    const modal = getModal();
    if (modal) {
      modal.classList.add('show');
      modal.classList.add('open');
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.lock(); } else { document.body.style.overflow = "hidden"; }
    }
  }

  function closeModal() {
    const modal = getModal();
    if (modal) {
      modal.classList.remove('show');
      modal.classList.remove('open');
      if (window.NGIS_MODAL_LOCK) { NGIS_MODAL_LOCK.unlock(); } else { document.body.style.overflow = ""; };
    }
    const cardWrap = getCardWrap();
    if (cardWrap) {
      cardWrap.classList.remove('flipped');
    }
  }

  window.openDigitalIdModal = openModal;
  window.closeDigitalIdModal = closeModal;

  function initListeners() {
    const openBtn = document.getElementById('viewIdBtn');
    const openBtnTop = document.getElementById('viewIdBtnTop');
    const closeBtn = document.getElementById('idCloseBtn');
    const cardWrap = getCardWrap();
    const modal = getModal();

    if (openBtn) openBtn.addEventListener('click', openModal);
    if (openBtnTop) openBtnTop.addEventListener('click', openModal);
    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    if (cardWrap) cardWrap.addEventListener('click', () => cardWrap.classList.toggle('flipped'));

    if (modal) {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initListeners);
  } else {
    initListeners();
  }

  document.addEventListener('click', (e) => {
    if (e.target.closest('#idCloseBtn') || e.target.closest('.id-close-btn')) {
      closeModal();
    } else if (e.target.id === 'idModal') {
      closeModal();
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeModal();
  });
})();

