// Pictures of the figures that do not arrive. A phone loses its connection for a second, and one of sixty files is missing: nobody may stand there without trousers because of that, and no dog may be invisible.
// twice() asks for such a picture once more. What is missing even then gets a small plain picture of its colour, so that the shaders of clothes, fur and hair (figures.js, fur.js, hair.js) find everything they need.
import * as THREE from '../lib/three.js';

// for GLTFLoader.register()
export const twice = parser => { const l = parser.textureLoader, load = l.load; l.load = (url, ok, part, bad) => load.call(l, url, ok, part, () => setTimeout(() => load.call(l, url, ok, part, bad), 700)); return { name: 'twice' }; };
// middle colour of every picture, the first name that fits
const TONE = [[/hair|brows|beard|lashes/, 0x4a3b31], [/teeth/, 0xd8cfc0], [/^dog_eye/, 0x0d0907], [/eye/, 0x957b70], [/hero_skin/, 0xbd8876], [/skin/, 0x97705a], [/shirt_black|hat/, 0x1c1b1f], [/shirt/, 0x5c5a46], [/trousers/, 0x353b51], [/tee/, 0x3f5366], [/jacket|cap/, 0xdfdedd], [/boots/, 0x46291b], [/straps/, 0x2f3237], [/dog_coat/, 0x857e78], [/collar|nose/, 0x1e1b1e], [/bow/, 0x91763d], [/clothes|prop/, 0x8c7868], [/goat/, 0x917d67], [/keeper/, 0x586e4a]], METAL = /chain|pendant|rings|watch|frame/;
// one point, laid on like the picture it stands for.
function point(rgba, info, colour) {
  const t = new THREE.DataTexture(new Uint8Array(rgba), 1, 1), k = info.extensions && info.extensions.KHR_texture_transform || {}; t.wrapS = t.wrapT = THREE.RepeatWrapping; if (k.offset) t.offset.fromArray(k.offset); if (k.scale) t.repeat.fromArray(k.scale);
  if (colour) t.colorSpace = THREE.SRGBColorSpace; t.name = 'stand-in'; t.needsUpdate = true; return t;
}
// g: what GLTFLoader made of a file. Gives it back complete
export function mend(g) {
  const { json, associations } = g.parser, done = new Set();
  g.scene.traverse(o => { const m = o.material, at = m && !done.has(m) && associations.get(m), d = at && json.materials[at.materials]; if (!d) return; done.add(m); const p = d.pbrMetallicRoughness || {}, name = d.name || '';
    if (p.baseColorTexture && !m.map) { const c = (TONE.find(([re]) => re.test(name)) || [0, 0x8c8070])[1]; m.map = point([c >> 16, c >> 8 & 255, c & 255, d.alphaMode === 'BLEND' ? 0 : 255], p.baseColorTexture, true); }      // hair that is laid over the skin stays away rather than being a mask
    if (d.normalTexture && !m.normalMap) m.normalMap = point([128, 128, 255, 255], d.normalTexture);
    if (p.metallicRoughnessTexture && !m.roughnessMap) m.roughnessMap = m.metalnessMap = point(/trousers/.test(name) ? [128, 230, 128, 255] : METAL.test(name) ? [0, 90, 255, 255] : [0, 230, 0, 255], p.metallicRoughnessTexture); });
  return g;
}
