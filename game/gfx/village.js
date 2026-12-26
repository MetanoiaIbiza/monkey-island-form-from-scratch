// The village round the bay: church, farm houses, mill, fishermen's huts, jetty, straw shades, boats at anchor. houses.js and boats.js make the things, here they are put up, lit and moved.
import * as THREE from '../lib/three.js';
import { ENV, LIGHT, every, mirrored } from './core.js';
import { H, sstep } from './terrain.js';
import { solid } from './solid.js';
import { chimney } from './fire.js';
import { skinned, SKINNED } from './props.js';
import { church, finca, small, mill, huts, jetty, shades } from './houses.js';
import { buildFleet } from './boats.js';

export function buildVillage({ world, camera, props }) {
  // the oil lamps of the village are out while the sun is up. They share everything with the things of props.js except this light
  const light = { value: new THREE.Vector3() }, own = { ...SKINNED, uLamp: light }, mats = { solid: skinned('', {}, own), thin: skinned('thin', {}, own) };
  const wheel = mill(world, mats), places = [church(world, mats), finca(world, mats), small(world, mats), wheel, huts(world, mats, [0, 1, 2]), huts(world, mats, [3, 4]), jetty(world, mats), shades(world, mats)]; mirrored(places[6].root);
  const fleet = buildFleet({ world, camera, props, own }), halos = [], leaves = []; for (const p of places) for (const o of p.far) o.userData.halo ? halos.push(o) : leaves.push({ o, at: p.root.position, till: o.userData.till });
  // the stove behind the bar and its pipe stand in props.js, the smoke comes from here
  const bar = new THREE.Group(); bar.position.set(84, H(84, 14), 14); bar.rotation.y = .22; world.add(bar); leaves.push({ o: chimney(bar, 3.1, 6.1, 3.95, .32, 7), at: bar.position, till: 130 }); solid({ x: 87.89, z: 17.18, hw: .5, hd: .4, turn: .22, y: bar.position.y + 1.5 });
  let forced = null, dark = 0, lit = -1;
  every((dt, tt) => {
    // main.js says with night(k) how dark it is. Without it: whenever the sun gives little light
    dark += ((forced ?? 1 - sstep(2.7, 4.6, LIGHT.sun.intensity)) - dark) * Math.min(1, dt * 2.2); const k = dark * (1 + .035 * Math.sin(tt * 5.3) + .025 * Math.sin(tt * 8.9 + 1.3)); light.value.set(1, .54, .21).multiplyScalar(k * 1.75);
    if (Math.abs(dark - lit) > .004) { lit = dark; halos.forEach((o, i) => { o.visible = dark > .12 + .6 * i / halos.length; }); }      // one lamp after the other
    for (const { o, at, till } of leaves) o.visible = at.distanceTo(camera.position) < till;
    wheel.hub.rotation.z -= dt * Math.min(1.25, .07 + .85 * ENV.wind + .5 * ENV.gust); fleet.update(dt, tt);
  });
  for (const o of halos) o.visible = false;
  return { night(k) { forced = k ?? null; }, boats: fleet.boats };      // night(0..1) sets the lamps by hand, night() lets them follow the light again
}
