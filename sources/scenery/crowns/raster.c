// Draws a heap of small triangles from the side, very large, so that a needle of a pine is several points wide. Used by grow.py.
// raster <mesh> <picture> <size> <half width> <foot y> <height>: mesh = int n, then n * 3 corners of 12 floats: x y z | normal x y z | colour r g b | shade | kind (0 wood, 1 leaf, 2 flower) | thin (how much light comes through)
// picture = size * size * 12 floats: colour, normal, height, shade, kind, thin, layers (how many triangles lie over each other), covered
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define F 12
int main(int c, char **v) {
  if (c < 7) return 1; int S = atoi(v[3]), n; float hw = atof(v[4]), y0 = atof(v[5]), k = S / (2 * hw); FILE *f = fopen(v[1], "rb"); if (!f || fread(&n, 4, 1, f) != 1) return 2;
  float *m = malloc((size_t)n * 3 * F * 4), *o = calloc((size_t)S * S * F, 4); if (!m || !o || fread(m, 4, (size_t)n * 3 * F, f) != (size_t)n * 3 * F) return 3; fclose(f);
  for (long i = 0; i < (long)S * S; i++) o[i * F + 6] = -1e9;
  for (int t = 0; t < n; t++) {
    float *a = m + (size_t)t * 3 * F, *b = a + F, *d = b + F, x[3], y[3]; float *p[3] = { a, b, d };
    for (int i = 0; i < 3; i++) { x[i] = (p[i][0] + hw) * k; y[i] = S - (p[i][1] - y0) * k; }
    float A = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (fabsf(A) < 1e-9f) continue;
    int lx = floorf(fminf(x[0], fminf(x[1], x[2]))), hx = ceilf(fmaxf(x[0], fmaxf(x[1], x[2]))), ly = floorf(fminf(y[0], fminf(y[1], y[2]))), hy = ceilf(fmaxf(y[0], fmaxf(y[1], y[2])));
    if (lx < 0) lx = 0; if (ly < 0) ly = 0; if (hx > S - 1) hx = S - 1; if (hy > S - 1) hy = S - 1;
    for (int j = ly; j <= hy; j++) for (int i = lx; i <= hx; i++) {
      float X = i + .5f, Y = j + .5f, w1 = ((X - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (Y - y[0])) / A, w2 = ((x[1] - x[0]) * (Y - y[0]) - (X - x[0]) * (y[1] - y[0])) / A, w0 = 1 - w1 - w2; if (w0 < 0 || w1 < 0 || w2 < 0) continue;
      float z = w0 * a[2] + w1 * b[2] + w2 * d[2], *q = o + ((size_t)j * S + i) * F; q[10] += 1; q[11] = 1; if (z <= q[6]) continue; q[6] = z;
#define I(e) (w0 * a[e] + w1 * b[e] + w2 * d[e])
      float nx = I(3), ny = I(4), nz = I(5), l = sqrtf(nx * nx + ny * ny + nz * nz) + 1e-6f; q[0] = I(6); q[1] = I(7); q[2] = I(8); q[3] = nx / l; q[4] = ny / l; q[5] = nz / l; q[7] = I(9); q[8] = a[10]; q[9] = I(11);
    } }
  f = fopen(v[2], "wb"); fwrite(o, 4, (size_t)S * S * F, f); fclose(f); return 0; }
