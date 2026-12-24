"""The Keeper: a wall lizard of the size of a rowing boat, very old. It lies like a sphinx: hips on the lower step, hands on the ledge (y .353), head high.
Faces +z. Body in metres of the model (the game shows it at .85), head in its own space: origin at the joint of the neck, z along the snout."""
from kit import *
from scipy.spatial import cKDTree
STEP = .353
HD = frame((0, 2.46, .92), (0, -.20, .980)); hw = lambda p: np.array(HD[0]) + (HD[1] @ np.array(p, float).T).T; hl = lambda P: (np.asarray(P) - HD[0]) @ HD[1]
EYE = (.250, .112, .455); ER = .104
LIP = lambda z: np.interp(z, [.02, .12, .22, .36, .60, .84, 1.06], [-.020, -.052, -.084, -.100, -.084, -.070, -.076])       # the line of the mouth: calm, the corner goes up
SPINE = [((0, .52, -2.10), .50), ((0, .60, -1.60), .62), ((0, .66, -1.05), .70), ((0, .76, -.50), .74), ((0, 1.00, .00), .70), ((0, 1.36, .34), .60), ((0, 1.78, .56), .50), ((0, 2.18, .70), .44), ((0, 2.46, .84), .41)]
TAIL = [((0, .52, -2.10), .50), ((-.34, .45, -2.50), .42), ((-.92, .37, -2.70), .345), ((-1.50, .31, -2.46), .295), ((-1.94, .28, -1.95), .260), ((-2.18, .28, -1.32), .225), ((-2.24, .42, -.70), .190), ((-2.16, .51, -.05), .158), ((-1.98, .485, .55), .130), ((-1.76, .460, 1.08), .104), ((-1.66, .435, 1.56), .079), ((-1.78, .410, 1.98), .054), ((-2.06, .390, 2.28), .031), ((-2.36, .378, 2.40), .012)]
SHO, ELB, WRI = (.56, 1.10, .30), (1.12, .88, .06), (.93, .50, .90); HIP, KNE, ANK = (.48, .56, -1.75), (1.20, .60, -1.12), (1.22, .20, -1.72)
FINGERS = [(-.75, .20, .034), (-.38, .30, .037), (-.06, .36, .039), (.24, .37, .039), (.62, .27, .035)]      # angle outwards, length, thickness
PALM = (.915, STEP + .062, 1.02); SOLE = (1.27, .075, -1.52)
def finger(p, ang, L, r, y0, s, up=.055):
    """points of a finger that starts at p, with raised knuckles; radius at every point"""
    d = np.array((s * np.sin(ang), 0, np.cos(ang))); a = np.array(p, float); return [(a + d * .07, r * 1.15), (a + d * (.07 + L * .38) + (0, up, 0), r * 1.10), (np.array((a[0], y0 + r * 1.05, a[2])) + d * (.07 + L * .80), r * .92), (np.array((a[0], y0 + r * .85, a[2])) + d * (.07 + L), r * .80)]
def build_body(h=.030):
    f = Field((-2.72, -.03, -3.20), (1.95, 2.78, 2.60), h)
    f.add(loft([(0, .50, -2.30, .44, .32, .44), (0, .56, -1.80, .66, .42, .52), (0, .62, -1.20, .80, .47, .59), (0, .73, -.60, .84, .50, .69), (0, .92, -.08, .80, .56, .84), (0, 1.08, .28, .70, .54, .78), (0, 1.12, .56, .52, .44, .74)], 44), .06)
    f.f = gaussian_filter(f.f, .03 / h)
    chain(f, [((0, 1.22, .28), .60), ((0, 1.70, .52), .49), ((0, 2.10, .68), .43), ((0, 2.32, .78), .37)], .10, (1.04, 1, 1))
    chain(f, [((0, 1.55, .20), .40), ((0, 2.02, .40), .35), ((0, 2.40, .55), .29), ((0, 2.50, .70), .18)], .14, (1.12, 1, 1))                   # heavy nape that runs into the back of the head
    f.add(ell((0, .82, .52), (.60, .50, .46)), .20)                                                              # breast: it rests heavily on the ledge
    chain(f, line(TAIL, 44), .10)
    f.add(rcone((0, .98, -1.75), (0, 1.20, -.45), .05, .06, (1.6, 1, 1)), .22); f.add(rcone((0, 1.20, -.45), (0, 1.80, .12), .06, .05, (1.6, 1, 1)), .22)     # ridge of the spine
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        f.add(ell(M((.60, 1.06, .22)), (.22, .33, .34)), .16); chain(f, [(M(SHO), .235), (M((.90, 1.02, .16)), .200), (M(ELB), .150)], .10); f.add(ell(M((1.15, .87, .03)), (.115, .125, .125)), .05)
        chain(f, line([(M(ELB), .135), (M((1.09, .78, .36)), .158), (M((.97, .58, .78)), .112), (M(WRI), .098)], 12), .05); f.add(ell(M(PALM), (.150, .072, .165)), .06)
        for a, L, r in FINGERS: chain(f, finger(M(PALM), a + .10, L, r, STEP, s), .025)
        f.add(ell(M((.52, .60, -1.70)), (.32, .36, .42)), .18); chain(f, line([(M(HIP), .27), (M((.88, .62, -1.40)), .245), (M(KNE), .175)], 10), .12); chain(f, line([(M(KNE), .165), (M((1.24, .42, -1.42)), .160), (M(ANK), .105)], 10), .08); f.add(rcone(M(ANK), M(SOLE), .098, .085, (1.25, .8, 1)), .06)
        for a, L, r in FINGERS: chain(f, finger(M(SOLE), a + .25, L * 1.15, r, 0, s), .025)
    # loose skin: folds where the arm meets the body and along the flank
    x, y, z = f.grid(); q = np.sin((z * 1.0 + y * .55) * 21. + 1.6 * np.sin(y * 5.)) * np.exp(-((np.abs(x) - .74) / .20) ** 2) * np.exp(-((y - .74) / .26) ** 2) * np.exp(-((z + .55) / .75) ** 2); f.f += (q * .013).astype(F)
    a = (y - 1.75) * .80 + (z - .95) * -.35; q = np.sin(a * 44) * np.exp(-((y - 1.80) / .34) ** 2) * sstep(.55, .95, z) * np.exp(-(x / .36) ** 2); f.f += (q * .018).astype(F)     # throat
    # what lies on the rock gets flat: the ledge begins at a slant, because the whole animal is turned a little
    x, y, z = f.grid(); rock = np.maximum(y - (STEP - .022), .53 + .365 * x - z); f.f = np.maximum(f.f, np.maximum(-rock, -y).astype(F)); return f
