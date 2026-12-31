// Draws a tree out of cards with the picture gx_crowns on them. For the small pictures in the distance (bake.py) and for a quick look at a new tree without the game.
// view <mesh> <atlas> <picture> <width> <height> <fine> <flat 1 | perspective 0> <eye xyz> <right xyz> <up xyz> <half width or tangent> <sun xyz>
// mesh = int n, n * 3 corners of 16 floats: x y z | u v | hull normal | side | up | open | wood. atlas = int w, h, then w * h * 7 floats: colour, alpha, relief. picture = floats: colour, normal, open, sun, thin, wood, covered, depth
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define F 16
#define O 12
static float *A; static int AW, AH;
static void tri(const float *p[3], const float s[3][3], int W, int H, float *out, float *zb, int persp) {
  float d = (s[1][0] - s[0][0]) * (s[2][1] - s[0][1]) - (s[2][0] - s[0][0]) * (s[1][1] - s[0][1]); if (fabsf(d) < 1e-7f) return;
  int lx = fmaxf(0, floorf(fminf(s[0][0], fminf(s[1][0], s[2][0])))), hx = fminf(W - 1, ceilf(fmaxf(s[0][0], fmaxf(s[1][0], s[2][0])))), ly = fmaxf(0, floorf(fminf(s[0][1], fminf(s[1][1], s[2][1])))), hy = fminf(H - 1, ceilf(fmaxf(s[0][1], fmaxf(s[1][1], s[2][1]))));
  for (int j = ly; j <= hy; j++) for (int i = lx; i <= hx; i++) {
    float X = i + .5f, Y = j + .5f, b = ((X - s[0][0]) * (s[2][1] - s[0][1]) - (s[2][0] - s[0][0]) * (Y - s[0][1])) / d, c = ((s[1][0] - s[0][0]) * (Y - s[0][1]) - (X - s[0][0]) * (s[1][1] - s[0][1])) / d, a = 1 - b - c; if (a < 0 || b < 0 || c < 0) continue;
    float z; if (persp) { float q = a / s[0][2] + b / s[1][2] + c / s[2][2]; z = 1 / q; a = a / s[0][2] * z; b = b / s[1][2] * z; c = c / s[2][2] * z; } else z = a * s[0][2] + b * s[1][2] + c * s[2][2];
    if (z < .02f) continue; float *Z = zb + (size_t)j * W + i; if (z >= *Z) continue;
#define I(e) (a * p[0][e] + b * p[1][e] + c * p[2][e])
    float u = I(3), v = I(4); int x = u * AW, y = (1 - v) * AH; if (x < 0) x = 0; if (y < 0) y = 0; if (x >= AW) x = AW - 1; if (y >= AH) y = AH - 1; float *t = A + ((size_t)y * AW + x) * 7; if (t[3] < .45f) continue; *Z = z; if (!out) continue;
    float *o = out + ((size_t)j * W + i) * O, nx = t[4] * 2 - 1, ny = t[5] * 2 - 1, nz = .45f, h[3] = { I(5), I(6), I(7) }, S[3] = { I(8), I(9), I(10) }, U[3] = { I(11), I(12), I(13) }, N[3] = { S[1] * U[2] - S[2] * U[1], S[2] * U[0] - S[0] * U[2], S[0] * U[1] - S[1] * U[0] }, l = 0, r[3];
    for (int k = 0; k < 3; k++) { r[k] = S[k] * nx + U[k] * ny + N[k] * nz + h[k] * (I(15) > .5f ? 1.f : 1.1f); l += r[k] * r[k]; } l = sqrtf(l) + 1e-6f; for (int k = 0; k < 3; k++) { o[k] = t[k]; o[3 + k] = r[k] / l; } o[6] = I(14); o[8] = t[6]; o[9] = I(15); o[10] = 1; o[11] = z; } }
