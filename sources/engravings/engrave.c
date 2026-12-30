// engrave.c: the slow parts of the engraver. Build: gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC engrave.c -o engrave.so -lm
// raster: triangles -> which triangle stands at which pixel | bvh/light: sun and open sky for every pixel | blur_reg, poisson: calm line directions and an even spacing inside every region
// isolines: the lines themselves | chains: outlines from the borders between regions | strokes: lines with a swelling width -> picture, and the moment at which each place gets its ink
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#include <omp.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
typedef float f32;

// ------------------------------------------------------------------ triangles. xy in pixels, z = distance along the view (> 0). A texture with holes: tt[t] = its number or -1, uv, alpha pictures one after the other
void raster(int W, int H, int nt, const f32 *xy, const f32 *z, const int *tt, const f32 *uv, const unsigned char *tex, const int *texo, const int *texw, const int *texh, int *tid, f32 *b0, f32 *b1, f32 *zb) {
  long n = (long)W * H; for (long i = 0; i < n; i++) { tid[i] = -1; zb[i] = 1e30f; b0[i] = b1[i] = 0; }
  int nb = 24;
  #pragma omp parallel for schedule(dynamic, 1)
  for (int b = 0; b < nb; b++) {
    int ya = (long)H * b / nb, ye = (long)H * (b + 1) / nb;
    for (int t = 0; t < nt; t++) {
      const f32 *p = xy + t * 6, *q = z + t * 3; f32 x0 = p[0], y0 = p[1], x1 = p[2], y1 = p[3], x2 = p[4], y2 = p[5];
      f32 mny = MIN(y0, MIN(y1, y2)), mxy = MAX(y0, MAX(y1, y2)); if (mxy < ya || mny > ye) continue; f32 mnx = MIN(x0, MIN(x1, x2)), mxx = MAX(x0, MAX(x1, x2)); if (mxx < 0 || mnx > W) continue;
      double ar = (double)(x1 - x0) * (y2 - y0) - (double)(x2 - x0) * (y1 - y0); if (fabs(ar) < 1e-9) continue; double ia = 1. / ar;
      int ix0 = MAX(0, (int)floorf(mnx - .5f)), ix1 = MIN(W - 1, (int)ceilf(mxx - .5f)), iy0 = MAX(ya, (int)floorf(mny - .5f)), iy1 = MIN(ye - 1, (int)ceilf(mxy - .5f)); f32 i0 = 1 / q[0], i1 = 1 / q[1], i2 = 1 / q[2];
      for (int y = iy0; y <= iy1; y++) for (int x = ix0; x <= ix1; x++) {
        double px = x + .5, py = y + .5, w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) * ia, w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) * ia, w0 = 1 - w1 - w2; if (w0 < 0 || w1 < 0 || w2 < 0) continue;
        double iz = w0 * i0 + w1 * i1 + w2 * i2; f32 zz = 1. / iz; long k = (long)y * W + x; if (zz >= zb[k]) continue; f32 c0 = w0 * i0 * zz, c1 = w1 * i1 * zz;
        if (tt[t] >= 0) { int o = tt[t]; const f32 *u = uv + t * 6; f32 c2 = 1 - c0 - c1, uu = c0 * u[0] + c1 * u[2] + c2 * u[4], vv = c0 * u[1] + c1 * u[3] + c2 * u[5]; int tw = texw[o], th = texh[o], a = (int)floorf(uu * tw), c = (int)floorf(vv * th); a = ((a % tw) + tw) % tw; c = ((c % th) + th) % th; if (tex[texo[o] + (long)c * tw + a] < 128) continue; }
        zb[k] = zz; tid[k] = t; b0[k] = c0; b1[k] = c1;
      }
    }
  }
}

