// test server of the page part: h2 + https with a self-made certificate, the rules of the real page, a shared line of limited speed, range answers on/off, text packed like the real host
// const s = await require('./server').start({ rate: 10e6 (bit/s, 0 = free), lat: 60 (ms), range: true, log: [] })   s.port, s.stop(), s.set({...})
const http2 = require('http2'), http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib'), { execSync } = require('child_process');
const { ROOT, GAME_DIR, outDir } = require('../common.js'), HERE = outDir('page');
const RULES = /const RULES = "(.*?)";/.exec(fs.readFileSync(ROOT + '/tools/serve.js', 'utf8'))[1];
const T = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.css': 'text/css', '.wav': 'audio/wav', '.mp4': 'video/mp4', '.webm': 'video/webm', '.ttf': 'font/ttf', '.woff2': 'font/woff2' };
const zip = new Map();
function cert() { const k = HERE + '/key.pem', c = HERE + '/cert.pem'; if (!fs.existsSync(c) || Date.now() - fs.statSync(c).mtimeMs > 25 * 864e5) execSync(`openssl req -x509 -newkey rsa:2048 -nodes -keyout ${k} -out ${c} -days 30 -subj /CN=localhost -addext subjectAltName=DNS:localhost,DNS:cdn.jsdelivr.net,DNS:fonts.googleapis.com,DNS:fonts.gstatic.com 2>/dev/null`); return { key: fs.readFileSync(k), cert: fs.readFileSync(c) }; }
// fingerprint of our own certificate: the test browser accepts exactly this one and still checks all others
const spki = () => execSync(`openssl x509 -in ${HERE}/cert.pem -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl enc -base64`).toString().trim();
exports.start = (o = {}) => new Promise(done => {
  const cfg = Object.assign({ root: GAME_DIR, rate: 0, lat: 0, range: true, prio: true, log: null, map: {}, fail: null }, o), live = new Set(), t0 = Date.now();
  // one line for everybody: every 10 ms the bytes of that slice are shared out; with prio the more urgent streams are served first (as the host's network does with the "priority" header), otherwise all get the same
  let last = Date.now(); const pump = setInterval(() => {
    const now = Date.now(), dt = now - last; last = now; if (!cfg.rate) { for (const j of [...live]) j.give(1e12); return; }
    let left = cfg.rate / 8 * Math.min(dt, 60) / 1000; const w = [...live].filter(j => j.ready <= now && j.want());
    if (!w.length) return; if (cfg.prio) w.sort((a, b) => a.u - b.u);
    while (left > 1 && w.length) { const top = cfg.prio ? w.filter(j => j.u === w[0].u) : w, share = Math.max(1, left / top.length); let used = 0; for (const j of top) { const g = j.give(share); used += g; } left -= used; for (let i = w.length - 1; i >= 0; i--) if (!w[i].want()) w.splice(i, 1); if (!used) break; }
  }, 10);
  // answers of other hosts (three.js, fonts) are given by Playwright, but they wait for their share of the same line
  const line = (url, size, u) => new Promise(ok => { const rec = { t: Date.now() - t0, url, u, size, raw: size, sent: 0, end: 0, status: 200 }; if (cfg.log) cfg.log.push(rec); let at = 0; const j = { u, ready: Date.now() + cfg.lat, want: () => at < size, give(n) { if (Date.now() < j.ready || at >= size) return 0; const k = Math.min(Math.max(1, Math.ceil(n)), size - at); at += k; rec.sent = at; if (at >= size) { rec.end = Date.now() - t0; live.delete(j); ok(); } return k; } }; live.add(j); });
  const handler = (q, r) => {
    let p = decodeURIComponent((q.url || '/').split('?')[0]); if (p === '/') p = '/index.html'; if (p === '/_host.js') { r.writeHead(200, { 'content-type': T['.js'], 'access-control-allow-origin': '*' }); return r.end('export {};'); }      // the real page asks for a module of its own before index.html is read
    let f = path.join(cfg.root, p); 
    for (const k in cfg.map) if (p.endsWith(k)) f = cfg.map[k];
    const u = +(/u=(\d)/.exec(q.headers.priority || '') || [0, 3])[1], rec = { t: Date.now() - t0, url: p.split('/').slice(-2).join('/'), u, range: q.headers.range, sent: 0, end: 0 }; if (cfg.log) cfg.log.push(rec);
    const bad = cfg.fail && cfg.fail(p); if (bad || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { rec.status = 404; r.writeHead(404); return r.end('nf'); }
    const ext = path.extname(f), h = { 'content-type': T[ext] || 'application/octet-stream', 'cache-control': cfg.cache || 'no-store', 'content-security-policy': RULES, 'access-control-allow-origin': '*', ...(ext === '.html' ? { link: '</_host.js>; rel=modulepreload' } : {}) };
    let b = fs.readFileSync(f), status = 200; const body0 = b.length; if (cfg.edit) b = Buffer.from(cfg.edit(p, b));
    if (/\.(html|js|json|css)$/.test(f) && /gzip/.test(q.headers['accept-encoding'] || '')) { const key = f + fs.statSync(f).mtimeMs + b.length; if (!zip.has(key)) zip.set(key, zlib.gzipSync(b, { level: 6 })); b = zip.get(key); h['content-encoding'] = 'gzip'; }
    else if (cfg.range) { h['accept-ranges'] = 'bytes'; const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || ''); if (m) { const a = +m[1], e = m[2] ? Math.min(+m[2], b.length - 1) : b.length - 1; h['content-range'] = `bytes ${a}-${e}/${b.length}`; b = b.subarray(a, e + 1); status = 206; } }
    if (!cfg.nolength) h['content-length'] = b.length; rec.size = b.length; rec.raw = body0; rec.status = status;
    r.writeHead(status, h); if (q.method === 'HEAD') return r.end();
    let at = 0, blocked = false; const j = { u, ready: Date.now() + cfg.lat, want: () => !blocked && at < b.length, give(n) { if (blocked || at >= b.length || Date.now() < j.ready) return 0; const k = Math.min(Math.max(1, Math.ceil(n)), b.length - at, 1 << 20); blocked = !r.write(b.subarray(at, at + k)); at += k; rec.sent = at; if (at >= b.length) { rec.end = Date.now() - t0; live.delete(j); r.end(); } return k; } };
    r.on('drain', () => { blocked = false; }); r.on('close', () => { if (!rec.end) { rec.end = Date.now() - t0; rec.cut = true; } live.delete(j); }); live.add(j);
  };
  const srv = http2.createSecureServer({ ...cert(), allowHTTP1: true }, handler); srv.on('sessionError', () => { }); srv.on('error', e => console.log('server', e.message));
  srv.listen(cfg.port || 0, () => done({ port: srv.address().port, cfg, line, spki: spki(), set: x => Object.assign(cfg, x), t0, stop: () => { clearInterval(pump); srv.close(); } }));
});
if (require.main === module) exports.start({ port: +process.argv[2] || 8443, root: process.argv[3] || GAME_DIR, rate: +(process.argv[4] || 0), lat: +(process.argv[5] || 0) }).then(s => console.log('up', s.port));
