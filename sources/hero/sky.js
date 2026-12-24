// copied from the game (sky shader) so the viewer uses the same light
const SKY_V = 'varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; gl_Position.z = gl_Position.w; }';
const SKY_F = `varying vec3 vW; uniform vec3 sunDir; uniform float time;
  float h1(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
  float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
  float fb(vec2 p){float a=0.,w=.5;for(int i=0;i<5;i++){a+=w*n2(p);p*=2.03;w*=.5;}return a;}
  vec3 L(vec3 c){return pow(c,vec3(2.2));}
  void main(){
    vec3 d = normalize(vW - cameraPosition); float h = d.y; float sd = max(dot(d, sunDir), 0.);
    float az = .5 + .5*dot(normalize(d.xz+1e-4), normalize(sunDir.xz));
    vec3 zen = L(vec3(.09,.17,.36)), mid = L(vec3(.36,.33,.55)), low = L(vec3(.95,.55,.36)), hor = L(vec3(1.,.80,.55));
    vec3 c = mix(hor, low, smoothstep(.0,.06,h));
    c = mix(c, mid, smoothstep(.05,.22,h));
    c = mix(c, zen, smoothstep(.2,.65,h));
    c = mix(c, c*vec3(1.15,.95,.85), az*smoothstep(.35,.0,h));
    c = mix(c, L(vec3(.55,.42,.42)), smoothstep(0.,-.08,h));
    c += L(vec3(1.,.62,.32)) * (pow(sd,6.)*.55 + pow(sd,40.)*.9) * (1.-smoothstep(.0,.5,h)*.5);
    c += L(vec3(1.,.9,.7)) * smoothstep(.99955,.9998,sd) * 9.;
    if(h > .015){ vec2 uv = d.xz/(h+.12)*1.6 + vec2(time*.004,0.); float cl = fb(uv*vec2(.6,2.2)); cl = smoothstep(.52,.78,cl)*smoothstep(.015,.08,h)*smoothstep(.55,.2,h);
      vec3 cc = mix(L(vec3(1.,.62,.45)), L(vec3(.62,.45,.6)), smoothstep(.05,.4,h)); cc += L(vec3(1.,.7,.4))*pow(sd,4.)*.8; c = mix(c, cc, cl*.85); }
    gl_FragColor = vec4(c,1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

export {SKY_V,SKY_F};
