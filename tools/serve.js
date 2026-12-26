// A small web server to play and test the game on this computer:
//   node tools/serve.js [folder=game] [port=8080]
// It sends the same security rules as the page the game is played on, so a file that would be blocked there is blocked here too. And like that page it asks for a module of its own before index.html is read: older browsers take no import map any more after that.
// Without those rules: FREE=1 node tools/serve.js
const http = require('http'), fs = require('fs'), path = require('path');
const root = path.resolve(process.argv[2] || path.join(__dirname, '..', 'game')), port = +(process.argv[3] || 8080);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.txt': 'text/plain; charset=utf-8', '.json': 'application/json', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.mp4': 'video/mp4', '.webm': 'video/webm', '.woff2': 'font/woff2' };
const RULES = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval' blob: https://cdnjs.cloudflare.com https://cdn.jsdelivr.net/pyodide/ https://cdn.jsdelivr.net/gh/python-visualization/ https://cdn.jsdelivr.net/npm/ https://cdn.tailwindcss.com https://code.jquery.com https://unpkg.com https://cdn.plot.ly; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdnjs.cloudflare.com https://cdn.jsdelivr.net/npm/ https://unpkg.com; img-src 'self' data: blob:; font-src 'self' data: blob: https://fonts.gstatic.com https://cdnjs.cloudflare.com https://cdn.jsdelivr.net/npm/ https://unpkg.com; media-src 'self' data: blob:; connect-src 'self' blob: https://fonts.googleapis.com https://fonts.gstatic.com; worker-src 'self' blob:; form-action 'self'; frame-src 'self' blob: data:; object-src 'none'; base-uri 'self'; sandbox allow-scripts allow-same-origin allow-forms allow-pointer-lock allow-popups";
http.createServer((q, r) => {
  let p; try { p = decodeURIComponent(q.url.split('?')[0]); } catch { r.writeHead(400); return r.end('bad address'); }
  if (p === '/_host.js') { r.writeHead(200, { 'content-type': TYPES['.js'], 'cache-control': 'no-store' }); return r.end('export {};'); }
  let f = path.join(root, p); if (f !== root && !f.startsWith(root + path.sep)) { r.writeHead(404); return r.end('not found'); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end('not found'); }
  r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store', ...(process.env.FREE ? {} : { 'content-security-policy': RULES }), ...(!process.env.FREE && f.endsWith('.html') ? { link: '</_host.js>; rel=modulepreload' } : {}) }); fs.createReadStream(f).pipe(r);
}).listen(port, '127.0.0.1', () => console.log(`${root} is at http://localhost:${port}`));
