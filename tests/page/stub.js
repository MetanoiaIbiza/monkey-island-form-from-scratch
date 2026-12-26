// a stand-in for the island (main.js) for quick looks at the film: loads for ?load= seconds, then a picture of the 3D title that glides like the real camera
import { T } from './__texts.js'; window.ISLAND = true;
const Q = new URLSearchParams(location.search), LOAD = +(Q.get('load') || 5), $ = s => document.querySelector(s), FILM = window.INTRO, wait = ms => new Promise(r => setTimeout(r, ms)); let frames = 0;
document.querySelectorAll('[data-t]').forEach(e => { const v = T[INTRO.lang][e.dataset.t]; if (v) e.textContent = v; });
const bg = document.createElement('div'); bg.style.cssText = 'position:fixed;inset:0;z-index:1;background:url(__bg.jpg) center/cover'; $('#game').prepend(bg);
const loop = () => { requestAnimationFrame(loop); if (!FILM.hold) frames++; };
(async () => {
  if (FILM.begin) await FILM.begin();
  for (let p = 5; p <= 100; p += 5) { FILM.load && FILM.load(p); $('#lbar').style.width = p + '%'; await wait(LOAD * 50); }
  document.body.classList.add('menu'); $('#title').hidden = false; $('#mContinue').hidden = true; window.__ready = performance.now();
  if (Q.get('fail')) return window.loadFailed(); if (Q.get('lost')) await window.figuresLost();
  await wait(+(Q.get('rest') || 0) * 1000); window.loadDone();      // ?rest=: seconds at 100 percent
  if (FILM.on) { await FILM.ready(); loop(); window.__wait = await FILM.change({ frames: () => frames, arrive() { window.__arrive = performance.now(); bg.animate([{ transform: 'scale(1.32) translate(-4%,-3%)' }, { transform: 'none' }], { duration: 3200, easing: 'cubic-bezier(.12,.6,.3,1)' }); $('#loader').classList.add('done'); }, sun: () => [innerWidth * .8, innerHeight * .36], lang: () => INTRO.lang }); window.__waitAt = performance.now(); }
  else { FILM.quit(); $('#loader').classList.add('done'); loop(); FILM.logo(INTRO.lang); }
  window.__left = performance.now();
})();
