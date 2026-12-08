# Sous-tuiles MNT 2 m pour la page 3D (zoom extrême) : chaque tuile 10 m (2,56 km) est divisée en 4 x 4 sous-tuiles de 640 m
# 321 x 321 sommets (1 sommet de recouvrement), Int16 dm compressé gzip ; résultat zippé.
import os, json, time, gzip, zipfile, traceback
import numpy as np
from osgeo import gdal
gdal.UseExceptions()
D = r"E:\01_CMM\00_NUMERISATION\atlas_3d"
G = r"E:\01_CMM\PACES_FINAL_26_10_2026\ISOPAQUE\Remise_1er_jet_raster_int_roc_sed\1erjet_int_roc_sed.gdb"
OUT = os.path.join(D, "t2"); os.makedirs(OUT, exist_ok=True)
LOG = os.path.join(D, "tuiles_3d_2m.json"); E = {"debut": time.strftime("%H:%M:%S")}
def log(): json.dump(E, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
try:
    idx = json.load(open(os.path.join(D, "t10", "index.json")))
    X0, Y1, p10, T = idx["x0"], idx["y1"], idx["pixel"], idx["taille"]
    mnt = gdal.Open('OpenFileGDB:"%s":MNT' % G)
    P = 2.0; S = 4; L = T * p10 / S; N = int(L / P) + 1          # 640 m, 321 sommets
    E["total"] = len(idx["tuiles"]) * S * S; E["faites"] = 0; liste = []; log()
    for t in idx["tuiles"]:
        for b in range(S):
            for a in range(S):
                xs0 = X0 + t["ti"] * T * p10 + a * L; ys1 = Y1 - t["tj"] * T * p10 - b * L
                bd = (xs0, ys1 - N * P, xs0 + N * P, ys1)
                w = gdal.Warp("", mnt, format="MEM", outputBounds=bd, xRes=P, yRes=P, resampleAlg="average", dstNodata=-9999, outputType=gdal.GDT_Float32)
                arr = w.GetRasterBand(1).ReadAsArray().astype("float32"); w = None
                arr[arr <= -9998] = np.nan
                E["faites"] += 1
                if not np.isfinite(arr).any(): continue
                q = np.where(np.isfinite(arr), np.round(arr * 10), -32768).astype("<i2")
                nom = "%s_%d%d" % (t["n"], b, a)
                with gzip.open(os.path.join(OUT, nom + ".i16.gz"), "wb", compresslevel=9) as f: f.write(q.tobytes())
                liste.append(nom)
                if E["faites"] % 50 == 0: log()
    json.dump({"pixel": P, "n": N, "sous": S, "longueur": L, "x0": X0, "y1": Y1, "taille10": T, "pixel10": p10, "echelle": 0.1, "nodata": -32768, "tuiles": liste},
              open(os.path.join(OUT, "index2.json"), "w"), indent=0)
    z = os.path.join(D, "t2.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as zf:
        for f in os.listdir(OUT): zf.write(os.path.join(OUT, f), f)
    E["n"] = len(liste); E["zip_mo"] = round(os.path.getsize(z) / 1e6, 1); E["fin"] = time.strftime("%H:%M:%S"); log()
    print("sous-tuiles 2 m :", len(liste))
except Exception:
    E["erreur"] = traceback.format_exc(); log(); print(E["erreur"])
