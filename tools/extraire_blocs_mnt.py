# Exécuté dans la VM de travail (Python + NumPy, sans GDAL) sur le poste GeoLAS :
#   python extraire_blocs_mnt.py F:\00_ESTRIE_BEAUCE\LEAPFROG\Leapfrog_2021\MNT\MNTtif1.tif
# blocs_mnt.json (à côté du script) liste les tuiles 128 x 128 (rangée, colonne) qui recouvrent l isopaque.
# Extrait de MNTtif1.tif (BigTIFF float32 tuilé 128x128, non compressé) les tuiles couvrant l'isopaque,
# en Int16 décimètres, par lots de 1000 (npz compressé). Reprend là où il s'est arrêté.
import struct, json, os, sys, time, numpy as np
P = sys.argv[1]; D = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(D, 'blocs'); os.makedirs(OUT, exist_ok=True)
L = json.load(open(os.path.join(D, 'blocs_mnt.json'))); N = 1000; t0 = time.time(); lim = float(sys.argv[2]) if len(sys.argv) > 2 else 150
f = open(P, 'rb'); h = f.read(16); f.seek(struct.unpack('<Q', h[8:16])[0]); n = struct.unpack('<Q', f.read(8))[0]; tags = {}
for _ in range(n):
    t, ty, c, v = struct.unpack('<HHQQ', f.read(20)); tags[t] = (ty, c, v)
W, H, T = tags[256][2], tags[257][2], tags[322][2]; tx = (W + T - 1) // T
def tab(tag):
    ty, c, v = tags[tag]; dt = {4: '<u4', 16: '<u8'}[ty]; f.seek(v); return np.frombuffer(f.read(c * np.dtype(dt).itemsize), dt)
offs, cnts = tab(324), tab(325)
for p in range(0, len(L), N):
    nom = os.path.join(OUT, 'part_%02d.npz' % (p // N))
    if os.path.exists(nom): continue
    if time.time() - t0 > lim: print('pause'); break
    idx, dat = [], []
    for r, c in L[p:p + N]:
        i = r * tx + c
        if r < 0 or c < 0 or c >= tx or i >= len(cnts) or not cnts[i]: continue
        f.seek(int(offs[i])); a = np.frombuffer(f.read(T * T * 4), '<f4').reshape(T, T)
        q = np.where(a < -1e30, -32768, np.round(a * 10)).astype('<i2')
        if (q == -32768).all(): continue
        idx.append((r, c)); dat.append(q)
    np.savez_compressed(nom + '.tmp.npz', idx=np.array(idx, np.int32), dat=np.array(dat, np.int16)); os.rename(nom + '.tmp.npz', nom)
    print(nom, len(idx), round(time.time() - t0))
print('fini' if all(os.path.exists(os.path.join(OUT, 'part_%02d.npz' % (p // N))) for p in range(0, len(L), N)) else 'à suivre')
