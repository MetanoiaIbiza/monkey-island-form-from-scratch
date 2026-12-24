// small software renderer for previews: smooth shaded triangles, sun with shadow map, sky light, gloss, optional textures
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float x, y, z; } v3;
static v3 V(const float *p) { v3 r = { p[0], p[1], p[2] }; return r; }
static v3 sub(v3 a, v3 b) { v3 r = { a.x - b.x, a.y - b.y, a.z - b.z }; return r; }
static v3 add(v3 a, v3 b) { v3 r = { a.x + b.x, a.y + b.y, a.z + b.z }; return r; }
static v3 mul(v3 a, float s) { v3 r = { a.x * s, a.y * s, a.z * s }; return r; }
static float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static v3 cross(v3 a, v3 b) { v3 r = { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; return r; }
static v3 nrm(v3 a) { float l = sqrtf(dot(a, a)) + 1e-12f; return mul(a, 1 / l); }
static float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
#define SM 1024
// T: triangles; N, C (linear rgb), G (gloss 0..1) per vertex; UV + tex (linear rgb, tw x th) + ntex (tangent space) optional (NULL)
void render(int nt, const int *T, const float *P, const float *N, const float *C, const float *G, const float *UV, const float *tex, const float *ntex, int tw, int th,
            const float *cam, int W, int H, const float *sund, float sunI, const float *bg, int wire, unsigned char *out) {
  int SS = 2, w = W * SS, h = H * SS; float *zb = malloc(sizeof(float) * w * h), *img = malloc(sizeof(float) * 3 * w * h); for (int i = 0; i < w * h; i++) { zb[i] = 1e9f; }
  v3 S = nrm(V(sund)), eye = V(cam), tg = V(cam + 3), up = { 0, 1, 0 }; v3 f = nrm(sub(tg, eye)), r = nrm(cross(f, up)), u = cross(r, f); float k = 1 / tanf(cam[6] * 3.14159265f / 360);
  // shadow map
  float *sm = malloc(sizeof(float) * SM * SM); for (int i = 0; i < SM * SM; i++) sm[i] = 1e9f; v3 sr = nrm(cross(S, up)), su = cross(sr, S);
  v3 mn = { 1e9f, 1e9f, 1e9f }, mx = { -1e9f, -1e9f, -1e9f };
  for (int i = 0; i < nt * 3; i++) { v3 p = V(P + 3 * T[i]); float a = dot(p, sr), b = dot(p, su); mn.x = fminf(mn.x, a); mx.x = fmaxf(mx.x, a); mn.y = fminf(mn.y, b); mx.y = fmaxf(mx.y, b); }
  float sc = (SM - 8) / fmaxf(mx.x - mn.x, mx.y - mn.y);
  for (int t = 0; t < nt; t++) { float X[3], Y[3], Z[3]; for (int i = 0; i < 3; i++) { v3 p = V(P + 3 * T[3 * t + i]); X[i] = (dot(p, sr) - mn.x) * sc + 4; Y[i] = (dot(p, su) - mn.y) * sc + 4; Z[i] = -dot(p, S); }
    float A = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (fabsf(A) < 1e-9f) continue; int x0 = fmaxf(0, floorf(fminf(X[0], fminf(X[1], X[2])))), x1 = fminf(SM - 1, ceilf(fmaxf(X[0], fmaxf(X[1], X[2])))), y0 = fmaxf(0, floorf(fminf(Y[0], fminf(Y[1], Y[2])))), y1 = fminf(SM - 1, ceilf(fmaxf(Y[0], fmaxf(Y[1], Y[2]))));
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = x + .5f, py = y + .5f, a = ((X[1] - px) * (Y[2] - py) - (X[2] - px) * (Y[1] - py)) / A, b = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / A, c = 1 - a - b; if (a < 0 || b < 0 || c < 0) continue; float z = a * Z[0] + b * Z[1] + c * Z[2]; if (z < sm[y * SM + x]) sm[y * SM + x] = z; } }
  float bias = 3.2f / sc;
#define SHADOW(p) ({ float a_ = (dot(p, sr) - mn.x) * sc + 4, b_ = (dot(p, su) - mn.y) * sc + 4, z_ = -dot(p, S) - bias, l_ = 0; int n_ = 0; for (int j_ = -2; j_ <= 2; j_++) for (int i_ = -2; i_ <= 2; i_++) { int X_ = a_ + i_ * .9f, Y_ = b_ + j_ * .9f; n_++; if (X_ < 0 || Y_ < 0 || X_ >= SM || Y_ >= SM || z_ < sm[Y_ * SM + X_]) l_ += 1; } l_ / n_; })
  // background: floor at y 0 and sky colour
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { float *o = img + 3 * (y * w + x); v3 d = nrm(add(f, add(mul(r, ((x + .5f) / w * 2 - 1) * w / h / k), mul(u, (1 - (y + .5f) / h * 2) / k)))); o[0] = bg[0]; o[1] = bg[1]; o[2] = bg[2];
    if (d.y < -1e-3f && eye.y > 0) { float t = -eye.y / d.y; if (t < 40) { v3 p = add(eye, mul(d, t)); float l = SHADOW(p) * S.y * sunI; float c[3] = { .30f, .23f, .16f }, a[3] = { .34f, .38f, .48f }, s[3] = { 1.f, .8f, .55f }; for (int q = 0; q < 3; q++) { float v = c[q] * (a[q] + s[q] * l); float fo = expf(-t * .05f); o[q] = v * fo + bg[q] * (1 - fo); } } } }
  for (int t = 0; t < nt; t++) { const int *I = T + 3 * t; float X[3], Y[3], Z[3]; int bad = 0; for (int i = 0; i < 3; i++) { v3 p = sub(V(P + 3 * I[i]), eye); Z[i] = dot(p, f); if (Z[i] < .02f) { bad = 1; break; } X[i] = (dot(p, r) / Z[i] * k * h / w + 1) * .5f * w; Y[i] = (1 - dot(p, u) / Z[i] * k) * .5f * h; } if (bad) continue;
    float A = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (A >= 0) continue; int x0 = fmaxf(0, floorf(fminf(X[0], fminf(X[1], X[2])))), x1 = fminf(w - 1, ceilf(fmaxf(X[0], fmaxf(X[1], X[2])))), y0 = fmaxf(0, floorf(fminf(Y[0], fminf(Y[1], Y[2])))), y1 = fminf(h - 1, ceilf(fmaxf(Y[0], fmaxf(Y[1], Y[2]))));
    v3 E1 = sub(V(P + 3 * I[1]), V(P + 3 * I[0])), E2 = sub(V(P + 3 * I[2]), V(P + 3 * I[0])); float du1 = 0, dv1 = 0, du2 = 0, dv2 = 0; if (UV) { du1 = UV[2 * I[1]] - UV[2 * I[0]]; dv1 = UV[2 * I[1] + 1] - UV[2 * I[0] + 1]; du2 = UV[2 * I[2]] - UV[2 * I[0]]; dv2 = UV[2 * I[2] + 1] - UV[2 * I[0] + 1]; }
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = x + .5f, py = y + .5f, a = ((X[1] - px) * (Y[2] - py) - (X[2] - px) * (Y[1] - py)) / A, b = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / A, c = 1 - a - b; if (a < 0 || b < 0 || c < 0) continue;
      float iz = a / Z[0] + b / Z[1] + c / Z[2], z = 1 / iz; int o = y * w + x; if (z >= zb[o]) continue; zb[o] = z; float wa = a / Z[0] * z, wb = b / Z[1] * z, wc = c / Z[2] * z;
      v3 p = add(mul(V(P + 3 * I[0]), wa), add(mul(V(P + 3 * I[1]), wb), mul(V(P + 3 * I[2]), wc))), n = nrm(add(mul(V(N + 3 * I[0]), wa), add(mul(V(N + 3 * I[1]), wb), mul(V(N + 3 * I[2]), wc))));
      float cc[3]; for (int q = 0; q < 3; q++) cc[q] = C[3 * I[0] + q] * wa + C[3 * I[1] + q] * wb + C[3 * I[2] + q] * wc; float g = G ? G[I[0]] * wa + G[I[1]] * wb + G[I[2]] * wc : 0;
      if (UV && tex) { float U = UV[2 * I[0]] * wa + UV[2 * I[1]] * wb + UV[2 * I[2]] * wc, Vv = UV[2 * I[0] + 1] * wa + UV[2 * I[1] + 1] * wb + UV[2 * I[2] + 1] * wc; float fx = U * tw - .5f, fy = Vv * th - .5f; int ix = floorf(fx), iy = floorf(fy); fx -= ix; fy -= iy; float tc[3] = { 0 }, nc[3] = { 0 };
        for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { int xx = cl(ix + i, 0, tw - 1), yy = cl(iy + j, 0, th - 1); float wt = (i ? fx : 1 - fx) * (j ? fy : 1 - fy); for (int q = 0; q < 3; q++) { tc[q] += wt * tex[3 * (yy * tw + xx) + q]; if (ntex) nc[q] += wt * ntex[3 * (yy * tw + xx) + q]; } }
        for (int q = 0; q < 3; q++) cc[q] *= tc[q];
        if (ntex) { v3 p2 = cross(E2, n), p1 = cross(n, E1); v3 Tt = add(mul(p2, du1), mul(p1, du2)), Bt = add(mul(p2, dv1), mul(p1, dv2)); float de = fmaxf(dot(Tt, Tt), dot(Bt, Bt)); float s = de > 0 ? 1 / sqrtf(de) : 0; n = nrm(add(mul(Tt, nc[0] * s), add(mul(Bt, nc[1] * s), mul(n, nc[2])))); } }
      v3 v = nrm(sub(eye, p)); float nl = cl(dot(n, S), 0, 1); if (nl > 0) nl *= SHADOW(p); float sky = .5f + .5f * n.y, rim = powf(cl(1 - dot(n, v), 0, 1), 3) * .16f; v3 hv = nrm(add(S, v)); float ex = 6 + g * g * 260, sp = powf(cl(dot(n, hv), 0, 1), ex) * (g * g * 2.2f) * nl;
      float am[3] = { .34f * sky + .20f * (1 - sky), .39f * sky + .16f * (1 - sky), .52f * sky + .13f * (1 - sky) }, s[3] = { 1.f, .8f, .55f }, rc[3] = { .5f, .6f, .85f }; float *O = img + 3 * o; for (int q = 0; q < 3; q++) O[q] = cc[q] * (am[q] + s[q] * sunI * nl) + (sp * s[q] * sunI + rim * rc[q]) * .6f;
      if (wire) { float m = fminf(a, fminf(b, c)) * sqrtf(fabsf(A)); if (m < 1.1f) for (int q = 0; q < 3; q++) O[q] *= .25f; } } }
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) for (int q = 0; q < 3; q++) { float s = 0; for (int j = 0; j < SS; j++) for (int i = 0; i < SS; i++) { float c = img[3 * ((y * SS + j) * w + x * SS + i) + q]; c = cl(c * (2.51f * c + .03f) / (c * (2.43f * c + .59f) + .14f), 0, 1); s += c < .0031308f ? c * 12.92f : 1.055f * powf(c, 1 / 2.4f) - .055f; } out[3 * (y * W + x) + q] = s / (SS * SS) * 255 + .5f; }
  free(zb); free(img); free(sm);
}
// which triangle covers each texel. tri: -1 = none; bary: weights of the 2nd and 3rd corner. Texels just outside a triangle are filled too, so nothing bleeds
void uvraster(int nt, const int *T, const float *UV, int W, int H, int *tri, float *bary) {
  float *best = malloc(sizeof(float) * W * H); for (int i = 0; i < W * H; i++) { tri[i] = -1; best[i] = 1e9f; }
  for (int t = 0; t < nt; t++) { float X[3], Y[3]; for (int i = 0; i < 3; i++) { X[i] = UV[2 * T[3 * t + i]] * W; Y[i] = UV[2 * T[3 * t + i] + 1] * H; }
    float A = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (fabsf(A) < 1e-7f) continue; float pad = 2.6f;
    int x0 = fmaxf(0, floorf(fminf(X[0], fminf(X[1], X[2])) - pad)), x1 = fminf(W - 1, ceilf(fmaxf(X[0], fmaxf(X[1], X[2])) + pad)), y0 = fmaxf(0, floorf(fminf(Y[0], fminf(Y[1], Y[2])) - pad)), y1 = fminf(H - 1, ceilf(fmaxf(Y[0], fmaxf(Y[1], Y[2])) + pad));
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = x + .5f, py = y + .5f, b = ((X[2] - px) * (Y[0] - py) - (X[0] - px) * (Y[2] - py)) / A, c = ((X[0] - px) * (Y[1] - py) - (X[1] - px) * (Y[0] - py)) / A, a = 1 - b - c, d = 0;
      if (a < 0 || b < 0 || c < 0) { float bd = 1e9f, B0 = 0, C0 = 0; for (int e = 0; e < 3; e++) { int i = e, j = (e + 1) % 3; float ex = X[j] - X[i], ey = Y[j] - Y[i], l = ex * ex + ey * ey + 1e-9f, s = cl(((px - X[i]) * ex + (py - Y[i]) * ey) / l, 0, 1), qx = X[i] + ex * s - px, qy = Y[i] + ey * s - py, dd = qx * qx + qy * qy; if (dd < bd) { bd = dd; float w[3] = { 0, 0, 0 }; w[i] = 1 - s; w[j] = s; B0 = w[1]; C0 = w[2]; } } if (bd > pad * pad) continue; d = sqrtf(bd); b = B0; c = C0; }
      int o = y * W + x; if (d < best[o]) { best[o] = d; tri[o] = t; bary[2 * o] = b; bary[2 * o + 1] = c; } } }
  free(best); }
