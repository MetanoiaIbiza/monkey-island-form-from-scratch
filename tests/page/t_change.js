// the change into the title picture in slow motion: node t_change.js <name> <w> <h> <lang> <query> <stub 1|0> <slower by>   -> one sheet
const { open, sleep, log, OUT, slow, SLOW } = require('./lib.js'); const { execFileSync } = require('child_process');
(async () => {
  const [name, w, h, lang = 'en', query = 'film=1', stub = '1', k = '12', from = '13'] = process.argv.slice(2), K = +k;
  const x = await open({ w: +w, h: +h, touch: +w < 1000, fast: false, stub: stub === '1', query: query + '&load=3', lang, init: SLOW, settings: { q: 'low' } }); const { p } = x;
  await p.waitForFunction(t => window.INTRO && INTRO.stage && INTRO.stage.total() >= t && INTRO.stage.done, +from, { timeout: 160000, polling: 30 }); if (query.includes('tap=1')) await p.mouse.click(+w / 2, +h / 2); else await p.waitForFunction(() => INTRO.stage.leaving || INTRO.stage.total() > 13.3, null, { timeout: 160000, polling: 10 }); await slow(x, K);
  await p.waitForFunction(() => INTRO.stage.leaving, null, { timeout: 160000, polling: 20 }); const t0 = await p.evaluate(() => performance.now()); log('leaving');
  const T = [0, 150, 300, 420, 500, 600, 750, 950, 1200, 1500, 1900, 2400, 3000], files = [];
  for (const t of T) { for (; ;) { const n = await p.evaluate(() => performance.now()) - t0; if (n >= t) break; await sleep(Math.min(200, (t - n) * K * .7 + 5)); } const f = `${OUT}${name}_c${String(t).padStart(4, '0')}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 85 }); files.push(f); log('shot', t, Math.round(await p.evaluate(() => performance.now()) - t0)); }
  log(x.bad()); await x.close(); execFileSync('python3', [__dirname + '/mont.py', `${OUT}${name}_change.jpg`, process.env.H || '520', ...files]);
})().catch(e => { log('FAILED', e.stack.slice(0, 500)); process.exit(1); });
