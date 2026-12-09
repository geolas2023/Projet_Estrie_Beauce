# Modèle géologique 3D Estrie-Beauce : toit du roc = MNT − épaisseur des sédiments (isopaque), comme l'atlas PACES CMM
# (tools/calcul_roc_3d.py + tools/tuiles_3d_10m.py du projet CMM), adapté aux données de l'Estrie et de la Beauce.
#
# Entrées
#   --blocs     dossier des part_XX.npz produits par tools/extraire_blocs_mnt.py (tuiles 128 x 128 de MNTtif1.tif,
#               MNT 10 m du projet, NAD83 UTM 19N, Int16 décimètres)
#   --isopaque  épaisseur des sédiments (m), raster lisible par GDAL (ex. F:\00_ESTRIE_BEAUCE\Github\isopaque, 50 m)
#   --depot     racine du dépôt (data/3d/meta.json et mnt_40m.i16 de la grille de base y sont lus)
#   --tuiles    dossier de sortie des tuiles 10 m (à pousser dans la branche « tuiles », relief3d/t10/)
#
# Sorties
#   data/3d/roc_40m.i16    toit du roc sur la grille de base (même grille que mnt_40m.i16), Int16 dm
#   data/3d/meta.json      statistiques du roc et de l'épaisseur ajoutées
#   data/3d/t10_index.json index des tuiles 10 m
#   <tuiles>/t10/NN_MM.i16 MNT puis roc, 257 x 257 sommets chacun (Int16 dm, nodata −32768)
#   <tuiles>/t10/NN_MM.jpg relief ombré de la tuile
#   <tuiles>/geotiff/      MNT, épaisseur et roc à 10 m en GeoTIFF MTM 7 (pour ArcGIS Pro / Leapfrog)
#
# Les épaisseurs négatives de l'isopaque (artefacts d'interpolation) sont ramenées à 0 : le roc affleure.
import argparse, glob, json, math, os
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
from rasterio.crs import CRS
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('--blocs', required=True); ap.add_argument('--isopaque', required=True)
ap.add_argument('--depot', required=True); ap.add_argument('--tuiles', required=True)
ap.add_argument('--px-ombrage', type=int, default=512)
ap.add_argument('--ep-min-base', type=float, default=0.5)
a = ap.parse_args()

# ---- MNTtif1.tif (géoréférence lue dans le fichier) ----
UPX = 10.00001449103; UX0, UY1 = 87642.39502215484, 5150968.406252078; UTM = CRS.from_epsg(26919); BT = 128
idx, dat = [], []
for p in sorted(glob.glob(os.path.join(a.blocs, 'part_*.npz'))):
    z = np.load(p); idx.append(z['idx']); dat.append(z['dat'])
idx = np.concatenate(idx); dat = np.concatenate(dat)
r0, c0 = idx.min(0); r1, c1 = idx.max(0) + 1
mu = np.full(((r1 - r0) * BT, (c1 - c0) * BT), np.nan, np.float32)
for (r, c), q in zip(idx, dat):
    mu[(r - r0) * BT:(r - r0 + 1) * BT, (c - c0) * BT:(c - c0 + 1) * BT] = np.where(q == -32768, np.nan, q * 0.1)
tu = from_origin(UX0 + c0 * BT * UPX, UY1 - r0 * BT * UPX, UPX, UPX)
print('MNT UTM 19N', mu.shape, np.nanmin(mu), np.nanmax(mu))

# ---- grille de base (data/3d, PR « mnt-3d ») ----
D3 = os.path.join(a.depot, 'data', '3d'); M = json.load(open(os.path.join(D3, 'meta.json'), encoding='utf-8'))
X0, Y0, X1, Y1 = M['bornes']; P = M['pixel']; nx, ny = M['nx'], M['ny']; MTM = CRS.from_epsg(M['epsg'])
base_mnt = np.fromfile(os.path.join(D3, 'mnt_40m.i16'), '<i2').reshape(ny, nx).astype(np.float32)
base_mnt[base_mnt == -32768] = np.nan; base_mnt *= 0.1