static float dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
int main(int c, char **v) {
  if (c < 21) return 1; int n, W = atoi(v[4]), H = atoi(v[5]), S = atoi(v[6]), flat = atoi(v[7]); FILE *f = fopen(v[1], "rb"); if (!f || fread(&n, 4, 1, f) != 1) return 2; float *m = malloc((size_t)n * 3 * F * 4); if (fread(m, 4, (size_t)n * 3 * F, f) != (size_t)n * 3 * F) return 2; fclose(f);
  f = fopen(v[2], "rb"); if (!f || fread(&AW, 4, 1, f) != 1 || fread(&AH, 4, 1, f) != 1) return 3; A = malloc((size_t)AW * AH * 28); if (fread(A, 28, (size_t)AW * AH, f) != (size_t)AW * AH) return 3; fclose(f);
  float e[3], R[3], U[3], B[3], T, L[3]; for (int k = 0; k < 3; k++) { e[k] = atof(v[8 + k]); R[k] = atof(v[11 + k]); U[k] = atof(v[14 + k]); L[k] = atof(v[18 + k]); } T = atof(v[17]); B[0] = U[1] * R[2] - U[2] * R[1]; B[1] = U[2] * R[0] - U[0] * R[2]; B[2] = U[0] * R[1] - U[1] * R[0];
  int w = W * S, h = H * S; float *out = calloc((size_t)w * h * O, 4), *zb = malloc((size_t)w * h * 4), k = w / (2 * T); for (long i = 0; i < (long)w * h; i++) zb[i] = 1e9;
  // shadow picture along the sun
  int M = 1400; float *sb = malloc((size_t)M * M * 4), sr[3], su[3], q = sqrtf(L[0] * L[0] + L[2] * L[2]) + 1e-6f, lo[3] = { 1e9, 1e9, 1e9 }, hi[3] = { -1e9, -1e9, -1e9 }; for (long i = 0; i < (long)M * M; i++) sb[i] = 1e9; sr[0] = L[2] / q; sr[1] = 0; sr[2] = -L[0] / q; su[0] = L[1] * sr[2]; su[1] = L[2] * sr[0] - L[0] * sr[2]; su[2] = -L[1] * sr[0];
  for (long i = 0; i < (long)n * 3; i++) { float *p = m + i * F, a[3] = { dot(p, sr), dot(p, su), -dot(p, L) }; for (int j = 0; j < 3; j++) { if (a[j] < lo[j]) lo[j] = a[j]; if (a[j] > hi[j]) hi[j] = a[j]; } } float ks = M / fmaxf(hi[0] - lo[0], hi[1] - lo[1]) * .99f;
  for (int t = 0; t < n; t++) { const float *p[3]; float s[3][3]; for (int j = 0; j < 3; j++) { p[j] = m + ((size_t)t * 3 + j) * F; s[j][0] = (dot(p[j], sr) - lo[0]) * ks; s[j][1] = (dot(p[j], su) - lo[1]) * ks; s[j][2] = -dot(p[j], L) - lo[2] + 1; } tri(p, s, M, M, 0, sb, 0); }
  for (int t = 0; t < n; t++) { const float *p[3]; float s[3][3]; int bad = 0; for (int j = 0; j < 3; j++) { p[j] = m + ((size_t)t * 3 + j) * F; float d[3] = { p[j][0] - e[0], p[j][1] - e[1], p[j][2] - e[2] }, z = dot(d, B), g = flat ? 1 : 1 / z; if (z < .05f) bad = 1; s[j][0] = dot(d, R) * g * k + w * .5f; s[j][1] = h * .5f - dot(d, U) * g * k; s[j][2] = z; } if (!bad) tri(p, s, w, h, out, zb, !flat); }
  for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { float *o = out + ((size_t)j * w + i) * O; if (o[10] < .5f) continue; float g = flat ? 1 : o[11], x = (i + .5f - w * .5f) / k * g, y = (h * .5f - j - .5f) / k * g, p[3]; for (int a = 0; a < 3; a++) p[a] = e[a] + R[a] * x + U[a] * y + B[a] * o[11] + L[a] * .012f; float X = (dot(p, sr) - lo[0]) * ks, Y = (dot(p, su) - lo[1]) * ks, Z = -dot(p, L) - lo[2] + 1, sum = 0; int cnt = 0;
    for (int a = -1; a < 2; a++) for (int b = -1; b < 2; b++) { int x_ = X + a * 1.6f, y_ = Y + b * 1.6f; cnt++; if (x_ < 0 || y_ < 0 || x_ >= M || y_ >= M || sb[(size_t)y_ * M + x_] > Z - .004f) sum++; } o[7] = sum / cnt; }
  float *res = calloc((size_t)W * H * O, 4); for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { float *o = out + ((size_t)j * w + i) * O, *r = res + ((size_t)(j / S) * W + i / S) * O; if (o[10] > .5f) for (int a = 0; a < O; a++) r[a] += o[a]; } for (long i = 0; i < (long)W * H; i++) { float *r = res + i * O, q = r[10]; if (q > 0) for (int a = 0; a < O; a++) if (a != 10) r[a] /= q; r[10] = q / (S * S); }
  f = fopen(v[3], "wb"); fwrite(res, 4, (size_t)W * H * O, f); fclose(f); return 0; }