// ------------------------------------------------------------------ rays
typedef struct { f32 lo[3], hi[3]; int a, n; } Node;            // n > 0: leaf with n triangles from a; n = 0: children a, a + 1
typedef struct { Node *nd; int nn; int *ord; f32 *v; int nt; } Bvh;
static void grow(f32 *lo, f32 *hi, const f32 *p) { for (int k = 0; k < 3; k++) { if (p[k] < lo[k]) lo[k] = p[k]; if (p[k] > hi[k]) hi[k] = p[k]; } }
static void bv_split(Bvh *b, const f32 *cen, int node, int a, int e) {
  Node *nd = b->nd + node; for (int k = 0; k < 3; k++) { nd->lo[k] = 1e30f; nd->hi[k] = -1e30f; } f32 clo[3] = {1e30f, 1e30f, 1e30f}, chi[3] = {-1e30f, -1e30f, -1e30f};
  for (int i = a; i < e; i++) { const f32 *t = b->v + (long)b->ord[i] * 9; grow(nd->lo, nd->hi, t); grow(nd->lo, nd->hi, t + 3); grow(nd->lo, nd->hi, t + 6); grow(clo, chi, cen + (long)b->ord[i] * 3); }
  int n = e - a; if (n <= 4) { nd->a = a; nd->n = n; return; }
  int ax = 0; f32 ex = chi[0] - clo[0]; for (int k = 1; k < 3; k++) if (chi[k] - clo[k] > ex) { ex = chi[k] - clo[k]; ax = k; }
  int m = (a + e) / 2;
  if (ex > 1e-12f) {      // the best of 16 places to cut (surface times number)
    enum { NB = 16 }; f32 bl[NB][3], bh[NB][3]; int cn[NB] = {0}; for (int i = 0; i < NB; i++) for (int k = 0; k < 3; k++) { bl[i][k] = 1e30f; bh[i][k] = -1e30f; }
    f32 sc = NB * .9999f / ex; for (int i = a; i < e; i++) { int o = b->ord[i], j = (int)((cen[(long)o * 3 + ax] - clo[ax]) * sc); const f32 *t = b->v + (long)o * 9; cn[j]++; grow(bl[j], bh[j], t); grow(bl[j], bh[j], t + 3); grow(bl[j], bh[j], t + 6); }
    f32 best = 1e38f; int bj = -1; for (int j = 1; j < NB; j++) { f32 l0[3] = {1e30f, 1e30f, 1e30f}, h0[3] = {-1e30f, -1e30f, -1e30f}, l1[3] = {1e30f, 1e30f, 1e30f}, h1[3] = {-1e30f, -1e30f, -1e30f}; int n0 = 0, n1 = 0;
      for (int i = 0; i < NB; i++) if (cn[i]) { if (i < j) { n0 += cn[i]; grow(l0, h0, bl[i]); grow(l0, h0, bh[i]); } else { n1 += cn[i]; grow(l1, h1, bl[i]); grow(l1, h1, bh[i]); } }
      if (!n0 || !n1) continue; f32 d0[3], d1[3]; for (int k = 0; k < 3; k++) { d0[k] = h0[k] - l0[k]; d1[k] = h1[k] - l1[k]; } f32 c = n0 * (d0[0] * d0[1] + d0[1] * d0[2] + d0[2] * d0[0]) + n1 * (d1[0] * d1[1] + d1[1] * d1[2] + d1[2] * d1[0]); if (c < best) { best = c; bj = j; } }
    if (bj > 0) { int i = a, j = e - 1; while (i <= j) { int q = (int)((cen[(long)b->ord[i] * 3 + ax] - clo[ax]) * sc); if (q < bj) i++; else { int t = b->ord[i]; b->ord[i] = b->ord[j]; b->ord[j] = t; j--; } } if (i > a && i < e) m = i; }
  }
  int c = b->nn; b->nn += 2; nd->a = c; nd->n = 0; bv_split(b, cen, c, a, m); bv_split(b, cen, c + 1, m, e);
}
void *bvh_new(int nt, const f32 *v) {
  Bvh *b = calloc(1, sizeof(Bvh)); b->nt = nt; b->v = malloc(sizeof(f32) * 9 * (nt + 1)); memcpy(b->v, v, sizeof(f32) * 9 * (long)nt); b->ord = malloc(sizeof(int) * (nt + 1)); b->nd = malloc(sizeof(Node) * (2 * (long)nt + 8)); f32 *cen = malloc(sizeof(f32) * 3 * (nt + 1));
  for (int i = 0; i < nt; i++) { b->ord[i] = i; for (int k = 0; k < 3; k++) cen[(long)i * 3 + k] = (v[(long)i * 9 + k] + v[(long)i * 9 + 3 + k] + v[(long)i * 9 + 6 + k]) / 3; } b->nn = 1; if (nt) bv_split(b, cen, 0, 0, nt); free(cen); return b;
}
void bvh_free(void *p) { Bvh *b = p; free(b->v); free(b->ord); free(b->nd); free(b); }
static int hit(const Bvh *b, const f32 *o, const f32 *d, f32 tmax) {      // is anything in the way?
  if (!b->nt) return 0; int st[96], sp = 0; st[sp++] = 0; f32 id[3]; for (int k = 0; k < 3; k++) id[k] = fabsf(d[k]) > 1e-9f ? 1 / d[k] : (d[k] < 0 ? -1e9f : 1e9f);
  while (sp) { const Node *n = b->nd + st[--sp]; f32 t0 = 0, t1 = tmax; for (int k = 0; k < 3; k++) { f32 a = (n->lo[k] - o[k]) * id[k], c = (n->hi[k] - o[k]) * id[k]; if (a > c) { f32 q = a; a = c; c = q; } if (a > t0) t0 = a; if (c < t1) t1 = c; } if (t0 > t1) continue;
    if (!n->n) { st[sp++] = n->a; st[sp++] = n->a + 1; continue; }
    for (int i = n->a; i < n->a + n->n; i++) { const f32 *v = b->v + (long)b->ord[i] * 9; f32 e1[3] = {v[3] - v[0], v[4] - v[1], v[5] - v[2]}, e2[3] = {v[6] - v[0], v[7] - v[1], v[8] - v[2]}, p[3] = {d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]}; f32 det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2]; if (fabsf(det) < 1e-14f) continue; f32 inv = 1 / det, s[3] = {o[0] - v[0], o[1] - v[1], o[2] - v[2]}, u = (s[0] * p[0] + s[1] * p[1] + s[2] * p[2]) * inv; if (u < 0 || u > 1) continue;
      f32 q[3] = {s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]}, w = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) * inv; if (w < 0 || u + w > 1) continue; f32 t = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) * inv; if (t > 0 && t < tmax) return 1; } }
  return 0;
}
static uint32_t hsh(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
// P, N: places and directions they face; eps: how far a ray starts from the surface; sun: direction to the light, or its place (point = 1); rad: size of the light (tangent of half its angle, or its radius)
void light(void *pb, int n, const f32 *P, const f32 *N, const f32 *eps, const f32 *sun, int point, f32 rad, int ns, int na, f32 far, f32 *so, f32 *ao) {
  const Bvh *b = pb;
  #pragma omp parallel for schedule(dynamic, 2048)
  for (int i = 0; i < n; i++) {
    const f32 *p = P + (long)i * 3, *m = N + (long)i * 3; f32 o[3] = {p[0] + m[0] * eps[i], p[1] + m[1] * eps[i], p[2] + m[2] * eps[i]}; uint32_t h = hsh(i * 2654435761u + 77); f32 r0 = (h & 65535) / 65536.f, r1 = (h >> 16) / 65536.f;
    f32 L[3] = {sun[0], sun[1], sun[2]}, dist = 1e9f; if (point) { L[0] -= p[0]; L[1] -= p[1]; L[2] -= p[2]; dist = sqrtf(L[0] * L[0] + L[1] * L[1] + L[2] * L[2]); for (int k = 0; k < 3; k++) L[k] /= dist; }
    f32 a[3], c[3]; if (fabsf(L[1]) < .9f) { a[0] = L[2]; a[1] = 0; a[2] = -L[0]; } else { a[0] = 0; a[1] = -L[2]; a[2] = L[1]; } f32 q = 1 / sqrtf(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]); for (int k = 0; k < 3; k++) a[k] *= q; c[0] = L[1] * a[2] - L[2] * a[1]; c[1] = L[2] * a[0] - L[0] * a[2]; c[2] = L[0] * a[1] - L[1] * a[0];
    f32 s = 0; if (ns && L[0] * m[0] + L[1] * m[1] + L[2] * m[2] > -.05f) for (int j = 0; j < ns; j++) { f32 rr = sqrtf((j + r0) / ns) * (point ? rad / dist : rad), an = 6.2831853f * fmodf(j * .61803399f + r1, 1), x = rr * cosf(an), y = rr * sinf(an), d[3]; for (int k = 0; k < 3; k++) d[k] = L[k] + a[k] * x + c[k] * y; s += !hit(b, o, d, dist * .995f); } so[i] = ns ? s / ns : 1;
    if (fabsf(m[1]) < .9f) { a[0] = m[2]; a[1] = 0; a[2] = -m[0]; } else { a[0] = 0; a[1] = -m[2]; a[2] = m[1]; } q = 1 / sqrtf(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]); for (int k = 0; k < 3; k++) a[k] *= q; c[0] = m[1] * a[2] - m[2] * a[1]; c[1] = m[2] * a[0] - m[0] * a[2]; c[2] = m[0] * a[1] - m[1] * a[0];
    s = 0; for (int j = 0; j < na; j++) { f32 u = fmodf((j + r1) / na, 1), rr = sqrtf(u), z = sqrtf(1 - u), an = 6.2831853f * fmodf(j * .61803399f + r0, 1), x = rr * cosf(an), y = rr * sinf(an), d[3]; for (int k = 0; k < 3; k++) d[k] = a[k] * x + c[k] * y + m[k] * z; s += !hit(b, o, d, far); } ao[i] = na ? s / na : 1;
  }
}