iso = rasterio.open(a.isopaque)
def lire_iso(transform, shape, alg):
    out = np.full(shape, np.nan, np.float32)
    src = iso.read(1).astype(np.float32); src[(src < -1e30) | ~np.isfinite(src)] = np.nan
    reproject(src, out, src_transform=iso.transform, src_crs=iso.crs, src_nodata=np.nan,
              dst_transform=transform, dst_crs=MTM, dst_nodata=np.nan, resampling=alg)
    return out

# épaisseur sur la grille de base (moyenne des cellules 50 m) -> roc de base
ep_b = lire_iso(from_origin(X0, Y1, P, P), (ny, nx), Resampling.average)
neg = np.mean(ep_b[np.isfinite(ep_b)] < 0)
# Grille de base (vue lointaine) : épaisseur d'affichage d'au moins EP_MIN m, sinon le roc et la surface se superposent
# (scintillement). Les tuiles 10 m, utilisées de près et par l'outil de coupe, gardent l'épaisseur exacte.
EP_MIN = a.ep_min_base
ep_b = np.maximum(ep_b, 0); roc_b = base_mnt - np.maximum(ep_b, EP_MIN)
np.where(np.isfinite(roc_b), np.round(roc_b * 10), -32768).astype('<i2').tofile(os.path.join(D3, 'roc_40m.i16'))

