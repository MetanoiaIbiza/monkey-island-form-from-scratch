# store.py: a small box for number tables that pack.mjs can read: Store(path).put(name, array); .meta = anything; .save()
import json, numpy as np
class Store:
    def __init__(s, path): s.path = path; s.a = {}; s.b = []; s.off = 0; s.meta = {}
    def put(s, name, arr):
        arr = np.ascontiguousarray(arr); dt = arr.dtype.str[1:]; raw = arr.tobytes(); s.a[name] = dict(off=s.off, dt=dt, shape=list(arr.shape)); s.b.append(raw + b'\0' * (-len(raw) % 8)); s.off += len(s.b[-1]); return name
    def save(s): open(s.path + '.bin', 'wb').write(b''.join(s.b)); json.dump(dict(arrays=s.a, **s.meta), open(s.path + '.json', 'w'))
