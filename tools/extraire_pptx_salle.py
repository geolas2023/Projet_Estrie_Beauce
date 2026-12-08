# Extrait texte, notes, images et vidéos d'un PowerPoint pour la « Salle de lecture » de l'atlas PACES CMM.
# Console Python de QGIS :
# exec(open(r"E:\01_CMM\00_NUMERISATION\extraire_pptx_salle.py", encoding="utf-8").read())
import os, re, json, glob, zipfile, posixpath, time, traceback
import xml.etree.ElementTree as ET
from qgis.PyQt.QtGui import QImage, QImageWriter
from qgis.PyQt.QtCore import Qt

D = r"E:\01_CMM\00_NUMERISATION"
OUT = os.path.join(D, "salle_lecture")
MAXPX = 1800          # côté max des images publiées
VID_MAX = 90e6        # vidéos plus lourdes : non copiées (limite GitHub 100 Mo)
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
RID = "{%s}id" % NS["r"]; REMB = "{%s}embed" % NS["r"]; RLINK = "{%s}link" % NS["r"]
ETAT = {"debut": time.strftime("%H:%M:%S")}
def _e(cls, scoped, name):
    try: return getattr(getattr(cls, scoped), name)
    except AttributeError: return getattr(cls, name)
KEEP = _e(Qt, "AspectRatioMode", "KeepAspectRatio"); SMOOTH = _e(Qt, "TransformationMode", "SmoothTransformation")
FMT = "webp" if b"webp" in [bytes(f) for f in QImageWriter.supportedImageFormats()] else "jpg"

def log():
    json.dump(ETAT, open(os.path.join(OUT, "_extraction.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

try:
    src = sorted(glob.glob(os.path.join(D, "*megantic*.pptx")) + glob.glob(os.path.join(D, "*.pptx")), key=os.path.getsize)[-1]
    os.makedirs(OUT, exist_ok=True)
    ETAT["source"] = os.path.basename(src); ETAT["octets"] = os.path.getsize(src); log()
    z = zipfile.ZipFile(src)
    def rels(part):
        rp = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
        if rp not in z.namelist(): return {}
        out = {}
        for r in ET.fromstring(z.read(rp)).findall("rel:Relationship", NS):
            t = r.get("Target"); ext = r.get("TargetMode") == "External"
            out[r.get("Id")] = (r.get("Type").rsplit("/", 1)[-1], t if ext else posixpath.normpath(posixpath.join(posixpath.dirname(part), t)), ext)
        return out
    pres = ET.fromstring(z.read("ppt/presentation.xml")); prel = rels("ppt/presentation.xml")
    slides = [prel[s.get(RID)][1] for s in pres.find("p:sldIdLst", NS)]
    def paras(root):
        out = []
        for p in root.iter("{%s}p" % NS["a"]):
            t = "".join(x.text or "" for x in p.iter("{%s}t" % NS["a"])).strip()
            if t:
                lvl = p.find("a:pPr", NS); bu = lvl is not None and (lvl.find("a:buChar", NS) is not None or lvl.find("a:buAutoNum", NS) is not None)
                out.append(("• " if bu else "") + t)
        return out
    vus = {}; diapos = []; lourds = []
    for i, part in enumerate(slides, 1):
        x = ET.fromstring(z.read(part)); rl = rels(part)
        if x.get("show") == "0": continue
        titre, texte = "", []
        for sp in x.iter("{%s}sp" % NS["p"]):
            ph = sp.find(".//p:nvPr/p:ph", NS); tx = sp.find("p:txBody", NS)
            if tx is None: continue
            ps = paras(tx)
            if ph is not None and ph.get("type") in ("title", "ctrTitle") and not titre: titre = " ".join(ps)
            else: texte += ps
        for gf in x.iter("{%s}graphicFrame" % NS["p"]):     # tableaux
            for tr in gf.iter("{%s}tr" % NS["a"]):
                cells = [" ".join(paras(tc)) for tc in tr.findall("a:tc", NS)]
                if any(cells): texte.append(" | ".join(cells))
        if not titre and texte: titre = texte.pop(0).lstrip("• ")
        medias = []
        refs = [e.get(REMB) or e.get(RLINK) for e in x.iter() if e.get(REMB) or e.get(RLINK)]
        for rid in dict.fromkeys(r for r in refs if r):
            if rid not in rl: continue
            typ, tgt, ext = rl[rid]
            if ext or tgt not in z.namelist(): continue
            e = os.path.splitext(tgt)[1].lower()
            if tgt in vus:
                if vus[tgt] and vus[tgt] not in medias: medias.append(vus[tgt])
                continue
            nom = None
            if e in (".mp4", ".mov", ".m4v", ".webm", ".wmv", ".avi"):
                taille = z.getinfo(tgt).file_size
                if taille <= VID_MAX and e in (".mp4", ".webm", ".m4v", ".mov"):
                    nom = "d%02d_%s%s" % (i, posixpath.splitext(posixpath.basename(tgt))[0], ".mp4" if e == ".m4v" else e)
                    with z.open(tgt) as f, open(os.path.join(OUT, nom), "wb") as o:
                        while True:
                            b = f.read(1 << 22)
                            if not b: break
                            o.write(b)
                else: lourds.append({"diapo": i, "fichier": posixpath.basename(tgt), "mo": round(taille / 1e6)})
            elif e in (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf", ".svg"):
                if e in (".emf", ".wmf"): vus[tgt] = None; continue
                if e == ".svg": continue
                im = QImage(); im.loadFromData(z.read(tgt))
                if im.isNull() or im.width() < 60 or im.height() < 60: vus[tgt] = None; continue
                if max(im.width(), im.height()) > MAXPX: im = im.scaled(MAXPX, MAXPX, KEEP, SMOOTH)
                nom = "d%02d_%s.%s" % (i, posixpath.splitext(posixpath.basename(tgt))[0], FMT)
                im.save(os.path.join(OUT, nom), FMT.upper(), 82)
            vus[tgt] = nom
            if nom: medias.append(nom)
        notes = []
        for typ, tgt, ext in rl.values():
            if typ == "notesSlide" and tgt in z.namelist():
                n = ET.fromstring(z.read(tgt))
                for sp in n.iter("{%s}sp" % NS["p"]):
                    ph = sp.find(".//p:nvPr/p:ph", NS); tx = sp.find("p:txBody", NS)
                    if tx is not None and ph is not None and ph.get("type") == "body": notes += paras(tx)
        diapos.append({"n": i, "titre": titre, "texte": texte, "medias": medias, "notes": notes})
        ETAT["diapos_lues"] = i; ETAT["total"] = len(slides); log()
    json.dump({"titre": os.path.splitext(os.path.basename(src))[0], "source": os.path.basename(src), "diapos": diapos,
               "videos_non_copiees": lourds}, open(os.path.join(OUT, "diapos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ETAT["fin"] = time.strftime("%H:%M:%S"); ETAT["videos_non_copiees"] = lourds; ETAT["format_images"] = FMT; log()
    print("Salle de lecture : %d diapositives extraites -> %s" % (len(diapos), OUT))
except Exception:
    ETAT["erreur"] = traceback.format_exc(); os.makedirs(OUT, exist_ok=True); log(); print(ETAT["erreur"])
