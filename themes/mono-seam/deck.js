/* SEAM / 隙光 — one-take page transition
   A normal page turn: elements that exist on both pages (matched by data-k,
   the same role names the PPTX shapes use) glide from their old position to
   the new one; everything else fades in place. No camera, no zoom, no
   staggered entrances. No dependencies. No network. Original implementation. */
(function () {
  'use strict';

  document.documentElement.classList.add('js');

  var doc = document.documentElement;
  var body = document.body;
  var deck = document.getElementById('deck');
  var stage = document.getElementById('stage');
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var N = slides.length;
  if (!N || !deck || !stage) return;

  var params = new URLSearchParams(window.location.search);
  var STILL = params.get('still') === '1' || params.get('still') === 'true';
  var reduceQuery = params.get('motion') === 'off';
  var reduceMedia = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

  var W = 1600;
  var H = 900;
  var DURATION = 640; // one normal page turn, in ms
  var EASE = 'cubic-bezier(0.22, 0.61, 0.36, 1)';
  var canAnimate = typeof Element !== 'undefined' && typeof Element.prototype.animate === 'function';

  var index = -1;
  var moving = false;
  var anims = [];
  var timer = 0;
  var motionOn = !(reduceQuery || (reduceMedia && reduceMedia.matches));
  var motionOverride = reduceQuery;
  var hudTimer = 0;
  var lastWheel = 0;
  var wheelAcc = 0;
  var pointerStart = null;

  var announcer = document.getElementById('sr-status');
  var hudCount = document.getElementById('hud-count');
  var progress = document.getElementById('hud-progress');
  var btnPrev = document.getElementById('btn-prev');
  var btnNext = document.getElementById('btn-next');
  var btnFull = document.getElementById('btn-full');
  var segs = [];

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function pad2(n) { return n < 10 ? '0' + n : String(n); }

  function fit() {
    var s = Math.min(window.innerWidth / W, window.innerHeight / H);
    stage.style.setProperty('--fit', String(Math.max(0.05, s)));
  }

  // Keep the split-page list clear of a body that runs to four lines.
  function layoutSplits() {
    var splits = document.querySelectorAll('.split');
    for (var k = 0; k < splits.length; k++) {
      var bodyEl = splits[k].querySelector('.split-body');
      var listEl = splits[k].querySelector('.split-list');
      if (!bodyEl || !listEl) continue;
      var bottom = bodyEl.offsetTop + bodyEl.offsetHeight;
      listEl.style.top = Math.max(462, Math.ceil(bottom + 24)) + 'px';
    }
  }

  if (STILL) body.classList.add('still');
  doc.setAttribute('data-motion', motionOn ? 'on' : 'off');

  for (var si = 0; si < N; si++) {
    var seg = document.createElement('span');
    seg.className = 'seg';
    seg.setAttribute('aria-hidden', 'true');
    progress.appendChild(seg);
    segs.push(seg);
  }

  function writeHash(i) {
    try {
      var next = window.location.pathname + window.location.search + '#' + (i + 1);
      window.history.replaceState(null, '', next);
    } catch (err) { /* file:// on restrictive browsers */ }
  }

  // Update everything that describes the current page (HUD, ARIA, hash)
  // without touching slide visibility — slide classes are set by the caller.
  function syncChrome(i) {
    body.setAttribute('data-tone', slides[i].getAttribute('data-tone') || 'light');
    if (hudCount) hudCount.textContent = pad2(i + 1) + ' / ' + pad2(N);
    for (var j = 0; j < segs.length; j++) {
      segs[j].className = 'seg' + (j === i ? ' on' : (j < i ? ' done' : ''));
    }
    if (progress) progress.setAttribute('aria-valuenow', String(i + 1));
    if (btnPrev) btnPrev.disabled = i === 0;
    if (btnNext) btnNext.disabled = i === N - 1;
    if (announcer) {
      var title = slides[i].getAttribute('data-title') || '';
      announcer.textContent = '第 ' + (i + 1) + ' 页，共 ' + N + ' 页' + (title ? '：' + title : '');
    }
    writeHash(i);
  }

  function showInstant(i) {
    index = i;
    for (var k = 0; k < N; k++) {
      var s = slides[k];
      var on = k === i;
      s.classList.toggle('is-active', on);
      s.classList.remove('is-leaving');
      s.setAttribute('aria-hidden', on ? 'false' : 'true');
      if (on) s.removeAttribute('inert');
      else s.setAttribute('inert', '');
    }
    syncChrome(i);
  }

  function finishMorph() {
    if (timer) {
      window.clearTimeout(timer);
      timer = 0;
    }
    for (var i = 0; i < anims.length; i++) {
      try { anims[i].cancel(); } catch (err) { /* already gone */ }
    }
    anims = [];
    for (var k = 0; k < N; k++) {
      if (slides[k].classList.contains('is-leaving')) slides[k].classList.remove('is-leaving');
    }
    moving = false;
  }

  // Page turn: the new page sits on top of the old one. Shared elements
  // start where they were on the old page and glide to their new place;
  // unshared elements fade; the old page fades out underneath.
  function morph(from, to) {
    var oldS = slides[from];
    var newS = slides[to];

    // 1. Record where each shared role sat on the page we are leaving.
    var oldRects = {};
    var oldEls = oldS.querySelectorAll('[data-k]');
    for (var a = 0; a < oldEls.length; a++) {
      var oldRole = oldEls[a].getAttribute('data-k');
      if (!(oldRole in oldRects)) oldRects[oldRole] = oldEls[a].getBoundingClientRect();
    }

    // 2. Switch the deck to the new page.
    index = to;
    for (var k = 0; k < N; k++) {
      var s = slides[k];
      var on = k === to;
      if (k === from) {
        s.classList.remove('is-active');
        s.classList.add('is-leaving');
      } else {
        s.classList.toggle('is-active', on);
        s.classList.remove('is-leaving');
      }
      s.setAttribute('aria-hidden', on ? 'false' : 'true');
      if (on) s.removeAttribute('inert');
      else s.setAttribute('inert', '');
    }
    syncChrome(to);

    var scale = (stage.getBoundingClientRect().width / W) || 1;
    var local = [];
    function play(el, frames, opts) { local.push(el.animate(frames, opts)); }

    // New background dissolves in over the old page first, so the new
    // content settles onto a clean surface instead of over the old text.
    var newBg = newS.querySelector('.slide-bg');
    if (newBg) {
      play(newBg, [{ opacity: 0 }, { opacity: 1 }], {
        duration: Math.round(DURATION * 0.55), easing: 'ease-out', fill: 'both'
      });
    }

    // New content.
    var newEls = newS.querySelectorAll('[data-k]');
    for (var b = 0; b < newEls.length; b++) {
      var el = newEls[b];
      var role = el.getAttribute('data-k');
      var o = oldRects[role];
      if (o) {
        var nr = el.getBoundingClientRect();
        var dx = (o.left - nr.left) / scale;
        var dy = (o.top - nr.top) / scale;
        if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) {
          // Same place on both pages: crossfade in place.
          play(el, [{ opacity: 0 }, { opacity: 1 }], {
            duration: Math.round(DURATION * 0.5), delay: Math.round(DURATION * 0.2), easing: 'ease-out', fill: 'both'
          });
        } else {
          // Related element: glide from its old position to its new one.
          play(el, [
            { transform: 'translate(' + dx.toFixed(2) + 'px,' + dy.toFixed(2) + 'px)', opacity: 0 },
            { transform: 'translate(0px,0px)', opacity: 1 }
          ], { duration: DURATION, easing: EASE, fill: 'both' });
        }
      } else {
        // Nothing in common: a plain fade after the old page has cleared.
        play(el, [{ opacity: 0 }, { opacity: 1 }], {
          duration: Math.round(DURATION * 0.5), delay: Math.round(DURATION * 0.3), easing: 'ease-out', fill: 'both'
        });
      }
    }

    // Old content fades in place.
    for (var c = 0; c < oldEls.length; c++) {
      play(oldEls[c], [{ opacity: 1 }, { opacity: 0 }], {
        duration: Math.round(DURATION * 0.4), easing: 'ease-in', fill: 'both'
      });
    }

    anims = local;
    moving = true;
    timer = window.setTimeout(finishMorph, DURATION + 30);
  }

  function goTo(rawTarget, opts) {
    opts = opts || {};
    var target = clamp(rawTarget, 0, N - 1);
    if (moving) finishMorph();
    if (STILL || !motionOn || opts.instant || !canAnimate || index < 0) {
      showInstant(target);
      return;
    }
    if (target === index) return;
    morph(index, target);
  }

  function setMotion(on, announce) {
    motionOn = !!on;
    doc.setAttribute('data-motion', motionOn ? 'on' : 'off');
    if (!motionOn && moving) finishMorph();
    if (announce && announcer) announcer.textContent = motionOn ? '动效已开启' : '动效已关闭，将直接切换页面';
  }

  function hudShow() {
    if (STILL) return;
    body.classList.add('hud-on');
    window.clearTimeout(hudTimer);
    hudTimer = window.setTimeout(function () {
      var hover = document.querySelector('.hud:hover');
      var focus = document.activeElement && document.activeElement.closest ? document.activeElement.closest('.hud') : null;
      if (!hover && !focus) body.classList.remove('hud-on');
    }, 2800);
  }

  function toggleFullscreen() {
    var root = document.documentElement;
    if (!document.fullscreenElement) {
      if (root.requestFullscreen) root.requestFullscreen().catch(function () {});
    } else if (document.exitFullscreen) {
      document.exitFullscreen().catch(function () {});
    }
  }

  function syncFullscreenLabel() {
    if (!btnFull) return;
    var on = !!document.fullscreenElement;
    var label = on ? '退出全屏' : '进入全屏';
    btnFull.setAttribute('aria-label', label);
    btnFull.setAttribute('title', label);
  }

  function step(dir) { goTo(index + dir); }

  // Controls
  if (btnPrev) btnPrev.addEventListener('click', function () { step(-1); hudShow(); });
  if (btnNext) btnNext.addEventListener('click', function () { step(1); hudShow(); });
  if (btnFull) btnFull.addEventListener('click', function () { toggleFullscreen(); hudShow(); });
  document.addEventListener('fullscreenchange', function () { syncFullscreenLabel(); fit(); hudShow(); });
  syncFullscreenLabel();

  // Keyboard
  window.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key;
    var onButton = e.target && e.target.closest && e.target.closest('button');
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'PageDown' || k === ' ' || k === 'Spacebar') {
      if (k === ' ' && onButton) return;
      e.preventDefault();
      step(1);
    } else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp') {
      e.preventDefault();
      step(-1);
    } else if (k === 'Home') {
      e.preventDefault();
      goTo(0);
    } else if (k === 'End') {
      e.preventDefault();
      goTo(N - 1);
    } else if (k === 'm' || k === 'M') {
      motionOverride = true;
      setMotion(!motionOn, true);
    } else if (k === 'f' || k === 'F') {
      toggleFullscreen();
    } else {
      return;
    }
    hudShow();
  }, true);

  // Wheel / trackpad — one page per gesture, matched to the page-turn length.
  window.addEventListener('wheel', function (e) {
    if (STILL || e.ctrlKey) return;
    if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
    var now = performance.now();
    if (now - lastWheel < 620) return;
    wheelAcc += e.deltaY;
    if (Math.abs(wheelAcc) >= 42) {
      e.preventDefault();
      lastWheel = now;
      var dir = wheelAcc > 0 ? 1 : -1;
      wheelAcc = 0;
      step(dir);
      hudShow();
    } else {
      e.preventDefault();
    }
  }, { passive: false });

  // Touch swipe
  deck.addEventListener('pointerdown', function (e) {
    if (e.pointerType === 'touch') pointerStart = { x: e.clientX, y: e.clientY };
  }, { passive: true });

  deck.addEventListener('pointerup', function (e) {
    if (!pointerStart || e.pointerType !== 'touch') return;
    var dx = e.clientX - pointerStart.x;
    var dy = e.clientY - pointerStart.y;
    pointerStart = null;
    if (Math.abs(dx) > 56 && Math.abs(dx) > Math.abs(dy) * 1.35) step(dx < 0 ? 1 : -1);
  }, { passive: true });

  deck.addEventListener('pointercancel', function () { pointerStart = null; }, { passive: true });

  // HUD reveal
  window.addEventListener('pointermove', hudShow, { passive: true });
  window.addEventListener('pointerdown', hudShow, { passive: true });
  document.addEventListener('focusin', function (e) {
    if (e.target && e.target.closest && e.target.closest('.hud')) hudShow();
  });

  // Reduced-motion changes at OS level (unless the viewer pressed M)
  if (reduceMedia) {
    var onMedia = function (ev) {
      if (!motionOverride) setMotion(!ev.matches, false);
    };
    if (reduceMedia.addEventListener) reduceMedia.addEventListener('change', onMedia);
    else if (reduceMedia.addListener) reduceMedia.addListener(onMedia);
  }

  // Deep links: #7, ?slide=7
  window.addEventListener('hashchange', function () {
    var n = parseInt((window.location.hash || '').replace('#', ''), 10);
    if (!isNaN(n) && n >= 1 && n <= N) goTo(n - 1);
  });

  window.addEventListener('resize', fit);
  window.addEventListener('orientationchange', fit);

  // Init
  fit();
  layoutSplits();
  var qSlide = parseInt(params.get('slide') || '0', 10);
  var hSlide = parseInt((window.location.hash || '').replace('#', ''), 10);
  var start = clamp((qSlide || hSlide || 1) - 1, 0, N - 1);
  showInstant(start);
  if (!STILL) hudShow();
})();
