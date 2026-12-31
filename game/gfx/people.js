// Skin, hair, fur and cloth. The light model of the engine stays, each kind of material gets one or two things it really does with light.
// Use inside onBeforeCompile:  sh.fragmentShader = asPeople( sh.fragmentShader, kindOf( material.name ) )   and put the kind into the cache key.
import * as THREE from '../lib/three.js';

const KIND = [[/skin/, 'SKIN'], [/hair|beard|brows|lashes/, 'HAIR'], [/coat/, 'FUR'], [/shirt|tee|trousers|jacket|straps|cap|hat|bow|cloth/, 'CLOTH']];
export const kindOf = name => (KIND.find(([re]) => re.test(name || '')) || [0, ''])[1];

// nl_, nv_: how far the surface looks towards the light and the eye. back_: the light stands behind the figure. All of it runs once per lamp, so keep it short
const LOOK = {
  // light travels a little way under the skin: the edge of the shadow gets soft and warm, thin edges glow against the sun. A second, sharper highlight for the natural shine
  SKIN: `vec3 w_ = vec3( .22, .1, .06 ), soft_ = .96 * pow( saturate( ( nl_ + w_ ) / ( 1. + w_ ) ), vec3( 1.15 ) );
    PhysicalMaterial shine_ = material; shine_.roughness = max( material.roughness * .6, .08 );
    reflectedLight.directSpecular += irradiance * .3 * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, shine_ );
    reflectedLight.directDiffuse += directLight.color * ( soft_ + pow( back_, 3. ) * edge_ * edge_ * vec3( .42, .19, .11 ) ) * BRDF_Lambert( material.diffuseColor );`,
  // strands shine across their direction: one narrow white highlight and one wide one in the colour of the hair. The strands run down over the head
  HAIR: `vec3 up_ = ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz, t_ = normalize( up_ - geometryNormal * dot( up_, geometryNormal ) + vec3( 1e-4 ) ), h_ = normalize( directLight.direction + geometryViewDir );
    #ifdef STRANDS
    t_ = normalize( t_ + geometryNormal * ( strand_ - .5 ) * .5 );
    #endif
    float a_ = dot( normalize( t_ + geometryNormal * .1 ), h_ ), b_ = dot( normalize( t_ - geometryNormal * .2 ), h_ ), lit_ = saturate( nl_ * .8 + .2 );
    reflectedLight.directSpecular += directLight.color * lit_ * ( .012 * pow( max( 1. - a_ * a_, 0. ), 40. ) + .22 * pow( max( 1. - b_ * b_, 0. ), 9. ) * material.diffuseColor );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .25 ) / 1.25 ) + pow( back_, 4. ) * edge_ * edge_ * edge_ * 2.5 ) * BRDF_Lambert( material.diffuseColor );`,
  // short fur: the tips catch light at the outline of the body
  FUR: `reflectedLight.directSpecular += irradiance * .7 * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .18 ) / 1.18 ) * BRDF_Lambert( material.diffuseColor ) + edge_ * edge_ * edge_ * saturate( nl_ * .6 + .4 ) * ( material.diffuseColor * .5 + .02 ) * RECIPROCAL_PI );`,
  // short fur whose hairs have a direction (comb_, gfx/fur.js): a sharp white highlight and a wide one in the colour of the coat run across the hairs, light comes a little way round the body
  COAT: `vec3 h_ = normalize( directLight.direction + geometryViewDir ); float a_ = dot( normalize( comb_ + geometryNormal * .16 ), h_ ), b_ = dot( normalize( comb_ - geometryNormal * .12 ), h_ ), lit_ = saturate( nl_ * .85 + .15 );
    reflectedLight.directSpecular += directLight.color * lit_ * ( .0055 * pow( max( 1. - a_ * a_, 1e-4 ), 26. ) + ( .007 + .16 * material.diffuseColor ) * pow( max( 1. - b_ * b_, 1e-4 ), 9. ) );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .2 ) / 1.2 ) * BRDF_Lambert( material.diffuseColor ) + edge_ * edge_ * edge_ * saturate( nl_ * .6 + .4 + back_ * .6 ) * ( material.diffuseColor * .5 + .025 ) * RECIPROCAL_PI );`,
  // woven cloth: a little fuzz at the outline, softer shadow edge
  CLOTH: `reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
    reflectedLight.directDiffuse += directLight.color * ( saturate( ( nl_ + .1 ) / 1.1 ) * BRDF_Lambert( material.diffuseColor ) + edge_ * edge_ * edge_ * edge_ * saturate( nl_ * .6 + .4 ) * ( material.diffuseColor * .5 + .015 ) * RECIPROCAL_PI );`
};
const SPEC = 'reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );', DIFF = 'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );';
export function asPeople(fragmentShader, kind) {
  const c = THREE.ShaderChunk.lights_physical_pars_fragment; if (!LOOK[kind] || !c.includes(SPEC) || !c.includes(DIFF)) return fragmentShader;
  const head = 'float nl_ = dot( geometryNormal, directLight.direction ), nv_ = saturate( dot( geometryNormal, geometryViewDir ) ), back_ = saturate( - dot( geometryViewDir, directLight.direction ) ), edge_ = 1. - nv_;\n    ';
  return fragmentShader.replace('#include <lights_physical_pars_fragment>', c.replace(SPEC, kind === 'SKIN' ? SPEC : '').replace(DIFF, head + LOOK[kind]));
}

