// words.mjs : all words of the game, for tools that run without a browser.   const { TXT, CUES } = await words('game')
// The words of the places inland stand in game/places/*.js, next to what is built there, and those files load three.js and ask how large the window is. Here three.js comes from tests/node_modules
// (once: cd tests && npm install), and the few things a browser would answer are answered as on a computer. Nothing is built or drawn.
import fs from 'node:fs'; import path from 'node:path'; import { registerHooks } from 'node:module'; import { fileURLToPath, pathToFileURL } from 'node:url';
const THREE = fileURLToPath(new URL('../tests/node_modules/three/', import.meta.url)), WEB = /^https:\/\/cdn\.jsdelivr\.net\/npm\/three@[\d.]+\//;
registerHooks({ resolve(s, from, next) {
  if (!WEB.test(s)) return next(s, from); const f = THREE + s.replace(WEB, ''); if (!fs.existsSync(f)) throw new Error('three.js is missing, please run once: cd tests && npm install'); return { url: pathToFileURL(f).href, shortCircuit: true };
} });
export async function words(game) {
  globalThis.location ??= { search: '', hash: '', href: 'http://localhost/' }; globalThis.innerWidth ??= 1280; globalThis.innerHeight ??= 800; globalThis.matchMedia ??= () => ({ matches: false, addEventListener() { } });
  const load = f => import(pathToFileURL(path.resolve(game, f))), { TXT } = await load('story.js'); await load('story_quests.js'); if (fs.existsSync(path.resolve(game, 'places/index.js'))) await load('places/index.js');
  const { CUES, AFTER = {} } = await load('cues.js'); return { TXT, CUES, AFTER };
}