// ------------------------------------------------------------------ smooth inside regions: every pixel only listens to neighbours of its own region. nc numbers per pixel, one after the other. cut: 1 = no way to the right neighbour, 2 = none to the one below (steps in depth)
#define LR(i) (!(cut[i] & 1))
#define LD(i) (!(cut[i] & 2))
void blur_reg(int W, int H, const int *reg, const unsigned char *cut, int nc, f32 *a, int it) {
  long n = (long)W * H; f32 *t = malloc(sizeof(f32) * n);
  for (int c = 0; c < nc; c++) { f32 *s = a + c * n, *d = t; for (int k = 0; k < it; k++) {
      #pragma omp parallel for
      for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { long i = (long)y * W + x; int r = reg[i]; f32 v = s[i]; if (r < 0) { d[i] = v; continue; } f32 m = 4 * v, w = 4; if (x && reg[i - 1] == r && LR(i - 1)) { m += s[i - 1]; w++; } if (x < W - 1 && reg[i + 1] == r && LR(i)) { m += s[i + 1]; w++; } if (y && reg[i - W] == r && LD(i - W)) { m += s[i - W]; w++; } if (y < H - 1 && reg[i + W] == r && LD(i)) { m += s[i + W]; w++; } d[i] = m / w; }
      f32 *q = s; s = d; d = q; } if (s != a + c * n) { memcpy(a + c * n, s, sizeof(f32) * n); t = s; } else t = d; }
  free(t);
}
// a wave front over the free places: fills reg < 0 from the nearest filled pixel (for values behind outlines)
void spread(int W, int H, const unsigned char *have, int nc, f32 *a) {
  long n = (long)W * H; int *q = malloc(sizeof(int) * n); unsigned char *s = malloc(n); memcpy(s, have, n); long h = 0, e = 0; for (long i = 0; i < n; i++) if (s[i]) q[e++] = i;
  while (h < e) { int i = q[h++], x = i % W, y = i / W; int nb[4] = {x ? i - 1 : -1, x < W - 1 ? i + 1 : -1, y ? i - W : -1, y < H - 1 ? i + W : -1}; for (int k = 0; k < 4; k++) if (nb[k] >= 0 && !s[nb[k]]) { s[nb[k]] = 1; for (int c = 0; c < nc; c++) a[c * n + nb[k]] = a[c * n + i]; q[e++] = nb[k]; } }
  free(q); free(s);
}

