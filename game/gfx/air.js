// Air and clear sky as shader functions. core.js puts them into EVERY material of the game, so keep them short: they run for each pixel of the screen.
// Values E_... are listed in core.js. All colours are linear light.
export const GLSL_AIR = `
// the clear sky in direction d, without clouds and sun disc. Sea and air use the same function, so far land melts into the sky behind it
vec3 envSky( vec3 d ) {
  float h = max( d.y, 0. ), s = dot( d, E_SUNDIR ), az = .5 + .5 * dot( d.xz, E_SUNDIR.xz ) * inversesqrt( dot( d.xz, d.xz ) + 1e-4 );
  vec3 w = exp( -vec3( h * ( 1.1 + 2.6 * h ), h * ( 5. + 26. * h ), h * 24. ) );      // four colours that fade into each other the way real air does: deep above, paler and paler towards the horizon, without visible steps
  vec3 c = mix( mix( mix( E_TOP, E_MID, w.x ), E_LOW, w.y ), E_HOR, w.z );
  c *= 1. + ( az - .55 ) * w.x * E_GILD * vec3( .20, .08, -.08 );             // warmer and brighter towards the low sun, cooler away from it
  vec3 g = exp( ( s - 1. ) * vec3( 3.2, 14., 90. ) );                         // glow of the sun in the haze: wide, near, close
  c += E_SUNCOL * E_SUNVIS * ( .10 * g.x + .30 * g.y + .75 * g.z );
  return c + E_FLASH * vec3( .30, .33, .46 );
}
// how much air lies between the eye and the point wp: haze that thins out with height, and mist that lies on the sea with an uneven, slowly moving top
float envHaze( vec3 wp ) {
  vec3 v = wp - cameraPosition; float l = length( v ), y0 = max( cameraPosition.y, 0. ), t = ( l + 190. * smoothstep( 14., 190., l ) ) * E_FOGD * exp( -.0032 * ( y0 + max( wp.y, 0. ) ) );      // a little more in the middle distance, so that hills, trees and coast lie in layers
  { float in_ = smoothstep( 70., 330., l ) * smoothstep( 40., 150., wp.z ); if ( in_ > 0. ) t += in_ * ( 60. * E_FOGD + E_GILD * ( 1. - E_NIGHT ) * ( .04 + .24 * exp( -.045 * max( wp.y - 10., 0. ) ) ) ); }      // over the land: slope behind slope a little paler. When the sun is low, haze gathers in the valleys
  if ( E_MIST > 1e-4 ) {
    float n = texture2D( uNoise, vec2( wp.x + wp.y * .6, wp.z * .7 + wp.y * 2.6 ) * .0042 + vec2( E_CLOUDX, E_CLOUDZ ) * .0011 ).r - .5;
    float y1 = max( wp.y - n * 16. * smoothstep( 40., 200., l ), 0. ), k = ( y1 - y0 ) * E_FOGF;
    t += l * E_MIST * ( 1. + n * .9 ) * exp( -y0 * E_FOGF ) * ( abs( k ) > 1e-3 ? ( 1. - exp( -k ) ) / k : 1. );
  }
  return t;
}
// how much of a thing at wp still reaches the eye (1 near .. 0 far)
float envThrough( vec3 wp ) { return exp( -envHaze( wp ) ); }
// the colour everything fades into in direction d
vec3 envVeil( vec3 d ) {
  vec3 far = envSky( normalize( vec3( d.x, clamp( d.y, .004, .1 ) + .07 * E_RAIN, d.z ) ) );        // through falling rain nothing is as bright as the strip of light on the horizon
  return far * mix( vec3( .86, .89, .94 ), vec3( 1. ), smoothstep( -.022, .004, d.y ) );             // over the water the air is a little darker than the sky above it: a soft but clear horizon
}
vec3 envAir( vec3 col, vec3 wp ) {
  vec3 t = exp( -envHaze( wp ) * vec3( .84, 1., 1.24 ) );       // air swallows blue first and gives sky light back
  return mix( envVeil( normalize( wp - cameraPosition ) ), col, t );
}
// shadows of the clouds, drifting over land and sea: multiply sunlight with this
float envCloud( vec3 wp ) {
  if ( E_CLOUDS <= 0. ) return 1.;
  float n = texture2D( uNoise, ( wp.xz + vec2( E_CLOUDX, E_CLOUDZ ) ) * .0031 ).r;
  return 1. - E_CLOUDS * smoothstep( .62 - .4 * E_COVER, .86 - .4 * E_COVER, n );
}
`;
