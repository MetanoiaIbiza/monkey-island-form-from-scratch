// Calculates the light that never moves in the cave: for every corner of the rock, how much of each of four lights arrives there, with shadows and all reflections between the walls.
// trace <shape.bin> <light.bin> <samples per corner> <threads>        shape.bin comes from shape.mjs, light.bin has 6 floats per corner: sea, beam, lamp, passage, open (3 m), open (.5 m)
#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } V;
static inline V v(float x, float y, float z) { V a = { x, y, z }; return a; }
static inline V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float k) { return v(a.x * k, a.y * k, a.z * k); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline V norm(V a) { return mul(a, 1 / sqrtf(dot(a, a) + 1e-20f)); }
#define PI 3.14159265f
#define ALB .5f

typedef struct { V a, e1, e2, n; int kind; } Tri;                       // kind 0 rock, 1 door (gone in the open state), 2 water, 3 passage (only there in the open state)
typedef struct { V lo, hi; int first, count; } Node;                    // count 0: children are first, first + 1
static Tri *T; static int nT; static Node *N; static int nN; static V *P, *Nr; static float *Rad; static int nP;
static float L_lamp[3], L_top[3], L_foot[3], L_beamR, L_quad[5];        // from the shape file

static void build(int me, int first, int count, int depth) {
  Node *k = &N[me]; V lo = v(1e9, 1e9, 1e9), hi = v(-1e9, -1e9, -1e9), cl = lo, ch = hi;
  for (int i = first; i < first + count; i++) { V p[3] = { T[i].a, add(T[i].a, T[i].e1), add(T[i].a, T[i].e2) }; for (int j = 0; j < 3; j++) { lo = v(fminf(lo.x, p[j].x), fminf(lo.y, p[j].y), fminf(lo.z, p[j].z)); hi = v(fmaxf(hi.x, p[j].x), fmaxf(hi.y, p[j].y), fmaxf(hi.z, p[j].z)); }
    V c = add(T[i].a, mul(add(T[i].e1, T[i].e2), 1 / 3.f)); cl = v(fminf(cl.x, c.x), fminf(cl.y, c.y), fminf(cl.z, c.z)); ch = v(fmaxf(ch.x, c.x), fmaxf(ch.y, c.y), fmaxf(ch.z, c.z)); }
  k->lo = lo; k->hi = hi; k->first = first; k->count = count; if (count <= 4 || depth > 40) return;
  // best cut out of 16 per axis (surface area)
  float best = 1e30f; int ba = -1; float bp = 0; float *CL = &cl.x, *CH = &ch.x;
  for (int ax = 0; ax < 3; ax++) { float w = CH[ax] - CL[ax]; if (w < 1e-5f) continue; int cn[16] = { 0 }; V bl[16], bh[16]; for (int b = 0; b < 16; b++) { bl[b] = v(1e9, 1e9, 1e9); bh[b] = v(-1e9, -1e9, -1e9); }
    for (int i = first; i < first + count; i++) { V c = add(T[i].a, mul(add(T[i].e1, T[i].e2), 1 / 3.f)); int b = (int)(((&c.x)[ax] - CL[ax]) / w * 15.99f); cn[b]++; V p[3] = { T[i].a, add(T[i].a, T[i].e1), add(T[i].a, T[i].e2) }; for (int j = 0; j < 3; j++) { bl[b] = v(fminf(bl[b].x, p[j].x), fminf(bl[b].y, p[j].y), fminf(bl[b].z, p[j].z)); bh[b] = v(fmaxf(bh[b].x, p[j].x), fmaxf(bh[b].y, p[j].y), fmaxf(bh[b].z, p[j].z)); } }
    float la[16], ra[16]; int lc[16], rc[16]; V a = v(1e9, 1e9, 1e9), z = v(-1e9, -1e9, -1e9); int c = 0;
    #define AREA(a, z) ({ V q = sub(z, a); q.x < 0 ? 0.f : q.x * q.y + q.y * q.z + q.z * q.x; })
    #define GROW(b) a = v(fminf(a.x, bl[b].x), fminf(a.y, bl[b].y), fminf(a.z, bl[b].z)); z = v(fmaxf(z.x, bh[b].x), fmaxf(z.y, bh[b].y), fmaxf(z.z, bh[b].z)); c += cn[b];
    for (int b = 0; b < 16; b++) { GROW(b) la[b] = AREA(a, z); lc[b] = c; } a = v(1e9, 1e9, 1e9); z = v(-1e9, -1e9, -1e9); c = 0; for (int b = 15; b >= 0; b--) { GROW(b) ra[b] = AREA(a, z); rc[b] = c; }
    for (int b = 0; b < 15; b++) if (lc[b] && rc[b + 1]) { float s = la[b] * lc[b] + ra[b + 1] * rc[b + 1]; if (s < best) { best = s; ba = ax; bp = CL[ax] + (b + 1) * w / 15.99f; } } }
  if (ba < 0) return;
  int i = first, j = first + count - 1; while (i <= j) { V c = add(T[i].a, mul(add(T[i].e1, T[i].e2), 1 / 3.f)); if ((&c.x)[ba] < bp) i++; else { Tri t = T[i]; T[i] = T[j]; T[j--] = t; } }
  int l = i - first; if (l == 0 || l == count) return;
  int ch0 = nN; nN += 2; k->first = ch0; k->count = 0; build(ch0, first, l, depth + 1); build(ch0 + 1, i, count - l, depth + 1);
}
static inline int box(const Node *k, V o, V inv, float tm) {
  float a = (k->lo.x - o.x) * inv.x, b = (k->hi.x - o.x) * inv.x, t0 = fminf(a, b), t1 = fmaxf(a, b);
  a = (k->lo.y - o.y) * inv.y; b = (k->hi.y - o.y) * inv.y; t0 = fmaxf(t0, fminf(a, b)); t1 = fminf(t1, fmaxf(a, b));
  a = (k->lo.z - o.z) * inv.z; b = (k->hi.z - o.z) * inv.z; t0 = fmaxf(t0, fminf(a, b)); t1 = fminf(t1, fmaxf(a, b)); return t1 >= fmaxf(t0, 0) && t0 < tm;
}
// nearest hit, or with any = 1 just whether something is in the way. open: the door is gone
static int shoot(V o, V d, float *tm, int *id, int open, int any) {
  V inv = v(1 / (fabsf(d.x) < 1e-9f ? 1e-9f : d.x), 1 / (fabsf(d.y) < 1e-9f ? 1e-9f : d.y), 1 / (fabsf(d.z) < 1e-9f ? 1e-9f : d.z)); int st[64], sp = 0, got = 0; st[sp++] = 0;
  while (sp) { const Node *k = &N[st[--sp]]; if (!box(k, o, inv, *tm)) continue;
    if (!k->count) { int near = dot(d, sub(N[k->first + 1].lo, N[k->first].lo)) < 0; st[sp++] = k->first + !near; st[sp++] = k->first + near; continue; }
    for (int i = k->first; i < k->first + k->count; i++) { const Tri *t = &T[i]; if (open ? t->kind == 1 : t->kind == 3) continue; V p = cross(d, t->e2); float det = dot(t->e1, p); if (fabsf(det) < 1e-12f) continue; float iv = 1 / det; V s = sub(o, t->a); float u = dot(s, p) * iv; if (u < 0 || u > 1) continue; V q = cross(s, t->e1); float w = dot(d, q) * iv; if (w < 0 || u + w > 1) continue; float tt = dot(t->e2, q) * iv; if (tt > 1e-4f && tt < *tm) { if (any) return 1; *tm = tt; *id = i; got = 1; } } }
  return got;
}
static inline int blocked(V o, V d, float t, int open) { int id; return shoot(o, d, &t, &id, open, 1); }

static inline float rnd(uint64_t *s) { uint64_t x = *s; x ^= x << 13; x ^= x >> 7; x ^= x << 17; *s = x; return (float)((x >> 40) * (1.0 / 16777216.0)); }
static V around(V n, float a, float b) { V t = fabsf(n.y) < .9f ? norm(cross(n, v(0, 1, 0))) : v(1, 0, 0), u = cross(n, t); float r = sqrtf(a), f = 2 * PI * b; return norm(add(add(mul(t, r * cosf(f)), mul(u, r * sinf(f))), mul(n, sqrtf(fmaxf(0, 1 - a))))); }
static float smooth(float a, float b, float x) { float k = (x - a) / (b - a); k = k < 0 ? 0 : k > 1 ? 1 : k; return k * k * (3 - 2 * k); }

// how strongly the water itself shines at x, z: sunlight that comes in under water through the mouth
static float waterGlow(float x, float z) { float a = (x + 21) / 9.f, b = (z - 5.8f) / 5.f; return expf(-(a * a + b * b)) + .16f * expf(-sqrtf(a * a * .5f + b * b)); }
// light that arrives directly at p (facing n)
static float quad(V p, V n, V q, V nl, float area, int open, float minD) { V l = sub(q, p); float d2 = dot(l, l), d = sqrtf(d2); l = mul(l, 1 / d); float c = dot(n, l), cl = -dot(nl, l); if (c <= 0 || cl <= 0 || blocked(p, l, d - .02f, open)) return 0; return area * c * cl / fmaxf(d2, minD); }
// light of the beam that comes back from the bright spot on the floor: follow one random ray of the beam down and see how much of it reaches p
static float spot(V p, V n, uint64_t *s) {
  V tp = v(L_top[0], L_top[1], L_top[2]), ft = v(L_foot[0], L_foot[1], L_foot[2]), ax = norm(sub(ft, tp)), t = norm(cross(ax, v(0, 1, 0))), u = cross(ax, t); float rad = L_beamR * 1.15f, r = rad * sqrtf(rnd(s)), f = 2 * PI * rnd(s), wide = 1; V o = add(ft, mul(ax, -1.6f)), q;
  o = add(o, add(mul(t, cosf(f) * r * wide), mul(u, sinf(f) * r * wide))); float tm = 9, k = 1 - smooth(L_beamR * .45f, L_beamR * 1.15f, r); int id = -1; if (k <= 0 || !shoot(o, ax, &tm, &id, 0, 0) || dot(T[id].n, ax) > 0) return 0;
  q = add(add(o, mul(ax, tm)), mul(T[id].n, .01f)); V l = sub(q, p); float d2 = dot(l, l), d = sqrtf(d2); if (d < .05f) return 0; l = mul(l, 1 / d); float c = dot(n, l), cq = -dot(T[id].n, l); if (c <= 0 || cq <= 0 || blocked(p, l, d - .02f, 0)) return 0; return 3 * k * PI * rad * rad * ALB / PI * c * cq / fmaxf(d2, .35f);
}
static void direct(V p, V n, uint64_t *s, int open, float w, float *L, int first) {
  if (open) { V q = v(L_quad[0] + rnd(s) * (L_quad[1] - L_quad[0]), L_quad[2] + rnd(s) * (L_quad[3] - L_quad[2]), L_quad[4]); L[3] += w * quad(p, n, q, v(0, 0, 1), (L_quad[1] - L_quad[0]) * (L_quad[3] - L_quad[2]), 1, 1.f); return; }
  { V q = v(-21.5f, .1f + rnd(s) * 3.7f, 3 + rnd(s) * 6); L[0] += w * .55f * quad(p, n, q, v(1, 0, 0), 22, 0, 1.f); }
  L[1] += w * spot(p, n, s);
  { V q = v(L_top[0] + (rnd(s) - .5f) * 2.6f, 8.3f, L_top[2] + (rnd(s) - .5f) * 1.2f); L[1] += w * 3.2f * quad(p, n, q, v(0, -1, 0), 2.6f * 1.2f, 0, 4.f); }   // soft daylight under the crack, stronger than in nature: it shows the way from the boat to the niche
  if (first) { V tp = v(L_top[0], L_top[1], L_top[2]), ft = v(L_foot[0], L_foot[1], L_foot[2]), ax = norm(sub(tp, ft)), r = sub(p, ft); float al = dot(r, ax), of = sqrtf(fmaxf(0, dot(r, r) - al * al)), len = sqrtf(dot(sub(tp, ft), sub(tp, ft))), rad = L_beamR * (1 - .35f * al / len), c = dot(n, ax), k = 1 - smooth(rad * .45f, rad * 1.15f, of);
    if (c > 0 && k > 0 && al < len && !blocked(p, ax, len - al, 0)) L[1] += w * c * k * 3; }
  { V q = v(L_lamp[0] + (rnd(s) - .5f) * .16f, L_lamp[1] + (rnd(s) - .5f) * .16f, L_lamp[2] + (rnd(s) - .5f) * .16f), l = sub(q, p); float d2 = dot(l, l), d = sqrtf(d2); l = mul(l, 1 / d); float c = dot(n, l); if (c > 0 && !blocked(p, l, d - .12f, 0)) L[2] += w * c / (powf(d, 1.55f) + .35f); }
}
static int SPP = 64, THREADS = 3, next = 0, bounces = 5; static float *OUT; static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static void corner(int i) {
  uint64_t s = 88172645463325252ull ^ ((uint64_t)(i + 1) * 0x9E3779B97F4A7C15ull); for (int k = 0; k < 6; k++) rnd(&s); float L[4] = { 0 }, ao = 0, cv = 0, r1 = rnd(&s), r2 = rnd(&s); V n0 = Nr[i], t = fabsf(n0.y) < .9f ? norm(cross(n0, v(0, 1, 0))) : v(1, 0, 0), u = cross(n0, t);
  for (int k = 0; k < SPP; k++) for (int open = 0; open < 2; open++) {
    float w = 1, ja = 2 * PI * rnd(&s), jr = Rad[i] * sqrtf(rnd(&s)); V p = add(add(P[i], mul(n0, .035f)), add(mul(t, cosf(ja) * jr), mul(u, sinf(ja) * jr))), n = n0;
    for (int b = 0; b <= bounces; b++) {
      direct(p, n, &s, open, w, L, b == 0); if (b == bounces) break;
      float a, c; if (b == 0) { a = fmodf(r1 + k * .7548776662f, 1); c = fmodf(r2 + k * .5698402910f, 1); } else { a = rnd(&s); c = rnd(&s); }
      V d = around(n, a, c); float tm = 200; int id = -1; int h = shoot(p, d, &tm, &id, open, 0);
      if (b == 0 && !open) { float q = h ? tm : 99; ao += q < 3 ? powf(q / 3, .7f) : 1; cv += q < .55f ? q / .55f : 1; }
      if (!h) break; const Tri *q = &T[id]; if (dot(q->n, d) > 0) break;                                   // back side of a wall: solid rock
      p = add(p, mul(d, tm)); if (q->kind == 2) { if (!open) L[0] += w * PI * waterGlow(p.x, p.z); break; }
      w *= ALB; n = q->n; p = add(p, mul(n, .01f));
    }
  }
  for (int k = 0; k < 4; k++) OUT[i * 6 + k] = L[k] / SPP; OUT[i * 6 + 4] = ao / SPP; OUT[i * 6 + 5] = cv / SPP;
}
static void *work(void *x) { (void)x; for (;;) { pthread_mutex_lock(&mu); int a = next; next += 64; pthread_mutex_unlock(&mu); if (a >= nP) return 0; for (int i = a; i < a + 64 && i < nP; i++) corner(i); } }

int main(int c, char **a) {
  FILE *f = fopen(a[1], "rb"); int32_t h[3]; if (!f || fread(h, 4, 3, f) != 3) return 1; nP = h[0]; nT = h[1]; SPP = atoi(a[3]); THREADS = atoi(a[4]);
  P = malloc(nP * sizeof(V)); Nr = malloc(nP * sizeof(V)); int32_t *I = malloc(nT * 16); T = malloc((nT + 2) * sizeof(Tri)); OUT = calloc(nP * 6, 4); Rad = calloc(nP, 4); int *cn = calloc(nP, 4); float K[15];
  size_t ok = fread(K, 4, 15, f); memcpy(L_lamp, K, 12); memcpy(L_top, K + 3, 12); memcpy(L_foot, K + 6, 12); L_beamR = K[9]; memcpy(L_quad, K + 10, 20);
  ok += fread(P, 12, nP, f) + fread(Nr, 12, nP, f) + fread(I, 16, nT, f); fclose(f); (void)ok;
  for (int i = 0; i < nT; i++) { V p = P[I[i * 4]], q = P[I[i * 4 + 1]], r = P[I[i * 4 + 2]]; T[i].a = p; T[i].e1 = sub(q, p); T[i].e2 = sub(r, p); T[i].n = norm(cross(T[i].e1, T[i].e2)); T[i].kind = I[i * 4 + 3];
    float e[3] = { sqrtf(dot(sub(q, p), sub(q, p))), sqrtf(dot(sub(r, q), sub(r, q))), sqrtf(dot(sub(p, r), sub(p, r))) }; for (int j = 0; j < 3; j++) { Rad[I[i * 4 + j]] += e[j] + e[(j + 2) % 3]; cn[I[i * 4 + j]] += 2; } }
  for (int i = 0; i < nP; i++) Rad[i] = fminf(.2f, .3f * Rad[i] / fmaxf(1, cn[i]));
  { V p[4] = { v(-40, 0, -20), v(-40, 0, 30), v(30, 0, 30), v(30, 0, -20) }; int q[2][3] = { { 0, 1, 2 }, { 0, 2, 3 } }; for (int j = 0; j < 2; j++) { Tri *t = &T[nT++]; t->a = p[q[j][0]]; t->e1 = sub(p[q[j][1]], t->a); t->e2 = sub(p[q[j][2]], t->a); t->n = norm(cross(t->e1, t->e2)); t->kind = 2; } }   // the sea
  N = malloc((2 * nT + 2) * sizeof(Node)); nN = 1; build(0, 0, nT, 0);
  pthread_t th[16]; for (int i = 0; i < THREADS; i++) pthread_create(&th[i], 0, work, 0); for (int i = 0; i < THREADS; i++) pthread_join(th[i], 0);
  f = fopen(a[2], "wb"); fwrite(OUT, 24, nP, f); fclose(f); printf("%d corners, %d triangles, %d samples\n", nP, nT, SPP); return 0;
}