// ------------------------------------------------------------------ poisson: a height field phi whose slope is (gx, gy) as well as it can be, separately in every region. Its contour lines at 0, 1, 2 ... are lines of even spacing across the wanted direction
static void sor(int W, int H, const int *reg, const unsigned char *cut, const f32 *gx, const f32 *gy, const f32 *wt, f32 *phi, int it, f32 om) {
  long n = (long)W * H; f32 *R, *D;      // links to the right and down (0 = none); c: what the slope adds; iw: 1 / sum
  f32 *iw = calloc(n, sizeof(f32)); f32 *c = calloc(n, sizeof(f32)), *r_ = calloc(n + W + 1, sizeof(f32)), *d_ = calloc(n + W + 1, sizeof(f32)); R = r_ + W; D = d_ + W;
  #pragma omp parallel for
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { long i = (long)y * W + x; int r = reg[i]; if (r < 0) continue; if (x < W - 1 && reg[i + 1] == r && LR(i)) R[i] = wt[i] + wt[i + 1]; if (y < H - 1 && reg[i + W] == r && LD(i)) D[i] = wt[i] + wt[i + W]; }
  #pragma omp parallel for
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { long i = (long)y * W + x; f32 l = x ? R[i - 1] : 0, u = D[i - W], w = l + R[i] + u + D[i], s = 0; if (w <= 0) continue; if (l > 0) s += l * .5f * (gx[i] + gx[i - 1]); if (R[i] > 0) s -= R[i] * .5f * (gx[i] + gx[i + 1]); if (u > 0) s += u * .5f * (gy[i] + gy[i - W]); if (D[i] > 0) s -= D[i] * .5f * (gy[i] + gy[i + W]); c[i] = s; iw[i] = om / w; }
  f32 *p = malloc(sizeof(f32) * (n + 2 * W)); memset(p, 0, sizeof(f32) * W); memset(p + n + W, 0, sizeof(f32) * W); f32 *q = p + W; memcpy(q, phi, sizeof(f32) * n);
  for (int k = 0; k < it; k++) for (int col = 0; col < 2; col++) {
    #pragma omp parallel for
    for (int y = 0; y < H; y++) { const f32 *Ry = R + (long)y * W, *Dy = D + (long)y * W, *Du = Dy - W, *cy = c + (long)y * W, *iy = iw + (long)y * W; f32 *qy = q + (long)y * W; const f32 *qu = qy - W, *qd = qy + W; int x0 = (y + col) & 1; if (!x0) { if (iy[0] > 0) qy[0] += iy[0] * (Ry[0] * qy[1] + Du[0] * qu[0] + Dy[0] * qd[0] + cy[0] - (Ry[0] + Du[0] + Dy[0]) * qy[0]); x0 = 2; }
      #pragma omp simd
      for (int x = x0; x < W - 1; x += 2) qy[x] += iy[x] * (Ry[x - 1] * (qy[x - 1] - qy[x]) + Ry[x] * (qy[x + 1] - qy[x]) + Du[x] * (qu[x] - qy[x]) + Dy[x] * (qd[x] - qy[x]) + cy[x]);
      if (((W - 1 - y - col) & 1) == 0 && iy[W - 1] > 0) { int x = W - 1; qy[x] += iy[x] * (Ry[x - 1] * (qy[x - 1] - qy[x]) + Du[x] * (qu[x] - qy[x]) + Dy[x] * (qd[x] - qy[x]) + cy[x]); } } }
  memcpy(phi, q, sizeof(f32) * n); free(p); free(iw); free(c); free(r_); free(d_);
}
void poisson(int W, int H, const int *reg, const unsigned char *cut, const f32 *gx, const f32 *gy, const f32 *wt, f32 *phi, int it) {
  if (W > 48 && H > 48) {      // first the same task at half the size
    int w = W / 2, h = H / 2; long m = (long)w * h; int *r = malloc(sizeof(int) * m); unsigned char *u = calloc(m, 1); f32 *a = calloc(m, 4), *b = calloc(m, 4), *c = calloc(m, 4), *p = calloc(m, 4);
    #pragma omp parallel for
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { long i = (long)y * w + x, k[4] = {(long)2 * y * W + 2 * x, (long)2 * y * W + 2 * x + 1, (long)(2 * y + 1) * W + 2 * x, (long)(2 * y + 1) * W + 2 * x + 1}; int best = -1, bn = 0; for (int q = 0; q < 4; q++) { int g = reg[k[q]], n = 0; if (g < 0) continue; for (int s = 0; s < 4; s++) n += reg[k[s]] == g; if (n > bn) { bn = n; best = g; } } r[i] = best; if (best < 0) continue; f32 sx = 0, sy = 0, sw = 0; for (int q = 0; q < 4; q++) if (reg[k[q]] == best) { sx += gx[k[q]]; sy += gy[k[q]]; sw += wt[k[q]]; } a[i] = 2 * sx / bn; b[i] = 2 * sy / bn; c[i] = sw / bn; }
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { long i = (long)y * w + x, k = (long)2 * y * W + 2 * x; if (x < w - 1 && !LR(k + 1) && !LR(k + W + 1)) u[i] |= 1; if (y < h - 1 && !LD(k + W) && !LD(k + W + 1)) u[i] |= 2; }
    poisson(w, h, r, u, a, b, c, p, MIN(it * 2, 700));
    #pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { long i = (long)y * W + x; int g = reg[i]; if (g < 0) continue; f32 fx = (x + .5f) / 2 - .5f, fy = (y + .5f) / 2 - .5f; int x0 = (int)floorf(fx), y0 = (int)floorf(fy); f32 s = 0, sw = 0; for (int q = 0; q < 4; q++) { int xx = x0 + (q & 1), yy = y0 + (q >> 1); if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue; long k = (long)yy * w + xx; if (r[k] != g) continue; f32 u = ((q & 1) ? fx - x0 : 1 - fx + x0) * ((q >> 1) ? fy - y0 : 1 - fy + y0) + 1e-4f; s += u * (p[k] + .5f * (a[k] * (fx - xx) + b[k] * (fy - yy))); sw += u; } if (sw > 0) phi[i] = s / sw; }
    free(r); free(u); free(a); free(b); free(c); free(p);
  }
  sor(W, H, reg, cut, gx, gy, wt, phi, it, 1.75f); sor(W, H, reg, cut, gx, gy, wt, phi, it / 8 + 2, 1.f);
}

