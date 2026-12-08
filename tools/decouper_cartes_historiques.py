# Écrivain PMTiles v3 minimal (pur Python) — tuiles raster
import gzip, json, struct, hashlib, os

def zxy_to_tileid(z, x, y):
    acc = ((1 << (2 * z)) - 1) // 3
    n = 1 << z
    d = 0
    s = n >> 1
    while s > 0:
        rx = 1 if (x & s) else 0
        ry = 1 if (y & s) else 0
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x = n - 1 - x
                y = n - 1 - y
            x, y = y, x
        s >>= 1
    return acc + d

def _varint(v, out):
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80); v >>= 7
    out.append(v)

def serialize_dir(entries):
    out = bytearray(); _varint(len(entries), out)
    last = 0
    for e in entries: _varint(e[0] - last, out); last = e[0]
    for e in entries: _varint(e[3], out)
    for e in entries: _varint(e[2], out)
    for i, e in enumerate(entries):
        if i > 0 and e[1] == entries[i-1][1] + entries[i-1][2]: _varint(0, out)
        else: _varint(e[1] + 1, out)
    return gzip.compress(bytes(out), mtime=0)

class PMTilesWriter:
    """Ajouter les tuiles dans n'importe quel ordre ; finalize() trie, déduplique et écrit."""
    TILE_TYPES = {'png': 2, 'jpg': 3, 'webp': 4}
    def __init__(self, path, tile_type='webp'):
        self.path = path; self.tile_type = self.TILE_TYPES[tile_type]
        self.tmp_path = path + '.tmp'; self.tmp = open(self.tmp_path, 'wb')
        self.recs = []; self.off = 0; self.zs = set()
    def add(self, z, x, y, data):
        self.tmp.write(data)
        self.recs.append((zxy_to_tileid(z, x, y), self.off, len(data), hashlib.md5(data).digest()))
        self.off += len(data); self.zs.add(z)
    def finalize(self, bounds, metadata):
        self.tmp.close()
        if not self.recs:
            os.remove(self.tmp_path); return 0
        self.recs.sort()
        data_path = self.path + '.data'
        entries = []; seen = {}; doff = 0
        with open(self.tmp_path, 'rb') as src, open(data_path, 'wb') as dst:
            for tid, toff, ln, h in self.recs:
                if h in seen:
                    off = seen[h]
                else:
                    src.seek(toff); dst.write(src.read(ln)); off = doff; seen[h] = off; doff += ln
                if entries and entries[-1][1] == off and entries[-1][0] + entries[-1][3] == tid:
                    e = entries[-1]; entries[-1] = (e[0], e[1], e[2], e[3] + 1)
                else:
                    entries.append((tid, off, ln, 1))
        os.remove(self.tmp_path)
        # répertoires : racine seule si elle tient, sinon feuilles
        root = serialize_dir(entries); leaves = b''
        if 127 + len(root) > 16384:
            leaf_size = 4096
            while True:
                leaf_entries = []; parts = []; loff = 0
                for i in range(0, len(entries), leaf_size):
                    chunk = entries[i:i + leaf_size]; b = serialize_dir(chunk)
                    parts.append(b); leaf_entries.append((chunk[0][0], loff, len(b), 0)); loff += len(b)
                root = serialize_dir(leaf_entries)
                if 127 + len(root) <= 16384: break
                leaf_size *= 2
            leaves = b''.join(parts)
        meta = gzip.compress(json.dumps(metadata).encode('utf-8'), mtime=0)
        root_off = 127; meta_off = root_off + len(root); leaf_off = meta_off + len(meta)
        data_off = leaf_off + len(leaves); data_len = doff
        minz, maxz = min(self.zs), max(self.zs)
        w, s, e, n = bounds
        e7 = lambda v: int(round(v * 1e7))
        hdr = b'PMTiles' + bytes([3]) + struct.pack('<QQQQQQQQ', root_off, len(root), meta_off, len(meta), leaf_off, len(leaves), data_off, data_len)
        hdr += struct.pack('<QQQ', sum(x[3] for x in entries), len(entries), len(seen))
        hdr += bytes([1, 2, 1, self.tile_type, minz, maxz])
        hdr += struct.pack('<iiii', e7(w), e7(s), e7(e), e7(n))
        hdr += bytes([min(maxz, max(minz, (minz + maxz) // 2))]) + struct.pack('<ii', e7((w + e) / 2), e7((s + n) / 2))
        assert len(hdr) == 127, len(hdr)
        with open(self.path, 'wb') as f:
            f.write(hdr); f.write(root); f.write(meta); f.write(leaves)
            with open(data_path, 'rb') as d:
                while True:
                    b = d.read(1 << 22)
                    if not b: break
                    f.write(b)
        os.remove(data_path)
        return os.path.getsize(self.path)

# ======================================================================
#  Découpage des cartes historiques en PMTiles — à lancer dans la console Python de QGIS :
#  exec(open(r"E:\01_CMM\00_NUMERISATION\atlas_historique\decouper_cartes_historiques.py", encoding="utf-8").read())
# ======================================================================
import re, math, time, traceback
from osgeo import gdal
from qgis.core import (QgsApplication, QgsTask, QgsRasterLayer, QgsPointXY, QgsRasterRange, QgsMapSettings, QgsMapRendererCustomPainterJob,
                       QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsProject, QgsRectangle)
from qgis.PyQt.QtCore import QSize, QBuffer, QByteArray, QIODevice, Qt
from qgis.PyQt.QtGui import QImage, QPainter, QColor, QImageWriter

GDB = r"E:\01_CMM\PACES_FINAL_26_10_2026\GDB\MOSAIC_GEOREFERENCEMENT.gdb"
OUT = r"E:\01_CMM\00_NUMERISATION\atlas_historique"
ZMIN = 10
ZMAX_CAP = 18
QUALITE = 72
# Exclus : doublons (_1), essais, images d'origine inconnue (Facebook), raster thématique non historique,
# et la 2e version de A12582_002 (on garde la Thin plate spline).
EXCLURE = {
    "T1954_Technoparc_PET_GeoRef_Correct_tif_1", "T1869_Sitwell_Jervois_georeferencee_tif_1",
    "Island_of_Montreal_1761_Murray_jpg_1", "ccccccc",
    "T492491619_1080097597480627_1675612926889803058_n_jpg", "T594990987_1362152012355092_8714158369662958080_n_jpg",
    "T492491619_1080097597480627_1675612926889803058_n_jpg_1", "T594990987_1362152012355092_8714158369662958080_n_jpg_1",
    "profondeur_int_roc_sed_10m_MTM8", "A12582_002_1950_0_CROP_Polynominal2_Lanczos_tif",
}
os.makedirs(os.path.join(OUT, "tuiles"), exist_ok=True)
VERSION = "5"  # change -> on repart de zéro
_marq = os.path.join(OUT, "tuiles", "version.txt")
if not os.path.exists(_marq) or open(_marq).read().strip() != VERSION:
    for _f in os.listdir(os.path.join(OUT, "tuiles")):
        try: os.remove(os.path.join(OUT, "tuiles", _f))
        except Exception: pass
    open(_marq, "w").write(VERSION)

def fond_transparent(lyr):
    """Rend transparentes les couleurs unies qui dominent le pourtour (ex. noir et blanc des mosaïques)."""
    prov = lyr.dataProvider(); e = lyr.extent()
    pts = []
    N = 60
    for k in range(N):
        f = (k + 0.5) / N
        for ins in (0.003, 0.02, 0.05):
            dx = e.width() * ins; dy = e.height() * ins
            x = e.xMinimum() + f * e.width(); y = e.yMinimum() + f * e.height()
            pts += [QgsPointXY(x, e.yMinimum() + dy), QgsPointXY(x, e.yMaximum() - dy),
                    QgsPointXY(e.xMinimum() + dx, y), QgsPointXY(e.xMaximum() - dx, y)]
    fait = []
    for b in range(1, lyr.bandCount() + 1):
        try:
            ci = prov.colorInterpretation(b)
            if "Alpha" in str(ci) or int(getattr(ci, "value", ci)) == 6:
                continue  # bande alpha : la transparence est déjà gérée par QGIS
        except Exception:
            pass
        vals = []
        for c in pts:
            v, ok = prov.sample(c, b)
            if ok and v == v: vals.append(v)
        if not vals: continue
        cand = sorted({v for v in vals if vals.count(v) >= 0.12 * len(vals)})
        if cand:
            prov.setUserNoDataValue(b, [QgsRasterRange(v, v) for v in cand]); fait.append((b, cand))
    return fait
PROGRES = os.path.join(OUT, "progression.json")
def _e(obj, scoped, name):
    return getattr(getattr(obj, scoped), name) if hasattr(obj, scoped) else getattr(obj, name)
FMT_ARGB = _e(QImage, "Format", "Format_ARGB32")
TRANSP = _e(Qt, "GlobalColor", "transparent")
WRITEONLY = _e(QIODevice, "OpenModeFlag", "WriteOnly")
try:
    from qgis.core import Qgis
    ANTIALIAS = Qgis.MapSettingsFlag.Antialiasing
except Exception:
    ANTIALIAS = QgsMapSettings.Antialiasing
FMT = "webp" if b"webp" in [bytes(f) for f in QImageWriter.supportedImageFormats()] else "png"
R = 6378137.0
ORIG = math.pi * R

def ecrire_progres(d):
    with open(PROGRES, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)

def identifiant(nom):
    s = re.sub(r"_(tif|jpg|tiff|png)$", "", nom, flags=re.I)
    return re.sub(r"[^A-Za-z0-9_-]+", "_", s).strip("_")

def annee(nom):
    m = re.search(r"(17|18|19|20)\d{2}", nom)
    return int(m.group(0)) if m else None

def titre(nom):
    s = re.sub(r"_(tif|jpg)$", "", nom, flags=re.I)
    s = re.sub(r"^T(?=\d{4})", "", s)
    s = re.sub(r"_(GeoRef|georeferencee)(_[Cc]orrect|_passable)?", "", s)
    s = re.sub(r"_(TPSpline|ThinPSpline|Thin_plate_spline|Thin|POLY2|CubicBS\w*|CBSpline\d+|CROP|moinsEau|tif)", "", s)
    return re.sub(r"_+", " ", s).replace("  ", " ").strip()

def tuile_bornes(z, x, y):
    t = 2 * ORIG / (1 << z)
    return (-ORIG + x * t, ORIG - (y + 1) * t, -ORIG + (x + 1) * t, ORIG - y * t)

def merc_vers_tuile(z, mx, my):
    t = 2 * ORIG / (1 << z)
    return int((mx + ORIG) // t), int((ORIG - my) // t)

def lister_rasters():
    ds = gdal.OpenEx(GDB, gdal.OF_RASTER)
    if ds is None:
        raise RuntimeError("GDAL n'arrive pas à lire les rasters de la GDB (GDAL %s). Il faut GDAL 3.7 ou plus." % gdal.__version__)
    subs = ds.GetSubDatasets()
    if not subs:  # un seul raster
        return [(os.path.basename(GDB), GDB)]
    out = []
    for uri, desc in subs:
        nom = uri.split(":")[-1]
        out.append((nom, uri))
    return out

def decouper(task):
    t0 = time.time()
    rasters = [(n, u) for n, u in lister_rasters() if n not in EXCLURE]
    etat = {"debut": time.strftime("%Y-%m-%d %H:%M:%S"), "format": FMT, "gdal": gdal.__version__,
            "total": len(rasters), "fait": 0, "en_cours": None, "cartes": [], "erreurs": []}
    ecrire_progres(etat)
    merc = QgsCoordinateReferenceSystem("EPSG:3857"); wgs = QgsCoordinateReferenceSystem("EPSG:4326")
    for i, (nom, uri) in enumerate(rasters):
        if task.isCanceled(): break
        ident = identifiant(nom)
        dest = os.path.join(OUT, "tuiles", ident + ".pmtiles")
        etat["en_cours"] = nom; ecrire_progres(etat)
        try:
            lyr = QgsRasterLayer(uri, nom, "gdal")
            if not lyr.isValid(): raise RuntimeError("couche invalide : " + uri)
            e0 = lyr.extent()
            if (not lyr.crs().isValid()) or (lyr.crs().isGeographic() and (abs(e0.xMaximum()) > 360 or abs(e0.yMaximum()) > 360)):
                lyr.setCrs(QgsCoordinateReferenceSystem("EPSG:2145"))  # SCR de la GDB (NAD83 SCRS / MTM 8)
            nodata = fond_transparent(lyr)
            ctx = QgsProject.instance().transformContext()
            ext_m = QgsCoordinateTransform(lyr.crs(), merc, ctx).transformBoundingBox(lyr.extent())
            ext_g = QgsCoordinateTransform(lyr.crs(), wgs, ctx).transformBoundingBox(lyr.extent())
            px = max(lyr.rasterUnitsPerPixelX(), lyr.rasterUnitsPerPixelY())
            if lyr.crs().isGeographic(): px *= 111320 * math.cos(math.radians(45.5))
            lat = ext_g.center().y()
            zmax = int(round(math.log2(2 * ORIG / 256 * math.cos(math.radians(lat)) / max(px, 0.05))))
            zmax = max(ZMIN + 2, min(ZMAX_CAP, zmax))
            if os.path.exists(dest) and os.path.exists(dest + ".json"):
                etat["cartes"].append(json.load(open(dest + ".json", encoding="utf-8")))
                etat["fait"] = i + 1; ecrire_progres(etat); continue
            w = PMTilesWriter(dest, FMT)
            ntiles = 0
            for z in range(ZMIN, zmax + 1):
                x0, y0 = merc_vers_tuile(z, ext_m.xMinimum(), ext_m.yMaximum())
                x1, y1 = merc_vers_tuile(z, ext_m.xMaximum(), ext_m.yMinimum())
                META = 4
                for mx in range(x0, x1 + 1, META):
                    for my in range(y0, y1 + 1, META):
                        if task.isCanceled(): break
                        nx = min(META, x1 - mx + 1); ny = min(META, y1 - my + 1)
                        b0 = tuile_bornes(z, mx, my + ny - 1); b1 = tuile_bornes(z, mx + nx - 1, my)
                        ms = QgsMapSettings()
                        ms.setDestinationCrs(merc); ms.setLayers([lyr])
                        ms.setExtent(QgsRectangle(b0[0], b0[1], b1[2], b1[3]))
                        ms.setOutputSize(QSize(256 * nx, 256 * ny)); ms.setOutputDpi(96)
                        ms.setBackgroundColor(QColor(0, 0, 0, 0))
                        ms.setFlag(ANTIALIAS, True)
                        img = QImage(256 * nx, 256 * ny, FMT_ARGB); img.fill(TRANSP)
                        p = QPainter(img); job = QgsMapRendererCustomPainterJob(ms, p)
                        job.start(); job.waitForFinished(); p.end()
                        for ix in range(nx):
                            for iy in range(ny):
                                t = img.copy(ix * 256, iy * 256, 256, 256)
                                ptr = t.constBits(); ptr.setsize(t.sizeInBytes())
                                if max(bytes(ptr)[3::4]) == 0: continue
                                ba = QByteArray(); buf = QBuffer(ba); buf.open(WRITEONLY)
                                t.save(buf, FMT.upper(), QUALITE); buf.close()
                                w.add(z, mx + ix, my + iy, bytes(ba)); ntiles += 1
                etat["en_cours"] = "%s (zoom %d/%d, %d tuiles)" % (nom, z, zmax, ntiles); ecrire_progres(etat)
            bounds = (ext_g.xMinimum(), ext_g.yMinimum(), ext_g.xMaximum(), ext_g.yMaximum())
            info = {"id": ident, "nom": nom, "titre": titre(nom), "annee": annee(nom), "fichier": ident + ".pmtiles",
                    "minzoom": ZMIN, "maxzoom": zmax, "bounds": [round(v, 6) for v in bounds],
                    "pixel_m": round(px, 3), "tuiles": ntiles, "nodata_auto": nodata}
            taille = w.finalize(bounds, {"name": info["titre"], "attribution": "PACES CMM · GeoLAS (UQAM)", "format": FMT})
            info["octets"] = taille
            json.dump(info, open(dest + ".json", "w", encoding="utf-8"), ensure_ascii=False)
            etat["cartes"].append(info)
        except Exception as e:
            etat["erreurs"].append({"nom": nom, "erreur": str(e), "trace": traceback.format_exc()[-1500:]})
        etat["fait"] = i + 1; etat["minutes"] = round((time.time() - t0) / 60, 1); ecrire_progres(etat)
    etat["en_cours"] = None; etat["fin"] = time.strftime("%Y-%m-%d %H:%M:%S")
    ecrire_progres(etat)
    json.dump(etat["cartes"], open(os.path.join(OUT, "cartes_historiques.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True

def _fini(exception, result=None):
    if exception: 
        ecrire_progres({"erreur_fatale": str(exception), "trace": traceback.format_exc()})
        print("Erreur :", exception)
    else:
        print("Découpage terminé. Voir", PROGRES)

try:
    print("GDAL", gdal.__version__, "— format des tuiles :", FMT, "—", len(lister_rasters()), "rasters dans la GDB")
    _tache = QgsTask.fromFunction("Atlas PACES : découpage des cartes historiques", decouper, on_finished=_fini)
    QgsApplication.taskManager().addTask(_tache)
    print("Tâche lancée en arrière-plan (barre de tâches en bas de QGIS). Progression :", PROGRES)
except Exception as e:
    ecrire_progres({"erreur_fatale": str(e), "trace": traceback.format_exc()})
    print("Erreur :", e)