line = lambda q, n: [(p[:3], p[3]) for p in curve(np.array([(*p, r) for p, r in q], float), n)]                     # points and thickness, rounder than single cones
def build_head(h=.0085, half=True):
    """in head space; only the half x >= 0"""
    f = Field((0 if half else -.62, -.72, -.46), (.62, .46, 1.24), h)
    f.add(loft([(0, .00, -.42, .37, .27, .36), (0, .015, -.20, .405, .262, .335), (0, .030, .02, .428, .245, .305), (0, .040, .22, .400, .235, .270), (0, .045, .40, .340, .222, .240), (0, .036, .56, .268, .190, .214), (0, .020, .72, .214, .155, .188), (0, .004, .86, .180, .126, .165), (0, -.012, .97, .148, .100, .140), (0, -.026, 1.04, .108, .074, .104)], 44), .03)
    f.f = gaussian_filter(f.f, .010 / h, mode='nearest')
    for s in ((1,) if half else (-1, 1)):
        M = lambda p: mirx(p, s); A = lambda p, k=.03, op='u': f.add(p, k, op)
        A(ell(M((.318, -.120, .030)), (.158, .175, .230)), .10); A(ell(M((.300, .060, -.080)), (.140, .130, .200)), .10)                      # muscles of the jaw and temple
        A(ell(M((EYE[0] - .012, EYE[1] - .014, EYE[2])), (.124, .130, .140)), .05)                                                             # ring around the eye
        chain(f, line([(M((.352, .088, .205)), .034), (M((.346, .156, .315)), .044), (M((.310, .195, .440)), .049), (M((.250, .203, .580)), .045), (M((.178, .158, .740)), .035), (M((.114, .098, .890)), .022)], 22), .055)      # brow: a calm arch
        A(ell(M((EYE[0] + .050, EYE[1] - .012, EYE[2] + .016)), (.110, .068, .108)), .020, 's')                                                 # opening
        chain(f, [(M((.322, .020, .330)), .026), (M((.322, .004, .445)), .030), (M((.268, .026, .590)), .026)], .030)                             # bags under the eye
        chain(f, [(M((.352, -.018, .270)), .022), (M((.342, -.032, .420)), .024), (M((.280, -.012, .620)), .020)], .026)
        chain(f, [(M((.385, -.040, .130)), .040), (M((.345, -.056, .320)), .036), (M((.262, -.046, .580)), .034), (M((.186, -.040, .800)), .032), (M((.092, -.040, .985)), .030)], .035)      # upper lip
        chain(f, [(M((.360, -.180, .070)), .100), (M((.300, -.185, .360)), .070), (M((.196, -.165, .700)), .052), (M((.080, -.150, .930)), .044)], .06)                           # lower jaw
        A(ell(M((.448, -.010, -.130)), (.050, .094, .056)), .025, 's'); chain(f, [(M((.420, .100, -.130)), .020), (M((.426, .062, -.068)), .021), (M((.426, -.078, -.068)), .021), (M((.416, -.115, -.130)), .020)], .02)     # ear
        A(ell(M((.098, .046, .915)), (.040, .034, .050)), .022); A(rcone(M((.128, .050, .935)), M((.080, .030, .900)), .019, .012), .012, 's')      # nostril
    f.add(ell((0, .012, .985), (.100, .078, .090)), .05); f.add(ell((0, .150, .560), (.150, .058, .300)), .10); f.add(ell((0, -.140, .900), (.095, .045, .115)), .05)
    f.add(ell((0, -.320, .130), (.285, .185, .400)), .13)                                                                               # throat pouch
    x, y, z = f.grid(); q = np.sin(z * 34 + 7 * np.abs(x)) * np.exp(-((z - .04) / .30) ** 2) * sstep(-.20, -.32, y); f.f += (q * .015).astype(F)      # its folds
    # the mouth: a thin slit, the lips are two separate edges
    L = LIP(z); d = np.abs(y - L) - .0095; ins = -f.f - .052; g = np.maximum(np.maximum(d, ins), (.135 - z)); f.f = np.maximum(f.f, -g).astype(F)
    return f
gaze = lambda s: np.array((s * .74, .02, .67))
