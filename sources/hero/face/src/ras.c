// ras.c: a small depth buffer for quick looks without a browser. cc -O3 -march=native -shared -fPIC -o ras.so ras.c -lm
#include <math.h>
#include <stdint.h>
// v: x,y in pixels, z = distance in front of the camera (perspective: w = z). tex (alpha, may be 0) tested against cut. out: id of the triangle, 1/z, weights of corner b and c
void ras(int w, int h, const float *v, const int *t, int nt, int base, const float *uv, const uint8_t *al, int tw, int th, float cut, int cull, int *id, float *iz, float *bb, float *bc) {
  for (int k = 0; k < nt; k++) { const int a = t[k * 3], b = t[k * 3 + 1], c = t[k * 3 + 2]; const float *A = v + a * 3, *B = v + b * 3, *C = v + c * 3; if (A[2] < 1e-3f || B[2] < 1e-3f || C[2] < 1e-3f) continue;
    float ar = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); if (fabsf(ar) < 1e-9f) continue; if (cull && ar > 0) continue;
    int x0 = (int)floorf(fminf(A[0], fminf(B[0], C[0]))), x1 = (int)ceilf(fmaxf(A[0], fmaxf(B[0], C[0]))), y0 = (int)floorf(fminf(A[1], fminf(B[1], C[1]))), y1 = (int)ceilf(fmaxf(A[1], fmaxf(B[1], C[1]))); if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > w - 1) x1 = w - 1; if (y1 > h - 1) y1 = h - 1;
    float ia = 1 / A[2], ib = 1 / B[2], ic = 1 / C[2], q = 1 / ar;
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) { float px = x + .5f, py = y + .5f, wb = ((px - A[0]) * (C[1] - A[1]) - (py - A[1]) * (C[0] - A[0])) * q, wc = ((B[0] - A[0]) * (py - A[1]) - (B[1] - A[1]) * (px - A[0])) * q, wa = 1 - wb - wc; if (wa < 0 || wb < 0 || wc < 0) continue;
      float z = wa * ia + wb * ib + wc * ic; int p = y * w + x; if (z <= iz[p]) continue; float gb = wb * ib / z, gc = wc * ic / z, ga = 1 - gb - gc;
      if (al) { float U = ga * uv[a * 2] + gb * uv[b * 2] + gc * uv[c * 2], V = ga * uv[a * 2 + 1] + gb * uv[b * 2 + 1] + gc * uv[c * 2 + 1]; U -= floorf(U); V -= floorf(V); int X = (int)(U * tw), Y = (int)(V * th); if (X >= tw) X = tw - 1; if (Y >= th) Y = th - 1; if (al[Y * tw + X] < cut) continue; }
      iz[p] = z; id[p] = base + k; bb[p] = gb; bc[p] = gc; } } }
