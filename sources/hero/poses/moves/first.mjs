// first.mjs [clip] [picture]   writes one picture of a clip of the game (default: the first one of run) to stdout as JSON: local turns of the bones, place of the pelvis. Result kept in run0.json
import { gltf, sample } from './gltf.mjs';
const [clip = 'run', f = 0] = process.argv.slice(2), g = await gltf(), s = sample(g, clip, +f / 30), r = v => [...v].map(x => +x.toFixed(6));
console.log(JSON.stringify({ clip, picture: +f, pelvis: r(s.pelvis), turn: Object.fromEntries(Object.entries(s.turn).map(([k, v]) => [k, r(v)])) }));
