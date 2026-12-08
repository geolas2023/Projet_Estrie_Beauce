# Tuiles MNT 5 m pour la page 3D (niveau de détail rapproché) : 513 x 513 sommets par tuile (mêmes tuiles que le 10 m), Int16 dm compressé gzip
import os, json, time, gzip, zipfile, traceback
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
D = r"E:\01_CMM\00_NUMERISATION\atlas_3d"
G = r"E:\01_CMM\PACES_FINAL_26_10_2026\ISOPAQUE\Remise_1er_jet_raster_int_roc_sed\1erjet_int_roc_sed.gdb"
OUT = os.path.join(D, "t5"); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(D, "tuiles_3d_5m.json"); E = {"debut": time.strftime("%H:%M:%S")}
def log(): json.dump(E, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
try:
    idx = json.load(open(os.path.join(D, "t10", "index.json")))
    X0, Y1, p10, T = idx["x0"], idx["y1"], idx["pixel"], idx["taille"]
    mnt = 'OpenFileGDB:"%s":MNT' % G
    p5 = 5.0; N = 2 * T + 1
    E["total"] = len(idx["tuiles"]); E["faites"] = 0; liste = []; log()
    for t in idx["tuiles"]:
        ti, tj = t["ti"], t["tj"]
        # sommets 5 m : centres de cellules 5 m, k = 0..512, x = X0 + ti*T*p10 + (k + 0.5) * 5
        xa = X0 + ti * T * p10; yb = Y1 - tj * T * p10
        b = (xa, yb - N * p5, xa + N * p5, yb)
        tmp = os.path.join(OUT, "_m.tif")
        w = gdal.Warp(tmp, mnt, outputBounds=b, xRes=p5, yRes=p5, resampleAlg="average", dstNodata=-9999, outputType=gdal.GDT_Float32); w = None
        ds = gdal.Open(tmp); a = ds.GetRasterBand(1).ReadAsArray().astype("float32"); ds = None
        a[a <= -9998] = np.nan
        E["faites"] += 1
        if not np.isfinite(a).any(): continue
        q = np.where(np.isfinite(a), np.round(a * 10), -32768).astype("<i2")
        with gzip.open(os.path.join(OUT, t["n"] + ".i16.gz"), "wb", compresslevel=9) as f: f.write(q.tobytes())
        liste.append(t["n"])
        if E["faites"] % 10 == 0: log()
    for f in os.listdir(OUT):
        if f.startswith("_m"): os.remove(os.path.join(OUT, f))
    json.dump({"pixel": p5, "n": N, "x0": X0, "y1": Y1, "taille10": T, "pixel10": p10, "echelle": 0.1, "nodata": -32768, "tuiles": liste},
              open(os.path.join(OUT, "index5.json"), "w"), indent=0)
    z = os.path.join(D, "t5.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        for f in os.listdir(OUT): zf.write(os.path.join(OUT, f), f)
    E["n"] = len(liste); E["zip_mo"] = round(os.path.getsize(z) / 1e6, 1); E["fin"] = time.strftime("%H:%M:%S"); log()
    print("tuiles 5 m :", len(liste))
except Exception:
    E["erreur"] = traceback.format_exc(); log(); print(E["erreur"])
