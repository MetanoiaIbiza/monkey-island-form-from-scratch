# make.py [seconds] [filter] [--all] : speaks every line that the game has no recording of yet. Results: tmp/out/*.npy (24 kHz, mono).
#   seconds   stop after about this time; call it again and it goes on (default: until everything is done)
#   filter    only recordings whose name fits this pattern, for example  es_pepa  or  en_tomeu_D.t1r
#   --all     also the ones that are in the game already: to speak a line again after changing a voice or a pronunciation
import json, sys, time, os, re, hashlib, subprocess, numpy as np; from fractions import Fraction; from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import V, SR, lufs, kokoro
# Who speaks how: mix of Kokoro's voices, half tones (done by playing it faster or slower, so throat and pitch move together), speed, language of the reading rules, loudness in LUFS
CAST = {
 'en_tomeu': ({'bm_george': .5, 'em_santa': .5}, -1.5, 1.0, 'en-gb', -21.7), 'es_tomeu': ({'em_santa': 1}, -1.5, 1.02, 'es', -21.5),
 'en_pepa': ({'bf_emma': .55, 'ef_dora': .45}, .15, .985, 'en-gb', -21.3), 'es_pepa': ({'ef_dora': 1}, .3, .965, 'es', -21.7),
 'en_bruno': ({'am_michael': .5, 'im_nicola': .5}, .85, .955, 'en-us', -21.6), 'es_bruno': ({'em_alex': .5, 'im_nicola': .5}, .75, .965, 'es', -21.5),
 'en_keeper': ({'am_onyx': .7, 'bm_lewis': .3}, -4.5, 1.1, 'en-us', -22.3), 'es_keeper': ({'em_alex': .6, 'am_onyx': .4}, -5.0, 1.15, 'es', -22.2) }
# how the words of the island are said, in phonetic letters. The English reading rules would spoil them
SAY = { 'en': {'Es Vedrà': 'ɛs vɛdɾˈɑː', 'Tomeu': 'tomˈɛu', 'Pepa': 'pˈɛpa', 'chiringuito': 'tʃiɾiŋɡˈitoʊ', 'llaüt': 'ʎaˈut', 'Cala d’Hort': 'kˈala dˈɔɾt', 'Sa Pedrera': 'sa pɛdɾˈɛɾa', 'Savinar': 'savinˈɑːɹ', 'sabina': 'sabˈina', 'Bon dia': 'bˈɔn dˈia', 'sargantana': 'saɾɡantˈana', 'hierbas': 'jˈɛɾbas',
   'cariño': 'kaɾˈiɲo', 'Cariño': 'kaɾˈiɲo', 'guapo': 'ɡwˈapo', 'Bullit de peix': 'buʎˈit də pˈɛʃ', 'bullit': 'buʎˈit', 'Hola': 'ˈola', 'Ferrer': 'fɛɹˈɛɹ', 'Ferrer’s': 'fɛɹˈɛɹz', 'Pepa’s': 'pˈɛpaz', 'Tomeu’s': 'tomˈɛuz', 'Es Vedrà’s': 'ɛs vɛdɾˈɑːz', 'Ay': 'ˈaɪ', 'Ahh': 'ˈɑː', 'Shh': 'ʃː',
   'Ses Païsses': 'sɛs paˈisəs', 'hort': 'ˈɔɾt', 'Paciència': 'pasiˈɛnsja', 'Iboshim': 'iboʃˈiːm', 'Ibiza': 'ɪbˈiːθə'},
  'es': {'Happy': 'xˈapi', 'Bullit de peix': 'buʎˈit de pˈeʃ', 'bullit': 'buʎˈit', 'Es Vedrà': 'es beðɾˈa', 'Ahh': 'ˈaː', 'Bon dia': 'bˈon dˈia', 'Cala d’Hort': 'kˈala dˈoɾt', 'Ses Païsses': 'ses paˈises', 'Iboshim': 'iboʃˈim'} }
def phon(k, text, L, lang):
    w = sorted(SAY[L], key=len, reverse=True); out = []
    for p in re.split('(' + '|'.join(r'(?<!\w)' + re.escape(x) + r'(?!\w)' for x in w) + ')', text):
        if p in SAY[L]: out.append(SAY[L][p]); continue
        if not p.strip(): out.append(' ' if p else ''); continue
        q = k.tokenizer.phonemize(p, lang).strip(); out.append((' ' if p[0] == ' ' else '') + q + (' ' if p[-1] == ' ' else ''))
    return re.sub(' +', ' ', ''.join(out)).strip()
