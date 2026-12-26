// The four helper files of three.js that the game uses lie in game/lib/three. They are the files of the npm package three@0.170.0 (folder examples/jsm) with a single change: they take three.js from game/lib/three.js.
//   node tools/helpers.js            fetches them again from tests/node_modules/three (first: npm install in the folder tests)
//   node tools/helpers.js check      only compares
const fs = require('fs'), path = require('path'), FROM = path.join(__dirname, '..', 'tests', 'node_modules', 'three'), HOME = path.join(__dirname, '..', 'game', 'lib', 'three');
const FILES = { 'loaders/GLTFLoader.js': 1, 'utils/BufferGeometryUtils.js': 1, 'utils/SkeletonUtils.js': 1, 'libs/meshopt_decoder.module.js': 0 };      // and how often each of them names three.js
const made = name => { const t = fs.readFileSync(path.join(FROM, 'examples', 'jsm', name), 'utf8').split("from 'three';"); if (t.length !== FILES[name] + 1) throw new Error(name + ' looks different'); return t.join("from '../../three.js';"); };
exports.compare = (home = HOME) => Object.keys(FILES).filter(n => !fs.existsSync(path.join(home, n)) || fs.readFileSync(path.join(home, n), 'utf8') !== made(n));      // the files that differ
if (require.main === module) {
  if (process.argv[2] !== 'check') { for (const n of Object.keys(FILES)) { fs.mkdirSync(path.dirname(path.join(HOME, n)), { recursive: true }); fs.writeFileSync(path.join(HOME, n), made(n)); } fs.copyFileSync(path.join(FROM, 'LICENSE'), path.join(HOME, 'LICENSE.txt')); }
  const bad = exports.compare(); console.log(bad.length ? 'different: ' + bad.join(', ') : 'game/lib/three is right'); process.exit(bad.length ? 1 : 0);
}