// ------------------------------------------------------------------ contour lines of phi at whole numbers. A cell of four pixels counts if all four are of one region. Result: points (x, y in pixels, middle of a pixel = .5), start of every line, its level
int isolines(int W, int H, const int *reg, const unsigned char *cut, const f32 *phi, f32 *out, int *start, int *level, int maxp, int maxl) {
  long n = (long)W * H; int *nx = malloc(sizeof(int) * n * 2), *pv = malloc(sizeof(int) * n * 2); memset(nx, 255, sizeof(int) * n * 2); memset(pv, 255, sizeof(int) * n * 2);      // grid edges: 2 * i = to the right, 2 * i + 1 = down
  #define EH(x, y) (2 * ((y) * W + (x)))
  #define EV(x, y) (2 * ((y) * W + (x)) + 1)
  for (int y = 0; y < H - 1; y++) for (int x = 0; x < W - 1; x++) { long i = (long)y * W + x; int r = reg[i]; if (r < 0 || reg[i + 1] != r || reg[i + W] != r || reg[i + W + 1] != r || cut[i] || (cut[i + 1] & 2) || (cut[i + W] & 1)) continue; f32 a = phi[i], b = phi[i + 1], c = phi[i + W], d = phi[i + W + 1], lo = MIN(MIN(a, b), MIN(c, d)), hi = MAX(MAX(a, b), MAX(c, d)); int k0 = (int)ceilf(lo), k1 = (int)floorf(hi); if (k1 > k0 + 1) k1 = k0 + 1;
    for (int k = k0; k <= k1; k++) { int A = a >= k, B = b >= k, C = c >= k, D = d >= k, s = A | B << 1 | D << 2 | C << 3, T = EH(x, y), Bo = EH(x, y + 1), L = EV(x, y), Ri = EV(x + 1, y), f = -1, t = -1, f2 = -1, t2 = -1;      // from f to t: the higher side lies to the left
      switch (s) { case 1: f = L; t = T; break; case 14: f = T; t = L; break; case 2: f = T; t = Ri; break; case 13: f = Ri; t = T; break; case 4: f = Ri; t = Bo; break; case 11: f = Bo; t = Ri; break; case 8: f = Bo; t = L; break; case 7: f = L; t = Bo; break; case 3: f = L; t = Ri; break; case 12: f = Ri; t = L; break; case 6: f = T; t = Bo; break; case 9: f = Bo; t = T; break;
        case 5: f = L; t = T; f2 = Ri; t2 = Bo; break; case 10: f = T; t = Ri; f2 = Bo; t2 = L; break; }
      if (f >= 0 && nx[f] < 0 && pv[t] < 0) { nx[f] = t; pv[t] = f; } if (f2 >= 0 && nx[f2] < 0 && pv[t2] < 0) { nx[f2] = t2; pv[t2] = f2; } } }
  int np = 0, nl = 0; start[0] = 0; unsigned char *seen = calloc(n * 2, 1);
  for (int pass = 0; pass < 2; pass++) for (long e = 0; e < n * 2; e++) { if (seen[e] || nx[e] < 0 || (!pass && pv[e] >= 0)) continue; if (nl >= maxl - 1) break; int s0 = np, lev = 0; long q = e;
    while (q >= 0 && !seen[q] && np < maxp) { seen[q] = 1; int x = (q / 2) % W, y = (q / 2) / W; long i = q / 2, j = (q & 1) ? i + W : i + 1; f32 a = phi[i], b = phi[j]; int k = (int)ceilf(MIN(a, b)); if (np > s0 && abs(k - lev) == 1 && MAX(a, b) >= lev && MIN(a, b) <= lev) k = lev; if (np == s0) lev = k; f32 t = fabsf(b - a) > 1e-9f ? (k - a) / (b - a) : .5f; t = MIN(1, MAX(0, t)); out[2 * np] = x + .5f + ((q & 1) ? 0 : t); out[2 * np + 1] = y + .5f + ((q & 1) ? t : 0); np++; q = nx[q]; }
    if (np - s0 < 2) { np = s0; continue; } level[nl] = lev; nl++; start[nl] = np; }
  free(nx); free(pv); free(seen); return nl;
}