# ---- grille 10 m MTM 7 (mêmes origines que la grille de base) ----
p10 = 10.0; T = 256
iso_b = iso.bounds
from rasterio.warp import transform_bounds
bx0, by0, bx1, by1 = transform_bounds(iso.crs, MTM, *iso_b, densify_pts=50)
i_a = max(0, int((bx0 - X0) // (T * p10)) * T); i_b = min(int(round((X1 - X0) / p10)), int(math.ceil((bx1 - X0) / (T * p10))) * T + 1)
j_a = max(0, int((Y1 - by1) // (T * p10)) * T); j_b = min(int(round((Y1 - Y0) / p10)), int(math.ceil((Y1 - by0) / (T * p10))) * T + 1)
W10, H10 = i_b - i_a, j_b - j_a; t10 = from_origin(X0 + i_a * p10, Y1 - j_a * p10, p10, p10)
mnt = np.full((H10, W10), np.nan, np.float32)
reproject(mu, mnt, src_transform=tu, src_crs=UTM, src_nodata=np.nan, dst_transform=t10, dst_crs=MTM, dst_nodata=np.nan, resampling=Resampling.bilinear)
del mu
ep = np.maximum(lire_iso(t10, (H10, W10), Resampling.bilinear), 0)
roc = mnt - ep
print('grille 10 m', W10, H10)

# GeoTIFF 10 m (MTM 7) pour ArcGIS Pro / Leapfrog
G = os.path.join(a.tuiles, 'geotiff'); os.makedirs(G, exist_ok=True)
for nom, x in (('mnt_10m_mtm7.tif', mnt), ('epaisseur_10m_mtm7.tif', np.where(np.isfinite(roc), ep, np.nan)), ('roc_10m_mtm7.tif', roc)):
    with rasterio.open(os.path.join(G, nom), 'w', driver='GTiff', width=W10, height=H10, count=1, dtype='float32', crs=MTM,
                       transform=t10, nodata=-9999, compress='deflate', predictor=3, tiled=True) as d:
        d.write(np.where(np.isfinite(x), x, -9999).astype(np.float32), 1)

# relief ombré (azimut 315°, hauteur 45°, exagération 1,5), même recette que la grille de base
def ombrage(h, pix):
    if not np.isfinite(h).any(): return np.full(h.shape, 235, np.uint8)
    hf = np.where(np.isfinite(h), h, np.nanmedian(h)).astype(np.float32); gy, gx = np.gradient(hf, pix)
    az, alt = math.radians(315), math.radians(45); pente = np.arctan(np.hypot(gx, gy) * 1.5); asp = np.arctan2(-gx, gy)
    o = np.clip((np.sin(alt) * np.cos(pente) + np.cos(alt) * np.sin(pente) * np.cos(az - asp)) * 255, 0, 255).astype(np.uint8)
    o[~np.isfinite(h)] = 235; return o
v = np.isfinite(roc); ST = dict(cellules_roc=int(v.sum()), roc_min=float(np.nanmin(roc)), roc_max=float(np.nanmax(roc)),
          ep_min=float(np.nanmin(ep[v])), ep_max=float(np.nanmax(ep[v])), ep_moy=float(np.nanmean(ep[v])), ep_p98=float(np.percentile(ep[v][::97], 98)))
del ep, v

# ---- tuiles 257 x 257 sommets (centres de cellules), identiques au format CMM ----
O = os.path.join(a.tuiles, 't10'); os.makedirs(O, exist_ok=True); liste = []
for tj in range(j_a // T, (j_b - 1) // T + 1):
    for ti in range(i_a // T, (i_b - 1) // T + 1):
        i0, j0 = ti * T - i_a, tj * T - j_a
        A = np.full((T + 1, T + 1), np.nan, np.float32); B = A.copy(); Hh = np.full((T + 1, T + 1), 235, np.uint8)
        si, sj = slice(max(i0, 0), min(i0 + T + 1, W10)), slice(max(j0, 0), min(j0 + T + 1, H10))
        di, dj = slice(si.start - i0, si.stop - i0), slice(sj.start - j0, sj.stop - j0)
        if si.stop <= si.start or sj.stop <= sj.start: continue
        A[dj, di] = mnt[sj, si]; B[dj, di] = roc[sj, si]
        if not np.isfinite(A).any(): continue
        pj, pi = slice(max(sj.start - 1, 0), min(sj.stop + 1, H10)), slice(max(si.start - 1, 0), min(si.stop + 1, W10))
        o = ombrage(mnt[pj, pi], p10); Hh[dj, di] = o[sj.start - pj.start:sj.stop - pj.start, si.start - pi.start:si.stop - pi.start]
        nom = '%02d_%02d' % (tj, ti)
        np.concatenate([np.where(np.isfinite(A), np.round(A * 10), -32768), np.where(np.isfinite(B), np.round(B * 10), -32768)]).astype('<i2').tofile(os.path.join(O, nom + '.i16'))
        Image.fromarray(Hh).resize((a.px_ombrage, a.px_ombrage), Image.BILINEAR).save(os.path.join(O, nom + '.jpg'), quality=80)
        liste.append({'n': nom, 'ti': ti, 'tj': tj, 'roc': bool(np.isfinite(B).any())})
json.dump({'taille': T, 'pixel': p10, 'x0': X0, 'y1': Y1, 'nx': int(round((X1 - X0) / p10)), 'ny': int(round((Y1 - Y0) / p10)),
           'px_ombrage': a.px_ombrage, 'echelle': 0.1, 'nodata': -32768, 'tuiles': liste},
          open(os.path.join(D3, 't10_index.json'), 'w'), indent=0)

# ---- statistiques (cellules 10 m) ----
M['stats'].update(ST)
M['source'] = ('Surface : MNT 10 m du projet (MNTtif1.tif, modèle 3D INRS 2021) ; toit du roc = MNT − épaisseur des sédiments '
               '(isopaque PACES Estrie-Beauce, 50 m) ; tuiles 10 m près de la caméra')
M.pop('provisoire', None)
json.dump(M, open(os.path.join(D3, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('tuiles 10 m :', len(liste), '| part de l\'isopaque < 0 ramenée à 0 :', round(float(neg) * 100, 1), '%')
print(json.dumps(M['stats'], indent=1))
