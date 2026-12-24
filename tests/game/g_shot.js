// node g_shot.js <scene> [w] [h] [lang] [key=value ...]     real drawing of one scene into tests/out/pictures/<scene>_<w>x<h>[_lang].png
// needs the game from a server: node tools/serve.js, then GAME=http://localhost:8080 node tests/game/g_shot.js pet 390 844 en
// scenes: title titlepet sheet how first menu pet chest goat end cave map settings journal pause
const { open, log, outDir } = require('./g_lib.js'), fs = require('fs'); const [scene = 'title', w = 390, h = 844, lang = 'en', ...kv] = process.argv.slice(2), opt = Object.fromEntries(kv.map(x => x.split(/=(.*)/s)));
const dir = outDir('pictures') + '/';
const F_ALL = { metTomeu: 1, askedDog: 1, gotKey: 1, free: 1, goat: 1, rose: 1, gaveRose: 1, gaveFish: 1, caught: 1, gotLantern: 1, line: 1, shell: 1, drift: 1, door: 1, oar: 1, pg_beach: 1, pg_bar: 1, pg_tower: 1, pg_quarry: 1 };
(async () => {
  const touch = opt.touch ? opt.touch === '1' : +w < 900, profile = { ...(opt.you ? { you: opt.you } : {}), ...(opt.dog ? { dog: opt.dog } : {}), ...Object.fromEntries(['outfit', 'hat', 'glasses', 'neck'].filter(k => opt[k]).map(k => [k, opt[k]])) };
  const models = {}; if (opt.hero) models.hero = opt.hero; if (opt.dogfile) models.dog = opt.dogfile;
  const g = await open({ lang, w: +w, h: +h, touch, draw: true, profile, models, calm: opt.calm === '1', dpr: +(opt.dpr || 1), save: opt.save ? JSON.parse(opt.save) : undefined }), { p } = g; log('loaded');
  const wait = ms => p.waitForTimeout(ms), tap = sel => p.evaluate(q => document.querySelector(q).click(), sel),      // a real click waits too long while frames take seconds
    shot = async (n = scene) => { const f = `${dir}${n}_${w}x${h}${lang === 'es' ? '_es' : ''}${opt.tag ? '_' + opt.tag : ''}.png`; await p.screenshot({ path: f, timeout: 80000 }); log(f); };
  const frames = async n => { const f0 = await p.evaluate(() => __g.frames); await p.waitForFunction(([a, k]) => __g.frames >= a + k, [f0, n], { timeout: 80000, polling: 100 }); };
  const scenes = {
    title: async () => { await frames(3); await shot(); },
    titlepet: async () => { await p.evaluate(() => { const d = __g.clock.getDelta.bind(__g.clock); let n = 0; __g.duo.stage.update(.05, 0); for (let i = 0; i < 250; i++) __g.duo.stage.update(.05, 0); }); await frames(2); await shot(); },
    sheet: async () => { await tap('#title [data-open="duo"]'); await frames(2); if (opt.pick) await p.evaluate(x => { const [k, v] = x.split(':'), r = document.querySelector(`#duo [name="${k}"][value="${v}"]`); r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); }, opt.pick); await frames(3); await shot(); if (opt.scroll) { await p.evaluate(() => { const f = document.querySelector('.dform'); f.scrollTop = f.scrollHeight; }); await wait(200); await shot('sheet2'); } },
    how: async () => { await tap('#title [data-open="how"]'); await frames(2); await shot(); },
    first: async () => { await p.evaluate(() => __g.startGame(true)); await frames(6); await shot(); await p.evaluate(() => { document.querySelector('#msg .cont').click(); }); await frames(1); await p.evaluate(() => { document.querySelector('#msg .cont').click(); }); await frames(1); await shot('first3'); await p.evaluate(() => __g.hideSheet()); await frames(3); await shot('play'); },
  };
  const play = f => async () => { await p.evaluate(() => { __g.startGame(true); __g.hideSheet(); }); await f(); };
  Object.assign(scenes, {
    menu: play(async () => { await frames(2); await p.evaluate(() => { __g.F.free = 1; }); await tap('#paw'); await frames(1); await shot(); }),
    pet: play(async () => { await p.evaluate(() => { __g.put(6, 12, .4); __g.duo.pet(); }); await p.evaluate(async () => { for (let i = 0; i < 70; i++) { __g.duo.update(.05, i * .05); __g.player.anim(.05, 0); } }); await frames(14); await shot(); }),
    chest: play(async () => { await p.evaluate(o => { __g.F.metTomeu = 1; __g.put(-116.9, 23.9, 1.3); __g.cam.dist = 4.6; __g.cam.pitch = .3; if (o) { __g.F.free = 1; } }, opt.open === '1'); await frames(12); await shot(); }),
    goat: play(async () => { await p.evaluate(() => { __g.put(-133, .5, 1.2); }); await frames(8); await shot(); }),
    end: play(async () => { await p.evaluate(f => { Object.assign(__g.F, f, { pg_cave: 1 }); __g.showEnd(); }, F_ALL); await frames(4); await shot(); }),
    cave: async () => { await p.evaluate(f => { Object.assign(__g.S, { scene: 'cave', inv: ['lantern'] }); Object.assign(__g.F, f, { atSea: 1, lit: 1, open: 1 }); __g.startGame(false); __g.hideSheet(); }, F_ALL); await frames(10); await shot(); },
    map: play(async () => { await p.evaluate(() => { __g.S.disc = { beach: 1, bar: 1, path: 1, tower: 1, quarry: 1 }; }); await tap('#mapbtn'); await frames(1); console.log(await p.evaluate(() => JSON.stringify([...document.querySelectorAll('.pin')].map(b => { const r = b.getBoundingClientRect(); return [b.dataset.place, Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)]; })))); await shot(); }),
    settings: play(async () => { await tap('#menubtn'); await tap('#pause [data-open="settings"]'); await frames(1); await shot(); }),
    journal: play(async () => { await tap('#jbtn'); await frames(1); await shot(); }),
    pause: play(async () => { await tap('#menubtn'); await frames(2); await shot(); })
  });
  await scenes[scene](); const bad = g.bad(); if (bad.length) console.log('browser messages:', bad); await g.close();
})().catch(e => { console.log('FAILED', e.message.slice(0, 1500)); process.exit(1); });
