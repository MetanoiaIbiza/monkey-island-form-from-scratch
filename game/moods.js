/* What the weather and the sea do to the people and the dog: a remark of the islanders, wet clothes, a wet dog who shakes himself dry.
   Only small talk: nothing here changes puzzles or saved games. */
import * as THREE from './lib/three.js';
import { ENV } from './gfx/core.js';
import { SOAKED } from './duo.js';

const CALM = matchMedia('(prefers-reduced-motion: reduce)');
const BAR = { x: 84, z: 14, cos: Math.cos(.22), sin: Math.sin(.22), w: 7.6, d: 5.6 };
// under the roof of the beach bar nobody gets wet
export function sheltered(x, z) { const a = x - BAR.x, b = z - BAR.z; return Math.abs(a * BAR.cos - b * BAR.sin) < BAR.w && Math.abs(a * BAR.sin + b * BAR.cos) < BAR.d; }

// how far each bone rolls when the dog shakes himself (degrees) and how late it follows the head (radians)
const ROLL = [['hips', 3, 2.1], ['spine', 5, 1.7], ['chest', 7, 1.3], ['neck', 17, .6], ['head', 27, 0]], SHAKE = 1.35;

export function createMoods({ host, wx, duo, t, drops, mayTalk }) {
  const told = new Set(), q = new THREE.Quaternion(), ax = new THREE.Vector3(), fwd = new THREE.Vector3(), was = ROLL.map(() => new THREE.Quaternion());
  let soak = 0, wet = 0, shake = 0, calm = 0, rolled = false, lineIn = 0, line = '', lines = 0, owner = null, bones = [];
  const later = (key, sec) => { if (lines < 4) { line = key; lineIn = sec; } };
  if (wx.onChange) wx.onChange(name => { if (name === 'rain' || name === 'storm') later('duo.rainLines', 14); else if (line === 'duo.rainLines') lineIn = 0; });

  return {
    // one remark of every islander about the night and about every kind of weather, or null. Bad weather comes first
    remark(who) {
      const name = wx.name, wild = name === 'rain' || name === 'storm', now = wild ? ENV.rain > .3 : wx.settled, dark = ENV.night > .7;
      for (const word of wild ? [now && name, dark && 'night'] : [dark && 'night', now && name]) { const key = 'S.' + word + who, text = word && !told.has(key) && t(key); if (text && text !== key) { told.add(key); return text; } }
      return null;
    },
    // takes last frame's roll out again, before the animation writes the bones anew
    before() { if (rolled) { bones.forEach((b, i) => { if (b) b.quaternion.copy(was[i]); }); rolled = false; } },
    update(dt) {
      const dog = host.dog, p = dog.root.position, wade = host.active !== host.cave && p.y < -.02, dry = !wade && (host.active === host.cave || sheltered(p.x, p.z) || ENV.rain < .08);      // wade: he stands in the sea
      soak = Math.min(1, soak + dt * (wade ? .4 : dry ? 0 : ENV.rain / 9));
      // who has been swimming comes out dark and shining, and is dry again after half a minute (GLSL_WET does the rain). Nobody is wet in the pictures of the stage
      wet = Math.max(0, Math.min(1, wet + dt * (host.swims ? 2.5 : -1 / 32))); const stage = duo.stage && duo.stage.on; SOAKED.hero.value = stage ? 0 : wet * wet * (3 - 2 * wet); SOAKED.dog.value = stage || shake ? SOAKED.dog.value * (stage ? 0 : Math.exp(-dt * 2.5)) : Math.max(SOAKED.dog.value - dt / 20, wade ? soak : 0);
      calm = !dog.pose && host.speed < .3 ? calm + dt : 0;
      if (!shake && soak > .55 && dry && calm > 1.4 && host.state === 'play') { shake = SHAKE; soak = 0; if (drops) drops(dog); later('duo.shakeLines', 1.6); }
      if (shake) {
        shake = Math.max(0, shake - dt);
        if (dog.model) {
          if (owner !== dog) { owner = dog; bones = ROLL.map(([n]) => dog.model.getObjectByName(n)); }
          const k = 1 - shake / SHAKE, a = Math.sqrt(Math.sin(Math.PI * k)) * (CALM.matches ? .35 : 1); fwd.set(0, 0, 1).applyQuaternion(dog.root.quaternion);
          bones.forEach((b, i) => { if (!b) return; was[i].copy(b.quaternion); ax.copy(fwd).applyQuaternion(b.getWorldQuaternion(q).invert()); b.quaternion.multiply(q.setFromAxisAngle(ax, ROLL[i][1] * Math.PI / 180 * a * Math.sin(k * SHAKE * 33 - ROLL[i][2]))); b.updateMatrixWorld(true); }); rolled = true;
        }
      }
      if (lineIn > 0 && (lineIn -= dt) <= 0) { const rain = line === 'duo.rainLines'; if (rain && ENV.rain <= .2) return; if (mayTalk() && duo.mayChat()) { const L = [].concat(t(line)); duo.chat(L[Math.floor(Math.random() * L.length)]); lines++; } else if (rain) lineIn = 4; }      // the rain can wait for its remark, the shaking cannot
    }
  };
}
