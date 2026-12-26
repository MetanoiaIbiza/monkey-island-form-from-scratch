// Surfaces: rock texture from three sides, rain on materials, soft contact shadows under feet and paws. core.js puts GLSL_CONTACT, GLSL_TOUCH and GLSL_WET into every lit material.
import * as THREE from '../lib/three.js';

// uOcc: two groups (person, dog) of one big ball (nothing to do outside of it) and five small ones that take light away
export const GLSL_CONTACT = `
float envContact( vec3 p, vec3 n ) {
  float o = 1.;
  for ( int g = 0; g < 2; g ++ ) {
    vec4 b = uOcc[ g * 6 ]; vec3 q = b.xyz - p; float far_ = dot( q, q ) / max( b.w * b.w, 1e-6 ), k = 1.; if ( b.w <= 0. || far_ > 1. ) continue;
    for ( int i = 1; i < 6; i ++ ) { vec4 s = uOcc[ g * 6 + i ]; vec3 v = s.xyz - p; float r2 = s.w * s.w, l2 = max( dot( v, v ), r2 ); k *= 1. - .88 * clamp( dot( n, v ) * inversesqrt( l2 ) * .8 + .2, 0., 1. ) * r2 / l2; }
    o *= mix( k, 1., far_ * far_ * ( 3. - 2. * far_ ) );      // runs out softly, the edge of the big ball never shows
  }
  return o;
}`;
// at the end of the lighting: under feet and paws less light arrives. ENV_NOOCC switches it off for a material
export const GLSL_TOUCH = `
#if defined( USE_FOG ) && defined( STANDARD ) && ! defined( ENV_NOOCC )
  { float occ_ = envContact( vWpos, inverseTransformDirection( normal, viewMatrix ) );
    reflectedLight.indirectDiffuse *= occ_; reflectedLight.indirectSpecular *= occ_; reflectedLight.directDiffuse *= .3 + .7 * occ_; }
#endif
`;
// rain makes everything darker and shinier, most of all what looks up. Walls get wet in streaks, flat things keep drier islands for a while. ENV_DRY switches it off, ENV_SOAK (0..1) says how much a material takes up
export const GLSL_WET = `#if defined( USE_FOG ) && ! defined( ENV_DRY )
  if ( E_WET * ENV_SOAK > .004 ) {
    float up_ = clamp( dot( normal, ( viewMatrix * vec4( 0., 1., 0., 0. ) ).xyz ), 0., 1. ), side_ = ( vWpos.x + vWpos.z ) * .31;
    float run_ = texture2D( uNoise, vec2( side_ * 2.3, vWpos.y * .11 + .01 * side_ ) ).r, lie_ = texture2D( uNoise, vWpos.xz * .23 ).r;
    float wet_ = ENV_SOAK * mix( E_WET * ( .35 + .5 * smoothstep( .35, .65, run_ ) ), smoothstep( lie_ * .7, lie_ * .7 + .3, E_WET ), up_ * up_ );
    diffuseColor.rgb *= 1. - .42 * wet_; roughnessFactor = mix( roughnessFactor, roughnessFactor * .34 + .04, wet_ );
  }
#endif
`;

