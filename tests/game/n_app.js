// node n_app.js : does the Android app still fit the game? android/build.py changes lines of the game by their text, so a line that was written anew breaks the app without a sign in the browser
const { spawnSync } = require('child_process'), path = require('path'), { log, book, ROOT } = require('./g_lib.js'), T = book('n_app');
const r = spawnSync('python3', [path.join(ROOT, 'android/build.py'), '--check'], { encoding: 'utf8', timeout: 60000 }), said = ((r.stdout || '') + (r.stderr || '')).trim(); log(said.slice(0, 600));
T.is(r.status === 0, 'build.py finds everything it changes, and all lighter pictures', r.error ? r.error.message : said.slice(0, 400)); T.is(/fits the app: \d{3} files/.test(said), 'the page of the app is complete'); T.end();
