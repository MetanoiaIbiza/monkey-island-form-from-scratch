// What one can climb and stand on: roofs, walls and blocks with a flat top. [x, z, height of the top above the wall of gfx/solid.js at this place, wider (optional)]
// The heights were measured on the drawn world. tests/game/n_tops.js measures them again: run it after changing a house, and correct the number here.
import { SOLIDS, solid } from './solid.js';
const TOPS = [
  [-150, -12, -.10], [-121, 25, .26], [-86, 32, -.30],                                                          // watch tower, shed, lime kiln
  [133, 36.7, -1.19], [128.2, 33.1, .34], [131.1, 41.7, -.29], [138.6, 34.9, -.15],                              // church with its bell wall
  [-28, 47, -.29], [-33.7, 47.2, -.29], [-22.8, 48.9, -.29], [52, 50, -.29],                                     // farm houses
  [95.9, 8.2, .38, .2], [99.9, 7.8, .38, .2], [108.1, 7.2, .37, .2], [-61.2, 6, .37, .2], [-56.9, 5.6, .38, .2],  // fishermen's huts
  [-289.4, 9.7, .20], [-284.6, 9.7, .20], [-271.4, 12.9, 0], [-270.1, 13.7, 0], [-245.6, 2.6, 0], [-292.6, 6.4, 0], [-291.3, 7.6, 0], [-265.9, 12.6, 0], [-281, 3, 0], [-257.2, 13.8, 0],      // stones of the quarry
  [-292, 1, -.05], [-279, 6, -.05], [-252, 2, -.05], [-275.6, 14.6, 0]
];
// the large blocks at the eastern edge of the quarry stand in two steps: the lower one is the front, the upper one lies behind it
const STEPS = [[-240.3, 5.9], [-240.1, 9.5], [-240.3, 13.7]];
const near = (x, z) => SOLIDS.find(s => Math.abs(s.x - x) < .08 && Math.abs(s.z - z) < .08);
// runs once, when all walls stand
export function findTops() {
  const lost = [];
  for (const [x, z, up, wide] of TOPS) { const s = near(x, z); if (!s) { lost.push([x, z]); continue; } s.y += up; s.top = true; if (wide) s.wide = wide; }
  for (const [x, z] of STEPS) { const s = near(x, z); if (!s) { lost.push([x, z]); continue; } s.top = true; const w = s.hw - .95; solid({ x: s.x + .95, z: s.z, hw: w, hd: s.hd, y: s.y + 2.3 }).top = true; }
  return lost;
}
