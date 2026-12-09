/* The quest map: click a place, its card opens, and the little cat walks there. */
(function () {
  var realm = document.querySelector('.realm');
  if (!realm) return;

  var stage = realm.querySelector('.map-stage');
  var scroller = realm.querySelector('.map-scroll');
  var spots = [].slice.call(realm.querySelectorAll('.spot'));
  var cards = spots.map(function (s) { return document.getElementById(s.hash.slice(1)); });
  var cat = realm.querySelector('.traveller');
  var nav = realm.querySelector('.card-nav');
  var count = realm.querySelector('.card-count');
  var narrow = window.matchMedia('(max-width: 959px)');
  var calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  var current = -1;
  var walkTimer;

  realm.classList.add('is-live');
  nav.hidden = false;

  function placeCat(walk) {
    var label = spots[current].querySelector('.spot-label');
    var box = stage.getBoundingClientRect();
    var tag = label.getBoundingClientRect();
    var w = cat.offsetWidth, h = cat.offsetHeight;
    var x = tag.left - box.left - w - 4;
    if (x < 4) x = tag.right - box.left + 4;
    var y = tag.top - box.top + (tag.height - h) / 2;
    var before = parseFloat(cat.style.left);

    cat.classList.toggle('still', !walk || calm.matches);
    if (walk && !calm.matches) {
      cat.classList.toggle('facing-left', x < before);
      cat.classList.add('walking');
      clearTimeout(walkTimer);
      walkTimer = setTimeout(function () { cat.classList.remove('walking'); }, 950);
    }
    cat.style.left = x + 'px';
    cat.style.top = y + 'px';
  }

  function show(i, how) {
    how = how || {};
    i = (i + spots.length) % spots.length;
    var first = current < 0;
    current = i;
    spots.forEach(function (s, k) {
      if (k === i) s.setAttribute('aria-current', 'true');
      else s.removeAttribute('aria-current');
    });
    cards.forEach(function (c, k) { c.hidden = k !== i; });
    count.textContent = (i + 1) + ' of ' + spots.length;
    placeCat(!first);
    if (scroller.scrollWidth > scroller.clientWidth) {
      var spot = spots[i].getBoundingClientRect(), view = scroller.getBoundingClientRect();
      scroller.scrollTo({
        left: scroller.scrollLeft + spot.left + spot.width / 2 - view.left - view.width / 2,
        behavior: first || calm.matches ? 'auto' : 'smooth'
      });
    }
    if (how.focus) cards[i].focus({ preventScroll: true });
    if (how.scroll && narrow.matches) {
      cards[i].scrollIntoView({ block: 'nearest', behavior: calm.matches ? 'auto' : 'smooth' });
    }
  }

  spots.forEach(function (s, k) {
    s.addEventListener('click', function (e) {
      e.preventDefault();
      show(k, { focus: e.detail === 0, scroll: true });
    });
  });

  nav.addEventListener('click', function (e) {
    var b = e.target.closest('button');
    if (b) show(current + Number(b.getAttribute('data-step')));
  });

  window.addEventListener('resize', function () { placeCat(false); });

  var start = cards.findIndex(function (c) { return '#' + c.id === location.hash; });
  show(start < 0 ? 0 : start);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { placeCat(false); });
})();
