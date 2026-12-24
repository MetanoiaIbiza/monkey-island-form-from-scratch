// pictures of the film on the page: node t_look.js <name> <w> <h> <fast 1|0> <query> <times of the film, comma> [lang] [Mbit/s]
const { open, sleep, log, OUT } = require('./lib.js');
(async () => {
  const [name, w, h, fast, query, times, lang = 'en', rate = 0] = process.argv.slice(2);
  const x = await open({ w: +w, h: +h, touch: +w < 1000, fast: fast === '1', query: query || 'film=1', lang, rate: rate * 1e6, lat: rate > 0 ? 60 : 0, dpr: 1 }); const { p } = x;
  const st = () => p.evaluate(() => { const S = INTRO.stage; return { way: INTRO.way, on: INTRO.on, mode: S && S.mode, why: S && S.why, t: S && +S.total().toFixed(2), eng: S && S.film() && S.film().kind, ahead: S && S.film() && +S.film().ahead().toFixed(1), rate: S && S.film() && +(S.film().rate / 1e6).toFixed(1), play: S && S.playing(), done: document.querySelector('#loader').classList.contains('done'), p: S && S.p, vids: document.querySelectorAll('video').length, film: !!document.getElementById('film') }; }).catch(e => ({ err: String(e).slice(0, 80) }));
  let last = 0; for (const T of times.split(',').map(Number)) {
    for (let i = 0; i < 900; i++) { const s = await st(); if (Date.now() - last > 1500) { last = Date.now(); log(JSON.stringify(s)); } if (s.t >= T || !s.film || (s.mode === 'still' && !s.on)) break; await sleep(40); }
    await p.screenshot({ path: `${OUT}${name}_${String(T).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 82 }).catch(e => log('shot', String(e).slice(0, 100))); log('shot at', T, JSON.stringify(await st()));
  }
  for (const d of [0, 300, 600, 900, 1300, 2500, 4000]) { if (process.env.AFTER) { await sleep(d ? 300 : 0); await p.screenshot({ path: `${OUT}${name}_x${String(d).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 82 }); } }
  log(JSON.stringify(await st()), x.bad()); await x.close();
})();
