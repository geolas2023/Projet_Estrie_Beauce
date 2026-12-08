# Exporte en GeoTIFF rectifié les rasters dont le géoréférencement est stocké par ArcGIS (transformation non lue par GDAL).
# Fenêtre Python d'ArcGIS Pro :
# exec(open(r"E:\01_CMM\00_NUMERISATION\atlas_couches\rectifier_arcgis.py", encoding="utf-8").read())
import arcpy, os, json, time, traceback
G = r"E:\01_CMM\PACES_FINAL_26_10_2026\GDB"
OUT = r"E:\01_CMM\00_NUMERISATION\atlas_couches\rectifies"
os.makedirs(OUT, exist_ok=True)
LISTE = {
    "MOSAIC_GEOREFERENCEMENT.gdb": ["Island_of_Montreal_1761_Murray_jpg", "RiverFront_Montreal_Downton_1843",
        "Mosaique_1930___Rivage_Boucherville_a_Longueuil___tiers_de_la_resolution_des_originaux_jpg",
        "Mosaique_A3293_1931___Rivage_Boucherville_sans_indications___tiers_de_la_resolution_des_originaux_jpg"],
    "GEOREF_LONGUEUIL.gdb": ["FA1490_061_1928_0_1_tif", "A2251_029_1930_0_tif", "A2252_058_1930_0_tif", "A2252_057_1930_0_tif",
        "A12584_080_1950_0_tif", "Ile_SainteHelene_Montreal_1947_A_jpg", "Ile_SainteHelene_Montreal_1947_B_jpg",
        "A12584_083_1950_0_CROP_tif", "A12584_082_1950_0_CROP_tif", "A12584_081_1950_0_CROP_tif", "FA1490_049_1928_0_tif",
        "T1928_Longueuil_du_Pont_JC_a_Roland_Therrien_tif", "T06M_CA601S53SS1P0302_jpg", "T06M_CA601S53SS1P0302B_jpg", "T03Q_E21S555SS3SSS1P113_jpg",
        "Admiralty_Chart_No_1127_Montreal_Harbour__Published_1860_jpg", "HZC_HBW_EFK_I_jpg", "HZC_HBW_EFM_E_jpg"],
}
journal = {"debut": time.strftime("%H:%M:%S"), "ok": [], "erreurs": []}
arcpy.env.overwriteOutput = True
for gdb, noms in LISTE.items():
    for n in noms:
        src = os.path.join(G, gdb, n); dst = os.path.join(OUT, n + ".tif")
        try:
            if os.path.exists(dst): journal["ok"].append(n); continue
            arcpy.management.CopyRaster(src, dst, format="TIFF", nodata_value="", transform="Transform")
            d = arcpy.Describe(dst)
            journal["ok"].append({"nom": n, "srs": d.spatialReference.name, "etendue": [d.extent.XMin, d.extent.YMin, d.extent.XMax, d.extent.YMax]})
        except Exception as e:
            journal["erreurs"].append({"nom": n, "erreur": str(e)[:500]})
        json.dump(journal, open(os.path.join(OUT, "journal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(n, "ok" if n in str(journal["ok"]) else "ERREUR")
journal["fin"] = time.strftime("%H:%M:%S")
json.dump(journal, open(os.path.join(OUT, "journal.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Terminé :", len(journal["ok"]), "rasters rectifiés,", len(journal["erreurs"]), "erreurs")
