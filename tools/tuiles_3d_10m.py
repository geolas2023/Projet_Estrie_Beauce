# Tuiles haute résolution pour la page 3D : MNT et toit du roc à 10 m (Int16, dm) + relief ombré 2,5 m (JPEG)
# Tuiles de 256 cellules (2,56 km) avec 1 cellule de recouvrement (257 x 257 sommets). Résultat zippé.
import os, json, time, zipfile, traceback
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
D = r"E:\01_CMM\00_NUMERISATION\atlas_3d"
G = r"E:\01_CMM\PACES_FINAL_26_10_2026\ISOPAQUE\Remise_1er_jet_raster_int_roc_sed\1erjet_int_roc_sed.gdb"
OUT = os.path.join(D, "t10"); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(D, "tuiles_3d.json"); E = {"debut": time.strftime("%H:%M:%S")}
def log(): json.dump(E, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
T = 256; PX = 1024
try:
    dm = gdal.Open(os.path.join(D, "mnt_10m.tif")); gt = dm.GetGeoTransform(); mnt = dm.GetRasterBand(1).ReadAsArray().astype("float32"); dm = None
    dr = gdal.Open(os.path.join(D, "roc_10m.tif")); roc = dr.GetRasterBand(1).ReadAsArray().astype("float32"); dr = None
    mnt[mnt <= -9998] = np.nan; roc[roc <= -9998] = np.nan
    ny, nx = mnt.shape; p = gt[1]; X0, Y1 = gt[0], gt[3]
    hill = 'OpenFileGDB:"%s":HILL' % G
    nti, ntj = (nx - 2) // T + 1, (ny - 2) // T + 1
    liste = []
    E["total"] = nti * ntj; E["faites"] = 0; log()
    for tj in range(ntj):
        for ti in range(nti):
            i0, j0 = ti * T, tj * T
            i1, j1 = min(i0 + T, nx - 1), min(j0 + T, ny - 1)
            a = np.full((T + 1, T + 1), np.nan, "float32"); b = a.copy()
            a[: j1 - j0 + 1, : i1 - i0 + 1] = mnt[j0:j1 + 1, i0:i1 + 1]
            b[: j1 - j0 + 1, : i1 - i0 + 1] = roc[j0:j1 + 1, i0:i1 + 1]
            E["faites"] += 1
            if not np.isfinite(a).any(): continue
            q = np.concatenate([np.where(np.isfinite(a), np.round(a * 10), -32768), np.where(np.isfinite(b), np.round(b * 10), -32768)]).astype("<i2")
            nom = "%02d_%02d" % (tj, ti)
            q.tofile(os.path.join(OUT, nom + ".i16"))
            # emprise des sommets : du centre de la cellule i0 au centre de la cellule i0+256
            xa, xb = X0 + (i0 + 0.5) * p, X0 + (i0 + T + 0.5) * p
            yb, ya = Y1 - (j0 + 0.5) * p, Y1 - (j0 + T + 0.5) * p
            tmp = os.path.join(OUT, "_h.tif")
            w = gdal.Warp(tmp, hill, outputBounds=(xa, ya, xb, yb), width=PX, height=PX, resampleAlg="average", outputType=gdal.GDT_Byte, dstNodata=0); w = None
            t = gdal.Translate(os.path.join(OUT, nom + ".jpg"), tmp, format="JPEG", creationOptions=["QUALITY=82"]); t = None
            liste.append({"n": nom, "ti": ti, "tj": tj, "roc": bool(np.isfinite(b).any())})
            if E["faites"] % 10 == 0: log()
    for f in os.listdir(OUT):
        if f.startswith("_h") or f.endswith(".xml"): os.remove(os.path.join(OUT, f))
    json.dump({"taille": T, "pixel": p, "x0": X0, "y1": Y1, "nx": nx, "ny": ny, "px_ombrage": PX, "echelle": 0.1, "nodata": -32768, "tuiles": liste},
              open(os.path.join(OUT, "index.json"), "w"), indent=0)
    z = os.path.join(D, "t10.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        for f in os.listdir(OUT): zf.write(os.path.join(OUT, f), f)
    E["n"] = len(liste); E["zip_mo"] = round(os.path.getsize(z) / 1e6, 1); E["fin"] = time.strftime("%H:%M:%S"); log()
    print("tuiles 3D :", len(liste))
except Exception:
    E["erreur"] = traceback.format_exc(); log(); print(E["erreur"])
