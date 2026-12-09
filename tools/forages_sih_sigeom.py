"""Puits du SIH (MELCCFP) et forages au diamant du SIGEOM (MRNF) -> couches de l'atlas Estrie-Beauce.

Usage :
  python tools/forages_sih_sigeom.py --sih Puits_SIH.gdb --sigeom SO_SIGEOM_QC.GDB --emprise emprise.wkt --out data/couches

Sorties :
  sih.pmtiles       couche « sih » (zoom 12-14) : fiche complète + log stratigraphique (strat_json)
  sih_lite.pmtiles  couche « sih_lite » (zoom 6-11) : profondeur et profondeur du roc seulement
  forages_sigeom.geojson : forages au diamant (log lithologique, lien vers le rapport)

Les champs personnels du SIH (NOM, ADRESSE, CODE_POSTAL, DIVERS, NO_PERM_MUNCP) ne sont jamais lus.
Chaque couche de log a la forme {a, b, c, c2, d} : profondeurs (m), code de faciès (voir FACIES dans
assets/couches.js, couleurs de la légende CGC), code secondaire, description d'origine.
"""
import argparse, json, os, re, math
import numpy as np, pandas as pd, pyogrio, shapely
import geopandas as gpd

CHAMPS_SIH = ['CLE_PUITS', 'CONTEXTE', 'ENTREPRISE', 'METHODE_FORAGE', 'DATE_FORAGE', 'VILLE', 'LATITUDE', 'LONGITUDE',
              'PROFOND_PUITS', 'LONG_TUBAGE', 'DIAM_TUBAGE', 'TYPE_TUBAGE', 'EXCEDE_SOL', 'LONG_CIMENT', 'MATERIAU_CIMENT',
              'BENTONITE_CIMENT', 'LONG_CREPINE', 'DIAM_CREPINE', 'PROF_CREPINE', 'DATE_ESSAI_POMP', 'DUREE_ESSAI_POMP',
              'NIVEAU', 'DEBT_ESSAI_POMP', 'METH_POMPAGE']

# ---------- SIH : matériau (texte du puisatier) -> code de faciès ----------
ROC = {'roc': 'r', 'schiste ou shale': 'r_S', 'sédimentaire': 'r_S', 'calcaire': 'r_S', 'grès': 'r_S', 'conglomérat': 'r_S',
       'granite': 'r_I', 'marbre': 'r_M', 'quartzite': 'r_M', 'granite et gneiss': 'r', 'ignée et métamorphique': 'r'}
GRAIN = {'fin': '1', 'moyen': '2', 'grossier': '3'}
ADJ = {'graveleux': 'q_G', 'graveleuse': 'q_G', 'sablonneux': 'q_S', 'sablonneuse': 'q_S', 'argileux': 'q_F1', 'argileuse': 'q_F1',
       'silteux': 'q_F2', 'silteuse': 'q_F2', 'à blocaux': 'q_B'}


def terme(t):
    """Un terme du SIH -> (code principal, code secondaire)."""
    t = (t or '').strip().lower()
    if not t: return None, None
    if t in ROC: return ROC[t], None
    if t == 'terre végétale': return 'q_O', None
    if t == 'remblai': return 'q_X', None
    if t == 'dépôts non consolidés': return 'q', None
    if t in ('puits existant', 'eau'): return 'Vd', None
    if t.startswith('till') or t in ('argile à blocaux', 'silt à blocaux'): return 'q_D', None
    if t == 'blocaux': return 'q_B', None
    base = {'argile': 'q_F1', 'silt': 'q_F2', 'sable': 'q_S', 'gravier': 'q_G'}
    for mot, code in base.items():
        if t.startswith(mot):
            reste = t[len(mot):].strip()
            m = re.match(r'à grain (fin|moyen|grossier)', reste)
            if m and code in ('q_S', 'q_G'): return code + GRAIN[m.group(1)], None
            return code, ADJ.get(reste)
    return None, None


def code_sih(desc):
    parts = re.split(r' AVEC | PASSANT À ', desc or '')
    c, c2 = terme(parts[0])
    if not c2 and len(parts) > 1: c2 = terme(parts[1])[0]
    return c, c2


def num(v, nd=2):
    if v is None: return None
    if isinstance(v, str):
        v = v.replace(',', '.').strip()
        try: v = float(v)
        except ValueError: return None
    if isinstance(v, float) and math.isnan(v): return None
    return round(float(v), nd)


