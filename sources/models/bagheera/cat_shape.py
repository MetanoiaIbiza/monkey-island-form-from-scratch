"""Bagheera, a slim short-haired house cat, as a distance field. Faces +z, paws at y 0, metres. Shoulder .27 high, nose to root of the tail .48, tail .30."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'creatures'))
from kit import *
# ---------------------------------------------------------------- joints (left side, x > 0). The bones of the game begin here, too
SCAP, SHO, ELB, WRI, FBALL = (.0175, .262, .090), (.0315, .203, .131), (.0345, .144, .070), (.0290, .0460, .0860), (.0285, .0125, .0985)
HIP, KNEE, HOCK, HBALL = (.0290, .222, -.122), (.0440, .1390, -.0700), (.0345, .0800, -.1610), (.0340, .0125, -.1330)
SPINE = [('hips', (0, .234, -.112)), ('spine1', (0, .236, -.074)), ('spine2', (0, .236, -.034)), ('spine3', (0, .235, .008)), ('chest', (0, .233, .050))]
NECK1, NECK2, SKULL = (0, .231, .114), (0, .255, .146), (0, .282, .174)
TAIL = [(0, .2395, -.179), (0, .2320, -.2165), (0, .220, -.2565), (0, .210, -.297), (0, .203, -.341), (0, .200, -.385), (0, .201, -.427), (0, .205, -.466)]      # seven bones, the last point is the tip
TAILR = [.0130, .0112, .0102, .0096, .0090, .0083, .0072, .0042]
# ---------------------------------------------------------------- head space: origin in the skull, z along the muzzle, y up
HD = frame((0, .2985, .2050), (0, -.17, .985)); HS = 1.12
hw = lambda p: np.array(HD[0]) + HD[1] @ (np.array(p, float) * HS)
hl = lambda P: ((np.asarray(P) - HD[0]) @ HD[1]) / HS
def inh(prim): f, lo, hi = prim; return inframe((lambda x, y, z: f(x / HS, y / HS, z / HS) * HS, lo * HS, hi * HS), HD)
EYE = (.0176, .0036, .0252); ER = .0111; GAZE = (.34, .05, .94)      # eyeball in head space and where it looks
EARO, EARL, EARW = (.0212, .0165, -.0060), .0405, .0214               # ear: middle of the base, length, half width
def lipz(z): return np.interp(z, [.018, .026, .034, .042, .050, .056], [-.0165, -.0182, -.0180, -.0168, -.0152, -.0120])      # line of the mouth
def earframe(s):
    a = np.array((s * .36, .93, -.10)); a /= np.linalg.norm(a); n = np.array((s * .50, .02, .87)); n -= a * (n @ a); n /= np.linalg.norm(n); u = np.cross(a, n); return a, n, u      # along, where the hollow side looks, across
def ear(s):
    """leaf in the shape of a bowl, 3 mm thick, in head space"""
    a, n, u = earframe(s); o = np.array(mirx(EARO, s)); u = u * np.sign(u @ np.array((s, 0, 0)))      # u: outwards
    def f(x, y, z):
        x, y, z = x - o[0], y - o[1], z - o[2]; v = (x * a[0] + y * a[1] + z * a[2]) / EARL; q = (x * u[0] + y * u[1] + z * u[2]) / EARW; w = x * n[0] + y * n[1] + z * n[2]; vc = np.clip(v, -.3, 1.05)
        half = np.interp(vc, [-.3, 0, .25, .5, .75, .9, 1.0, 1.05], [.62, .96, .93, .73, .45, .27, .13, .04]); mid = np.interp(vc, [-.3, 0, .5, 1], [.10, .10, .03, .0])      # a little wider outside at the base
        t = (q - mid) / np.maximum(half, .02); bowl = (.0150 * np.minimum(t * t, 1.3) - .0100) * np.interp(vc, [-.3, 0, .6, 1], [1.1, 1.1, .78, .15]) - .0035 * vc * vc
        d1 = np.abs(w - bowl) * .86 - np.interp(vc, [-.3, 0, 1], [.0028, .0021, .0017]); d2 = (np.abs(q - mid) - half) * EARW * .80; d3 = (v - 1.0) * EARL; d4 = (-.30 - v) * EARL
        d = np.maximum(np.maximum(d2, d3), d4); k = .0026; return smax(d1, d, k).astype(F)
    r = .066; return f, (o - r).astype(F), (o + r).astype(F)
def build(h=.0016, tail=True):
    f = Field((-.066, -.006, -.480), (.066, .386, .300), h); G = lambda mm: setattr(f, 'f', gaussian_filter(f.f, mm / 1000 / h))
    # ---- trunk: deep narrow chest, tucked belly, back: a soft dip behind the shoulders, highest over the loin, then down to the tail
    f.add(loft([(0, .2205, -.181, .0140, .0165, .020), (0, .2190, -.164, .0255, .0295, .038), (0, .2195, -.140, .0350, .0385, .049), (0, .2205, -.108, .0380, .0420, .052), (0, .2185, -.070, .0372, .0425, .053), (0, .2115, -.026, .0405, .0465, .060), (0, .2050, .022, .0440, .0515, .064), (0, .203, .068, .0430, .0555, .064), (0, .205, .103, .0370, .0515, .058), (0, .210, .132, .0270, .0410, .043)], 40), .01)
    G(5)
    # ---- neck
    f.add(loft([(0, .214, .094, .0340, .043, .049), (0, .236, .126, .0298, .0370, .0420), (0, .260, .152, .0258, .0315, .0350), (0, .283, .178, .0252, .0280, .0305)], 24), .030)
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        # ---- shoulder: blade stands up beside the spine, then the mass of the upper arm
        f.add(inframe(ell((0, 0, 0), (.0072, .0420, .0190)), frame(M((.0215, .2310, .1060)), (-s * .10, .56, .84))), .016)
        f.add(inframe(ell((0, 0, 0), (.0095, .0060, .0260)), frame(M((.0150, .2570, .0840)), (0, .10, 1))), .014)                                            # its upper edge, over the line of the back
        f.add(inframe(ell((0, 0, 0), (.0135, .0400, .0210)), frame(M((.0310, .1850, .1060)), (0, -.62, .78))), .018)     # upper arm
        f.add(ell(M((.0305, .2030, .1270)), (.0120, .0160, .0130)), .014)                                            # point of the shoulder
        chain(f, [(M((.0290, .2150, .0720)), .0150), (M((.0330, .1720, .0700)), .0140), (M((.0345, .1470, .0650)), .0085)], .012)      # triceps down to the elbow
        # ---- forearm, wrist, front paw
        chain(f, [(q[:3], q[3]) for q in curve([(*M((.0345, .1480, .0740)), .0146), (*M((.0340, .1230, .0765)), .0131), (*M((.0315, .0850, .0815)), .0105), (*M(WRI), .0092), (*M((.0285, .0190, .0955)), .0098)], 14)], [.012] + [.006] * 12)
        f.add(ell(M((.0292, .0465, .0845)), (.0094, .0115, .0098)), .006); f.add(ell(M((.0288, .0390, .0755)), (.0042, .0050, .0040)), .005)      # wrist and the pad behind it
        f.add(ell(M((.0285, .0112, .1010)), (.0134, .0107, .0150)), .006)
        # ---- haunch
        f.add(inframe(ell((0, 0, 0), (.0190, .0600, .0375)), frame(M((.0315, .1900, -.1080)), (0, -.42, .91))), .020)      # thigh
        f.add(ell(M((.0225, .2500, -.1120)), (.0100, .0075, .0230)), .018)                                           # hip bone
        chain(f, [(M((.0215, .2130, -.1590)), .0145), (M((.0335, .1830, -.1470)), .0170), (M((.0390, .1450, -.1200)), .0130), (M((.0380, .1160, -.1230)), .0085)], .016)      # muscles behind the thigh, down to the calf
        f.add(rcone(M((.0345, .2000, -.0900)), M((.0425, .1520, -.0720)), .0200, .0135, (1, 1, 1)), .014)                    # front of the thigh
        f.add(ell(M((.0425, .1430, -.0760)), (.0130, .0190, .0150)), .012)                                           # knee
        f.add(rcone(M((.0330, .1650, -.0560)), M((.0260, .1900, -.0420)), .0070, .0040, (1, 1, 1)), .022)               # fold of skin in front of the thigh
        # ---- shin, hock with the heel, long hind foot
        chain(f, [(q[:3], q[3]) for q in curve([(*M((.0425, .1350, -.0820)), .0150), (*M((.0395, .1120, -.1150)), .0124), (*M((.0360, .0910, -.1480)), .0091), (*M((.0345, .0800, -.1590)), .0088)], 10)], [.010] + [.006] * 8)
        chain(f, [(M((.0385, .1180, -.1280)), .0075), (M((.0350, .0920, -.1660)), .0052)], .008); f.add(ell(M((.0345, .0880, -.1690)), (.0060, .0085, .0062)), .006)      # tendon and point of the heel
        chain(f, [(M((.0345, .0810, -.1610)), .0088), (M((.0342, .0480, -.1500)), .0080), (M((.0340, .0190, -.1370)), .0093)], .006)
        f.add(ell(M((.0340, .0108, -.1290)), (.0122, .0100, .0165)), .006)
    # ---- tail: a rope with weight, thick at the root
    f.add(rcone((0, .2345, -.146), TAIL[0], .0170, .0132), .014)
    if tail: C = curve(np.array([(*p, r) for p, r in zip(TAIL, TAILR)]), 30); chain(f, [(c[:3], c[3]) for c in C], [.010] + [.004] * 28)
    G(2.8)
    # ---- toes
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        for x, z, r in ((-.0094, .0095, .0046), (-.0034, .0150, .0050), (.0034, .0150, .0050), (.0094, .0095, .0046)):
            f.add(ell(M((.0285 + x, .0080, .1010 + z)), (r, .0078, .0088)), .0026); f.add(ell(M((.0340 + x * .92, .0076, -.1270 + z)), (r * .95, .0074, .0088)), .0026)
    # ---- head: wedge with big eyes, short muzzle, small chin
    H = lambda p, k=.006, op='u': f.add(inh(p), k, op)
    H(ell((0, .0040, -.0070), (.0290, .0250, .0330)), .012)                                                    # skull
    H(ell((0, .0130, .0130), (.0215, .0130, .0210)), .012)                                                    # forehead
    H(ell((0, -.0075, .0160), (.0225, .0165, .0240)), .010)                                                    # face
    H(rcone((0, .0070, .0250), (0, -.0010, .0500), .0105, .0066, (1.05, 1, 1)), .008)                              # bridge of the nose
    H(ell((0, -.0125, .0380), (.0140, .0115, .0180)), .008)                                                    # muzzle
    H(rcone((0, -.0175, .0100), (0, -.0205, .0380), .0125, .0070, (1.1, .8, 1)), .008); H(ell((0, -.0208, .0420), (.0070, .0056, .0080)), .005)      # lower jaw and chin
    H(ell((0, -.0022, .0540), (.0054, .0040, .0044)), .0030)                                                   # leather of the nose
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        H(ell(M((.0200, -.0070, .0010)), (.0142, .0165, .0205)), .012)                                            # cheek
        H(ell(M((.0145, .0015, .0230)), (.0105, .0090, .0110)), .008)                                             # cheek bone under the eye
        H(ell(M((.0074, -.0118, .0465)), (.0086, .0076, .0096)), .0040)                                           # pad of the whiskers
        H(ell(M((EYE[0], EYE[1], EYE[2])), (ER * 1.05,) * 3), .006)                                                # lids
        H(ell(M((.0165, .0140, .0240)), (.0115, .0036, .0090)), .006)                                             # brow
        H(ear(s), .0065)
    # ---- fine lines: sockets, nostrils, mouth, split of the lip
    c = f.cut(HD[0] - .07, HD[0] + np.array((.07, .07, .075), F), 0); x, y, z = f.grid(c); L = [(sum(HD[1][i, j] * (q - HD[0][i]) for i, q in enumerate((x, y, z))) / HS).astype(F) for j in range(3)]; ax = np.abs(L[0]); g = f.f[c]
    gz = np.array(GAZE) / np.linalg.norm(GAZE) * .0062; e = np.sqrt((ax - EYE[0] - gz[0]) ** 2 + (L[1] - EYE[1] - gz[1]) ** 2 + (L[2] - EYE[2] - gz[2]) ** 2) - ER * .80; g = smax(g, -e, .0016)
    lip = lipz(L[2] + ax * .55) ; g = g + .0014 * np.exp(-((L[1] - lip) / .0011) ** 2) * sstep(.017, .024, L[2]) * sstep(.019, .015, ax)
    g = g + .0012 * np.exp(-(ax / .0010) ** 2) * sstep(.050, .054, L[2]) * sstep(-.0045, -.0065, L[1]) * sstep(-.0160, -.0125, L[1])
    n = np.sqrt((ax - .0031) ** 2 + ((L[1] + .0024) * 1.3) ** 2 + ((L[2] - .0575) * .8) ** 2) - .0014; g = smax(g, -n, .0010)
    f.f[c] = g.astype(F)
    f.f = np.maximum(f.f, (-f.grid()[1]).astype(F)); return f
VIEWS = [((1.35, .20, .00), (0, .165, -.075), 23), ((.72, .30, 1.0), (0, .16, .03), 22), ((0, .24, 1.25), (0, .165, .1), 18), ((-.85, .42, -.90), (0, .16, -.06), 25), ((.02, 1.25, -.05), (0, .15, -.09), 30), ((.24, .34, .55), (0, .300, .20), 15)]
if __name__ == '__main__':
    t0 = time.time(); f = build(float(sys.argv[1]) if len(sys.argv) > 1 else .002); P, N, T = f.mesh(); print('fine', len(T), round(time.time() - t0, 1)); m = dict(P=P, N=N, T=T, C=np.full((len(P), 3), .32))
    sheet([draw(m, v, (640, 460)) for v in VIEWS], WORK + '/fine.jpg', 3); print(round(time.time() - t0, 1))
