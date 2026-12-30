// Only in the Android app: android/build.py puts this script before all others of the page.
(function () {
  var $ = function (id) { return document.getElementById(id); };

  // The saved game lies in a file of the app (Keep.java), and that is the one that counts. The storage of the page is filled from it at every start, because the web view writes it to the phone only now and then.
  var keep = window.AppKeep;
  if (keep) {
    var P = Storage.prototype, set = P.setItem, drop = P.removeItem, clear = P.clear, kept = {}, mine = function (s) { return s === window.localStorage; };
    try { kept = JSON.parse(keep.all()); clear.call(localStorage); } catch (e) {}
    Object.keys(kept).forEach(function (k) { try { set.call(localStorage, k, decodeURIComponent(kept[k])); } catch (e) {} });
    // Android has closed the page in the middle of the game, mostly because memory was short: it goes on where it was. The mark is the one main.js sets when the graphics chip has lost the picture
    try { if (keep.again()) { var game = JSON.parse(localStorage.getItem('esvedra-3d-v1')); game.back = Date.now(); set.call(localStorage, 'esvedra-3d-v1', JSON.stringify(game)); } } catch (e) {}
    addEventListener('DOMContentLoaded', function () { var t = $('title'); new MutationObserver(function () { keep.playing(t.hidden); }).observe(t, { attributes: true, attributeFilter: ['hidden'] }); });
    P.setItem = function (k, v) { if (mine(this)) try { keep.put(String(k), encodeURIComponent(v)); } catch (e) {} set.call(this, k, v); };
    P.removeItem = function (k) { if (mine(this)) keep.drop(String(k)); drop.call(this, k); };
    P.clear = function () { if (mine(this)) Object.keys(this).forEach(function (k) { keep.drop(k); }); clear.call(this); };
  }

  // The back button of the phone (Play.java). In the game it does what the Escape key does on a computer: skip the film, close what is open, pause.
  // On the title screen, or while the island is still loading and no film runs (any more), the app steps into the background.
  window.appBack = function () {
    var I = window.INTRO || {}, film = I.stage || {}, title = $('title'), box = $('loader').classList, loading = !box.contains('done');
    if (loading && (box.contains('says') || film.mode !== 'film' || film.jumped)) return 'leave';      // says: the message that the island could not be loaded. jumped: the film has been skipped
    if (!I.on && !I.again && (loading || !title.hidden)) return 'leave';
    var el = document.activeElement; if (el && /^(INPUT|TEXTAREA)$/.test(el.tagName)) el.blur();
    (document.activeElement || document.body).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', keyCode: 27, which: 27, bubbles: true, cancelable: true }));
    return 'stay';
  };

  // main.js has stopped before the island was there, mostly because the phone cannot draw it: say so at once instead of loading for ever
  addEventListener('error', function (e) {
    var box = $('loader'), gl = null; if (!e.error || !/\/main\.js/.test(e.error.stack) || !box || box.classList.contains('done') || !window.loadFailed) return;
    loadFailed(); try { gl = document.createElement('canvas').getContext('webgl2'); } catch (x) {}
    if (!gl) $('lmsg').textContent = (window.INTRO || {}).lang === 'es' ? 'Este móvil no puede dibujar la isla: su «Android System WebView» no permite gráficos 3D (WebGL 2).' : 'This phone cannot draw the island: its “Android System WebView” does not allow 3D graphics (WebGL 2).';
  });

  // Who made what, and the licences: the game sums it up in one line of the settings, here is all of it
  addEventListener('DOMContentLoaded', function () {
    var line = document.querySelector('#settings [data-t="QU.credits"]'), box = document.createElement('details'), style = document.createElement('style'); if (!line) return;
    var add = function (parent, tag, text) { var e = document.createElement(tag); if (text) e.textContent = text; parent.append(e); return e; }, load = function (file) { return fetch(file).then(function (r) { return r.ok ? r.text() : Promise.reject(r.status); }); };
    style.textContent = '.thanks{margin:8px 0 0}.thanks summary{min-height:44px;padding:11px 0;box-sizing:border-box;cursor:pointer;color:var(--ink);font-weight:500;font-size:19px}.thanks p,.thanks pre{margin:0 0 10px;overflow-wrap:anywhere}.thanks pre{white-space:pre-wrap;font:inherit;font-size:15px}.thanks h3{font-size:19px;margin:16px 0 8px}html[lang=es] .thanks [lang=en],html:not([lang=es]) .thanks [lang=es]{display:none}';
    document.head.append(style); box.className = 'small thanks'; box.innerHTML = '<summary><span lang="en">Credits and licences</span><span lang="es">Créditos y licencias</span></summary>'; line.after(box);
    box.addEventListener('toggle', function () {
      if (box.dataset.full) return; box.dataset.full = 1; var list = add(box, 'div');
      load('CREDITS.txt').then(function (text) {
        // The file is a table made of spaces: a name in front, what follows it in line with the first text. Here every entry becomes a paragraph
        var last = null, lines = text.split('\n'); lines.forEach(function (l, i) {
          var m = /^(\S.*?)\s{2,}(\S.*)$/.exec(l), next = lines[i + 1] || '';
          if (!l.trim() || /^[=-]{3,}$/.test(l)) return;
          if (/^\s/.test(l) && last) return void last.append(' ' + l.trim());
          if (/^[=-]{3,}$/.test(next)) { last = null; add(list, 'h3', l); return; }
          last = add(list, 'p'); if (m || /^\s+\S/.test(next)) { add(last, 'b', m ? m[1] : l); if (m) last.append(' ' + m[2]); } else last.append(l);
        });
        [['three.js', 'lib/three/LICENSE.txt'], ['meshoptimizer', 'lib/three/meshoptimizer-LICENSE.txt'], ['Pirata One', 'assets/fonts/OFL-PirataOne.txt'], ['Grenze', 'assets/fonts/OFL-Grenze.txt'], ['Vedra Text (IM FELL Great Primer)', 'media/vedra-text-OFL.txt']].forEach(function (x) {
          var d = add(list, 'details'); add(d, 'summary', x[0]); load(x[1]).then(function (t) { add(d, 'pre', t.trim()); });
        });
      }).catch(function () { delete box.dataset.full; list.remove(); });
    });
  });

  // The keyboard makes the page smaller: the field that is being filled in stays in sight, above the button that always lies at the bottom of the form
  addEventListener('resize', function () {
    var el = document.activeElement; if (el && el.tagName === 'INPUT') setTimeout(function () {
      el.scrollIntoView({ block: 'center' });
      var end = document.querySelector('#duo .end'), over = end && end.offsetParent ? el.getBoundingClientRect().bottom + 6 - end.getBoundingClientRect().top : 0; if (over > 0) end.parentNode.scrollTop += over;
    }, 60);
  });
})();