def txt(v):
    if v is None or (isinstance(v, float) and math.isnan(v)): return None
    s = str(v).strip()
    return s or None


def contexte_court(c):
    c = txt(c)
    if not c: return None
    return re.sub(r'\s+', ' ', c)


def sih(gdb, emprise):
    d = pyogrio.read_dataframe(gdb, layer='Puits_et_Forages', columns=CHAMPS_SIH, read_geometry=False)
    pts = shapely.points(d.LONGITUDE.values, d.LATITUDE.values)
    d = d[shapely.contains_xy(emprise, d.LONGITUDE.values, d.LATITUDE.values)].copy()
    m = pyogrio.read_dataframe(gdb, layer='Materiaux_recoupes', read_geometry=False)
    m = m[m.CLE_PUITS.isin(d.CLE_PUITS)].sort_values(['CLE_PUITS', 'NO_SEQ_COUCHE'])
    logs = {}
    for cle, g in m.groupby('CLE_PUITS', sort=False):
        a = 0.0; cs = []
        for ep, desc in zip(g.EPAISSEUR_COUCHE.values, g.TYPE_MATERIAU.values):
            ep = num(ep); c, c2 = code_sih(desc)
            b = round(a + ep, 2) if ep is not None else None
            cs.append({'a': round(a, 2), 'b': b, 'c': c, **({'c2': c2} if c2 else {}), 'd': txt(desc)})
            if b is not None: a = b
        logs[cle] = cs
    rec = []
    for r in d.itertuples(index=False):
        cs = logs.get(r.CLE_PUITS) or []
        roc = next((c['a'] for c in cs if c['c'] and c['c'][0] == 'r'), None)
        p = {'cle': r.CLE_PUITS, 'src_code': 'SIH', 'contexte': contexte_court(r.CONTEXTE), 'entreprise': txt(r.ENTREPRISE),
             'methode': txt(r.METHODE_FORAGE), 'date': txt(r.DATE_FORAGE), 'ville': txt(r.VILLE),
             'prof': num(r.PROFOND_PUITS), 'prof_roc': roc, 'ep_dm': roc,
             'tubage': num(r.LONG_TUBAGE), 'tubage_diam': num(r.DIAM_TUBAGE, 1), 'tubage_type': txt(r.TYPE_TUBAGE),
             'excede_sol': num(r.EXCEDE_SOL), 'ciment': num(r.LONG_CIMENT), 'ciment_mat': txt(r.MATERIAU_CIMENT), 'bentonite': txt(r.BENTONITE_CIMENT),
             'crepine_long': num(r.LONG_CREPINE), 'crepine_diam': num(r.DIAM_CREPINE, 1), 'prof_crepine': num(r.PROF_CREPINE),
             'essai_date': txt(r.DATE_ESSAI_POMP), 'essai_duree': num(r.DUREE_ESSAI_POMP), 'niveau': num(r.NIVEAU), 'debit': num(r.DEBT_ESSAI_POMP),
             'essai_meth': txt(r.METH_POMPAGE), 'x': round(float(r.LONGITUDE), 6), 'y': round(float(r.LATITUDE), 6),
             'strat_json': json.dumps(cs, ensure_ascii=False, separators=(',', ':')) if cs else None}
        rec.append({k: v for k, v in p.items() if v is not None})
    df = pd.DataFrame(rec)
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.x, df.y), crs='EPSG:4326').drop(columns=['x', 'y'])


# ---------- SIGEOM : code lithologique -> faciès ----------
FAM = {'I': ('r_I', 'Roche intrusive'), 'V': ('r_V', 'Roche volcanique'), 'S': ('r_S', 'Roche sédimentaire'), 'M': ('r_M', 'Roche métamorphique')}
SOUS = {'1': 'felsique', '2': 'intermédiaire', '3': 'mafique', '4': 'ultramafique'}


def code_sigeom(lith, rang):
    l = (lith or '').strip()
    if not l or l == '?': return None, 'Non décrit'
    if l in ('M', 'm') and rang == 0: return 'q', 'Mort-terrain (dépôts meubles)'
    m = re.match(r'^([A-Z])(\d*)', l)
    if not m: return 'r', 'Roc'
    f, n = m.groups()
    if f in FAM:
        c, lib = FAM[f]
        if f in 'IV' and n in SOUS: lib += ' ' + SOUS[n]
        return c, lib
    return 'r', 'Roc'