// ------------------------------------------------------------------ borders between pixels become long outlines. ch: border between a pixel and its right neighbour, cv: to the one below. At a crossing a line goes on into the straightest way
// out: number of the border: 2 * i (right side of pixel i, runs down) or 2 * i + 1 (lower side, runs right), +1 << 30 if it is walked backwards
int chains(int W, int H, const unsigned char *ch, const unsigned char *cv, int *out, int *start, int maxl) {
  int NW = W + 1, NH = H + 1; long nn = (long)NW * NH; long n = (long)W * H; signed char *pair = malloc(nn * 4); memset(pair, -1, nn * 4); unsigned char *deg = calloc(nn, 1);
  // four ways from a corner (i, j): 0 right, 1 down, 2 left, 3 up
  #define HASB(i, j, d) ((d) == 0 ? ((i) < W && (j) > 0 && (j) < H && cv[((long)(j) - 1) * W + (i)]) : (d) == 1 ? ((j) < H && (i) > 0 && (i) < W && ch[(long)(j) * W + (i) - 1]) : (d) == 2 ? ((i) > 0 && (j) > 0 && (j) < H && cv[((long)(j) - 1) * W + (i) - 1]) : ((j) > 0 && (i) > 0 && (i) < W && ch[((long)(j) - 1) * W + (i) - 1]))
  static const int DX[4] = {1, 0, -1, 0}, DY[4] = {0, 1, 0, -1};
  #pragma omp parallel for
  for (int j = 0; j < NH; j++) for (int i = 0; i < NW; i++) { int d = 0; for (int k = 0; k < 4; k++) d += HASB(i, j, k) ? 1 : 0; deg[(long)j * NW + i] = d; }
  #pragma omp parallel for
  for (int j = 0; j < NH; j++) for (int i = 0; i < NW; i++) { long q = (long)j * NW + i; if (deg[q] < 2) continue; if (deg[q] == 2) { int a = -1, b = -1; for (int k = 0; k < 4; k++) if (HASB(i, j, k)) { if (a < 0) a = k; else b = k; } pair[q * 4 + a] = b; pair[q * 4 + b] = a; continue; }
    f32 vx[4], vy[4]; int ok[4] = {0}; for (int k = 0; k < 4; k++) if (HASB(i, j, k)) { int x = i + DX[k], y = j + DY[k], c = k; for (int s = 0; s < 14; s++) { long p = (long)y * NW + x; if (deg[p] != 2) break; int o = -1; for (int m = 0; m < 4; m++) if (m != ((c + 2) & 3) && HASB(x, y, m)) o = m; if (o < 0) break; x += DX[o]; y += DY[o]; c = o; } f32 a = x - i, b = y - j, l = sqrtf(a * a + b * b) + 1e-6f; vx[k] = a / l; vy[k] = b / l; ok[k] = 1; }
    for (int r = 0; r < 2; r++) { f32 best = .35f; int ba = -1, bb = -1; for (int a = 0; a < 4; a++) for (int b = a + 1; b < 4; b++) if (ok[a] && ok[b]) { f32 s = -(vx[a] * vx[b] + vy[a] * vy[b]); if (s > best) { best = s; ba = a; bb = b; } } if (ba < 0) break; pair[q * 4 + ba] = bb; pair[q * 4 + bb] = ba; ok[ba] = ok[bb] = 0; } }
  unsigned char *seen = calloc(n * 2, 1); int nl = 0; long np = 0; start[0] = 0;
  #define BID(i, j, d) ((d) == 0 ? 2 * (((long)(j) - 1) * W + (i)) + 1 : (d) == 1 ? 2 * ((long)(j) * W + (i) - 1) : (d) == 2 ? 2 * (((long)(j) - 1) * W + (i) - 1) + 1 : 2 * (((long)(j) - 1) * W + (i) - 1))
  for (int pass = 0; pass < 2; pass++) for (int j = 0; j < NH; j++) for (int i = 0; i < NW; i++) { long q = (long)j * NW + i; if (!deg[q]) continue; for (int k = 0; k < 4; k++) { if (!HASB(i, j, k) || (!pass && pair[q * 4 + k] >= 0)) continue; long b = BID(i, j, k); if (seen[b]) continue; if (nl >= maxl - 1) goto done; int x = i, y = j, d = k;
        while (d >= 0) { b = BID(x, y, d); if (seen[b]) break; seen[b] = 1; out[np++] = (int)b | (d >= 2 ? 1 << 30 : 0); x += DX[d]; y += DY[d]; d = pair[((long)y * NW + x) * 4 + ((d + 2) & 3)]; } nl++; start[nl] = np; } }
  done: free(pair); free(deg); free(seen); return nl;
}

