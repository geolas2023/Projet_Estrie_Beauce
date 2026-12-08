# Inventaire des données pour le modèle 3D (isopaque + MNT)
import os, json, traceback
from osgeo import gdal, ogr
OUT = r"E:\01_CMM\00_NUMERISATION\atlas_3d"
os.makedirs(OUT, exist_ok=True)
SRC = {
    "isopaque": r"E:\01_CMM\PACES_FINAL_26_10_2026\ISOPAQUE\Remise_1er_jet_raster_int_roc_sed\1erjet_int_roc_sed.gdb",
    "numerisation": r"E:\01_CMM\PACES_FINAL_26_10_2026\GDB\NUMERISATION.gdb",
}
R = {}
for k, g in SRC.items():
    e = {"chemin": g, "rasters": [], "vecteurs": []}
    try:
        ds = gdal.OpenEx(g, gdal.OF_RASTER)
        subs = ds.GetSubDatasets() if ds else []
        if ds and not subs: subs = [(g, os.path.basename(g))]
        for uri, desc in subs:
            r = gdal.Open(uri)
            if r is None: continue
            b = r.GetRasterBand(1); gt = r.GetGeoTransform()
            try: st = b.ComputeStatistics(True)
            except Exception: st = None
            srs = r.GetSpatialRef()
            e["rasters"].append({"uri": uri, "nom": uri.split(":")[-1], "taille": [r.RasterXSize, r.RasterYSize], "pixel": [gt[1], gt[5]],
                                 "origine": [gt[0], gt[3]], "type": gdal.GetDataTypeName(b.DataType), "nodata": b.GetNoDataValue(),
                                 "stats_approx": st, "srs": srs.GetName() if srs else None,
                                 "epsg": srs.GetAuthorityCode(None) if srs else None, "bandes": r.RasterCount})
        ds = None
    except Exception: e["erreur_r"] = traceback.format_exc()
    try:
        dv = ogr.Open(g)
        if dv:
            for i in range(dv.GetLayerCount()):
                l = dv.GetLayer(i)
                e["vecteurs"].append({"nom": l.GetName(), "n": l.GetFeatureCount(), "geom": ogr.GeometryTypeToName(l.GetGeomType()),
                                      "champs": [l.GetLayerDefn().GetFieldDefn(j).GetName() for j in range(l.GetLayerDefn().GetFieldCount())]})
    except Exception: e["erreur_v"] = traceback.format_exc()
    R[k] = e
# dossier ISOPAQUE (fichiers)
base = r"E:\01_CMM\PACES_FINAL_26_10_2026\ISOPAQUE"
R["fichiers_isopaque"] = []
for root, dirs, files in os.walk(base):
    dirs[:] = [d for d in dirs if not d.lower().endswith(".gdb")]
    for f in files: R["fichiers_isopaque"].append(os.path.relpath(os.path.join(root, f), base))
    if len(R["fichiers_isopaque"]) > 400: break
json.dump(R, open(os.path.join(OUT, "inventaire.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
print("inventaire écrit")
