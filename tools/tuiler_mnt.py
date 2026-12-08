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
#  Atlas PACES CMM : tuilage des MNT LiDAR par ArcGIS
#  Console Python de QGIS :
#  exec(open(r"E:\01_CMM\00_NUMERISATION\atlas_couches\tuiler_rectifies.py", encoding="utf-8").read())
# ======================================================================
import re, math, time, traceback
from collections import defaultdict
from osgeo import gdal, ogr, osr
gdal.UseExceptions()
from qgis.core import (QgsApplication, QgsTask, QgsRasterLayer, QgsPointXY, QgsRasterRange, QgsMapSettings,
                       QgsMapRendererCustomPainterJob, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
                       QgsProject, QgsRectangle)
from qgis.PyQt.QtCore import QSize, QBuffer, QByteArray, QIODevice, Qt
from qgis.PyQt.QtGui import QImage, QPainter, QColor, QImageWriter

G = r"E:\01_CMM\PACES_FINAL_26_10_2026\GDB"
OUT = r"E:\01_CMM\00_NUMERISATION\atlas_couches"
GDB_F = os.path.join(G, "FORAGES_ARCHEO_AFF_OBS.gdb")
GDB_Q = os.path.join(G, "QUAT-CMM_KTC_JUL2025.gdb")
os.makedirs(os.path.join(OUT, "vecteurs"), exist_ok=True)
os.makedirs(os.path.join(OUT, "rasters"), exist_ok=True)
PROG = os.path.join(OUT, "progression_mnt.json")
ETAT = {"debut": time.strftime("%Y-%m-%d %H:%M:%S"), "etapes": [], "erreurs": [], "en_cours": None}

def prog(msg=None, **kw):
    if msg: ETAT["en_cours"] = msg
    ETAT.update(kw)
    with open(PROG, "w", encoding="utf-8") as f: json.dump(ETAT, f, ensure_ascii=False, indent=1, default=str)

def fini(nom, **info):
    ETAT["etapes"].append(dict(nom=nom, t=time.strftime("%H:%M:%S"), **info)); prog()

# ---------- Rasters : cartes anciennes supplémentaires, cartes géologiques numérisées, relief LiDAR ----------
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


QUALITE = 72
ZMIN = 10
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

SOURCES_R = [(os.path.join(G, "NUMERISATION.gdb"), "mnt", 14, {"HILL", "HILL_CMM_2023"})]
def lister(gdb):
    if gdb.lower().endswith(".tif"):
        return [(os.path.splitext(os.path.basename(gdb))[0], gdb)]
    ds = gdal.OpenEx(gdb, gdal.OF_RASTER)
    subs = ds.GetSubDatasets() if ds is not None else []
    if not subs: return [(os.path.splitext(os.path.basename(gdb))[0], gdb)]
    return [(u.split(":")[-1], u) for u, d in subs]