// ------------------------------------------------------------------ strokes: points x, y, half width r (0 = nothing here), t = moment. v = 1: ink, 0: clean paper (a line that must stand free in front of others). Order counts. cov: 0..255. tm: earliest moment of the ink at a picture ts times smaller, only where the ink is
void strokes(int W, int H, int nl, const int *start, const f32 *x, const f32 *y, const f32 *r, const f32 *t, const unsigned char *v, unsigned char *cov, int ts, f32 *tm) {
  int nb = 32, TW = W / ts, TH = H / ts;
  #pragma omp parallel for schedule(dynamic, 1)
  for (int b = 0; b < nb; b++) { int ya = (long)TH * b / nb * ts, ye = (long)TH * (b + 1) / nb * ts; if (b == nb - 1) ye = H;
    for (int l = 0; l < nl; l++) for (int k = start[l]; k < start[l + 1] - 1; k++) { f32 ra = r[k], rb = r[k + 1], x0 = x[k], y0 = y[k], x1 = x[k + 1], y1 = y[k + 1]; if (ra <= 0 && rb <= 0) continue; f32 m = MAX(ra, rb) + 1; if (MAX(y0, y1) + m < ya || MIN(y0, y1) - m > ye) continue;
      int ix0 = MAX(0, (int)floorf(MIN(x0, x1) - m)), ix1 = MIN(W - 1, (int)ceilf(MAX(x0, x1) + m)), iy0 = MAX(ya, (int)floorf(MIN(y0, y1) - m)), iy1 = MIN(ye - 1, (int)ceilf(MAX(y0, y1) + m)); f32 dx = x1 - x0, dy = y1 - y0, l2 = dx * dx + dy * dy, il = l2 > 1e-12f ? 1 / l2 : 0;
      for (int yy = iy0; yy <= iy1; yy++) for (int xx = ix0; xx <= ix1; xx++) { f32 px = xx + .5f - x0, py = yy + .5f - y0, s = (px * dx + py * dy) * il; s = MIN(1, MAX(0, s)); f32 ex = px - dx * s, ey = py - dy * s, rr = ra + (rb - ra) * s, d = rr - sqrtf(ex * ex + ey * ey) + .5f; if (d <= 0) continue; if (d > 1) d = 1; if (rr < .5f) d *= 2 * MAX(rr, 0); int c = (int)(d * 255 + .5f); long i = (long)yy * W + xx;
        if (v[l]) { if (c > cov[i]) cov[i] = c; if (tm && c > 90) { f32 *q = tm + (long)(yy / ts) * TW + xx / ts, tt = t[k] + (t[k + 1] - t[k]) * s; if (yy / ts < TH && xx / ts < TW && tt < *q) *q = tt; } } else if (255 - c < cov[i]) cov[i] = 255 - c; } } }
}
