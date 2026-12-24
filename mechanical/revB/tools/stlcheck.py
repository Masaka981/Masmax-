"""Check STLs: size, bed contact area, watertightness, volume and PETG mass.
petg_g: 3 perimeters + 4 top/bottom layers (about 1.2 mm of shell over the whole surface) and 15 % gyroid
infill in the rest; petg_g_40pct: the older 55 %-of-solid estimate. --reseat centres each part on z=0."""
import sys, struct, re, collections, numpy as np

def load(path):
    data = open(path, 'rb').read()
    if data[:5] == b'solid' and b'facet' in data[:300]:
        v = np.array(re.findall(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)', data), dtype=float)
        return v.reshape(-1, 3, 3)
    n = struct.unpack('<I', data[80:84])[0]
    a = np.frombuffer(data[84:84 + n * 50], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    return a['v'].reshape(-1, 3, 3).astype(float)

def save(path, tris):
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(tris), dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    rec['n'] = n; rec['v'] = tris.reshape(-1, 9)
    with open(path, 'wb') as f:
        f.write(b'PORT-CRANE'.ljust(80, b' ')); f.write(struct.pack('<I', len(tris))); f.write(rec.tobytes())

def report(path, reseat=False):
    t = load(path)
    if reseat:
        mn, mx = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        t = t - np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
        save(path, t)
    v = t.reshape(-1, 3); mn, mx = v.min(0), v.max(0)
    cr = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(cr, axis=1) / 2
    nz = cr[:, 2] / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)
    bed = area[(np.abs(t[:, :, 2] - mn[2]).max(1) < 1e-3) & (nz < -0.99)].sum()
    vol = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    edges = collections.Counter()
    for tri in np.round(t, 4):
        for i in range(3):
            a, b = tuple(tri[i]), tuple(tri[(i + 1) % 3])
            edges[(min(a, b), max(a, b))] += 1
    shell = min(abs(vol), area.sum() * 1.2)   # 1.2 mm under every surface
    petg = (shell + 0.15 * max(0.0, abs(vol) - shell)) / 1000 * 1.27
    open_edges = sum(1 for c in edges.values() if c != 2)
    return dict(size=[float(x) for x in np.round(mx - mn, 1)], bed_mm2=int(round(bed)), vol_cm3=float(round(abs(vol) / 1000, 2)),
                petg_g=float(round(petg, 1)), petg_g_40pct=float(round(abs(vol) / 1000 * 1.27 * 0.55, 1)), open_edges=open_edges)

if __name__ == '__main__':
    # usage: stlcheck.py [--reseat] [--json] file.stl ...
    import json
    reseat, as_json = '--reseat' in sys.argv, '--json' in sys.argv
    res = {p.split('/')[-1][:-4]: report(p, reseat) for p in sys.argv[1:] if not p.startswith('--')}
    if as_json:
        print(json.dumps(res, indent=1))
    else:
        for k, r in res.items():
            print(k.ljust(22), r, '' if r['open_edges'] == 0 else '  <-- OPEN MESH')
