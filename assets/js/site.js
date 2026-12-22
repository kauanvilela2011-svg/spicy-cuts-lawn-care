/* Spicy Cuts Lawn Care — interaction layer.
   Everything here is progressive: the page reads fine with none of it. */
(function () {
  'use strict';

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ------------------------------------------------------------ the film --- */

  var video = document.getElementById('heroVideo');
  var hero = document.querySelector('.hero');

  if (video && !reduced) {
    var start = function () {
      var p = video.play();
      if (p && typeof p.catch === 'function') p.catch(function () {});
    };

    var begin = function () {
      /* small screens get the 720p cut, which is a third of the bytes */
      var source = video.querySelector('source');
      if (source && window.innerWidth < 760) source.src = 'assets/media/hero-720.mp4';
      video.preload = 'auto';
      video.load();
      start();
    };

    video.addEventListener('canplay', function () {
      video.classList.add('is-ready');
      start();
    }, { once: true });

    /* The poster is the largest thing on screen, so the film waits for the page
       to settle before it starts pulling bytes. */
    if ('requestIdleCallback' in window) {
      requestIdleCallback(begin, { timeout: 3000 });
    } else {
      window.addEventListener('load', function () {
        setTimeout(begin, 300);
      }, { once: true });
    }

    /* stop decoding once the hero is off screen — nobody is watching it */
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            if (video.classList.contains('is-ready')) start();
          } else {
            video.pause();
          }
        });
      }, { threshold: 0.01 }).observe(hero);
    }
  }

  /* -------------------------------------------------------------- reveal --- */

  var revealables = Array.prototype.slice.call(document.querySelectorAll('[data-reveal]'));

  /* Anything already on screen is shown straight away, so the first paint is
     complete even if the observer is throttled or never runs at all. */
  revealables.forEach(function (el) {
    if (el.getBoundingClientRect().top < window.innerHeight * 0.94) el.classList.add('is-in');
  });

  if ('IntersectionObserver' in window && !reduced) {
    var revealer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-in');
        revealer.unobserve(entry.target);
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -5% 0px' });

    revealables.forEach(function (el) {
      if (!el.classList.contains('is-in')) revealer.observe(el);
    });
  } else {
    revealables.forEach(function (el) { el.classList.add('is-in'); });
  }

  /* ------------------------------------------------------------ parallax --- */
  /* Depth is faked three ways: the hero media against the page, the about
     stack's three plates against each other, and the floating review badge.
     Displacement is a pure transform, so it stays on the compositor. */

  var layers = [];
  var vh = window.innerHeight;

  function collect() {
    layers = [];
    vh = window.innerHeight;

    document.querySelectorAll('[data-parallax]').forEach(function (el) {
      layers.push({ el: el, rate: parseFloat(el.getAttribute('data-parallax')) || 0 });
    });

    var stack = document.querySelector('[data-parallax-stack]');
    if (stack) {
      stack.querySelectorAll('[data-depth]').forEach(function (el) {
        layers.push({ el: el, rate: parseFloat(el.getAttribute('data-depth')) || 0 });
      });
    }

    layers.forEach(function (layer) {
      var rect = layer.el.getBoundingClientRect();
      layer.mid = rect.top + window.pageYOffset + rect.height / 2;
    });
  }

  function paint() {
    var scroll = window.pageYOffset;
    var LIMIT = 56; /* keeps every layer inside its oversized frame */
    for (var i = 0; i < layers.length; i++) {
      var layer = layers[i];
      if (!layer.rate) continue;
      var delta = layer.mid - scroll - vh / 2;
      if (delta > vh * 2 || delta < -vh * 2) continue;
      var shift = -delta * layer.rate;
      if (shift > LIMIT) shift = LIMIT;
      else if (shift < -LIMIT) shift = -LIMIT;
      layer.el.style.transform = 'translate3d(0,' + shift.toFixed(2) + 'px,0)';
    }
  }

  if (!reduced) {
    collect();

    var queued = false;
    var onScroll = function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () {
        queued = false;
        paint();
      });
    };

    if ('ResizeObserver' in window) {
      var lastW = window.innerWidth;
      new ResizeObserver(function () {
        if (window.innerWidth === lastW) return;
        lastW = window.innerWidth;
        collect();
        paint();
      }).observe(document.documentElement);
    }

    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    window.addEventListener('load', function () { collect(); paint(); });
    requestAnimationFrame(paint);
  }

  /* ----------------------------------------------------------------- nav --- */

  var nav = document.getElementById('nav');
  if (nav) {
    var navTick = function () {
      nav.classList.toggle('is-stuck', window.pageYOffset > 40);
    };
    window.addEventListener('scroll', navTick, { passive: true });
    navTick();
  }

  /* ---------------------------------------------------------- open / shut --- */

  var DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  var OPEN = 9 * 60;
  var SHUT = 17 * 60;

  function shopClock() {
    var parts = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/New_York',
      weekday: 'short',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23'
    }).formatToParts(new Date());

    var pick = function (type) {
      for (var i = 0; i < parts.length; i++) if (parts[i].type === type) return parts[i].value;
      return '';
    };

    var weekday = DAY.indexOf(pick('weekday'));
    var minutes = (parseInt(pick('hour'), 10) || 0) * 60 + (parseInt(pick('minute'), 10) || 0);
    return { weekday: weekday < 0 ? new Date().getDay() : weekday, minutes: minutes };
  }

  function statusLine() {
    var clock = shopClock();
    var day = clock.weekday;
    var now = clock.minutes;
    var weekdayOpen = day >= 1 && day <= 5;

    if (weekdayOpen && now >= OPEN && now < SHUT) {
      return { open: true, text: 'Open now · until 5PM' };
    }
    if (weekdayOpen && now < OPEN) {
      return { open: false, text: 'Closed · opens 9AM' };
    }
    for (var ahead = 1; ahead < 8; ahead++) {
      var next = (day + ahead) % 7;
      if (next >= 1 && next <= 5) {
        return { open: false, text: 'Closed · opens ' + DAY[next] + ' 9AM' };
      }
    }
    return { open: false, text: 'Closed' };
  }

  var line = statusLine();
  document.querySelectorAll('[data-status]').forEach(function (el) {
    var label = el.querySelector('.status__text');
    if (label) label.textContent = line.text;
    el.classList.toggle('is-shut', !line.open);
  });

  var today = shopClock().weekday;
  var row = document.querySelector('.hrtable tr[data-day="' + today + '"]');
  if (row) row.classList.add('is-today');

  /* ----------------------------------------------------------------- year --- */

  document.querySelectorAll('[data-year]').forEach(function (el) {
    el.textContent = String(new Date().getFullYear());
  });
})();
