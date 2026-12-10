# Contrôle d'un PMTiles : en-tête + assemblage d'une zone en PNG.  lire_pmtiles.py FICHIER SORTIE.png z lon lat [nx ny]
import sys, struct, gzip, math, os
import numpy as np
from osgeo import gdal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pmtiles_writer import zxy_to_tileid

def varint(b, i):
    v = 0; s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 0x7F) << s; s += 7
        if c < 0x80: return v, i

def read_dir(b):
    b = gzip.decompress(b); n, i = varint(b, 0); ids = []; last = 0
    for _ in range(n): d, i = varint(b, i); last += d; ids.append(last)
    rl = [];  ln = []; of = []
    for _ in range(n): v, i = varint(b, i); rl.append(v)
    for _ in range(n): v, i = varint(b, i); ln.append(v)
    for k in range(n):
        v, i = varint(b, i)
        of.append(of[-1] + ln[k - 1] if v == 0 and k > 0 else v - 1)
    return list(zip(ids, of, ln, rl))

f = open(sys.argv[1], 'rb'); h = f.read(127)
ro, rl, mo, ml, lo, ll, do, dl, na, ne, nc = struct.unpack('<QQQQQQQQQQQ', h[8:96])
minz, maxz = h[100], h[101]; w, s, e, n = [v / 1e7 for v in struct.unpack('<iiii', h[102:118])]
print('tuiles', na, 'zooms', minz, maxz, 'emprise', w, s, e, n, 'taille', os.path.getsize(sys.argv[1]))

def get(tid, off=ro, ln=rl):
    f.seek(off); d = read_dir(f.read(ln))
    for t, o, l, r in reversed(d):
        if t <= tid:
            if r == 0: return get(tid, lo + o, l)
            if tid < t + r: f.seek(do + o); return f.read(l)
            return None
    return None

z = int(sys.argv[3]); lon, lat = float(sys.argv[4]), float(sys.argv[5])
nx = int(sys.argv[6]) if len(sys.argv) > 6 else 4; ny = int(sys.argv[7]) if len(sys.argv) > 7 else 3
N = 1 << z; x0 = int((lon + 180) / 360 * N) - nx // 2; y0 = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * N) - ny // 2
can = np.zeros((ny * 256, nx * 256, 4), np.uint8); found = 0
for ix in range(nx):
    for iy in range(ny):
        d = get(zxy_to_tileid(z, x0 + ix, y0 + iy))
        if not d: continue
        found += 1; gdal.FileFromMemBuffer('/vsimem/t.webp', d); ds = gdal.Open('/vsimem/t.webp')
        bs = [ds.GetRasterBand(i + 1).ReadAsArray() for i in range(ds.RasterCount)]
        if len(bs) == 3: bs.append(np.full_like(bs[0], 255))
        can[iy * 256:(iy + 1) * 256, ix * 256:(ix + 1) * 256] = np.dstack(bs)
m = gdal.GetDriverByName('MEM').Create('', nx * 256, ny * 256, 4)
for i in range(4): m.GetRasterBand(i + 1).WriteArray(can[:, :, i])
gdal.GetDriverByName('PNG').CreateCopy(sys.argv[2], m); print(found, 'tuiles trouvées')