def etape_rasters(task):
    merc = QgsCoordinateReferenceSystem("EPSG:3857"); wgs = QgsCoordinateReferenceSystem("EPSG:4326")
    ETAT["rasters"] = ETAT.get("rasters", [])
    for gdb, cat, zcap, excl in SOURCES_R:
        try:
            liste = [(n, u) for n, u in lister(gdb) if n not in excl]
        except Exception as e:
            ETAT["erreurs"].append({"source": gdb, "erreur": str(e)}); prog(); continue
        for nom, uri in liste:
            if task.isCanceled(): return
            ident = identifiant(nom); dest = os.path.join(OUT, "rasters", ident + ".pmtiles")
            if os.path.exists(dest) and os.path.exists(dest + ".json"):
                continue
            prog("Raster %s (%s)" % (nom, cat))
            try:
                lyr = QgsRasterLayer(uri, nom, "gdal")
                if not lyr.isValid(): raise RuntimeError("couche invalide")
                e0 = lyr.extent()
                if (not lyr.crs().isValid()) or (lyr.crs().isGeographic() and (abs(e0.xMaximum()) > 360 or abs(e0.yMaximum()) > 360)):
                    lyr.setCrs(QgsCoordinateReferenceSystem("EPSG:2145"))
                ctx = QgsProject.instance().transformContext()
                ext_g = QgsCoordinateTransform(lyr.crs(), wgs, ctx).transformBoundingBox(lyr.extent())
                if not (44 < ext_g.yMinimum() < 47 and -80 < ext_g.xMinimum() < -70):
                    raise RuntimeError("non géoréférencé (emprise %s)" % ext_g.toString(3))
                nodata = fond_transparent(lyr) if cat not in ("relief", "mnt") else []
                if cat == "mnt":
                    from qgis.core import QgsColorRampShader, QgsRasterShader, QgsSingleBandPseudoColorRenderer
                    fn = QgsColorRampShader(0, 240)
                    try:
                        from qgis.core import Qgis
                        fn.setColorRampType(Qgis.ShaderInterpolationMethod.Linear)
                    except Exception:
                        fn.setColorRampType(QgsColorRampShader.Interpolated)
                    stops = [(-5, "#5a8fb5"), (0, "#1a9850"), (20, "#66bd63"), (40, "#a6d96a"), (60, "#d9ef8b"), (90, "#fee08b"),
                             (130, "#fdae61"), (180, "#f46d43"), (220, "#a50026"), (260, "#f7f7f7")]
                    fn.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), str(v)) for v, c in stops])
                    sh = QgsRasterShader(); sh.setRasterShaderFunction(fn)
                    lyr.setRenderer(QgsSingleBandPseudoColorRenderer(lyr.dataProvider(), 1, sh))
                ext_m = QgsCoordinateTransform(lyr.crs(), merc, ctx).transformBoundingBox(lyr.extent())
                px = max(lyr.rasterUnitsPerPixelX(), lyr.rasterUnitsPerPixelY())
                if lyr.crs().isGeographic(): px *= 111320 * math.cos(math.radians(45.5))
                zmax = int(round(math.log2(2 * ORIG / 256 * math.cos(math.radians(ext_g.center().y())) / max(px, 0.05))))
                zmin = 8 if cat in ("relief", "mnt") else ZMIN
                zmax = max(zmin + 2, min(zcap, zmax))
                w = PMTilesWriter(dest, FMT); ntiles = 0
                for z in range(zmin, zmax + 1):
                    x0, y0 = merc_vers_tuile(z, ext_m.xMinimum(), ext_m.yMaximum())
                    x1, y1 = merc_vers_tuile(z, ext_m.xMaximum(), ext_m.yMinimum())
                    META = 4
                    for mx in range(x0, x1 + 1, META):
                        for my in range(y0, y1 + 1, META):
                            if task.isCanceled(): return
                            nx = min(META, x1 - mx + 1); ny = min(META, y1 - my + 1)
                            b0 = tuile_bornes(z, mx, my + ny - 1); b1 = tuile_bornes(z, mx + nx - 1, my)
                            ms = QgsMapSettings(); ms.setDestinationCrs(merc); ms.setLayers([lyr])
                            ms.setExtent(QgsRectangle(b0[0], b0[1], b1[2], b1[3]))
                            ms.setOutputSize(QSize(256 * nx, 256 * ny)); ms.setOutputDpi(96)
                            ms.setBackgroundColor(QColor(0, 0, 0, 0)); ms.setFlag(ANTIALIAS, True)
                            img = QImage(256 * nx, 256 * ny, FMT_ARGB); img.fill(TRANSP)
                            p = QPainter(img); job = QgsMapRendererCustomPainterJob(ms, p); job.start(); job.waitForFinished(); p.end()
                            for ix in range(nx):
                                for iy in range(ny):
                                    t = img.copy(ix * 256, iy * 256, 256, 256)
                                    ptr = t.constBits(); ptr.setsize(t.sizeInBytes())
                                    if max(bytes(ptr)[3::4]) == 0: continue
                                    ba = QByteArray(); buf = QBuffer(ba); buf.open(WRITEONLY)
                                    t.save(buf, FMT.upper(), QUALITE); buf.close()
                                    w.add(z, mx + ix, my + iy, bytes(ba)); ntiles += 1
                    prog("Raster %s (zoom %d/%d, %d tuiles)" % (nom, z, zmax, ntiles))
                bounds = (ext_g.xMinimum(), ext_g.yMinimum(), ext_g.xMaximum(), ext_g.yMaximum())
                info = {"id": ident, "nom": nom, "categorie": cat, "annee": annee(nom), "fichier": ident + ".pmtiles",
                        "minzoom": zmin, "maxzoom": zmax, "bounds": [round(v, 6) for v in bounds], "pixel_m": round(px, 3),
                        "tuiles": ntiles, "nodata_auto": nodata, "source": os.path.basename(gdb)}
                info["octets"] = w.finalize(bounds, {"name": nom, "attribution": "PACES CMM · GeoLAS (UQAM)", "format": FMT})
                json.dump(info, open(dest + ".json", "w", encoding="utf-8"), ensure_ascii=False)
                ETAT["rasters"].append(info); prog()
            except Exception as e:
                ETAT["erreurs"].append({"raster": nom, "erreur": str(e), "trace": traceback.format_exc()[-600:]}); prog()


def _run(task):
    etape_rasters(task); prog(None, en_cours=None, fin=time.strftime("%Y-%m-%d %H:%M:%S")); return True
def _fin2(exception, result=None):
    if exception: ETAT["erreurs"].append({"fatale": str(exception)}); prog()
    print("Tuilage des MNT LiDAR terminé. Voir", PROG)
prog("démarrage")
_tache2 = QgsTask.fromFunction("Atlas PACES : MNT LiDAR", _run, on_finished=_fin2)
QgsApplication.taskManager().addTask(_tache2)
print("Tuilage lancé :", len(SOURCES_R), "rasters. Progression :", PROG)
