# MNT PROVISOIRE pour la page 3D, en attendant le LiDAR et le modèle du roc du projet.
# Source : tuiles d'élévation publiques « Terrarium » (AWS Open Data, Mapzen ; au Canada, dérivées du MNEC/CDEM et de SRTM).
# Produit dans data/3d/ : mnt_40m.i16 (Int16, décimètres), ombrage.jpg et meta.json, au format lu par assets/scene3d.js et assets/coupe.js.
# Le fichier roc_40m.i16 n'est PAS produit : la page 3D affiche alors seulement la surface.
#
#   python tools/mnt_provisoire_terrarium.py            (emprise et projection de assets/config.js, pixel de 200 m)
#   python tools/mnt_provisoire_terrarium.py --pixel 150
#
# Dépendances : numpy, pillow, pyproj.
import argparse, io, json, math, os, re, urllib.request
import numpy as np
from PIL import Image
from pyproj import Transformer

ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.dirname(ICI)
ap = argparse.ArgumentParser()
ap.add_argument('--pixel', type=float, default=200.0, help='taille de cellule de la grille web (m)')
ap.add_argument('--zoom', type=int, default=10, help='niveau des tuiles Terrarium (10 ≈ 105 m à 46° N)')
ap.add_argument('--sortie', default=os.path.join(RACINE, 'data', '3d'))
a = ap.parse_args()

cfg = open(os.path.join(RACINE, 'assets', 'config.js'), encoding='utf-8').read()
bounds = [float(v) for v in re.search(r'bounds:\s*\[([^\]]+)\]', cfg).group(1).split(',')]
epsg = int(re.search(r'projection:\s*\{[^}]*epsg:\s*(\d+)', cfg).group(1))
lon0 = float(re.search(r'projection:\s*\{[^}]*lon0:\s*(-?[\d.]+)', cfg).group(1))
nomp = re.search(r"projection:\s*\{\s*nom:\s*'([^']+)'", cfg).group(1)
W, S, E, N = bounds
versm = Transformer.from_crs(4326, epsg, always_xy=True); versg = Transformer.from_crs(epsg, 4326, always_xy=True)

# --- mosaïque Terrarium ---
z = a.zoom
tx = lambda lon: (lon + 180) / 360 * 2 ** z
ty = lambda lat: (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * 2 ** z
x0, x1, y0, y1 = int(tx(W)), int(tx(E)), int(ty(N)), int(ty(S))
mos = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), np.float32)
cache = os.path.join(RACINE, '.cache_terrarium'); os.makedirs(cache, exist_ok=True)
for y in range(y0, y1 + 1):
    for x in range(x0, x1 + 1):
        f = os.path.join(cache, f'{z}_{x}_{y}.png')
        if not os.path.exists(f):
            url = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
            open(f, 'wb').write(urllib.request.urlopen(url, timeout=60).read())
        im = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
        mos[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = im[..., 0] * 256 + im[..., 1] + im[..., 2] / 256 - 32768
print('tuiles', (x1 - x0 + 1) * (y1 - y0 + 1))

def echant(lon, lat):  # bilinéaire dans la mosaïque
    px = (np.array([tx(v) for v in lon.ravel()]) - x0) * 256 - 0.5
    py = (np.array([ty(v) for v in lat.ravel()]) - y0) * 256 - 0.5
    i = np.clip(np.floor(px).astype(int), 0, mos.shape[1] - 2); j = np.clip(np.floor(py).astype(int), 0, mos.shape[0] - 2)
    u = np.clip(px - i, 0, 1); v = np.clip(py - j, 0, 1)
    r = (mos[j, i] * (1 - u) + mos[j, i + 1] * u) * (1 - v) + (mos[j + 1, i] * (1 - u) + mos[j + 1, i + 1] * u) * v
    return r.reshape(lon.shape)

# --- grille MTM ---
cx, cy = versm.transform([W, E, E, W, (W + E) / 2, (W + E) / 2], [S, S, N, N, S, N])
X0, X1 = math.floor(min(cx) / 1000) * 1000, math.ceil(max(cx) / 1000) * 1000
Y0, Y1 = math.floor(min(cy) / 1000) * 1000, math.ceil(max(cy) / 1000) * 1000
P = a.pixel; nx, ny = int((X1 - X0) / P), int((Y1 - Y0) / P); X1, Y0 = X0 + nx * P, Y1 - ny * P

def grille(k):  # centres des cellules, k sous-échantillons par cellule
    xs = X0 + (np.arange(nx * k) + 0.5) * P / k; ys = Y1 - (np.arange(ny * k) + 0.5) * P / k
    gx, gy = np.meshgrid(xs, ys); lon, lat = versg.transform(gx, gy)
    return lon, lat

lon, lat = grille(1)
mnt = np.maximum(echant(lon, lat), 0)   # quelques valeurs aberrantes négatives (fleuve, artefacts)
dedans = (lon >= W) & (lon <= E) & (lat >= S) & (lat <= N)
mnt[~dedans] = np.nan
q = np.where(np.isfinite(mnt), np.round(mnt * 10), -32768).astype('<i2')
os.makedirs(a.sortie, exist_ok=True)
q.tofile(os.path.join(a.sortie, 'mnt_40m.i16'))

# --- ombrage (2 × plus fin que la grille) ---
k = 2; lo2, la2 = grille(k); h = np.maximum(echant(lo2, la2), 0); d = P / k
gy_, gx_ = np.gradient(h, d)
az, alt = math.radians(315), math.radians(45)
pente = np.arctan(np.hypot(gx_, gy_) * 1.5); aspect = np.arctan2(-gx_, gy_)
omb = np.sin(alt) * np.cos(pente) + np.cos(alt) * np.sin(pente) * np.cos(az - aspect)
omb = np.clip(omb * 255, 0, 255).astype(np.uint8)
d2 = (lo2 >= W) & (lo2 <= E) & (la2 >= S) & (la2 <= N); omb[~d2] = 235
Image.fromarray(omb).save(os.path.join(a.sortie, 'ombrage.jpg'), quality=85)

lo, la = versg.transform([X0, X1, X0, X1], [Y1, Y1, Y0, Y0])
v = mnt[np.isfinite(mnt)]
meta = {"nx": nx, "ny": ny, "pixel": P, "bornes": [X0, Y0, X1, Y1], "epsg": epsg,
        "proj": {"nom": nomp, "lon0": lon0, "k0": 0.9999, "x0": 304800},
        "coins_lonlat": {"no": [lo[0], la[0]], "ne": [lo[1], la[1]], "so": [lo[2], la[2]], "se": [lo[3], la[3]]},
        "echelle": 0.1, "nodata": -32768, "texture": "ombrage.jpg",
        "stats": {"mnt_min": float(v.min()), "mnt_max": float(v.max())},
        "provisoire": True,
        "source": f"MNT provisoire à {P:g} m (tuiles Terrarium, AWS Open Data : MNEC/CDEM, SRTM), en attendant le LiDAR et le modèle du roc"}
json.dump(meta, open(os.path.join(a.sortie, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('grille', nx, 'x', ny, 'pixel', P, 'm ; altitude', round(float(v.min())), 'à', round(float(v.max())), 'm')
