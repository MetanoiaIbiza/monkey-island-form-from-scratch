// Scanned surfaces for the ground: sand, soil, path, stone. Every one is two pictures in assets/, made by a script from scans of real ground (CC0, see CREDITS.txt):
//   gx_ground_<name>_c  colour, square root of linear light
//   gx_ground_<name>_r  relief in grey: slope to the right | slope down, below them the height at half the size
// land.js puts them into its own layers when the game starts, together with light and small shadows; after that they are thrown away. If one does not arrive, land.js paints this layer itself.
import * as THREE from '../lib/three.js';
import { LITE, RICH } from './core.js';

// name: number of the layer in land.js, lowest and highest point of the height picture in metres
const LIST = { sand: [0, -.0088, .0064], trod: [1, -.014, .0091], soil: [2, -.01, .0145], path: [3, -.011, .0146], lime: [4, -.0214, .021], crag: [6, -.2344, .1571], stony: [7, -.0417, .0615] };
export const SCANS = new Map();      // number of the layer -> { colour, relief, low, high }

// the same limestone in small, for the skins of walls and towers (props.js): lightness (1 = the mean) and height, both without the long waves
export const STONE = { W: 256, light: null, high: null };
function smallStone(c, r) {
  const W = STONE.W, g = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), n = r.height * 2 / 3; g.canvas.width = W * 2; g.canvas.height = W; g.drawImage(c, 0, 0, W, W); g.drawImage(r, 0, n, n / 2, n / 2, W, 0, W, W);
  const d = g.getImageData(0, 0, W * 2, W).data, light = new Float32Array(W * W), high = new Float32Array(W * W); let sum = 0;
  for (let y = 0, i = 0; y < W; y++) for (let x = 0; x < W; x++, i++) { const o = (y * W * 2 + x) * 4, p = o + W * 4; light[i] = (d[o] * d[o] * .3 + d[o + 1] * d[o + 1] * .59 + d[o + 2] * d[o + 2] * .11) / 65025; high[i] = d[p + 1] / 255; sum += light[i]; }
  for (let i = 0, m = sum / light.length; i < light.length; i++) light[i] /= m; STONE.light = light; STONE.high = high;
}

const picture = async url => {
  for (let k = 0; ; k++) try { const i = new Image(); i.src = url; await i.decode(); return i; } catch (e) { if (k > 1) throw e; await new Promise(r => setTimeout(r, 400 + 800 * k)); }
};
const texture = image => { const t = new THREE.Texture(image); t.flipY = false; t.generateMipmaps = false; t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; };
export const loadScans = () => Promise.all(Object.entries(LIST).map(async ([name, [layer, low, high]]) => {
  try { const [c, r] = await Promise.all(['c', 'r'].map(p => picture(`assets/gx_ground_${name}_${p}${RICH && !LITE ? '' : '_m'}.webp`))); if (name === 'lime') smallStone(c, r); SCANS.set(layer, { colour: texture(c), relief: texture(r), low, high }); }
  catch (e) { console.warn('ground', name, String(e && e.message || e).slice(0, 120)); }
}));
// a painted layer needs its scan no longer: one at a time, so that phones never hold them all
export function dropScan(layer) { const s = SCANS.get(layer); if (s && s.colour) { s.colour.dispose(); s.relief.dispose(); s.colour = s.relief = null; } }
