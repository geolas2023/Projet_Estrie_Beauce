# Moyenne par blocs (8 × 8 pixels : 10 m -> 80 m) d'un gros GeoTIFF float32 tuilé non compressé, sans GDAL.
# Utilisé pour MNTtif1.tif (38 843 × 22 908, tuiles 128 × 128, BigTIFF). Lit les tags TIFF pour trouver les tuiles.
# Usage : python agreger_mnt_bigtiff.py MNTtif1.tif sortie.npy
import struct, sys, numpy as np
P, OUT = sys.argv[1], sys.argv[2]; K = 8
f = open(P, 'rb'); h = f.read(16); assert h[:2] == b'II' and struct.unpack('<H', h[2:4])[0] == 43, 'BigTIFF petit-boutiste attendu'
f.seek(struct.unpack('<Q', h[8:16])[0]); n = struct.unpack('<Q', f.read(8))[0]; tags = {}
for _ in range(n):
    t, ty, c, v = struct.unpack('<HHQQ', f.read(20)); tags[t] = (ty, c, v)
W, H, T = tags[256][2], tags[257][2], tags[322][2]
assert tags[259][2] == 1 and tags[258][2] == 32, 'float32 non compressé attendu'
def tableau(tag):
    ty, c, v = tags[tag]; dt = {4: '<u4', 16: '<u8'}[ty]; f.seek(v); return np.frombuffer(f.read(c * np.dtype(dt).itemsize), dt)
offs, cnts = tableau(324), tableau(325)
tx, ty_ = (W + T - 1) // T, (H + T - 1) // T
res = np.full((ty_ * T // K, tx * T // K), np.nan, np.float32)
for r in range(ty_):
    for c in range(tx):
        i = r * tx + c
        if not cnts[i]: continue
        f.seek(int(offs[i])); a = np.frombuffer(f.read(T * T * 4), '<f4').reshape(T, T)
        a = np.where(a < -1e30, np.nan, a).reshape(T // K, K, T // K, K)
        with np.errstate(all='ignore'): res[r * T // K:(r + 1) * T // K, c * T // K:(c + 1) * T // K] = np.nanmean(a, axis=(1, 3))
np.save(OUT, res[:H // K, :W // K]); print(res.shape)