/* ================= pores you can see up close (not on phones) ================= */
let poreTex = null;
function pores() {
  if (poreTex) return poreTex;
  let s = 77123; const r = () => (s = (s * 16807) % 2147483647) / 2147483647, N = 256, h = new Float32Array(N * N), at = (x, y) => h[((y + N) % N) * N + (x + N) % N];
  for (let o = 0, f = 16, a = .5; o < 3; o++, f *= 2, a *= .5) { const g = Array.from({ length: f * f }, r); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const u = x / N * f, v = y / N * f, i = u | 0, j = v | 0, e = u - i, w = v - j, q = (a_, b_) => g[(b_ % f) * f + a_ % f], E = e * e * (3 - 2 * e), W = w * w * (3 - 2 * w); h[y * N + x] += a * ((q(i, j) * (1 - E) + q(i + 1, j) * E) * (1 - W) + (q(i, j + 1) * (1 - E) + q(i + 1, j + 1) * E) * W); } }
  for (let i = 0; i < 1500; i++) { const x = r() * N, y = r() * N, R = 1.5 + r() * 1.5, d = .5 + r() * .7; for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) { const px = Math.floor(x) + dx, py = Math.floor(y) + dy, q = Math.hypot(px + .5 - x, py + .5 - y) / R; if (q < 1.6) h[((py + N) % N) * N + (px + N) % N] -= d * Math.exp(-q * q * 2) * .55; } }
  const d = new Uint8Array(N * N * 4); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const nx = at(x - 1, y) - at(x + 1, y), ny = at(x, y - 1) - at(x, y + 1), l = Math.hypot(nx, ny, 1), i = (y * N + x) * 4; d[i] = (nx / l * .5 + .5) * 255; d[i + 1] = (ny / l * .5 + .5) * 255; d[i + 2] = (1 / l * .5 + .5) * 255; d[i + 3] = 255; }
  poreTex = new THREE.DataTexture(d, N, N); poreTex.wrapS = poreTex.wrapT = THREE.RepeatWrapping; poreTex.magFilter = THREE.LinearFilter; poreTex.minFilter = THREE.LinearMipmapLinearFilter; poreTex.generateMipmaps = true; poreTex.anisotropy = 4; poreTex.needsUpdate = true; return poreTex;
}
export function withPores(sh) {
  sh.uniforms.uPore = { value: pores() };
  sh.fragmentShader = 'uniform sampler2D uPore;\n' + sh.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      #ifdef USE_MAP
      { vec3 pn_ = texture2D(uPore, vMapUv * 19.).xyz * 2. - 1.; vec3 t_ = normalize(cross(normal, vec3(.13, .97, .21))), b_ = cross(normal, t_); normal = normalize(normal + (t_ * pn_.x + b_ * pn_.y) * .42); }
      #endif`);
}

// skin is never one colour: a little more and less blood in patches, a finer grain, more shine in one place than in the next (not on phones)
export function skinLife(sh) {
  sh.uniforms.uPore = { value: pores() };
  sh.fragmentShader = 'uniform sampler2D uPore;\n' + sh.fragmentShader.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
      #ifdef USE_MAP
      { vec3 pn_ = texture2D( uPore, vMapUv * 25. ).xyz * 2. - 1.; vec3 t_ = normalize( cross( normal, vec3( .13, .97, .21 ) ) ), b_ = cross( normal, t_ ); normal = normalize( normal + ( t_ * pn_.x + b_ * pn_.y ) * .3 );
        float a_ = texture2D( uNoise, vMapUv * 5. ).r - .5, c_ = texture2D( uNoise, vMapUv * 23. + .3 ).r - .5; diffuseColor.rgb *= 1. + vec3( .05, -.09, -.1 ) * a_ + .1 * c_; roughnessFactor *= 1. + .5 * a_ + .4 * c_; }
      #endif`);
}

/* ================= a warm key light and a light from behind, only on people: title, talks and ending ================= */
// built into their materials, so the world pays nothing for it and nothing has to be recompiled when it goes on or off
export const KEY = { duoKeyDir: { value: new THREE.Vector3(.5, .55, .8).normalize() }, duoKeyCol: { value: new THREE.Color(0, 0, 0) }, duoRimDir: { value: new THREE.Vector3(-.75, .45, .15).normalize() }, duoRimCol: { value: new THREE.Color(0, 0, 0) } };
// wet: 0 dry .. 1 just out of the water, for one figure: cloth and hair get darker and shine, skin only shines
export function wetLook(sh, wet, kind) {
  sh.uniforms.duoWet = wet; sh.fragmentShader = 'uniform float duoWet;\n' + sh.fragmentShader.replace('#include <lights_physical_fragment>', `diffuseColor.rgb *= 1. - ${kind === 'SKIN' ? '.12' : '.46'} * duoWet; roughnessFactor = mix( roughnessFactor, roughnessFactor * ${kind === 'SKIN' ? '.5' : '.42'} + .06, duoWet );
#include <lights_physical_fragment>`);
}
export function keyLight(sh) {
  Object.assign(sh.uniforms, KEY);
  sh.fragmentShader = 'uniform vec3 duoKeyDir, duoKeyCol, duoRimDir, duoRimCol;\n' + sh.fragmentShader.replace('#include <lights_fragment_begin>', `#include <lights_fragment_begin>
    #ifdef RE_Direct
    { IncidentLight kl; kl.visible = true;
      kl.color = duoKeyCol; kl.direction = normalize((viewMatrix * vec4(duoKeyDir, 0.)).xyz); RE_Direct( kl, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
      kl.color = duoRimCol; kl.direction = normalize((viewMatrix * vec4(duoRimDir, 0.)).xyz); RE_Direct( kl, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight ); }
    #endif`);
}
