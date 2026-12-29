// Film curve and colour grade: linear light in, linear 0..1 out. Used by the last pass (post.js), or by every material directly at low quality,
// so both ways give the same colours. It runs for each pixel of every material there: keep it short.
export const GLSL_FILM = `
// film curve: open shadows, clear middle, long soft shoulder, the same for all three channels: a grey stone stays grey at every brightness. Strong colours give a part of their light
// to the other two channels before the curve and get most of it back afterwards. So they pale towards white where it gets very bright, as on a photograph, instead of clipping to a pure colour
vec3 envFilm( vec3 x ) {
  const vec3 w = vec3( .3, .5, .2 ); x = mix( vec3( dot( x, w ) ), x, .80 );
  x = x * ( x + .0471 ) / ( x * ( .95 * x + .3631 ) + .0935 );
  return clamp( ( x - .15 * dot( x, w ) ) / .85, 0., 1. );
}
vec3 envGrade( vec3 hdr ) {
  vec3 c = sqrt( envFilm( clamp( hdr, 0., 500. ) * E_EXPOSURE ) );                                         // from here on about the way the eye sees brightness
  float l = dot( c, vec3( .299, .587, .114 ) ), hi = max( c.r, max( c.g, c.b ) ), k = ( hi - min( c.r, min( c.g, c.b ) ) ) / ( hi + .001 );
  c = l + ( c - l ) * E_SAT * ( 1. - .28 * k * k );                                                        // pale colours stay what they are, very strong ones are held back
  c *= mix( vec3( 1. ), E_HITINT, smoothstep( .3, .95, l ) ) * mix( E_SHTINT, vec3( 1. ), smoothstep( 0., .55, l ) );   // a trace of warmth in the lights, of cold in the shadows
  c = clamp( c, 0., 1. ); c = mix( c, c * c * ( 3. - 2. * c ), E_CONTRAST ); return c * c;
}
`;
