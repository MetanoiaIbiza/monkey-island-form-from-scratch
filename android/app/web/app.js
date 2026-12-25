// Only in the Android app: android/build.py puts this script before all others of the page.
(function () {
  var $ = function (id) { return document.getElementById(id); };

  // The saved game lies in a file of the app (Keep.java), and that is the one that counts. The storage of the page is filled from it at every start, because the web view writes it to the phone only now and then.
  var keep = window.AppKeep;
  if (keep) {
    var P = Storage.prototype, set = P.setItem, drop = P.removeItem, clear = P.clear, kept = {}, mine = function (s) { return s === window.localStorage; };
    try { kept = JSON.parse(keep.all()); clear.call(localStorage); } catch (e) {}
    Object.keys(kept).forEach(function (k) { try { set.call(localStorage, k, decodeURIComponent(kept[k])); } catch (e) {} });
    P.setItem = function (k, v) { if (mine(this)) try { keep.put(String(k), encodeURIComponent(v)); } catch (e) {} set.call(this, k, v); };
    P.removeItem = function (k) { if (mine(this)) keep.drop(String(k)); drop.call(this, k); };
    P.clear = function () { if (mine(this)) Object.keys(this).forEach(function (k) { keep.drop(k); }); clear.call(this); };
  }

  // The back button of the phone (Play.java). In the game it does what the Escape key does on a computer: skip the film, close what is open, pause.
  // On the title screen, or while the island is still loading, the app steps into the background.
  window.appBack = function () {
    var I = window.INTRO || {}, title = $('title'), box = $('loader').classList, loading = !box.contains('done');
    if (loading && box.contains('says')) return 'leave';      // the message that the island could not be loaded
    if (!I.on && !I.again && (loading || !title.hidden)) return 'leave';
    var el = document.activeElement; if (el && /^(INPUT|TEXTAREA)$/.test(el.tagName)) el.blur();
    (document.activeElement || document.body).dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', keyCode: 27, which: 27, bubbles: true, cancelable: true }));
    return 'stay';
  };

  // The keyboard makes the page smaller: the field that is being filled in stays in sight
  addEventListener('resize', function () {
    var el = document.activeElement; if (el && el.tagName === 'INPUT') setTimeout(function () { el.scrollIntoView({ block: 'center' }); }, 60);
  });
})();
