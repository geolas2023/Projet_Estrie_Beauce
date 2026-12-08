# Prépare les grilles de la page 3D (data/3d/) à partir des rasters du projet.
# Version générique de tools/calcul_roc_3d.py (PACES CMM) : chemins et projection en arguments.
#
# Entrées (tout raster lisible par GDAL : GeoTIFF, raster de GDB « OpenFileGDB:"x.gdb":nom », etc.) :
#   --mnt         MNT (altitude du sol, m)                              obligatoire
#   --epaisseur   épaisseur des sédiments meubles (m)  → roc = MNT − épaisseur
#   --roc         ou directement l'altitude du toit du roc (m)
#   --ombrage     relief ombré (8 bits) pour la texture ; sinon il est calculé depuis le MNT
#   --epsg        projection des grilles web (défaut 2949 = NAD83 SCRS / MTM 7 ; 2950 = MTM 8)
#   --pixel       taille de cellule des grilles web (défaut 40 m ; 100 à 200 m pour toute la région)
#
# Exemple (console OSGeo4W ou Python de QGIS) :
#   python tools/preparer_3d.py --mnt E:/Estrie/MNT_LiDAR.tif --epaisseur E:/Estrie/isopaque.tif --pixel 100
#
# Sorties dans data/3d/ : mnt_40m.i16 et roc_40m.i16 (Int16, décimètres, nodata −32768 ; le nom garde « 40m »
# quelle que soit la taille de cellule, elle est écrite dans meta.json), ombrage.jpg, meta.json.
import argparse, json, math, os
import numpy as np
from osgeo import gdal, osr
gdal.UseExceptions()

ICI = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--mnt', required=True)
ap.add_argument('--epaisseur'); ap.add_argument('--roc'); ap.add_argument('--ombrage')
ap.add_argument('--epsg', type=int, default=2949)
ap.add_argument('--pixel', type=float, default=40.0)
ap.add_argument('--bornes', type=float, nargs=4, metavar=('XMIN', 'YMIN', 'XMAX', 'YMAX'), help='emprise en coordonnées de --epsg (défaut : celle du MNT)')
ap.add_argument('--source', default='', help='texte de source affiché sous la page 3D')
ap.add_argument('--sortie', default=os.path.join(os.path.dirname(ICI), 'data', '3d'))
a = ap.parse_args()
os.makedirs(a.sortie, exist_ok=True)
P = a.pixel; ND = -9999.0
dst = osr.SpatialReference(); dst.ImportFromEPSG(a.epsg)

def emprise(chemin):
    t = gdal.Warp('', chemin, format='VRT', dstSRS=dst.ExportToWkt())
    gt = t.GetGeoTransform(); return gt[0], gt[3] + gt[5] * t.RasterYSize, gt[0] + gt[1] * t.RasterXSize, gt[3]

b = a.bornes or emprise(a.mnt)
b = (math.floor(b[0] / P) * P, math.floor(b[1] / P) * P, math.ceil(b[2] / P) * P, math.ceil(b[3] / P) * P)
nx, ny = int(round((b[2] - b[0]) / P)), int(round((b[3] - b[1]) / P))

def lire(chemin, k=1, alg='average', type_=gdal.GDT_Float32):
    d = gdal.Warp('', chemin, format='MEM', dstSRS=dst.ExportToWkt(), outputBounds=b, width=nx * k, height=ny * k,
                  resampleAlg=alg, dstNodata=ND if type_ == gdal.GDT_Float32 else 0, outputType=type_, multithread=True)
    x = d.GetRasterBand(1).ReadAsArray(); d = None
    if type_ == gdal.GDT_Float32: x = x.astype('float32'); x[(x <= ND + 1) | (x > 1e30)] = np.nan
    return x

mnt = lire(a.mnt)
if a.roc: roc = lire(a.roc)
elif a.epaisseur:
    ep = lire(a.epaisseur); ep[ep < 0] = np.nan; roc = mnt - ep
else: roc = np.full_like(mnt, np.nan)
ep = mnt - roc

def ecrire(nom, x):
    np.where(np.isfinite(x), np.round(x * 10), -32768).astype('<i2').tofile(os.path.join(a.sortie, nom))
ecrire('mnt_40m.i16', mnt)
if np.isfinite(roc).any(): ecrire('roc_40m.i16', roc)

# texture : relief ombré fourni, ou calculé (4 × plus fin que la grille)
tex = os.path.join(a.sortie, 'ombrage.jpg')
if a.ombrage: o = lire(a.ombrage, 4, type_=gdal.GDT_Byte)
else:
    h = lire(a.mnt, 4); h = np.where(np.isfinite(h), h, np.nanmin(h)); gy, gx = np.gradient(h, P / 4)
    pente = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy); az, alt = math.radians(315), math.radians(45)
    o = np.clip((np.sin(alt) * np.cos(pente) + np.cos(alt) * np.sin(pente) * np.cos(az - aspect)) * 255, 0, 255).astype(np.uint8)
m = gdal.GetDriverByName('MEM').Create('', o.shape[1], o.shape[0], 1, gdal.GDT_Byte); m.GetRasterBand(1).WriteArray(o)
gdal.GetDriverByName('JPEG').CreateCopy(tex, m, options=['QUALITY=85']); m = None

geo = osr.SpatialReference(); geo.ImportFromEPSG(4326); geo.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER); tr = osr.CoordinateTransformation(dst, geo)
coins = {n: list(tr.TransformPoint(x, y)[:2]) for n, (x, y) in {'no': (b[0], b[3]), 'ne': (b[2], b[3]), 'so': (b[0], b[1]), 'se': (b[2], b[1])}.items()}
stats = {'mnt_min': float(np.nanmin(mnt)), 'mnt_max': float(np.nanmax(mnt))}
if np.isfinite(roc).any():
    stats.update(cellules_roc=int(np.isfinite(roc).sum()), roc_min=float(np.nanmin(roc)), roc_max=float(np.nanmax(roc)),
                 ep_min=float(np.nanmin(ep)), ep_max=float(np.nanmax(ep)), ep_moy=float(np.nanmean(ep)))
lon0 = dst.GetProjParm(osr.SRS_PP_CENTRAL_MERIDIAN); k0 = dst.GetProjParm(osr.SRS_PP_SCALE_FACTOR); x0 = dst.GetProjParm(osr.SRS_PP_FALSE_EASTING)
meta = {'nx': nx, 'ny': ny, 'pixel': P, 'bornes': list(b), 'epsg': a.epsg,
        'proj': {'nom': ('MTM' + dst.GetName().split('zone')[-1].strip()) if 'MTM zone' in dst.GetName() else dst.GetName(), 'lon0': lon0, 'k0': k0 or 0.9999, 'x0': x0 or 304800},
        'coins_lonlat': coins, 'echelle': 0.1, 'nodata': -32768, 'texture': 'ombrage.jpg', 'stats': stats,
        'source': a.source or ('MNT : %s ; roc : %s' % (os.path.basename(a.mnt), os.path.basename(a.roc or a.epaisseur or '—')))}
json.dump(meta, open(os.path.join(a.sortie, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('Grilles %d x %d à %g m écrites dans %s' % (nx, ny, P, a.sortie)); print(json.dumps(stats, indent=1))
