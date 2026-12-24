// the texts of the game as a small module for the stand-in of the island (stub.js): node mktexts.mjs <out file>
import fs from 'fs'; const { TXT } = await import('../../game/story.js'); await import('../../game/story_quests.js').catch(() => { }); const T = {};
for (const l of ['en', 'es']) { T[l] = {}; const walk = (o, p) => { for (const k in o) { const v = o[k]; if (typeof v === 'string') T[l][p + k] = v; else if (v && typeof v === 'object' && !Array.isArray(v) && (p + k).length < 6) walk(v, p + k + '.'); } }; walk(TXT[l], ''); }
fs.writeFileSync(process.argv[2], 'export const T = ' + JSON.stringify(T)); console.log(Object.keys(T.en).length, T.es.title1, T.es['U.settings']);
