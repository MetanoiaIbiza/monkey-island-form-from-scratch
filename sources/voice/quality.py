# quality.py [folder of the voice files] : measures every recording as it lies in the finished files (default: what pack.mjs has written last) and compares the new ones with those that were in the game before:
# loudness, peak, silence at start and end, pitch, spectrum, sounds per second. Prints the ones that fall out of the row.
import json, sys, os, subprocess, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import V, SR, lufs, f0, ltas, edges; import make
from kokoro_onnx.tokenizer import Tokenizer
class K: tokenizer = Tokenizer()
P = json.load(open(V + '/tmp/pieces.json')); D = sys.argv[1] if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else P['OUT']; files = {}
def body(b):
    while b[:3] == b'ID3': b = b[10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | b[9] & 127):]
    return b
def cut(L, w, at):
    k = L + '_' + w
    if k not in files: files[k] = body(open(f'{D}/{k}.mp3', 'rb').read())
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'mp3', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], input=files[k][at[0]:at[0] + at[1]], capture_output=True); return np.frombuffer(r.stdout, np.float32).copy(), r.stderr.decode()[:100]
if __name__ == '__main__':
    by = {}; odd = []
    for p in P['pieces']:
        x, err = cut(p['L'], p['w'], p['at']); job = p['L'] + '_' + p['w']; ph = ' '.join(make.phon(K, q, p['L'], make.CAST[job][3]) for q in p['say'] if isinstance(q, str)); pause = sum(q for q in p['say'] if not isinstance(q, str)); a, b = edges(x)
        f = f0(x); p.update(n=len(x) / SR, lufs=lufs(x), peak=float(abs(x).max()), head=a, tail=b, f0=float(np.median(f)) if len(f) else 0, spec=ltas(x).tolist(), rate=len(ph.replace(' ', '').replace('ˈ', '').replace('ˌ', '')) / max(.1, len(x) / SR - a - b - pause), err=err)
        if abs(p['n'] - p['at'][2]) > .09: odd.append(('LENGTH', job, p['key'], round(p['n'], 2), p['at'][2]))
        by.setdefault(job, ([], []))[1 if p['new'] else 0].append(p)
    json.dump(P['pieces'], open(V + '/tmp/quality.json', 'w'), ensure_ascii=False); race = lambda p: 'race' in p['key']
    for job, (old, new) in by.items():
        for name, g in (('before', [p for p in old if not race(p)]), ('new', [p for p in new if not race(p)]), ('race', [p for p in old + new if race(p)])):
            if not g: continue
            v = lambda k: np.array([p[k] for p in g]); print(f"{job:10} {name:6} {len(g):3}  loudness {v('lufs').mean():6.1f} ({v('lufs').min():.1f} .. {v('lufs').max():.1f})  peak {v('peak').max():.2f}  start {v('head').min():.3f}-{v('head').max():.3f}  end {v('tail').min():.3f}-{v('tail').max():.3f}  pitch {np.median(v('f0')):5.0f} ({v('f0').min():.0f}-{v('f0').max():.0f})  sounds/s {v('rate').mean():4.1f} ({v('rate').min():.1f}-{v('rate').max():.1f})")
        a, b = [p for p in old if not race(p)], [p for p in new if not race(p)]
        if a and b: d = np.mean([p['spec'] for p in b], 0) - np.mean([p['spec'] for p in a], 0); print('           spectrum new minus before, 90 Hz to 11 kHz:', ' '.join('%+.0f' % t for t in d), ' mean difference %.1f dB' % np.abs(d).mean())
        # speed is compared with all the lines of the same person
        r = np.array([p['rate'] for p in a + b]); m, s = (np.median(r), max(1e-3, np.std(r))) if len(r) else (0, 1e9)
        for p in a + b:
            if abs(p['rate'] - m) > 3 * s or p['err'] or p['peak'] > .98 or p['head'] > .2 or p['tail'] > .3: odd.append(('ODD', job, p['key'], p['i'], 'new' if p['new'] else 'before', 'sounds/s', round(p['rate'], 1), 'peak', round(p['peak'], 2), 'start', round(p['head'], 2), 'end', round(p['tail'], 2), p['err']))
    for o in odd: print(*o)
    print(len(P['pieces']), 'recordings measured,', len(odd), 'odd')
