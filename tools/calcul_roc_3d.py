# Surface du roc = MNT - épaisseur des sédiments (isopaque 1er jet)
# Produit : GeoTIFF 10 m et 20 m (pour Leapfrog) + grilles web 40 m (Int16, décimètres) + texture d'ombrage
import os, json, time, traceback
import numpy as np
from osgeo import gdal, osr
gdal.UseExceptions()
G = r"E:\01_CMM\PACES_FINAL_26_10_2026\ISOPAQUE\Remise_1er_jet_raster_int_roc_sed\1erjet_int_roc_sed.gdb"
OUT = r"E:\01_CMM\00_NUMERISATION\atlas_3d"; os.makedirs(OUT, exist_ok=True)
WEB = os.path.join(OUT, "web"); os.makedirs(WEB, exist_ok=True)
LOG = os.path.join(OUT, "calcul_roc.json"); E = {"debut": time.strftime("%H:%M:%S"), "etapes": []}
def log(m): E["etapes"].append(m); json.dump(E, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(m)
U = lambda n: 'OpenFileGDB:"%s":%s' % (G, n)
CO = ["COMPRESS=DEFLATE", "TILED=YES", "PREDICTOR=3"]
ND = -9999.0
try:
    iso = gdal.Open(U("profondeur_int_roc_sed_10m_MTM8")); bi = iso.GetRasterBand(1)
    gt = iso.GetGeoTransform(); nx, ny = iso.RasterXSize, iso.RasterYSize
    b = (gt[0], gt[3] + gt[5] * ny, gt[0] + gt[1] * nx, gt[3])
    E["grille"] = {"nx": nx, "ny": ny, "pixel": gt[1], "bornes": b}; log("isopaque %dx%d" % (nx, ny))
    ep = bi.ReadAsArray().astype("float32"); ndi = bi.GetNoDataValue()
    ep[(ep == ndi) | (ep > 1e30) | (ep < 0)] = np.nan
    # MNT 1 m -> 10 m (moyenne) sur la grille de l'isopaque
    m10 = os.path.join(OUT, "mnt_10m.tif")
    if not os.path.exists(m10):
      dw = gdal.Warp(m10, U("MNT"), outputBounds=b, xRes=10, yRes=10, resampleAlg="average", dstNodata=ND,
              outputType=gdal.GDT_Float32, creationOptions=CO, multithread=True, warpMemoryLimit=2048); dw = None
    log("MNT 10 m")
    dm = gdal.Open(m10); mnt = dm.GetRasterBand(1).ReadAsArray(); dm = None
    mnt = mnt.astype("float32"); mnt[mnt <= ND + 1] = np.nan
    roc = mnt - ep
    srs = iso.GetSpatialRef()
    def ecrire(nom, a, g=gt, ref=None):
        d = gdal.GetDriverByName("GTiff").Create(os.path.join(OUT, nom), a.shape[1], a.shape[0], 1, gdal.GDT_Float32, CO)
        d.SetGeoTransform(g); d.SetSpatialRef(srs); bb = d.GetRasterBand(1); bb.SetNoDataValue(ND)
        bb.WriteArray(np.where(np.isfinite(a), a, ND).astype("float32")); d = None
    ecrire("epaisseur_10m.tif", ep); ecrire("roc_10m.tif", roc)
    v = np.isfinite(roc)
    E["stats"] = {"cellules_roc": int(v.sum()), "roc_min": float(np.nanmin(roc)), "roc_max": float(np.nanmax(roc)),
                  "ep_min": float(np.nanmin(ep)), "ep_max": float(np.nanmax(ep)), "ep_moy": float(np.nanmean(ep)),
                  "mnt_min": float(np.nanmin(mnt)), "mnt_max": float(np.nanmax(mnt))}
    log("roc 10 m : %s" % E["stats"])
    # agrégation par blocs (moyenne en ignorant les vides)
    def bloc(a, k):
        h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k
        s = a[:h, :w].reshape(h // k, k, w // k, k)
        with np.errstate(all="ignore"):
            n = np.isfinite(s).sum(axis=(1, 3)); m = np.nansum(s, axis=(1, 3)) / np.maximum(n, 1)
        m[n < (k * k) / 2] = np.nan
        return m
    for k, nom in ((2, "20m"),):
        g2 = (gt[0], gt[1] * k, 0, gt[3], 0, gt[5] * k)
        ecrire("mnt_%s.tif" % nom, bloc(mnt, k), g2); ecrire("roc_%s.tif" % nom, bloc(roc, k), g2); ecrire("epaisseur_%s.tif" % nom, bloc(ep, k), g2)
    log("grilles 20 m (Leapfrog)")
    # Web : 40 m, Int16 en décimètres, nodata -32768
    K = 4
    w = {}
    for nom, a in (("mnt", mnt), ("roc", roc)):
        bm = bloc(a, K); q = np.where(np.isfinite(bm), np.round(bm * 10), -32768).astype("<i2")
        q.tofile(os.path.join(WEB, nom + "_40m.i16")); w[nom] = list(bm.shape)
    hh, ww = w["mnt"]
    # coins en lon/lat
    dst = osr.SpatialReference(); dst.ImportFromEPSG(4326); dst.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    s2 = osr.SpatialReference(); s2.ImportFromEPSG(2950); s2.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tr = osr.CoordinateTransformation(s2, dst)
    x0, y1 = gt[0], gt[3]; x1, y0 = gt[0] + gt[1] * K * ww, gt[3] + gt[5] * K * hh
    coins = {n: tr.TransformPoint(x, y)[:2] for n, (x, y) in {"no": (x0, y1), "ne": (x1, y1), "so": (x0, y0), "se": (x1, y0)}.items()}
    # Texture d'ombrage (HILL 2 m -> 10 m) recadrée sur la grille web
    tex = os.path.join(WEB, "ombrage.jpg")
    dh = gdal.Warp(os.path.join(OUT, "_ombrage.tif"), U("HILL"), outputBounds=(x0, y0, x1, y1), width=ww * 4, height=hh * 4,
              resampleAlg="average", outputType=gdal.GDT_Byte, dstNodata=0, multithread=True); dh = None
    dt = gdal.Translate(tex, os.path.join(OUT, "_ombrage.tif"), format="JPEG", creationOptions=["QUALITY=85"]); dt = None
    json.dump({"nx": ww, "ny": hh, "pixel": gt[1] * K, "mtm8": [x0, y0, x1, y1], "epsg": 2950, "coins_lonlat": coins,
               "echelle": 0.1, "nodata": -32768, "texture": "ombrage.jpg", "stats": E["stats"],
               "source": "profondeur_int_roc_sed_10m_MTM8 (1erjet_int_roc_sed.gdb) ; MNT LiDAR 1 m"},
              open(os.path.join(WEB, "meta.json"), "w", encoding="utf-8"), indent=1)
    E["fin"] = time.strftime("%H:%M:%S"); log("web %dx%d prêt" % (ww, hh))
except Exception:
    E["erreur"] = traceback.format_exc(); log("ERREUR")
