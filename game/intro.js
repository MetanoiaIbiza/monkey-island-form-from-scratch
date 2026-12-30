// The short film that runs while the island loads: player, sound, lettering, and the way from its last picture into the title of the game.
// An ordinary script: it runs before main.js and three.js are there and needs neither. The few lines in front of the loader (index.html) have already chosen the way
// (I.way: 'film', 'still' for reduced motion, saved data and everybody who comes back within ten minutes of playing, 'quick' for hot reload and tests) and asked for the first seconds of the film (I.first).
// main.js talks to it through window.INTRO: on, hold, load(p), ready(), change({...}), quit(), logo(lang), replay(), trouble(on)
(() => {
  const D = document, W = window, I = W.INTRO = W.INTRO || { way: 'quick', set: {}, lang: 'en', shape: 'p' }, Q = new URLSearchParams(location.search);
  const LOOP = 12, LEN = 8, BAR = 2, HIT = 9.4, M = 'media/', RATIO = { p: 1080 / 1920, o: 1, l: 1920 / 1080 };
  // the pieces of the film: [begins at second, bytes]; written by parts/page/install.py
  const FILM = /*FILM*/{p:{webm:[[0.0,940733],[4.0,1312654],[8.0,1328519],[12.0,2069932]],mp4:[[0.0,996604],[4.0,1417071],[8.0,1671917],[12.0,1766546]]},o:{webm:[[0.0,929200],[4.0,1165512],[8.0,1483722],[12.0,2078092]],mp4:[[0.0,966161],[4.0,1284299],[8.0,1690995],[12.0,1918800]]},l:{webm:[[0.0,835389],[4.0,1226879],[8.0,1389958],[12.0,2193987]],mp4:[[0.0,855976],[4.0,1398207],[8.0,1632267],[12.0,2002154]]}}/*END*/;
  const WIDE = /*WIDE*/'_w'/*END*/;      // '_w' when there is a set of letters lit from the left for wide windows
  const TXT = { en: { skip: 'Skip', close: 'Close', film: 'Intro film', hear: 'Tap for sound' }, es: { skip: 'Saltar', close: 'Cerrar', film: 'Película de introducción', hear: 'Toca para activar el sonido' } };
  const SKEY = 'esvedra-settings', read = () => { try { return JSON.parse(localStorage.getItem(SKEY)) || {}; } catch (e) { return {}; } }, keep = o => { try { localStorage.setItem(SKEY, JSON.stringify(Object.assign(read(), o))); } catch (e) { /* storage is forbidden: the film is simply shown again */ } };
  const el = (tag, cls, parent, html) => { const e = D.createElement(tag); if (cls) e.className = cls; if (html) e.innerHTML = html; if (parent) parent.append(e); return e; };
  const shapeNow = () => { const r = innerWidth / Math.max(1, innerHeight); return r < .62 ? 'p' : r < 1.45 ? 'o' : 'l'; };
  const wait = ms => new Promise(r => setTimeout(r, ms)), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), clock = () => performance.now() / 1000, calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fade = (e, from, to, ms, o = {}) => e.animate([{ opacity: from }, { opacity: to }], { duration: ms, fill: 'both', easing: 'ease-in-out', ...o });
  const video = parent => { const v = el('video', 'fv', parent); v.muted = v.defaultMuted = v.playsInline = true; v.setAttribute('muted', ''); v.setAttribute('playsinline', ''); v.preload = 'auto'; v.tabIndex = -1; v.disablePictureInPicture = true; v.disableRemotePlayback = true; v.setAttribute('aria-hidden', 'true'); return v; };
  const empty = v => { try { v.pause(); v.removeAttribute('src'); v.srcObject = null; v.load(); } catch (e) { /* already gone */ } v.remove(); };

  /* ================= two ways to play the file; both know the same words: start, time, run, toLoop, tick, stop ================= */
  // 1. One video that is fed piece by piece. It starts with the first bytes, needs no answers to range requests and only one decoder; the eight seconds of the loop are added again and again, so there is no seam at all
  function stream(v, o) {
    const MS = W.ManagedMediaSource || W.MediaSource, ms = new MS(), url = URL.createObjectURL(ms), list = FILM[o.shape][o.ext], last = list.length - 1, q = [], jobs = [], halt = []; let sb = null, dead = false, lap = null, end = 0, slip = 0, idle = 0;
    const EPS = .0005;      // a first picture that lands a hair before second 0 would be thrown away, and with it everything up to the next key picture
    const E = { kind: 'stream', bytes: 0, rate: 0, got: [], fail: () => { } }, seen = [];
    const pump = () => {
      if (dead || !sb || sb.updating || ms.readyState !== 'open' || !q.length) return; const [data, at] = q[0];
      try { if (at !== null) { sb.abort(); sb.timestampOffset = at; } sb.appendBuffer(data); q.shift(); }
      catch (e) { if (e.name === 'QuotaExceededError' && v.currentTime > 4) { try { sb.remove(0, v.currentTime - 2); } catch (x) { /* next time */ } } else { dead = true; E.fail(e); } }
    };
    ms.addEventListener('sourceopen', () => { if (sb || dead) return; try { sb = ms.addSourceBuffer(o.type); sb.addEventListener('updateend', pump); sb.addEventListener('error', () => { if (!dead) { dead = true; E.fail(new Error('sourcebuffer')); } }); pump(); } catch (e) { dead = true; E.fail(e); } });
    v.src = url;
    // how fast the line is: the best six tenths of a second, because every connection starts slowly (a shorter time takes a burst for a fast line, then the film would hold up the island)
    const note = n => { E.bytes += n; const t = clock(); if (!born) born = t; seen.push([t, n]); let sum = 0, i = seen.length - 1; for (; i > 0 && t - seen[i][0] < .6; i--) sum += seen[i][1]; if (t - seen[i][0] > .5) E.rate = Math.max(E.rate, sum * 8 / (t - seen[i][0])); };
    // the whole line: the film and everything else that has arrived since its first byte (scripts, fonts). What the film gets beside them says too little about the line
    let born = 0, best = 0; E.line = () => { const t = clock() - born; if (!born || t < .4) return 0; let n = E.bytes; for (const e of performance.getEntriesByType('resource')) { const a = e.responseStart / 1000, z = e.responseEnd / 1000; if (a > 0 && z > born && !e.name.includes('/intro_')) n += (e.encodedBodySize || 0) * (z - Math.max(a, born)) / Math.max(.001, z - a); } return best = Math.max(best, n * 8 / t); };
    // one piece after the other
    const piece = (i, priority) => jobs[i] = jobs[i] || (async () => {
      const at = list[i][0] - (list[i][2] || 0) + EPS, c = halt[i] = new AbortController(), parts = [], asked = clock(); let first = true, r = i === 0 && o.first ? await o.first : await fetch(`${M}intro_${o.shape}_${i}.${o.ext}`, { priority, signal: c.signal }); if (i === 0 && o.first && (!r || !r.ok)) throw new Error('first'); if (!r.ok) throw new Error(r.status);
      const put = d => { if (dead) return; q.push([d, first ? at : null, i]); first = false; if (i === list.length - 1) parts.push(d); pump(); };
      if (r.body && r.body.getReader) { const rd = r.body.getReader(); c.signal.addEventListener('abort', () => rd.cancel().catch(() => { })); for (; ;) { const { done, value } = await rd.read(); if (done || dead || c.signal.aborted) break; note(value.length); put(value); } } else { const b = new Uint8Array(await r.arrayBuffer()); note(b.length); put(b); }
      if (c.signal.aborted) throw new Error('stopped'); if (i === list.length - 1) { const whole = await new Blob(parts).arrayBuffer(); slip = list[i][2] || 0; end = LOOP + LEN; lap = whole; } E.got[i] = true; E.share = list[i][1] * 8 / Math.max(.05, clock() - asked);
    })();
    // the first four seconds at once, every other piece when the stock gets low (twice the time the last one needed beside the files of the island, and enough for a phone that is busy); in between the island has the line for itself. A fast line, or the files of the island are all there (hurry): everything at once, before the island keeps the page busy for seconds
    const all = async () => { await piece(0, 'high'); if (E.first) E.first(); for (let i = 1; i < list.length; i++) { for (; ;) { if (dead || E.stopped) return; const need = list[i][1] * 8 / Math.max(1e5, Math.min(E.rate || 1e9, E.share || 1e9)); if (E.hurry || need < .4 || E.ahead() < Math.max(4.6, need * 2 + 2.5)) break; await wait(120); } await piece(i, 'high'); } };
    E.start = () => { all().catch(e => { if (!dead && !E.stopped && e.message !== 'stopped') E.fail(e); }); };
    E.ahead = () => { const b = v.buffered, t = v.currentTime; if (t < .05 && b.length && b.start(0) > .1 && b.start(0) < 2 && !v.seeking) v.currentTime = b.start(0) + .01; for (let i = 0; i < b.length; i++) if (t >= b.start(i) - .15 && t < b.end(i)) return b.end(i) - t; return 0; };
    E.time = () => { const t = v.currentTime; return t < LOOP ? t : LOOP + (t - LOOP) % LEN; }; E.total = () => v.currentTime;
    E.run = () => v.play(); E.looped = () => !!lap;
    E.pause = () => { E.stopped = true; for (let i = 0; i < list.length; i++) if (halt[i] && !E.got[i]) { halt[i].abort(); jobs[i] = null; } };
    E.loadLoop = () => { E.stopped = true; for (let i = 0; i < list.length - 1; i++) if (halt[i] && !E.got[i]) halt[i].abort(); for (let k = q.length - 1; k >= 0; k--) if (q[k][2] !== last) q.splice(k, 1); return piece(last, 'low'); };      // (the loop itself may already be waiting in the queue when a phone is busy: it stays)
    E.lapTime = () => list[list.length - 1][1] * 8 / Math.max(1e5, E.rate);      // seconds the line needs for the loop
    E.toLoop = async () => { if (!lap) return false; const b = v.buffered; let there = q.some(e => e[2] === last); for (let i = 0; i < b.length; i++) if (b.start(i) < LOOP + .1 && b.end(i) > LOOP + .5) there = true; if (!there) { q.push([lap, LOOP - slip + EPS, last]); pump(); } if (v.currentTime < LOOP) await new Promise(r => { v.addEventListener('seeked', r, { once: true }); v.currentTime = LOOP + .001; setTimeout(r, 1500); }); return true; };
    E.tick = () => {
      // a hole in the stock (a piece that was cut badly) is stepped over, or the film would stand still for ever
      if (!dead && !v.paused && v.readyState < 3 && v.currentTime > .1) { const b = v.buffered, t = v.currentTime; for (let i = 0; i < b.length; i++) if (b.start(i) > t && b.start(i) - t < .8) { v.currentTime = b.start(i) + .01; break; } }
      if (dead || !lap || !sb) return;
      // an iPhone may throw stock away when its memory is short: the loop is laid down again where we are
      if (!v.paused && v.readyState < 3 && v.currentTime >= LOOP && !sb.updating && !q.length) { if (++idle > 7) { idle = 0; end = LOOP + Math.floor((v.currentTime - LOOP) / LEN) * LEN; } } else idle = 0;
      while (end - v.currentTime < LEN * 2.5 && end - v.currentTime > -LEN) { q.push([lap, end - slip + EPS, last]); end += LEN; } if (!sb.updating && !q.length && v.currentTime > LOOP + LEN * 2) { const b = v.buffered; if (b.length && b.start(0) < v.currentTime - LEN) try { sb.remove(0, v.currentTime - LEN / 2); } catch (e) { /* next time */ } } pump();
    };
    E.stop = () => { dead = true; halt.forEach(c => c.abort()); lap = null; q.length = 0; empty(v); URL.revokeObjectURL(url); };
    return E;
  }
  // 2. Browsers without MediaSource (older iPhones): two videos of the same file change roles at second 20. If the host does not answer range requests, the file is loaded into the memory first. The whole film lies there only as H.264, whichever kind the pieces for streaming are
  function pair(v, o) {
    const file = `${M}intro_${o.shape}.mp4`, stopper = new AbortController(); let a = v, b = null, url = '', dead = false, busy = false, solo = !!o.solo, laps = 0, blob = '', timer = 0; const E = { kind: 'pair', rate: 0, bytes: 0, left: 99, fail: () => { }, lapTime: () => E.left };
    E.start = async () => {
      try {
        const r = await fetch(file, { headers: { Range: 'bytes=0-1' }, signal: stopper.signal }), part = r.status === 206; if (part) { url = file; if (r.body) r.body.cancel().catch(() => { }); }
        else { if (!r.ok) throw new Error(r.status); const t0 = clock(), parts = [], size = o.weight / 8; const note = n => { E.bytes += n; const t = Math.max(.05, clock() - t0); E.rate = E.bytes * 8 / t; E.left = Math.max(0, size - E.bytes) * 8 / E.rate; }; if (r.body && r.body.getReader) { const rd = r.body.getReader(); for (; ;) { const { done, value } = await rd.read(); if (done || dead) break; parts.push(value); note(value.length); } } else { const b = await r.arrayBuffer(); parts.push(b); note(b.byteLength); } if (dead) return; E.left = 0; url = blob = URL.createObjectURL(new Blob(parts, { type: 'video/mp4' })); }
        if (dead) return; a.src = url; a.load(); if (E.first) E.first();
      } catch (e) { if (!dead) E.fail(e); }
    };
    E.ahead = () => { const r = a.buffered, t = a.currentTime; for (let i = 0; i < r.length; i++) if (t >= r.start(i) - .1 && t < r.end(i)) return r.end(i) - t; return a.readyState > 3 ? 9 : 0; };
    E.time = () => { const t = a.currentTime; return t < LOOP ? t : LOOP + (t - LOOP) % LEN; }; E.total = () => a.currentTime + laps * LEN; E.run = () => a.play(); E.looped = () => a.readyState > 2; E.loadLoop = () => Promise.resolve();
    // for devices with a single decoder: the last picture stays on a canvas while the same video goes back to second 12
    const alone = async at => { const c = el('canvas', 'fv'); c.width = a.videoWidth; c.height = a.videoHeight; try { c.getContext('2d').drawImage(a, 0, 0); a.after(c); } catch (e) { /* then it is only a short stop */ } await new Promise(r => { a.addEventListener('seeked', r, { once: true }); a.currentTime = at; setTimeout(r, 2500); }); a.play().catch(() => { }); fade(c, 1, 0, 500).onfinish = () => c.remove(); };
    E.toLoop = async () => { if (a.currentTime < LOOP) await alone(LOOP + .001); return true; };
    const turn = async () => {
      if (busy || dead) return; busy = true; laps++;
      const at = a.ended || a.currentTime > 20.5 ? 12.68 : 0; if (at && b) { b.currentTime = at; await new Promise(r => { b.addEventListener('seeked', r, { once: true }); setTimeout(r, 900); }); }
      let ok = false; if (b && !solo) { const t0 = b.currentTime; b.play().catch(() => { }); for (let i = 0; i < 60 && !ok; i++) { await wait(16); ok = b.currentTime > t0 + .001 && b.readyState > 2; } }
      if (dead) return;
      if (ok) { const was = a, now = b; now.style.zIndex = 2; was.style.zIndex = 1; now.style.visibility = 'visible'; a = now; b = was; await fade(now, 0, 1, 500).finished; was.pause(); was.style.visibility = 'hidden'; was.currentTime = LOOP; }
      else { solo = true; if (b) { empty(b); b = null; } laps--; const t = a.currentTime; laps++; await alone(t > LOOP + LEN ? LOOP + (t - LOOP) % LEN : LOOP); }
      busy = false;
    };
    E.tick = () => { if (dead || busy || a.readyState < 1) return; const t = a.currentTime; if (!b && !solo && t > 15) { b = video(a.parentNode); b.style.visibility = 'hidden'; b.src = url; b.currentTime = LOOP; b.load(); b.addEventListener('loadedmetadata', () => { if (b) b.currentTime = LOOP; }, { once: true }); } clearTimeout(timer); const left = LOOP + LEN - t; if (left < .4) timer = setTimeout(turn, Math.max(0, left * 1000 - 30)); };
    E.stop = () => { dead = true; stopper.abort(); clearTimeout(timer); empty(a); if (b) empty(b); if (blob) URL.revokeObjectURL(blob); };
    return E;
  }
  // which file: the one the device decodes in its chip (asked in the head of index.html). Apple devices always take H.264
  const TYPES = I.types || { webm: 'video/webm; codecs="vp09.00.41.08"', mp4: 'video/mp4; codecs="avc1.64002a"' };
  function engine(v, o) { const S = W.ManagedMediaSource || W.MediaSource, list = FILM[o.shape] && FILM[o.shape][o.ext]; return S && list && !/pair|solo/.test(Q.get('engine')) && (() => { try { return S.isTypeSupported(TYPES[o.ext]); } catch (e) { return false; } })() ? stream(v, { ...o, type: TYPES[o.ext] }) : pair(v, { ...o, solo: Q.get('engine') === 'solo' }); }

  /* ================= where the sun stands in the picture (share of the master picture, src/shot.py), and where that is on the screen ================= */
  const SUN = [[3, .645, .051], [4, .622, .261], [5, .612, .413], [6, .61, .461], [7, .618, .478], [8, .635, .495], [9, .649, .523], [10, .662, .558], [11, .67, .58], [12, .673, .585]];
  function sunAt(t, shape) {
    let i = 0; while (i < SUN.length - 2 && SUN[i + 1][0] < t) i++; const a = SUN[i], b = SUN[i + 1], k = clamp((t - a[0]) / (b[0] - a[0]), 0, 1); let x = a[1] + (b[1] - a[1]) * k, y = t < 3 ? -.05 : a[2] + (b[2] - a[2]) * k;
    if (shape === 'p') { let w = clamp((t - 10.2) / 1.8, 0, 1); w = w * w * (3 - 2 * w); x = (x - .21875 - w * .029167) / .5625; } if (shape === 'l') { let w = clamp((t - 5.5) / 5, 0, 1); w = w * w * (3 - 2 * w); y = (y - .21875 - w * .0625) / .5625; }
    const R = RATIO[shape], H = Math.max(innerHeight, innerWidth / R), low = innerWidth / innerHeight >= 2 ? (H - innerHeight) * .25 : 0; return [innerWidth / 2 + (x - .5) * H * R, innerHeight / 2 + (y - .5) * H - low];      // low: very wide windows show the lower part (index.html, .fv)
  }

  /* ================= sound ================= */
  const sound = (() => {
    const AC = W.AudioContext || W.webkitAudioContext, files = {}; let g = null, src = null, t0 = 0, from = 0, on = false, last = null;
    const level = () => { const s = read(), m = Number.isFinite(s.music) ? s.music : .55; return Math.min(1, m); };      // the score is much louder than the guitar of the game: .55 at the slider's usual .55 (parts/score/README.md)
    const ctx = () => I.ctx || (AC ? I.ctx = new AC() : null);
    const load = name => files[name] = files[name] || fetch(`${M}${name}.mp3`, { priority: on ? 'high' : 'low' }).then(r => { if (!r.ok) throw new Error(r.status); return r.arrayBuffer(); }).then(b => new Promise((ok, no) => { const p = ctx().decodeAudioData(b, ok, no); if (p && p.catch) p.catch(() => { }); })).catch(e => { setTimeout(() => { delete files[name]; }, 8000); throw e; });      // a file that is missing is not asked for again at once
    const out = (node, v, when, ms) => { const k = ctx().createGain(), t = when; k.gain.setValueAtTime(ms ? .0001 : v, t); if (ms) k.gain.exponentialRampToValueAtTime(Math.max(.0001, v), t + ms / 1000); node.connect(k); k.connect(ctx().destination); return k; };
    const late = () => { const c = ctx(); return (c.outputLatency || c.baseLatency || .02); };
    const drop = (sec, when = ctx().currentTime) => { if (!src) return; const s = src, k = g; src = null; k.gain.cancelScheduledValues(when); k.gain.setValueAtTime(Math.max(.0001, k.gain.value), when); k.gain.exponentialRampToValueAtTime(.0001, when + sec); s.stop(when + sec + .05); };
    const where = () => { const t = from + ctx().currentTime - t0; return t < LOOP ? t : LOOP + (t - LOOP) % LEN; };
    const ending = () => load('score_end').then(b => { last = b; }).catch(() => { });
    // starts in time with the picture; what is heard now left the browser a moment ago
    const begin = (film, ms = 350) => load('score').then(b => { if (!on || src) return; const c = ctx(), t = c.currentTime + .05; let at = film() + .05 + late(); if (at >= LOOP + LEN) at -= LEN; src = c.createBufferSource(); src.buffer = b; src.loop = true; src.loopStart = LOOP + .5; src.loopEnd = LOOP + LEN + .5; g = out(src, level(), t, ms); src.start(t, at); t0 = t; from = at; ending(); }).catch(() => { });
    return {
      get on() { return on; }, load,
      async allowed() { const c = ctx(); if (!c) return false; for (let i = 0; i < 8 && c.state !== 'running'; i++) await wait(60); return c.state === 'running'; },
      // (a device may take a moment to wake its loudspeaker: then the music is put right once, as soon as it is awake)
      play(film) { const c = ctx(); if (!c) return; on = true; if (c.state !== 'running') { const p = c.resume(); if (p && p.then) p.then(() => { if (src && Math.abs(where() - film() - late()) > .045) { drop(.12); begin(film, 120); } }).catch(() => { }); } begin(film); },
      stop(sec = .3) { on = false; if (I.ctx) drop(sec); },
      // a stalled or skipped picture: the music goes on where the picture is
      sync(film, moving) { if (!on || !I.ctx || I.ctx.state !== 'running') return; if (!src) { if (moving) begin(film, 200); return; } if (!moving) { drop(.25); return; } let d = where() - film() - late(); if (d > LEN / 2) d -= LEN; if (d < -LEN / 2) d += LEN; if (Math.abs(d) > .14) { drop(.22); begin(film, 220); } },
      // the ending begins on a line between two bars, there the loop goes out within a quarter of a second. The guitar of the game starts .84 s later: its first note then falls on the last chord of the ending
      finish(sec) {
        sound.guitar = 0; if (!on || !I.ctx || !src) { on = false; return; } on = false; const c = I.ctx; if (!last) { drop(1.4); sound.guitar = c.currentTime + .8; return; }      // the ending has not arrived: a calm fade
        const t = c.currentTime + Math.max(.02, sec), s = src, k = g, v = level(), e = c.createBufferSource(); src = null; k.gain.cancelScheduledValues(t); k.gain.setValueAtTime(v, t); k.gain.linearRampToValueAtTime(0, t + .25); s.stop(t + .3);
        e.buffer = last; out(e, v, t, 0); e.start(t); sound.guitar = t + .84;
      },
      // how long the music of the game has to wait from now on
      rest() { return sound.guitar && I.ctx ? Math.max(0, sound.guitar - I.ctx.currentTime) : 0; },
    };
  })();

  /* ================= the stage: picture, light, words, buttons ================= */
  let words = null; const lettering = () => words = words || Promise.all([import('./media/title.js'), new Promise(r => { const l = el('link'); l.rel = 'stylesheet'; l.href = M + 'title.css'; l.onload = l.onerror = r; D.head.append(l); setTimeout(r, 6000); })]).then(r => r[0]).catch(e => { console.warn('title', e); return null; });
  const tidy = () => { D.querySelectorAll('link[href$="title.css"]').forEach(l => l.remove()); words = null; };
  function stage(root, o) {
    const S = { root, o, mode: o.way, began: clock(), titled: 0, shown: false, gone: false, t: 0 }, pic = el('div', 'fpic', root); S.pic = pic; S.begun = new Promise(r => { S.start = r; });
    el('div', 'ftiny' + (o.way === 'film' ? '' : ' end'), pic); let still = null, film = null, moved = 0, lastT = -1, lastAt = 0, T = null, C = null, P = null, B = null, playing = false;
    if (o.replay) el('i', 'fwait', root); const flare = el('div', 'flare', root, '<i class="veil"></i><i class="ray"></i><i class="core"></i>');
    S.still = ms => { if (still) return still.done; still = el('img', 'fv', pic); still.alt = ''; still.style.opacity = 0; still.src = `${M}intro_${o.shape}.webp`; still.done = (still.decode ? still.decode() : new Promise(r => still.onload = r)).then(() => { if (still.isConnected) fade(still, 0, 1, ms); }).catch(() => { }); if (!calm() && !I.back) pic.animate([{ transform: 'none' }, { transform: 'scale(1.045)' }], { duration: 26000, easing: 'cubic-bezier(.2,.4,.5,1)', fill: 'forwards' }); return still.done; };
    // slow line, autoplay refused, broken file: the title picture stands at once and the island gets the whole line. The picture comes alive (the loop begins with exactly this picture) when the files of the island are there, or with the first touch
    S.toStill = why => { if (S.mode === 'still' || S.gone) return; S.mode = 'still'; S.start(); S.why = why; root.dataset.way = 'still ' + why; S.still(700); if (o.after) o.after(); if (!film) return; if (why === 'refused') film.loadLoop().catch(() => { }); else if (film.kind === 'stream' && why === 'slow') film.pause(); else { const f = film; film = null; playing = false; setTimeout(() => f.stop(), S.shown ? 900 : 0); } };      // the last picture stays until the still one lies over it
    S.join = async touched => {
      if (S.mode !== 'still' || !film || S.joining || S.leaving || S.gone || (S.why === 'refused' && !touched)) return; S.joining = true;
      try { if (!film.looped()) await film.loadLoop(); if (S.leaving || S.gone) return; await film.toLoop(); await film.run(); if (S.leaving || S.gone) return; const v = pic.querySelector('video'); v.getAnimations().forEach(a => a.cancel()); pic.append(v); fade(v, 0, 1, 900); S.shown = playing = true; S.base = 0; S.mode = 'film'; root.dataset.way = 'joined'; } catch (e) { S.joining = false; }
    };
    S.film = () => film;
    // a line that carries the film, but not the film and the island side by side
    S.tight = () => { const l = film && film.line ? film.line() : 0; return l > 0 && l < o.weight / 5; };
    S.play = () => {
      if (o.way !== 'film') { S.mode = 'still'; S.start(); S.still(500); return; }
      if (o.pick) { const p = o.pick; o.pick = null; let on = false; const next = e => { if (on || S.gone) return; on = true; if (e) { o.ext = e; o.weight = weight(o.shape, e); } S.play(); }; p.then(next, () => next()); setTimeout(next, 400); return; }
      const v = video(pic); v.style.opacity = 0; film = engine(v, o); film.hurry = !!o.replay; root.dataset.engine = film.kind; film.fail = e => { console.warn('film', String(e && e.message || e)); if (!playing) S.toStill('broken'); };
      const shown = () => { if (S.shown) return; S.shown = true; S.start(); S.first = clock(); root.classList.add('runs'); v.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 800, fill: 'both', easing: 'ease-in' }); };
      v.addEventListener('playing', shown); v.addEventListener('timeupdate', () => { if (v.currentTime > .02) shown(); });
      film.first = () => { const free = !S.tight(); S.stocked = true; if (o.after && free) o.after(); if (S.letters) S.letters(); if (free && !o.replay && I.set.sound !== false) sound.load('score').catch(() => { }); }; film.start();      // the pictures of the lettering are needed at second 9.4: they come behind the first piece of the film. So does the music, then it is there when somebody taps for it
    };
    // turned before the film has begun: the file for the other shape. Later the picture is only cut differently
    S.turned = () => { const k = shapeNow(); if (k === o.shape || playing || S.shown || S.mode !== 'film' || !film) return; film.stop(); pic.querySelectorAll('video,canvas').forEach(e => e.remove()); o.shape = k; o.first = null; o.weight = weight(k, o.ext); S.play(); };
    // good enough to begin? One and a half seconds in stock, and a line that carries the film with something to spare. If it does not carry the island beside it, the island waits (begin, below)
    S.check = () => {
      const tick = clock(); S.waited = (S.waited || 0) + (D.hidden ? 0 : Math.min(.2, tick - (S.asked || tick))); S.asked = tick;      // only time in which the page could react counts: scripts that block it for a second say nothing about the line
      if (!film || playing || S.mode !== 'film' || D.hidden) return;      // it does not begin while nobody can see it
      const past = S.waited, stock = film.ahead(), need = o.weight / 13, line = film.line ? film.line() : 0; const fast = film.kind !== 'stream' ? (film.rate ? film.rate > need : stock > 4) : o.replay ? film.rate > o.weight / 16 && stock > 3 : line > need;
      const carried = !o.replay && film.kind === 'stream' && line > need;      // the film will come: a little more patience
      if (stock > 1.3 && (fast || (film.got && film.got[0] && past < 1.4))) { playing = true; S.ran = S.waited; Promise.resolve(film.run()).catch(e => { if (e && e.name === 'NotAllowedError') { playing = false; S.toStill('refused'); } else if (!S.gone && e && e.name !== 'AbortError') S.toStill('broken'); }); }
      else if (past > (o.replay ? 15 : film.left < 3.5 ? 7 : film.kind === 'stream' && film.bytes > 1.5e5 && line < need * .85 ? 1.5 : carried ? 4.2 : 2.6)) S.toStill('slow'); else if (past > 2.6 && !still && !carried) S.still(900);
    };
    S.time = () => S.mode === 'film' && film ? film.time() : LOOP + (clock() - S.began) % LEN; S.total = () => S.mode === 'film' && film ? film.total() : LOOP + clock() - S.began; S.moving = () => S.mode !== 'film' || moved < .5; S.playing = () => playing;
    S.title = () => { if (S.titled) return; S.titled = clock(); if (T) T.show(); else if (S.letters) S.letters(); };
    S.tick = () => {
      if (film) film.tick(); S.check(); const t = S.t = S.time(); if (film && playing) { const c = film.total(); if (c !== lastT) { lastT = c; lastAt = clock(); } moved = clock() - lastAt; }
      if (film && playing && S.mode === 'film' && S.shown && !D.hidden && !S.leaving && !still && moved > (o.replay ? 9 : 4)) S.toStill('stuck');      // the film has stopped for good (line or decoder): nobody waits for it
      if (D.hidden || S.shown) S.ran = S.waited; else if (film && playing && S.mode === 'film' && !S.leaving && S.waited - S.ran > (o.replay ? 9 : 4)) S.toStill('stuck');      // it was told to play, but not even its first picture comes (seen in an older WebKit)
      if (C) C.at(S.mode === 'film' && S.shown && t < 10 && !S.leaving && !S.jumped ? t : -1); if ((S.mode === 'film' ? S.shown && t >= HIT : clock() - S.began > .35)) S.title();
      sound.sync(S.time, S.mode !== 'film' || (S.shown && moved < .5));
    };
    S.toLoop = async () => {      // the skip button before the island is ready
      if (S.mode !== 'film' || S.jumped) return; S.jumped = true; S.title(); if (C) C.at(-1);
      if (film.time() >= LOOP && S.shown) return;
      if (film.looped() && S.shown) { const s = S.still(350); await Promise.race([s, wait(900)]); await wait(350); await film.toLoop(); fade(still, 1, 0, 600); }
      else { S.mode = 'still'; S.why = 'skipped'; root.dataset.way = 'still skipped'; S.still(450); if (film.looped() || film.lapTime() < 3) S.join(true); else if (film.pause) film.pause(); }
    };
    S.words = (lang, m) => {
      if (S.gone || !m) return; const base = new URL(M, location.href).href; S.letters = () => { if (T || S.gone) return; T = S.T = m.createTitle(root, { lang, calm: calm(), base }); if (S.titled) T.show(); }; if (S.mode !== 'film' || S.stocked || S.titled) S.letters(); else setTimeout(() => S.letters(), 3500); C = m.createCaptions(root, { lang }); P = m.createProgress(root, { lang }); if (o.replay) P.hide(); else if (!sound.on && !S.done && !I.back && I.set.sound !== false) S.hint(P.el.querySelector('.ldl-t'), TXT[lang].hear); B = m.createSound(root, { lang, on: sound.on, change: v => { S.touched = true; if (!o.replay) I.chosen = v; if (v) sound.play(S.time); else sound.stop(); S.unhint(); } }); S.C = C; S.P = P; S.B = B; if (o.replay && sound.on) B.set(true); if (S.p) P.set(S.p); if (S.done) S.ready();
    };
    // for six seconds, or until the music plays, the line below says that there is music: browsers only let it sound after a touch
    S.unhint = () => { }; S.hint = (e, text) => { const was = e.textContent; e.textContent = text; S.unhint = () => { S.unhint = () => { }; if (S.done) return; e.style.opacity = 0; wait(300).then(() => { if (!S.done) e.textContent = was; e.style.opacity = ''; }); }; wait(6000).then(() => S.unhint()); };
    S.speaker = v => { if (B) B.set(v); if (v) S.unhint(); }; S.progress = p => { S.p = p = Math.min(.96, p); if (P) P.set(p); if (p >= .37 && film) film.hurry = true; if (p >= .4 && p < .9 && S.why === 'slow' && film && film.lapTime() < 5) S.join(); }; S.ready = () => { S.done = true; if (P) { P.set(1); P.ready(); } };      // the line is full when one can really begin
    // the sun flares up, and under its light the film gives way
    S.light = (up, down, to) => {
      const [x, y] = sunAt(S.time(), o.shape), [cx, cy] = [clamp(x, -innerWidth * .1, innerWidth * 1.1), clamp(y, -innerHeight * .1, innerHeight * 1.1)]; flare.style.cssText = `--x:${cx}px;--y:${cy}px;display:block`; const [veil, ray, core] = flare.children, all = up + down, k = up / all, half = 'cubic-bezier(.5,0,.8,.4)', out = 'cubic-bezier(.15,.55,.35,1)';
      // the light spreads from the sun: first a small glow, at the peak the whole picture. Then it draws back to the place of the sun in the title picture
      S.pic.animate([{ opacity: 1 }, { opacity: 1, offset: k }, { opacity: 0, offset: k + .045 }, { opacity: 0 }], { duration: all, fill: 'forwards' });      // under the full light the film goes. It runs together with the light, not by a timer: at this moment the island draws its first pictures and would hold a timer up
      const u = Math.max(innerWidth, innerHeight) / 100, V = u * 420 / 480, K = u / 2, X = u / 2, Y = u * 10 / 24, [ex, ey] = to || [cx, cy], move = `translate(${ex - cx}px,${ey - cy}px)`;
      veil.animate([{ opacity: 0, transform: `scale(${V * .1})`, easing: 'cubic-bezier(.45,0,.75,.5)' }, { opacity: .82, transform: `scale(${V * .34})`, offset: k * .62, easing: 'cubic-bezier(.4,.2,.7,.8)' }, { opacity: 1, transform: `scale(${V})`, offset: k, easing: 'linear' }, { opacity: 1, transform: `scale(${V})`, offset: k + .05, easing: out }, { opacity: 0, transform: `scale(${V * 1.04})` }], { duration: all, fill: 'both' });
      core.animate([{ opacity: 0, transform: `scale(${K * .12})`, easing: half }, { opacity: 1, transform: `scale(${K})`, offset: k, easing: out }, { opacity: 0, transform: `${move} scale(${K * .5})` }], { duration: all * 1.25, fill: 'both' });
      ray.animate([{ opacity: 0, transform: `scale(${X * .1},${Y * .6})`, easing: half }, { opacity: .9, transform: `scale(${X},${Y})`, offset: k, easing: out }, { opacity: 0, transform: `${move} scale(${X * 1.25},${Y * .3})` }], { duration: all, fill: 'both' });
      const letters = root.querySelector('.ttl-z') || root.querySelector('.ttl-b'); if (letters) letters.animate([{ filter: 'brightness(1)', easing: half }, { filter: 'brightness(1.75)', offset: k, easing: out }, { filter: 'brightness(1.18)' }], { duration: all * 1.1, fill: 'both' });
    };
    S.rest = v => { const w = pic.querySelector('video'), live = film && playing; if (v) { if (live && w) w.pause(); if (I.ctx && sound.on) I.ctx.suspend(); } else { lastAt = clock(); if (live) Promise.resolve(film.run()).catch(() => { }); if (I.ctx && sound.on) I.ctx.resume(); } };      // back again: the time away is no standstill of the film
    S.clear = () => { S.gone = true; if (film) { film.stop(); film = null; } pic.remove(); };
    return S;
  }

  /* ================= the line: the first seconds of the film, then the island ================= */
  // the figures are the largest files of the island and are always needed. They are asked for while its code is still being read, that wins back the time the film takes
  const hints = () => { if (hints.done || !el('link').relList.supports('preload')) return; hints.done = true; const phone = matchMedia('(pointer:coarse)').matches || innerWidth < 700; for (const n of [phone ? 'hero_m' : 'hero', 'dog', 'keeper', 'goat']) { const l = el('link'); l.rel = 'preload'; l.as = 'fetch'; l.crossOrigin = 'anonymous'; l.fetchPriority = 'low'; l.href = `assets/${n}.gltf.json`; D.head.append(l); } };

  // what lies behind the film is out of reach for keys and screen readers; the answer opens it again
  const shutOut = (...keep) => { const l = [...D.body.children].filter(e => !/^(SCRIPT|STYLE|LINK)$/.test(e.tagName) && !keep.includes(e) && !e.inert); l.forEach(e => { e.inert = true; }); return () => l.forEach(e => { e.inert = false; }); };

  /* ================= the film in front of the loader ================= */
  I.on = false; I.hold = false;
  const none = () => { }; Object.assign(I, { load: none, begin: () => Promise.resolve(), ready: () => Promise.resolve(), change: () => Promise.resolve(), quit: none, trouble: none });
  const weight = (shape, ext) => { const l = FILM[shape] && FILM[shape][ext]; return l ? l.reduce((s, p) => s + p[1], 0) * 8 : 4e7; };
  const root = D.getElementById('film');
  if (root && I.way !== 'quick') {
    I.on = true; const seen = !!I.seen; let ready = false, skip = false, open = null, bad = false;
    const S = I.stage = stage(root, { way: I.way, shape: I.shape, ext: I.ext, first: I.first, pick: I.pick, after: hints, weight: weight(I.shape, I.ext) }); if (I.way === 'still') hints(); else setTimeout(hints, 3000);
    addEventListener('resize', () => { if (I.on) S.turned(); });
    const btn = el('button', 'fskip', root); btn.type = 'button'; btn.innerHTML = '<span></span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 5l7 7-7 7M13 5l7 7-7 7"/></svg>'; btn.firstChild.textContent = TXT[I.lang].skip;
    const go = () => { if (bad || !I.on) return; skip = true; btn.classList.remove('on'); if (!ready) { hints(); S.toLoop(); } };
    btn.addEventListener('click', e => { e.stopPropagation(); go(); }); root.addEventListener('click', () => { if (ready) go(); else if (!sound.on && !S.touched && I.set.sound !== false) { S.touched = true; sound.play(S.time); S.speaker(true); } });      // before the island is ready, the first touch brings the music
    const key = e => { if (!I.on || bad || e.repeat || !['Escape', 'Enter', ' '].includes(e.key) || (e.key !== 'Escape' && e.target.closest && e.target.closest('button'))) return; e.preventDefault(); e.stopPropagation(); go(); }; addEventListener('keydown', key, true);
    lettering().then(m => { S.words(I.lang, m); }); S.play();
    if (I.set.sound !== false) sound.allowed().then(ok => { if (ok && I.on && !S.touched) { sound.play(S.time); S.speaker(true); } });
    const beat = () => { if (!I.on) return; S.tick(); if (!skip && !S.leaving && I.way === 'film' && S.mode === 'film' && clock() - S.began > 1.5) btn.classList.add('on'); if (S.mode === 'still') btn.classList.remove('on'); if (open && (D.hidden || skip || S.mode === 'still' || S.time() >= LOOP)) { open(); open = null; } };
    const pulse = setInterval(beat, 100); D.addEventListener('visibilitychange', () => { if (!I.on) return; S.rest(D.hidden); beat(); }); root.addEventListener('pointerup', () => S.join(true));
    // the island begins its heavy work when the first pictures of the film are running (or after a moment at most)
    let undo = null; const behind = v => { if (undo) undo(); undo = v ? shutOut(root, D.getElementById('loader')) : null; };
    I.begin = async () => {
      behind(true); await Promise.race([S.begun, wait(3000)]); hints.done = true;      // now the island asks for its files itself: a hint that comes later would load them twice
      // a line that is too slow for both: first the film as far as its loop (a heavy one with it), eight seconds at most, then the island. Side by side the film would halt again and again
      const end = clock() + 8, far = S.o.weight > 4e7 ? 3 : 2; if (S.mode !== 'film' || !S.tight()) return;
      for (let f; S.mode === 'film' && !S.jumped && !D.hidden && clock() < end && (f = S.film()) && f.got && !f.got[far]; await wait(100)) f.hurry = true;
    };
    I.load = p => { S.progress(Math.min(1, p / 100)); };
    I.trouble = v => { bad = v; if (v) { sound.stop(.6); S.speaker(false); } root.classList.toggle('dim', v); };
    // everything is loaded. The answer comes as soon as the first pictures of the island may be drawn behind the film: they make it stutter, so they wait for the calm loop
    I.ready = () => { ready = true; S.ready(); I.logo(I.lang); return new Promise(r => { open = r; beat(); }); };
    const until = (f, ms) => new Promise(r => { const t = clock(), n = setInterval(() => { if (f() || D.hidden || clock() - t > ms / 1000) { clearInterval(n); r(); } }, 40); });
    // the change: at once after a tap, else after two seconds of title (for somebody who knows the film as soon as it has come to rest), with sound on a line between two bars
    I.change = async g => {
      await until(() => g.frames() > 2, 4000); I.hold = true; const slow = calm(), up = slow ? 450 : 500, now = () => skip || D.hidden;
      if (S.mode === 'still') { await until(() => now() || seen || I.back || (S.titled && clock() - S.titled > 3), 6000); }
      else { const least = S.titled && clock() - S.titled > 3 ? 0 : seen ? LOOP : LOOP + BAR; for (; ;) { const t = S.total(), line = Math.max(least, Math.ceil((t + .02) / BAR) * BAR), left = line - t - up / 1000; if (now() || (!sound.on && t >= least - up / 1000) || (left <= .06 && left > -.1)) break; await wait(clamp((left - .05) * 1000, 16, 100)); if (S.mode === 'still') break; } }
      const t = S.total(), next = S.mode === 'still' ? up / 1000 : Math.ceil((t + .1) / BAR) * BAR - t; sound.finish(next); S.leaving = true; if (S.C) S.C.at(-1); if (S.P) S.P.hide(); btn.classList.remove('on'); if (S.B) S.B.el.classList.add('off'); root.classList.add('leaving'); I.hold = false;
      if (S.titled === 0) S.title();
      if (!slow) S.light(up, 900, g.sun && g.sun()); else fade(S.pic, 1, 0, 900);
      const lead = slow ? 0 : 170; await wait(D.hidden ? 0 : up - lead); if (!slow) g.arrive(false);      // the camera of the game takes its place while the film still covers it
      const letters = glide(g, slow); await wait(D.hidden ? 0 : lead); behind(false); if (slow) g.arrive(true); keep({ intro: 1 }); I.on = false; clearInterval(pulse); removeEventListener('keydown', key, true); root.style.pointerEvents = 'none';
      wait(slow ? 950 : 260).then(() => S.clear()); leave(letters, slow); return sound.rest();
    };
    I.quit = () => { if (!I.on) return; behind(false); I.on = I.hold = false; clearInterval(pulse); sound.stop(.6); root.style.pointerEvents = 'none'; const end = () => { S.clear(); root.remove(); tidy(); }; if (D.hidden) end(); else fade(root, 1, 0, 800).onfinish = end; };
    // the lettering goes to its place in the title screen: near by it glides there, in wide windows it goes out in the light and lights up again over the menu. Never two titles at once
    const glide = async (g, slow) => {
      const b = root.querySelector('.ttl-b'), to = D.querySelector('#title .logo'); if (!to) return; const ok = b && await I.logo(g.lang(), true), done = () => to.classList.remove('wait'); if (!ok) { if (b) await fade(b, 1, 0, 400).finished; return done(); }
      const A = b.getBoundingClientRect(), Z = to.getBoundingClientRect(), far = Math.hypot(Z.left + Z.width / 2 - A.left - A.width / 2, Z.top + Z.height / 2 - A.top - A.height / 2) > .35 * Math.hypot(innerWidth, innerHeight);
      if (far || slow) { fade(b, 1, 0, slow ? 700 : 480); await wait(slow ? 400 : 560); done(); await to.animate([{ opacity: 0, transform: slow ? 'none' : 'translateY(10px) scale(.96)', filter: 'brightness(2.2)' }, { opacity: 1, transform: 'none', filter: 'brightness(1)' }], { duration: slow ? 700 : 1100, easing: 'cubic-bezier(.2,.7,.3,1)' }).finished; }
      else { b.style.transformOrigin = '0 0'; await b.animate([{ transform: 'none' }, { transform: `translate(${Z.left - A.left}px,${Z.top - A.top}px) scale(${Z.width / A.width})` }], { duration: 980, easing: 'cubic-bezier(.62,.02,.16,1)', fill: 'both' }).finished; done(); b.style.visibility = 'hidden'; }
    };
    // then the menu comes up
    const leave = async (letters, slow) => {
      const menu = D.querySelectorAll('#title .tag, #title .mbtns, #title .lseg'), title = D.getElementById('title');
      menu.forEach((m, i) => m.animate([{ opacity: 0, transform: slow ? 'none' : 'translateY(14px)' }, { opacity: 1, transform: 'none' }], { duration: 700, delay: (slow ? 300 : skip ? 350 : 1000) + i * 90, fill: 'backwards', easing: 'cubic-bezier(.2,.7,.3,1)' }));
      if (title) { title.inert = true; wait(skip || slow ? 420 : 1100).then(() => { title.inert = false; }); }
      await letters; await wait(700); root.remove(); tidy();
    };
  }
  if (!I.on) hints();
  // settings: the whole film once more over the game, with sound. It ends by itself after the title, with a tap or a key
  I.replay = (lang = I.lang) => new Promise(done => {
    if (I.again || I.on) return done(); const shape = shapeNow(), ext = I.ext || 'webm', root = el('div', 'film again', D.body); root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true'); root.setAttribute('aria-label', TXT[lang].film); I.again = true; const back = shutOut(root); let over = false, ended = false, sung = false;
    const S = I.stage = stage(root, { way: 'film', replay: true, shape, ext, weight: weight(shape, ext) }), btn = el('button', 'fskip on', root); btn.type = 'button'; btn.innerHTML = '<span></span><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'; btn.firstChild.textContent = TXT[lang].close; fade(root, 0, 1, 450);
    const close = async ms => { if (over) return; over = true; clearInterval(beat); removeEventListener('keydown', key, true); D.removeEventListener('visibilitychange', rest); if (!sung) sound.stop(ms / 1000); back(); done(); await fade(root, 1, 0, ms).finished; S.clear(); root.remove(); I.again = false; tidy(); }, key = e => { if (['Escape', 'Enter', ' '].includes(e.key) && !(e.key !== 'Escape' && e.target.closest && e.target.closest('.snd'))) { e.preventDefault(); close(500); } e.stopPropagation(); }, rest = () => S.rest(D.hidden);
    addEventListener('keydown', key, true); D.addEventListener('visibilitychange', rest); btn.addEventListener('click', e => { e.stopPropagation(); close(500); }); root.addEventListener('click', () => close(500)); btn.focus({ preventScroll: true });
    lettering().then(m => S.words(lang, m)); if (read().sound !== false) { sound.play(S.time); S.speaker(true); } S.play();
    const beat = setInterval(() => { S.tick(); const t = S.total(); if (!ended && S.mode === 'film' && t > LOOP + BAR - .3) { ended = true; sung = sound.on; sound.finish(LOOP + BAR - t); wait(2600).then(() => close(1100)); } if (S.mode === 'still' && clock() - S.began > 22) close(900); }, 100);
  });
  // the golden lettering is also the title of the title screen; until its picture is there (or if it never comes) the written title stands
  I.logo = async (lang, hide) => {
    const h = D.querySelector('#title .logo'); if (!h) return false; let i = h.querySelector('img'); if (!i) { i = el('img', '', h); i.alt = ''; i.decoding = 'async'; } if (hide) h.classList.add('wait'); const get = async k => { const src = `${M}title_${lang}${k}.webp`; if (i.getAttribute('src') !== src) i.src = src; await Promise.race([i.decode(), wait(hide ? 700 : 9000).then(() => { throw 0; })]); };
    try { if (!WIDE.length || !matchMedia('(min-aspect-ratio:29/20)').matches) await get(''); else await get(WIDE); h.classList.add('gold'); return true; } catch (e) { if (hide) h.classList.remove('wait'); return false; }
  };
})();
