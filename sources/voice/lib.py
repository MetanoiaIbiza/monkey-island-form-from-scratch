# Shared helpers of the voice tools: the speech model, loudness, pitch, spectrum, silence at the ends.
import os, numpy as np
from scipy import signal
V = os.path.dirname(os.path.abspath(__file__)); SR = 24000

def kokoro(threads=3, more=b''):
    import onnxruntime as rt
    from kokoro_onnx import Kokoro
    o = rt.SessionOptions(); o.intra_op_num_threads = threads; o.inter_op_num_threads = 1; f = V + '/dl/kokoro-v1.0.onnx'
    s = rt.InferenceSession(open(f, 'rb').read() + more if more else f, o, providers=['CPUExecutionProvider']); s._model_path = f
    return Kokoro.from_session(s, V + '/dl/voices-v1.0.bin')

# The same model, and k.sounds() tells afterwards how long every sound of the last text is: [phonetic letter, first sample, last sample].
# The model works these lengths out itself before it speaks, in steps of 600 samples, but does not hand them over. An .onnx file is a protobuf message, and whatever is put behind such a message
# is joined to it when it is read: a few bytes at the end give the graph one more output. No other program is needed for that
def timed(threads=3):
    num = lambda n: bytes([n]) if n < 128 else bytes([n & 127 | 128]) + num(n >> 7); box = lambda no, b: num(no << 3 | 2) + num(len(b)) + b
    k = kokoro(threads, box(7, box(12, box(1, b'/encoder/Clip_output_0') + box(2, box(1, b'\x08\x01')))))      # graph > output > name, type > tensor > float
    names = {i: c for c, i in k.tokenizer.vocab.items()}; run, last = k.sess.run, []
    class Ear:      # stands between the library and the model
        def run(self, want, given): out = run(want, given); last.append((given['tokens'][0], out[1].ravel(), len(out[0]))); return out
    def sounds():
        out, at = [], 0
        for ids, frames, n in last:
            e = at + np.round(np.concatenate([[0], np.cumsum(frames)]) * n / frames.sum()).astype(int); at += n; out += [[names.get(int(c), ''), int(a), int(b)] for c, a, b in zip(ids, e, e[1:])]
        last.clear(); return out
    k.sess, k.sounds = Ear(), sounds; return k

# integrated loudness after ITU-R BS.1770 (gated), mono
def lufs(x, sr=SR):
    f0, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196; K = np.tan(np.pi * f0 / sr); Vh = 10 ** (G / 20); Vb = Vh ** .4996667741545416; a0 = 1 + K / Q + K * K
    b1 = [(Vh + Vb * K / Q + K * K) / a0, 2 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]; a1 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    f0, Q = 38.13547087602444, .5003270373238773; K = np.tan(np.pi * f0 / sr); a0 = 1 + K / Q + K * K; b2 = [1, -2, 1]; a2 = [1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0]
    y = signal.lfilter(b2, a2, signal.lfilter(b1, a1, np.concatenate([x, np.zeros(int(.4 * sr))]).astype(np.float64))); n, h = int(.4 * sr), int(.1 * sr)
    p = np.array([np.mean(y[i:i + n] ** 2) for i in range(0, max(1, len(y) - n), h)]); L = -.691 + 10 * np.log10(p + 1e-12); g = p[L > -70]
    if not len(g): return -70.
    t = -.691 + 10 * np.log10(g.mean()) - 10; g = p[(L > -70) & (L > t)]; return float(-.691 + 10 * np.log10(g.mean()))

def f0(x, sr=SR, lo=55, hi=420):
    import librosa
    h = 240; f = librosa.yin(x.astype(np.float32), fmin=lo, fmax=hi, sr=sr, frame_length=1200, hop_length=h); e = librosa.feature.rms(y=x, frame_length=1200, hop_length=h)[0][:len(f)]
    ok = (e > e.max() * .15) & (f > lo * 1.05) & (f < hi * .95); return f[:len(ok)][ok]

# long-term average spectrum in dB, 24 bands, level removed
def ltas(x, sr=SR):
    f, p = signal.welch(x, sr, nperseg=1024); ed = np.geomspace(90, 11000, 25); b = np.array([p[(f >= ed[i]) & (f < ed[i + 1])].mean() if ((f >= ed[i]) & (f < ed[i + 1])).any() else p[np.argmin(abs(f - ed[i]))] for i in range(24)])
    d = 10 * np.log10(b + 1e-12); return d - d[:16].mean()

# seconds of silence at the start and at the end
def edges(x, sr=SR, db=-45):
    e = np.sqrt(signal.lfilter(np.ones(240) / 240, 1, x.astype(np.float64) ** 2)); t = e.max() * 10 ** (db / 20); i = np.nonzero(e > t)[0]; return (max(0, i[0] - 240) / sr, (len(x) - i[-1]) / sr) if len(i) else (0, 0)
