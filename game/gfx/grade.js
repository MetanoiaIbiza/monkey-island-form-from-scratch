// Film curve and colour grade: linear light in, linear 0..1 out. Used by the last pass (post.js), or by every material directly at low quality,
// so both ways give the same colours. It runs for each pixel of every material there: keep it short.
export const GLSL_FILM = `
// film curve: open shadows, clear middle, long soft shoulder. Strong colours give a little of their light to the other two channels before the curve and get
// it back afterwards: so bright gold turns pale instead of clipping, and skin in warm light stays skin instead of turning orange
vec3 envFilm( vec3 x ) {
  const vec3 w = vec3( .3, .5, .2 ); x = mix( vec3( dot( x, w ) ), x, .84 );
  x = x * ( x + .0421 ) / ( x * ( .9283 * x + .3431 ) + .09435 );
  return clamp( ( x - .16 * dot( x, w ) ) / .84, 0., 1. );
}
vec3 envGrade( vec3 hdr ) {
  vec3 c = sqrt( envFilm( clamp( hdr, 0., 500. ) * E_EXPOSURE ) );                                         // from here on about the way the eye sees brightness
  float l = dot( c, vec3( .299, .587, .114 ) ), hi = max( c.r, max( c.g, c.b ) ), k = ( hi - min( c.r, min( c.g, c.b ) ) ) / ( hi + .001 );
  c = l + ( c - l ) * E_SAT * ( 1.12 - .12 * k - .34 * k * k * k );                                        // pale colours get a little stronger, very strong ones are held back: rich, but never neon
  c *= mix( vec3( 1. ), E_HITINT, smoothstep( .3, .95, l ) ) * mix( E_SHTINT, vec3( 1. ), smoothstep( 0., .55, l ) );   // warm lights, cool shadows
  c = clamp( c, 0., 1. ); c = mix( c, c * c * ( 3. - 2. * c ), E_CONTRAST ); return c * c;
}
`;
