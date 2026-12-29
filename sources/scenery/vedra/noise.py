# noise on points of the surface, fast (numba)
import numpy as np
from numba import njit, prange
@njit(inline='always')
def _h(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 1274126177 + s * 974634777) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1103515245) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return (n ^ (n >> 15)) & 0xFFFFFFFF
@njit(inline='always')
def _g(i, j, k, s, x, y, z):
    h = _h(i, j, k, s) & 15
    u = x if h < 8 else y
    v = y if h < 4 else (x if h == 12 or h == 14 else z)
    return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)
@njit(inline='always')
def gn(x, y, z, s):
    i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); x -= i; y -= j; z -= k
    u = x*x*x*(x*(x*6-15)+10); v = y*y*y*(y*(y*6-15)+10); w = z*z*z*(z*(z*6-15)+10)
    def L(a, b, t): return a + (b - a) * t
    a = L(L(_g(i,j,k,s,x,y,z), _g(i+1,j,k,s,x-1,y,z), u), L(_g(i,j+1,k,s,x,y-1,z), _g(i+1,j+1,k,s,x-1,y-1,z), u), v)
    b = L(L(_g(i,j,k+1,s,x,y,z-1), _g(i+1,j,k+1,s,x-1,y,z-1), u), L(_g(i,j+1,k+1,s,x,y-1,z-1), _g(i+1,j+1,k+1,s,x-1,y-1,z-1), u), v)
    return L(a, b, w)
@njit(parallel=True)
def fbm(X, Y, Z, s, oct, ridged=False, gain=.5):
    out = np.empty(X.size, np.float32); x = X.ravel(); y = Y.ravel(); z = Z.ravel()
    for n in prange(x.size):
        a = 0.; w = 1.; t = 0.; f = 1.
        for o in range(oct):
            g = gn(x[n]*f + o*17.3, y[n]*f + o*5.1, z[n]*f - o*9.7, s + o)
            a += w * ((1 - 2.2*abs(g)) if ridged else g); t += w; w *= gain; f *= 2.03
        out[n] = a / t
    return out.reshape(X.shape)
@njit(parallel=True)
def worley(X, Y, Z, s):
    # distance to the nearest point, distance to the border, number of the cell
    n_ = X.size; f1 = np.empty(n_, np.float32); ed = np.empty(n_, np.float32); cid = np.empty(n_, np.float32); x = X.ravel(); y = Y.ravel(); z = Z.ravel()
    for n in prange(n_):
        i = int(np.floor(x[n])); j = int(np.floor(y[n])); k = int(np.floor(z[n])); a = 9.; b = 9.; c = 0
        for di in range(-1, 2):
            for dj in range(-1, 2):
                for dk in range(-1, 2):
                    h = _h(i+di, j+dj, k+dk, s); px = i+di+(h & 1023)/1023.; py = j+dj+((h >> 10) & 1023)/1023.; pz = k+dk+((h >> 20) & 1023)/1023.
                    d = np.sqrt((px-x[n])**2 + (py-y[n])**2 + (pz-z[n])**2)
                    if d < a: b = a; a = d; c = h
                    elif d < b: b = d
        f1[n] = a; ed[n] = b - a; cid[n] = ((c * 2654435761 & 0xFFFFFFFF) >> 8 & 1023) / 1023.
    return f1.reshape(X.shape), ed.reshape(X.shape), cid.reshape(X.shape)
@njit
def erode(h, base, rnd, steps, K, m, Sc, dx, keep):
    # rivers and falling stones: every cell gives its water to one lower neighbour; the more water, the deeper the cut
    H, W = h.shape; N = H * W; rec = np.empty(N, np.int64); rl = np.empty(N); A = np.empty(N); f = h.ravel(); b = base.ravel(); sc = Sc.ravel(); kp = keep.ravel()
    for it in range(steps):
        for y in range(H):
            for x in range(W):
                i = y*W + x; best = 0.; r = i; l = dx
                for a in range(-1, 2):
                    for c in range(-1, 2):
                        if (a or c) and 0 <= y+a < H and 0 <= x+c < W:
                            j = i + a*W + c; d = dx * (1.4142 if a and c else 1.); s = (f[i] - f[j]) / d * (.75 + .5 * rnd[(i*7 + it*9973 + a*3 + c) % rnd.size])
                            if s > best: best = s; r = j; l = d
                rec[i] = r; rl[i] = l
        order = np.argsort(f); A[:] = dx * dx
        for q in range(N - 1, -1, -1):
            i = order[q]
            if rec[i] != i: A[rec[i]] += A[i]
        for q in range(N):
            i = order[q]; r = rec[i]
            if r == i or kp[i] <= 0: continue
            c = K * kp[i] * A[i]**m / rl[i]; v = (f[i] + c * f[r]) / (1 + c); t = f[r] + sc[i] * rl[i]
            if v > t: v += (t - v) * .35
            f[i] = max(v, b[i]) if f[i] > b[i] else f[i]
    return f.reshape(H, W), A.reshape(H, W)
