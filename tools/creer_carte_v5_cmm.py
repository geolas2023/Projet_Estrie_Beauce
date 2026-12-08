# Carte quaternaire v5 : la v4 découpée sur le territoire de la CMM.
# Console Python de QGIS :
# exec(open(r"E:\01_CMM\00_NUMERISATION\creer_carte_v5_cmm.py", encoding="utf-8").read())
import os, json, re, time, traceback
import processing
from qgis.core import (QgsProject, QgsVectorLayer, QgsVectorFileWriter, QgsCoordinateReferenceSystem,
                       QgsCoordinateTransformContext, QgsFillSymbol, QgsLineSymbol, QgsCategorizedSymbolRenderer,
                       QgsRendererCategory, QgsSingleSymbolRenderer, edit)

D = r"E:\01_CMM\00_NUMERISATION"
V4 = os.path.join(D, "Carte_Quaternaire_v4_CGC.gpkg")
V5 = os.path.join(D, "Carte_Quaternaire_v5_CGC_CMM.gpkg")
GDB_Q = r"E:\01_CMM\PACES_FINAL_26_10_2026\GDB\QUAT-CMM_KTC_JUL2025.gdb"
LOG = os.path.join(D, "carte_v5_cmm.json")
CRS = QgsCoordinateReferenceSystem("EPSG:2950")
ETAT = {"debut": time.strftime("%H:%M:%S"), "etapes": []}

def log(m):
    ETAT["etapes"].append(m); print(m)
    json.dump(ETAT, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def ecrire(lyr, nom, premier):
    o = QgsVectorFileWriter.SaveVectorOptions()
    o.driverName = "GPKG"; o.layerName = nom; o.fileEncoding = "UTF-8"
    o.actionOnExistingFile = (QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile if premier
                              else QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer)
    r = QgsVectorFileWriter.writeAsVectorFormatV3(lyr, V5, QgsCoordinateTransformContext(), o)
    if r[0] != 0: raise RuntimeError("écriture %s : %s" % (nom, r))

try:
    if os.path.exists(V5): os.remove(V5)
    # 1. Limite de la CMM = fusion des municipalités
    mun = QgsVectorLayer(GDB_Q + "|layername=CMM_Municipalites", "mun", "ogr")
    if not mun.isValid(): raise RuntimeError("CMM_Municipalites introuvable dans " + GDB_Q)
    log("municipalités : %d" % mun.featureCount())
    r = processing.run("native:reprojectlayer", {"INPUT": mun, "TARGET_CRS": CRS, "OUTPUT": "memory:"})["OUTPUT"]
    r = processing.run("native:fixgeometries", {"INPUT": r, "OUTPUT": "memory:"})["OUTPUT"]
    lim = processing.run("native:dissolve", {"INPUT": r, "FIELD": [], "OUTPUT": "memory:limite_cmm"})["OUTPUT"]
    aire_lim = sum(f.geometry().area() for f in lim.getFeatures()) / 1e4
    log("limite CMM : %.0f ha" % aire_lim)
    ecrire(lim, "limite_cmm", True)

    # 2. Découpage de chaque couche de la v4
    stats = {}
    for nom in ("carte_quaternaire", "contours_CGC", "contours_unites", "conflits_coutures"):
        src = QgsVectorLayer(V4 + "|layername=" + nom, nom, "ogr")
        if not src.isValid(): log("absente : " + nom); continue
        n0 = src.featureCount()
        if nom == "carte_quaternaire":
            src = processing.run("native:fixgeometries", {"INPUT": src, "OUTPUT": "memory:"})["OUTPUT"]
        c = processing.run("native:clip", {"INPUT": src, "OVERLAY": lim, "OUTPUT": "memory:" + nom})["OUTPUT"]
        if nom == "carte_quaternaire":
            # garder les polygones (le découpage peut créer des débris linéaires) et recalculer la superficie
            c = processing.run("native:multiparttosingleparts", {"INPUT": c, "OUTPUT": "memory:"})["OUTPUT"]
            c = processing.run("native:extractbyexpression", {"INPUT": c,
                 "EXPRESSION": "geometry_type($geometry) = 'Polygon' AND $area > 1", "OUTPUT": "memory:"})["OUTPUT"]
            c = processing.run("native:promotetomulti", {"INPUT": c, "OUTPUT": "memory:"})["OUTPUT"]
            c = processing.run("native:collect", {"INPUT": c, "FIELD": ["fid"], "OUTPUT": "memory:carte_quaternaire"})["OUTPUT"]
            i = c.fields().indexOf("AIRE_HA")
            with edit(c):
                for f in c.getFeatures():
                    c.changeAttributeValue(f.id(), i, round(f.geometry().area() / 1e4, 4))
            stats["aire_ha"] = round(sum(f["AIRE_HA"] or 0 for f in c.getFeatures()), 1)
        ecrire(c, nom, False)
        stats[nom] = [n0, c.featureCount()]
        log("%s : %d -> %d" % (nom, n0, c.featureCount()))
    ETAT["stats"] = stats

    # 3. Ajout au projet, aux couleurs CGC (comme la v4)
    exec(open(os.path.join(D, "charger_carte_v4_cgc.py"), encoding="utf-8").read().split("p = QgsProject.instance()")[0])
    p = QgsProject.instance(); root = p.layerTreeRoot()
    grp = root.insertGroup(0, "Carte quaternaire v5 - CMM")
    poly = QgsVectorLayer(V5 + "|layername=carte_quaternaire", "Carte quaternaire v5 CMM (CODE_CGC)", "ogr")
    cont = QgsVectorLayer(V5 + "|layername=contours_CGC", "Contours des unités CGC (v5)", "ogr")
    limv = QgsVectorLayer(V5 + "|layername=limite_cmm", "Limite de la CMM", "ogr")
    vals = sorted(set(f["CODE_CGC"] for f in poly.getFeatures() if f["CODE_CGC"]))
    cats = [QgsRendererCategory(v, QgsFillSymbol.createSimple({"color": RGB.get(base(v), "200,200,200") + ",255",
                                                               "outline_style": "no"}), v) for v in vals]
    poly.setRenderer(QgsCategorizedSymbolRenderer("CODE_CGC", cats))
    cont.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "35,35,35,255", "width": "0.2"})))
    limv.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "0,0,0,255",
                                                                          "outline_width": "0.6"})))
    for l in (limv, cont, poly):
        p.addMapLayer(l, False); grp.addLayer(l)
    for g in root.findGroups():
        if g.name().startswith("Carte quaternaire v4"): g.setItemVisibilityChecked(False)
    ETAT["codes"] = len(vals); ETAT["fin"] = time.strftime("%H:%M:%S")
    log("Carte v5 CMM créée : %d polygones, %d codes CGC -> %s" % (poly.featureCount(), len(vals), V5))
except Exception as e:
    ETAT["erreur"] = traceback.format_exc(); log("ERREUR : %s" % e)
