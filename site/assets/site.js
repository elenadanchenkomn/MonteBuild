// MonteBuild: ссылки при просмотре с компьютера, слайдер «до/после», заявка в WhatsApp
(function () {
  // 1) Если сайт открыт как файл (file://), переписываем ссылки, чтобы меню работало и без хостинга
  if (location.protocol === 'file:') {
    var s = document.querySelector('script[src$="assets/site.js"]');
    var root = s.src.replace(/assets\/site\.js.*$/, '');
    document.querySelectorAll('a[href^="/"]').forEach(function (a) {
      var h = a.getAttribute('href');
      if (h.indexOf('//') === 0) return;
      var hash = '', i = h.indexOf('#');
      if (i > -1) { hash = h.slice(i); h = h.slice(0, i); }
      h = h.replace(/^\//, '');
      if (h === '' || h.slice(-1) === '/') h += 'index.html';
      a.setAttribute('href', root + h + hash);
    });
  }

  // 2) Слайдер «до/после»: тянется пальцем, мышью и стрелками клавиатуры
  document.querySelectorAll('[data-ba]').forEach(function (ba) {
    var handle = ba.querySelector('.ba-handle'), pos = 50, drag = false;
    function set(p) {
      pos = Math.max(0, Math.min(100, p));
      ba.style.setProperty('--pos', pos + '%');
      handle.setAttribute('aria-valuenow', Math.round(pos));
    }
    function fromEvent(e) {
      var r = ba.getBoundingClientRect();
      set((e.clientX - r.left) / r.width * 100);
    }
    ba.addEventListener('pointerdown', function (e) {
      drag = true; try { ba.setPointerCapture(e.pointerId); } catch (x) {} fromEvent(e);
    });
    ba.addEventListener('pointermove', function (e) { if (drag) fromEvent(e); });
    ba.addEventListener('pointerup', function () { drag = false; });
    ba.addEventListener('pointercancel', function () { drag = false; });
    handle.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') { set(pos - 5); e.preventDefault(); }
      if (e.key === 'ArrowRight') { set(pos + 5); e.preventDefault(); }
    });
  });

  // 3) Форма заявки -> WhatsApp
  document.querySelectorAll('.lead-form').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var d = new FormData(f);
      // Подписи сообщения на языке страницы (русский по умолчанию, сербский на /me/sr/)
      var sr = /^sr/i.test(document.documentElement.lang || '');
      var w = sr ? ['Zdravo! Upit sa sajta MonteBuild.', 'Ime', 'Telefon', 'Usluga', 'Detalji']
                 : ['Здравствуйте! Заявка с сайта MonteBuild.', 'Имя', 'Телефон', 'Услуга', 'Детали'];
      var t = w[0] + '\n' + w[1] + ': ' + d.get('name') + '\n' + w[2] + ': ' + d.get('phone') +
        (d.get('service') ? '\n' + w[3] + ': ' + d.get('service') : '') + (d.get('msg') ? '\n' + w[4] + ': ' + d.get('msg') : '');
      if (window.fbq) fbq('track', 'Lead');
      window.open('https://wa.me/' + f.dataset.wa + '?text=' + encodeURIComponent(t), '_blank', 'noopener');
    });
  });

  // 4) Пиксель Meta (ID 3747250425430719): просмотры страниц и клики «связаться» — для рекламы и ретаргетинга
  if (location.protocol !== 'file:') {
    !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?
    n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;
    n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;
    t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,
    document,'script','https://connect.facebook.net/en_US/fbevents.js');
    fbq('init', '3747250425430719');
    fbq('track', 'PageView');
    // Клик по WhatsApp, телефону или Telegram = событие Contact
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a[href]');
      if (!a) return;
      var h = a.getAttribute('href') || '';
      if (/wa\.me|whatsapp\.com|^tel:|t\.me\//i.test(h)) {
        fbq('track', 'Contact', { content_name: location.pathname });
      }
    }, true);
  }
})();