/* ================= rock texture from three sides ================= */
let rockT = null;
// limestone, worked out here: soft stains, beds that lean a little, broken lines, pores. 
export function rockTex() {
  if (rockT) return rockT;
  const W = 256, d = new Uint8Array(W * W * 4), hash = (x, y, p, s) => { const n = Math.sin(((x % p + p) % p) * 127.1 + ((y % p + p) % p) * 311.7 + s * 74.7) * 43758.5453; return n - Math.floor(n); }, soft = f => f * f * (3 - 2 * f);
  const val = (u, v, p, s) => { const x = u * p, y = v * p, i = Math.floor(x), j = Math.floor(y), a = soft(x - i), b = soft(y - j); return (hash(i, j, p, s) * (1 - a) + hash(i + 1, j, p, s) * a) * (1 - b) + (hash(i, j + 1, p, s) * (1 - a) + hash(i + 1, j + 1, p, s) * a) * b; };
  const sum = (u, v, p, s) => { let r = 0, w = .53; for (let k = 0; k < 4; k++) { r += w * val(u, v, p << k, s + k); w *= .5; } return r; };
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const u = x / W, v = y / W, n = sum(u, v, 4, 1), m = sum(u, v, 7, 9), bed = val(u + n * .05, v * 1 + n * .08, 14, 21) * .6 + val(u * 1, v + n * .06, 32, 23) * .4, line = Math.max(0, 1 - Math.abs(n - m) * 26) * val(u, v, 6, 31), pore = hash(x, y, W, 41) > .985 ? .8 : 1;
    const g = (.30 + .34 * n + .20 * bed + .10 * (hash(x, y, W, 43) - .5)) * (1 - .42 * line) * pore, i = (y * W + x) * 4; d[i] = Math.min(255, g * 262); d[i + 1] = Math.min(255, g * (246 + 14 * m)); d[i + 2] = Math.min(255, g * (222 + 40 * m)); d[i + 3] = 255;
  }
  rockT = new THREE.DataTexture(d, W, W, THREE.RGBAFormat); rockT.wrapS = rockT.wrapT = THREE.RepeatWrapping; rockT.magFilter = THREE.LinearFilter; rockT.minFilter = THREE.LinearMipmapLinearFilter; rockT.generateMipmaps = true; rockT.anisotropy = 4; rockT.needsUpdate = true; return rockT;
}
const TRI_V = `
  { vec4 rw_ = vec4( transformed, 1. ); vec3 rn_ = objectNormal;
  #ifdef USE_INSTANCING
    rw_ = instanceMatrix * rw_; rn_ = mat3( instanceMatrix ) * rn_;
  #endif
    rw_ = modelMatrix * rw_; vRW = rw_.xyz; vRN = normalize( mat3( modelMatrix ) * rn_ ); }`;
const TRI_F = `uniform sampler2D uRock; uniform float uRockS, uRockA; varying vec3 vRW; varying vec3 vRN;
  vec3 rockTri() { vec3 bw = pow( abs( normalize( vRN ) ), vec3( 4. ) ); bw /= ( bw.x + bw.y + bw.z + 1e-5 ); vec3 p = vRW * uRockS;
    return texture2D( uRock, p.zy ).rgb * bw.x + texture2D( uRock, p.xz + .37 ).rgb * bw.y + texture2D( uRock, p.xy + .71 ).rgb * bw.z; }
`;
export function rockify(mat, scale, amt, steep = false) {
  if (mat.userData.rockified) return mat; mat.userData.rockified = true;
  const prev = mat.onBeforeCompile && mat.onBeforeCompile !== THREE.Material.prototype.onBeforeCompile ? mat.onBeforeCompile : null;
  mat.onBeforeCompile = (sh, r) => {
    sh.uniforms.uRock = { value: rockTex() }; sh.uniforms.uRockS = { value: scale }; sh.uniforms.uRockA = { value: amt };
    sh.vertexShader = 'varying vec3 vRW; varying vec3 vRN;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>' + TRI_V);
    let f = sh.fragmentShader;
    if (steep) {
      f = f.replace('#include <map_fragment>', 'vec4 preMapDC = diffuseColor;\n#include <map_fragment>');
      f = f.replace('#include <color_fragment>', `#include <color_fragment>
        { float st_ = smoothstep( .42, .72, 1. - normalize( vRN ).y ); vec3 rk_ = preMapDC.rgb * rockTri() * 2.;
        #ifdef USE_COLOR
          rk_ *= vColor.rgb;
        #endif
          diffuseColor.rgb = mix( diffuseColor.rgb, rk_, st_ * uRockA ); }`);
    } else f = f.replace('#include <color_fragment>', '#include <color_fragment>\n  diffuseColor.rgb *= mix( vec3( 1. ), rockTri() * 2., uRockA );');
    sh.fragmentShader = f.replace('#include <common>', '#include <common>\n' + TRI_F);
    if (prev) prev(sh, r);
  };
  const key = 'rock' + (steep ? 's' : 'm') + (prev ? prev.toString().length : 0);
  mat.customProgramCacheKey = () => key; return mat;
}
