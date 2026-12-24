// Films made of steps: a line of text over a moving camera, one step after the other, with a skip button.
// step = { txt, who, sec, start(), cam(k 0..1, seconds in this step, time) }
// Cut out of an older state of game/main.js. It does not run alone: README.md says which names came from the rest of that file and what they are called now.

/* ================= films: lines over a moving camera ================= */
let film = null;
function playFilm(steps, done) { hideSheet(); stopRoute(); film = { steps, i: -1, t: 0, done }; scene = film; body.classList.add('film'); $('#skip').textContent = t('U.skip'); advance(); }
const nextLine = () => { if (film && !busy) advance(); };
function advance() {
  const f = film; f.i++; f.t = 0; const s = f.steps[f.i]; if (!s) return skipFilm();
  if (s.start) s.start(); f.sec = s.sec || Math.max(3.2, (s.txt || '').replace(/<[^>]+>/g, '').length * .062 + 1.6); $('#line').innerHTML = s.txt ? `${s.who ? `<b>${s.who}</b>` : ''}<span>${s.txt}</span>` : ''; if (s.txt) snd.voice(s.who || null, s.txt.split(' ').length);
}
function skipFilm() { if (!film) return; const d = film.done; film = null; $('#line').innerHTML = ''; snd.hush(); d(); }
function endFilm() { scene = null; body.classList.remove('film'); }
function updateFilm(dt, tt) { if (!film) return; film.t += dt; const s = film.steps[film.i]; if (s && s.cam) s.cam(Math.min(1, film.t / film.sec), film.t, tt); if (film && film.t > film.sec && !busy) advance(); }
$('#film').addEventListener('click', e => { if (e.target.id === 'skip') return skipFilm(); if (film && film.t > .4) nextLine(); });

/* ---- camera helpers ---- */
const setFov = f => { if (Math.abs(camera.fov - f) > .02) { camera.fov = f; camera.updateProjectionMatrix(); } };
const view = (a, b, ta, tb, f0, f1 = f0) => k => { const e = k * k * (3 - 2 * k); camera.position.lerpVectors(a, b, e); camera.lookAt(_ct.lerpVectors(ta, tb, e)); setFov((camera.aspect < 1 ? 1.3 : 1) * (f0 + (f1 - f0) * e)); };
// the same, but the camera travels with the boat
const deckView = (a, b, ta, tb, f0, f1 = f0) => { const A = V3(), B = V3(), C = V3(), D = V3(), at = (v, o) => { const s = Math.sin(boat.rotation.y), c = Math.cos(boat.rotation.y); return o.set(boat.position.x + v.x * c + v.z * s, v.y, boat.position.z - v.x * s + v.z * c); }; return k => view(at(a, A), at(b, B), at(ta, C), at(tb, D), f0, f1)(k); };
function note(on) { const c = $('#filmc'); c.hidden = !on; if (on) { const r = Math.min(2, devicePixelRatio); c.width = Math.round(c.clientWidth * r) || 900; c.height = Math.round(c.width * 2 / 3); drawNote(c.getContext('2d'), c.width, c.height, t('introNote')); } }