# where the sound begins and ends: 44 dB below the loudest place
def ends(x):
    e = np.sqrt(signal.lfilter(np.ones(120) / 120, 1, x.astype(np.float64) ** 2)); i = np.nonzero(e > e.max() * .006)[0]; return max(0, i[0] - 120), min(len(x), i[-1] + 240)
def trim(x):
    s, t = ends(x); y = x[s:t].copy(); n = min(240, len(y) // 4); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n); return y
def ratio(st):
    f = Fraction(2 ** (-st / 12)).limit_denominator(200); return f.numerator, f.denominator
HEAD, TAIL = .04, .07      # seconds of silence in front of every recording and behind it
# marks: a list that gets [sound, start, end] for every sound, in seconds of the finished recording, and None between two parts. Only with a model that tells how long the sounds are, see timed() in lib.py
def speak(k, job, parts, marks=None):
    mix, st, speed, lang, level = CAST[job]; L = job[:2]; style = sum(k.voices[v] * w for v, w in mix.items()).astype(np.float32); out = []; at = HEAD
    for p in parts:
        if not isinstance(p, str): out.append(np.zeros(int(p * SR), np.float32)); at += len(out[-1]) / SR; continue
        x, _ = k.create(phon(k, p, L, lang), style, speed, lang, is_phonemes=True, trim=False); n = len(x); x = signal.resample_poly(x, *ratio(st)).astype(np.float32); out.append(trim(x))
        if marks is not None: marks += [[c, at + (a * len(x) / n - ends(x)[0]) / SR, at + (b * len(x) / n - ends(x)[0]) / SR] for c, a, b in k.sounds()] + [None]
        at += len(out[-1]) / SR
    y = np.concatenate(out); y = y * 10 ** ((level - lufs(y)) / 20); m = np.abs(y).max(); y = y if m < .9 else np.tanh(y / .9 * 1.1) * .82      # a rare loud peak is rounded, never cut
    return np.concatenate([np.zeros(int(HEAD * SR), np.float32), y.astype(np.float32), np.zeros(int(TAIL * SR), np.float32)])
def name(x, i): return f"{x['L']}_{x['w']}_{x['key']}~{i}"
# changes with the text, the voice and the pronunciation of the words in it: a recording with another stamp is out of date
def stamp(job, parts): return hashlib.md5(json.dumps([CAST[job], [[w, p] for w, p in SAY[job[:2]].items() if any(isinstance(q, str) and w in q for q in parts)], parts], ensure_ascii=False).encode()).hexdigest()[:10]
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--all']; limit = float(a.pop(0)) if a and re.fullmatch(r'[\d.]+', a[0]) else 1e9; flt = a[0] if a else ''; O = V + '/tmp/out'; os.makedirs(O, exist_ok=True)
    subprocess.run(['node', V + '/lines.mjs'], check=True); want = {}; J = []
    for x in json.load(open(V + '/lines.json')):
        for i, p in enumerate(x['say']):
            f = f"{name(x, i)}.{stamp(x['L'] + '_' + x['w'], p)}.npy"; want[f] = {'name': name(x, i), 'say': p}
            if (not x['have'][i] or '--all' in sys.argv) and not os.path.exists(f'{O}/{f}') and re.search(flt, name(x, i)): J.append((f, x, p))
    for f in os.listdir(O):      # out of date
        if f.endswith('.npy') and f not in want: os.remove(f'{O}/{f}')
    def book(): json.dump({w['name']: {'file': f, 'say': w['say']} for f, w in want.items() if os.path.exists(f'{O}/{f}')}, open(V + '/tmp/made.json', 'w'), ensure_ascii=False, indent=1)      # for pack.mjs
    J.sort(key=lambda j: 'race' in j[1]['key']); book()
    if not J: print('nothing to speak'); sys.exit()
    t0 = time.time(); k = kokoro(4); n = 0; sec = 0
    for f, x, p in J:
        if time.time() - t0 > limit: break
        y = speak(k, x['L'] + '_' + x['w'], p); np.save(f'{O}/{f}', y); n += 1; sec += len(y) / SR; book()
    print(n, 'of', len(J), 'spoken,', round(sec, 1), 's of sound in', round(time.time() - t0, 1), 's')