def sigeom(gdb, emprise):
    b = emprise.bounds
    s = pyogrio.read_dataframe(gdb, layer='F5E02_FORAGE_DIAMANT', bbox=b).to_crs('EPSG:4326')
    s = s[shapely.contains(emprise, s.geometry.values)].copy()
    u = pyogrio.read_dataframe(gdb, layer='F5E05_UNITE_LITHOLOGIQUE', read_geometry=False)
    u = u[u.NUMR_FORG_DIAMN.isin(s.NUMR_FORG_DIAMN)].sort_values(['NUMR_FORG_DIAMN', 'NUMR_SEQN_LITH'])
    logs = {}
    for k, g in u.groupby('NUMR_FORG_DIAMN', sort=False):
        a = 0.0; cs = []
        for i, (fin, lith) in enumerate(zip(g.PROF_FIN_UNITE_LITH.values, g.LITH.values)):
            c, lib = code_sigeom(lith, i); fin = num(fin)
            cs.append({'a': round(a, 2), 'b': fin, 'c': c, 'd': f'{lib} — code SIGEOM {txt(lith)}' if c else lib})
            if fin is not None: a = fin
        logs[k] = cs
    feats = []
    for r in s.itertuples(index=False):
        cs = logs.get(r.NUMR_FORG_DIAMN) or []
        mt = cs[0]['b'] if cs and cs[0]['c'] == 'q' else None
        p = {'ref': txt(r.NUMR_ORGN_FORG), 'num': int(r.NUMR_FORG_DIAMN) if num(r.NUMR_FORG_DIAMN) is not None else None, 'src_code': 'SIGEOM',
             'annee': int(r.AN_FORG) if num(r.AN_FORG) is not None else None, 'azimut': num(r.AZMT_DEPR, 0), 'plongee': num(r.PLON_DEPR, 0),
             'azimut_fin': num(r.AZMT_FIN, 0), 'plongee_fin': num(r.PLON_FIN, 0), 'altitude': num(r.ALTT, 1),
             'prof': max([c['b'] for c in cs if c['b'] is not None], default=None), 'prof_roc': mt, 'ep_dm': mt,
             'somr_lith': txt(r.SOMR_LITH), 'rapport': txt(r.NUMR_RAPR), 'lien': txt(r.URL_NUMR_RAPR), 'canton': txt(r.NOM_CANT_SEIGN),
             'rang': txt(r.NUMR_RANG), 'lot': txt(r.NUMR_LOT), 'feuillet': txt(r.NUMR_FEUILT_SNRC), 'prec_loc': num(r.CODE_PREC_LOCL, 0),
             'commentaire': txt(r.COMN_FORG_DIAMN), 'x_utm': num(r.ESTN, 0), 'y_utm': num(r.NORD, 0), 'fuseau': num(r.FUS, 0),
             'strat_json': json.dumps(cs, ensure_ascii=False, separators=(',', ':')) if cs else None}
        x, y = r.geometry.x, r.geometry.y
        feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(x, 6), round(y, 6)]},
                      'properties': {k: v for k, v in p.items() if v is not None}})
    return {'type': 'FeatureCollection', 'features': feats}


def pmtiles(gdf, dest, couche, zmin, zmax):
    if os.path.exists(dest): os.remove(dest)
    pyogrio.write_dataframe(gdf.to_crs('EPSG:3857'), dest, driver='PMTiles', layer=couche,
                            dataset_options={'MINZOOM': zmin, 'MAXZOOM': zmax, 'MAX_SIZE': 4000000, 'MAX_FEATURES': 400000, 'NAME': couche,
                                             'DESCRIPTION': 'Atlas PACES Estrie-Beauce'})


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sih'); ap.add_argument('--sigeom'); ap.add_argument('--emprise', required=True); ap.add_argument('--out', default='data/couches')
    a = ap.parse_args()
    emp = shapely.from_wkt(open(a.emprise).read())
    if a.sih:
        g = sih(a.sih, emp)
        print('SIH', len(g), 'puits,', g.strat_json.notna().sum(), 'avec log')
        pmtiles(g, os.path.join(a.out, 'sih.pmtiles'), 'sih', 12, 14)
        pmtiles(g[['prof', 'prof_roc', 'geometry']], os.path.join(a.out, 'sih_lite.pmtiles'), 'sih_lite', 6, 11)
    if a.sigeom:
        fc = sigeom(a.sigeom, emp)
        print('SIGEOM', len(fc['features']), 'forages')
        json.dump(fc, open(os.path.join(a.out, 'forages_sigeom.geojson'), 'w'), ensure_ascii=False, separators=(',', ':'))
