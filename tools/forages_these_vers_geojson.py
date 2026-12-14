"""Forages et coupes compilés pour la thèse d'O. Caron (dossier FORAGES_DATAS) -> couches de l'atlas.

Usage :
  python tools/forages_these_vers_geojson.py "G:/00_ESTRIE_BEAUCE/CHAUDIERE_ST_FRANCOIS_PHD_MAIN/FORAGES_DATAS"

Sorties (data/couches/) :
  forages_these.geojson  coupes et forages avec log (src_code : theses, hydro, mtq)
  forages_usa.geojson    puits du Vermont et du Maine dans l'emprise de l'atlas
Puis ajoute ces sources à data/3d/forages_3d.json (cylindres 3D et outil de coupe) sans toucher aux autres.

Sources lues (rien d'autre n'est exporté ; aucun nom de propriétaire ni adresse) :
  A_AJOUTER_MENAGE_/STRAT_SECTIONS3.xlsx       compilation interprétée, bassin de la Saint-François (1 460 logs,
                                                épaisseur de chaque unité CGC : Caron 2012, LaRocque 1999, McDonald 1967,
                                                Parent 1987, GM 45375, McCormack, Simard 1970, MDDEP, MTQ)
  FORAGES_CHAUDIERE/Compilation_3D_Chaudiere.xls compilation interprétée, bassin de la Chaudière (MTQ, MENV, McCormack 1982)
  MTQ_CHAUDIERE/.../Sommaire_oli_GIS.TAB, BDG_oli_GIS.TAB  logs MTQ interprétés (Chaudière) absents de la compilation
  FORAGES_Hydrogeol_McCormack/.../McCormak_StFrancois_18.shp  McCormack, fuseau 18 (descriptions d'origine)
  MTQ_STFRANCOIS/SHP/TRANSPORT_Qc_ORIGINAL_Final.shp, MTQ_CHAUDIERE/.../Forlog_simpBV.TAB  sondages MTQ (descriptions)
  FORAGES_CHAUDIERE/forage_MENV_chau.xls        puits et forages du MENV/MDDEP, Chaudière (descriptions)
  FORAGES_USA/.../Vermont/Private_Wells.shp, Maine/Profondeur/Maine_Puits_Profondeur.shp

Doublons : un log interprété l'emporte sur une description d'origine à moins de 30 m ; un point à moins de 15 m
d'un forage déjà publié (PACES, Shilts, SIGEOM) avec la même profondeur à 1 m près est écarté.
Log : [{a, b, c, d}] ; c = code de FACIES (assets/couches.js) : unités CGC u_* pour les logs interprétés,
codes de faciès q_* / r pour les descriptions d'origine (classées par mots clés, description conservée dans d).
"""
import json, math, os, re, sys, unicodedata
import numpy as np, pandas as pd, pyogrio
from pyproj import Transformer

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COUCHES = os.path.join(RACINE, 'data', 'couches')
BOITE = (-74.0, 44.4, -69.5, 47.5)          # points hors de cette boîte : coordonnées erronées
EMPRISE_USA = (-72.65, 44.50, -70.30, 46.21)  # bounds de assets/config.js


def num(v):
    try: v = float(str(v).replace(',', '.'))
    except (TypeError, ValueError): return None
    return None if (math.isnan(v) or math.isinf(v)) else v


def txt(v):
    if v is None or (isinstance(v, float) and math.isnan(v)): return None
    v = re.sub(r'\s+', ' ', str(v)).strip()
    return None if v in ('NaT', 'nan', 'None') else (v or None)


def dans(lon, lat, b=BOITE):
    return lon is not None and lat is not None and b[0] <= lon <= b[2] and b[1] <= lat <= b[3]


def utm(x, y, fuseau):
    z = int(fuseau) if num(fuseau) in (18, 19) else None
    if z is None or num(x) is None or num(y) is None: return None, None
    return Transformer.from_crs(26900 + z, 4326, always_xy=True).transform(float(x), float(y))


def sansac(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


# ---------- description d'origine -> code de faciès ----------
ROC = ('roc', 'shale', 'schiste', 'ardoise', 'gres', 'calcaire', 'socle', 'granite', 'serpentin', 'quartzite', 'phyllade', 'mudstone', 'grauwacke', 'bedrock', 'rock', 'ledge')
NOMS = [('argile', 'q_F1'), ('glaise', 'q_F1'), ('clay', 'q_F1'), ('silt', 'q_F2'), ('limon', 'q_F2'), ('sable', 'q_S'), ('sand', 'q_S'),
        ('gravier', 'q_G'), ('gravel', 'q_G'), ('cailloux', 'q_G'), ('caillou', 'q_G'), ('galet', 'q_G'), ('bloc', 'q_B'), ('boulder', 'q_B')]


def coder(desc):
    if not desc: return None
    t = sansac(desc)
    if re.search(r'fin d[eu] (forage|sondage)|^arr[eê]t|^refus|^eau$|^nappe|^vide', t): return '-'
    if re.search(r'remblai|\bfill\b|remplissage|tout.venant|concass', t): return 'q_X'
    if re.search(r'^(argile|silt|glaise)[^.;]{0,25}\b(cailloux|caillou|blocs?|blocaux)\b', t): return 'q_D'
    if re.search(r'terre (vegetale|noire|arable)|tourbe|organique|humus|\bmo\b|top ?soil|peat|muck', t): return 'q_O'
    if re.search(r'\btills?\b|hardpan|diamicton|argile a blocaux', t): return 'q_D'
    if any(re.search(r'\b' + r, t) for r in ROC) and not re.search(r'(fragment|morceau|debris)s? de (roc|schiste|shale)', t):
        if 'altere' in t or 'weathered' in t: return 'r'
        if not any(re.search(r'\b' + n, t) for n, _ in NOMS) or re.match(r'\s*(roc|shale|schiste|ardoise|gres|calcaire|socle|bedrock|rock|ledge)', t): return 'r'
    pos = [(t.find(n), c) for n, c in NOMS if n in t]
    if not pos: return 'q'
    c = min(pos)[1]
    if c in ('q_S', 'q_G'):
        if re.search(r'\bfin', t): c += '1'
        elif 'grossier' in t: c += '3'
    return c


def log_desc(couches, prof=None):
    """couches : [(haut, bas, description)] -> log [{a, b, c, d}] ; bas manquant = haut suivant ou profondeur."""
    out = []
    for k, (a, b, d) in enumerate(couches):
        c = coder(d)
        if c == '-' or c is None: continue
        if b is None: b = couches[k + 1][0] if k + 1 < len(couches) else prof
        if a is None or (b is not None and b <= a): continue
        out.append({'a': round(a, 2), 'b': round(b, 2) if b is not None else None, 'c': c, 'd': d})
    return out


def finir(p):
    cs = p.pop('_log', None)
    if cs:
        p['strat_json'] = json.dumps(cs, ensure_ascii=False, separators=(',', ':'))
        bas = [c['b'] for c in cs if c.get('b') is not None]
        if not p.get('prof'): p['prof'] = round(max(bas), 2) if bas else None
        rc = [c['a'] for c in cs if str(c.get('c', '')).startswith(('r', 'u_R'))]
        if rc and p.get('prof_roc') is None: p['prof_roc'] = rc[0]
    if p.get('tot') == 0: p['tot'] = None
    for k in [k for k, v in p.items() if v is None or v == '']: del p[k]
    return p


# ---------- 1. compilation interprétée de la Saint-François ----------
U_SF = [('O', 'u_O'), ('C', 'u_C'), ('Ap', 'u_Ap'), ('AT', 'u_At'), ('MGd', 'u_MGd'), ('MGb', 'u_MGb'), ('Mga', 'u_MGa'),
        ('LGd', 'u_LGd'), ('LGb', 'u_LGb'), ('LGa', 'u_LGa'), ('GS', 'u_Gs'), ('GX', 'u_Gx'), ('Gxi', 'u_Gxi'), ('Gxt', 'u_GxT'),
        ('G', 'u_G'), ('T', 'u_T'), ('GH', 'u_GH'), ('TC', 'u_TC'), ('MASW', 'u_MASW'), ('PW/PT', 'u_PW')]
GROUPE = {2: 'theses', 3: 'theses', 4: 'theses', 5: 'theses', 7: 'theses', 8: 'hydro', 13: 'hydro', 17: 'hydro', 20: 'mtq', 21: 'mtq', 22: 'mtq'}
NOM_SRC = {2: 'Caron, thèse de doctorat (UQAM, 2012-2013)', 3: 'LaRocque, 1999', 4: 'McDonald, thèse de doctorat, 1967', 5: 'Parent, thèse de doctorat, 1987',
           7: 'Rapport GM 45375 (rivière Moe)', 8: 'McCormack, rapports hydrogéologiques (1978-1982)', 13: 'Simard, rapport hydrogéologique, 1970 (rivières Eaton et Clifton)',
           17: 'Rapports hydrogéologiques du MENV/MDDEP', 20: 'MTQ — Banque de données géotechniques (BDG)', 21: 'MTQ — rapports de sondages (FORLOG)', 22: 'MTQ — rapports géotechniques (GEOTEC)'}


def empiler(r, unites, haut=None):
    a = 0.0; cs = []
    if haut:
        for ep, code, d in haut:
            if ep and ep > 0: cs.append({'a': round(a, 2), 'b': round(a + ep, 2), 'c': code, **({'d': d} if d else {})}); a += ep
    for col, code in unites:
        ep = num(r.get(col))
        if ep and ep > 0: cs.append({'a': round(a, 2), 'b': round(a + ep, 2), 'c': code}); a += ep
    return cs, a


def oui(v):
    v = sansac(str(v or '')).strip()
    return True if v.startswith(('oui', 'r', 'y')) else (False if v.startswith('non') else None)


def saint_francois(src):
    d = pd.read_excel(os.path.join(src, 'A_AJOUTER_MENAGE_', 'STRAT_SECTIONS3.xlsx'))
    out, rej = [], 0
    for r in d.to_dict('records'):
        x, y = num(r['X (DD)']), num(r['Y (DD)'])
        lon, lat = (y, x) if (x is not None and x > 0) else (x, y)
        if not dans(lon, lat): lon, lat = utm(r['X (m)'], r['Y (m)'], r['FUSEAU'])
        if not dans(lon, lat): rej += 1; continue
        cle = int(r['CLE_FORAGE']) if num(r['CLE_FORAGE']) else 17
        sl = num(r.get('SLUMP'))
        cs, a = empiler(r, U_SF, [(sl, 'u_C', 'Matériaux glissés (slump)')] if sl else None)
        roc = oui(r.get('ROC'))
        if roc and cs: cs.append({'a': round(a, 2), 'b': None, 'c': 'u_R', 'd': 'Roc atteint à la base'})
        nom = txt(r['NOM']) or ''
        m = re.search(r'(19\d\d|20[01]\d)', (txt(r['SOURCE']) or '') + ' ' + nom)
        out.append(({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                     'properties': {'ref': nom, 'src_code': GROUPE.get(cle, 'hydro'), 'source': NOM_SRC.get(cle, txt(r['SOURCE'])),
                                    'source_code': txt(r['SOURCE']), 'localisation': txt(r['Localisation']), 'annee': m.group(1) if m else None,
                                    'tot': num(r['TOT']), 'prof': num(r['TOT']) or (round(a, 2) if a else None), 'roc': {True: 'oui', False: 'non'}.get(roc),
                                    'prof_roc': round(a, 2) if roc else None, 'altitude': num(r['ALTITUDE']), 'feuillet': txt(r['BNDT_50k']),
                                    'id_coupe': txt(r['API']), 'notes': txt(r['Notes']),
                                    'x_utm': num(r['X (m)']), 'y_utm': num(r['Y (m)']), 'fuseau': int(r['FUSEAU']) if num(r['FUSEAU']) in (18, 19) else None,
                                    'interp': 'interprété', 'compil': 'Compilation STRAT_SECTIONS (bassin de la Saint-François)', '_log': cs}}))
    print('Saint-François :', len(out), 'logs ;', rej, 'sans coordonnées valides')
    return out


# ---------- 2. compilation interprétée de la Chaudière ----------
U_CH = [('MB', 'u_MGb'), ('MA', 'u_MGa'), ('FG', 'u_G'), ('T', 'u_T')]
SRC_CH = {'FORLOG_MTQ': ('mtq', 'MTQ — rapports de sondages (FORLOG)'), 'BDG_MTQ': ('mtq', 'MTQ — Banque de données géotechniques (BDG)'),
          'SOMMAIRE_MTQ': ('mtq', 'MTQ — sommaires de sondages'), 'MENV': ('hydro', 'Rapports hydrogéologiques du MENV/MDDEP'),
          'MCCORMACK82': ('hydro', 'McCormack, rapport hydrogéologique de la Chaudière (1982)')}


def ch_log(r, k):
    """k : noms des colonnes (remblai, organique, alluvions, pré-till, desc pré-till)."""
    haut = [(num(r.get(k[0])), 'q_X', None), (num(r.get(k[1])), 'u_O', None), (num(r.get(k[2])), 'u_Ap', None)]
    cs, a = empiler(r, [(c, u) for c, u in zip(k[5:9], ['u_MGb', 'u_MGa', 'u_G', 'u_T'])], haut)
    pt = num(r.get(k[3]))
    if pt and pt > 0: cs.append({'a': round(a, 2), 'b': round(a + pt, 2), 'c': 'u_PW', 'd': 'Sédiments sous le till' + (f" ({txt(r.get(k[4]))})" if k[4] and txt(r.get(k[4])) else '')}); a += pt
    return cs, a


def chaudiere(src):
    out, vus = [], set()
    c = pd.read_excel(os.path.join(src, 'FORAGES_CHAUDIERE', 'Compilation_3D_Chaudiere.xls'))
    k = ['REMB', 'ORG', 'ALL', 'PT', 'DESC_PT', 'MB', 'MA', 'FG', 'T']
    for r in c.to_dict('records'):
        lon, lat = num(r['X']), num(r['Y'])
        if not dans(lon, lat): continue
        cs, a = ch_log(r, k); roc = oui(r['ROC'])
        if roc and cs: cs.append({'a': round(a, 2), 'b': None, 'c': 'u_R', 'd': 'Roc atteint à la base'})
        g, nom = SRC_CH.get(txt(r['SOURCE']) or '', ('hydro', txt(r['SOURCE'])))
        ref = txt(r['NUM_UNIQUE']); vus.add(ref)
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                    'properties': {'ref': ref, 'src_code': g, 'source': nom, 'source_code': txt(r['SOURCE']), 'tot': num(r['TOT_PREM']) or (round(a, 2) or None),
                                   'roc': {True: 'oui', False: 'non'}.get(roc), 'prof_roc': round(a, 2) if roc else None, 'notes': txt(r['NOTE']),
                                   'interp': 'interprété', 'compil': 'Compilation 3D de la Chaudière (Caron)', '_log': cs}})
    n0 = len(out)
    # logs MTQ interprétés absents de la compilation
    base = os.path.join(src, 'MTQ_CHAUDIERE', 'Donnees_Sources_forages MTQ')
    for f, k, nom in [('Sommaire_oli_GIS.TAB', ['remblai', 'O', 'A', 'PT', None, 'Mb', 'Ma', 'FG', 'T'], 'MTQ — sommaires de sondages'),
                      ('BDG_oli_GIS.TAB', ['remblai', 'Organique', 'Alluvion', 'PT__pre_till_Gayhurst_', None, 'Mb__marin_littoral_', 'Ma__marin_profond_', 'FG__fluvioglaciaire_', 'T__till_'],
                       'MTQ — Banque de données géotechniques (BDG)')]:
        t = pyogrio.read_dataframe(os.path.join(base, f), read_geometry=False)
        for r in t.to_dict('records'):
            ref = txt(r['num_unique_du_site']); lon, lat = num(r['X']), num(r['Y'])
            if ref in vus or not dans(lon, lat): continue
            vus.add(ref); cs, a = ch_log(r, k); roc = oui(r['Roc'])
            if roc and cs: cs.append({'a': round(a, 2), 'b': None, 'c': 'u_R', 'd': 'Roc atteint à la base'})
            out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                        'properties': {'ref': ref, 'src_code': 'mtq', 'source': nom, 'tot': num(r['Total']), 'roc': {True: 'oui', False: 'non'}.get(roc),
                                       'prof_roc': round(a, 2) if roc else None, 'interp': 'interprété', 'compil': 'Logs MTQ interprétés (Caron), bassin de la Chaudière', '_log': cs}})
    print('Chaudière :', n0, 'logs de la compilation +', len(out) - n0, 'logs MTQ interprétés')
    return out


# ---------- 3. descriptions d'origine ----------
def couches_paires(r, cols, mode):
    """cols : [(col profondeur, col description)] ; mode 'haut' (profondeur du haut) ou 'bas' ou 'ep' (épaisseur)."""
    v = [(num(r.get(z)), txt(r.get(dc))) for z, dc in cols]
    v = [(z, dc) for z, dc in v if dc or z]
    out, a = [], 0.0
    for k, (z, dc) in enumerate(v):
        if not dc: continue
        if mode == 'haut': out.append((z if z is not None else a, None, dc))
        elif mode == 'bas':
            if z is None: continue
            out.append((a, z, dc)); a = z
        else:
            if not z: continue
            out.append((a, a + z, dc)); a += z
    return out


def hydro_bruts(src):
    """Descriptions d'origine des rapports hydrogéologiques (couche n : Descriptio, DZ_1 ; Descript_1, DZ_2 ; ... = épaisseurs)."""
    H = os.path.join(src, 'FORAGES_Hydrogeol_McCormack', 'McCormack_StFrancois')
    jeux = [(os.path.join(H, 'McCormak_StFrancois_18.shp'), NOM_SRC[8], '', 1.0),
            (os.path.join(H, 'McCormak_StFrancois_19.shp'), NOM_SRC[8], '', 1.0),
            (os.path.join(src, 'FORAGES_Hydrogeol_Simard', 'SHP', 'Forages_Simard.shp'), NOM_SRC[13], '', 0.3048),   # pieds
            (os.path.join(src, 'FORAGES_MDDEP', 'MDDEP_ST_FRANCOIS', 'FORAGES_MDDEP_2020', 'St_Francois_MDDEP_Compil.shp'), NOM_SRC[17], '__M_', 1.0)]
    out = []
    for f, nom, suf, k in jeux:
        d = pyogrio.read_dataframe(f).to_crs('EPSG:4326'); n0 = len(out)
        descs = ['Descriptio'] + [c for c in d.columns if re.match(r'Descri?p?t?_\d+$', c)]
        dzs = [c for c in d.columns if re.match(r'DZ_\d+' + re.escape(suf) + '$', c)]
        for g, r in zip(d.geometry, d.to_dict('records')):
            if g is None or not dans(g.x, g.y): continue
            r = dict(r); [r.__setitem__(z, (num(r[z]) or 0) * k) for z in dzs]
            cs = log_desc(couches_paires(r, list(zip(dzs, descs)), 'ep'))
            if oui(r.get('Roc')) and cs and not str(cs[-1]['c']).startswith('r'): cs.append({'a': cs[-1]['b'], 'b': None, 'c': 'r', 'd': 'Roc'})
            out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(g.x, 6), round(g.y, 6)]},
                        'properties': {'ref': txt(r['Nom__num_R']), 'src_code': 'hydro', 'source': nom, 'altitude': num(r.get('Altitude')),
                                       'feuillet': txt(r.get('SNRC')), 'roc': {True: 'oui', False: 'non'}.get(oui(r.get('Roc'))), 'interp': "description d'origine", '_log': cs}})
        print('Descriptions,', os.path.basename(f), ':', len(out) - n0)
    return out


def mtq_bruts(src):
    out = []
    t = pyogrio.read_dataframe(os.path.join(src, 'MTQ_STFRANCOIS', 'SHP', 'TRANSPORT_Qc_ORIGINAL_Final.shp'), read_geometry=False)
    paires = [(f'F{i}', f'F{i + 1}') for i in range(18, 112, 2) if f'F{i + 1}' in t.columns]
    for r in t.to_dict('records'):
        lon, lat = num(r['X']), num(r['Y'])
        if not dans(lon, lat): continue
        prof = num(r['Z_TOT']) or num(r['F16'])
        cs = log_desc(couches_paires(r, paires, 'haut'), prof)
        dt = txt(r.get('F6')); dt = dt[:10] if dt else None
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                    'properties': {'ref': ' '.join(x for x in [txt(r['F1']), ('S' + str(int(num(r['F4'])))) if num(r['F4']) else None] if x), 'src_code': 'mtq',
                                   'source': 'MTQ — ' + (txt(r['F5']) or 'sondages') + ' (fichier TRANSPORT-Qc)', 'localisation': ' — '.join(x for x in [txt(r['F2']), txt(r['F3'])] if x),
                                   'date': dt, 'altitude': num(r['F12']), 'prof': prof, 'interp': "description d'origine", '_log': cs}})
    n1 = len(out)
    t = pyogrio.read_dataframe(os.path.join(src, 'MTQ_CHAUDIERE', 'Donnees_Sources_forages MTQ', 'Forlog_simpBV.TAB'), read_geometry=False)
    dz = [c for c in t.columns if re.match(r'Dz_\d+$', c)]
    for r in t.to_dict('records'):
        lon, lat = num(r['Long']), num(r['Lat'])
        if not dans(lon, lat): continue
        cols = [(z, z.replace('Dz', 'Desc')) for z in dz]
        prof = num(r['Prof_max'])
        cs = log_desc(couches_paires(r, cols, 'bas'), prof)
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                    'properties': {'ref': f"{txt(r['Id'])} S{txt(r['Num_sond']) or ''}".strip(), 'src_code': 'mtq', 'source': 'MTQ — rapports de sondages (FORLOG)',
                                   'prof': prof, 'interp': "description d'origine", '_log': cs}})
    print('MTQ, descriptions :', n1, '(Saint-François) +', len(out) - n1, '(Chaudière)')
    return out


def menv_chaudiere(src):
    d = pd.read_excel(os.path.join(src, 'FORAGES_CHAUDIERE', 'forage_MENV_chau.xls'), sheet_name='Puits_Forages')
    out, cur = [], None
    t83 = Transformer.from_crs(26919, 4326, always_xy=True)
    def fermer():
        if cur and cur['_c']:
            p = cur['p']; p['_log'] = log_desc(cur['_c'], p.get('prof'))
            if p.get('prof_roc') is not None and p['_log'] and not any(str(c['c']).startswith('r') for c in p['_log']):
                p['_log'].append({'a': p['prof_roc'], 'b': p.get('prof'), 'c': 'r', 'd': 'Roc'})
            out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': cur['xy']}, 'properties': p})
    for r in d.to_dict('records'):
        x, y = num(r['x_UTM_nad_83']), num(r['y_UTM_nad_83'])
        if x is not None and y is not None:
            fermer(); lon, lat = t83.transform(x, y)
            if not dans(lon, lat): cur = None; continue
            dt = txt(r.get('date_forage')); dt = dt[:10] if dt else None
            cur = {'xy': [round(lon, 6), round(lat, 6)], '_c': [],
                   'p': {'ref': 'MENV ' + (txt(r['no_id']) or ''), 'src_code': 'hydro', 'source': 'Rapports hydrogéologiques du MENV/MDDEP (extraction 2007)',
                         'localisation': txt(r['municipalite']), 'date': dt, 'methode': txt(r['methode_forage']), 'prof': num(r['prof_forage(m)']),
                         'prof_roc': num(r['prof_roc(m)']), 'niveau': num(r['niv_statique(m)']), 'debit': num(r['debit_essai(m3/j)']),
                         'interp': "description d'origine", 'x_utm': x, 'y_utm': y, 'fuseau': 19}}
        if cur is not None and txt(r.get('materiel')):
            cur['_c'].append((num(r['prof_de(m)']), num(r['prof_a(m)']), txt(r['materiel'])))
    fermer()
    print('MENV Chaudière, descriptions :', len(out))
    return out


# ---------- 4. puits des États-Unis ----------
def usa(src):
    out, P = [], 0.3048
    base = os.path.join(src, 'FORAGES_USA', 'USA', 'USA', 'PuitsUSA')
    v = pyogrio.read_dataframe(os.path.join(base, 'Vermont', 'Private_Wells.shp'),
                               columns=['Town', 'WellReport', 'DateComple', 'WellDepth', 'YieldGPM', 'StaticWate', 'OverBurden', 'CasingLeng', 'WellUseCod', 'WellType', 'DrillingMe', 'LONGDD', 'LATDD']).to_crs('EPSG:4326')
    v = v.cx[EMPRISE_USA[0]:EMPRISE_USA[2], EMPRISE_USA[1]:EMPRISE_USA[3]]
    for g, r in zip(v.geometry, v.to_dict('records')):
        if g is None or g.is_empty: continue
        pr, ob = num(r['WellDepth']), num(r['OverBurden'])
        pr = pr * P if pr else None; ob = ob * P if ob is not None else None
        cs = []
        if ob is not None and pr:
            if ob > 0: cs.append({'a': 0, 'b': round(min(ob, pr), 2), 'c': 'q', 'd': 'Overburden (dépôts meubles)'})
            if pr > ob: cs.append({'a': round(ob, 2), 'b': round(pr, 2), 'c': 'r', 'd': 'Bedrock (roc)'})
        dt = txt(r.get('DateComple')); dt = dt[:10] if dt else None
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(g.x, 6), round(g.y, 6)]},
                    'properties': {'ref': txt(r['WellReport']) or txt(r['Town']), 'src_code': 'vermont', 'source': 'Vermont Agency of Natural Resources — Private Wells',
                                   'localisation': txt(r['Town']), 'date': dt, 'prof': round(pr, 2) if pr else None, 'prof_roc': round(ob, 2) if ob is not None else None,
                                   'debit_gpm': num(r['YieldGPM']), 'niveau': round(num(r['StaticWate']) * P, 2) if num(r['StaticWate']) is not None else None,
                                   'tubage': round(num(r['CasingLeng']) * P, 2) if num(r['CasingLeng']) else None, 'usage': txt(r['WellUseCod']), 'type': txt(r['WellType']),
                                   'methode': txt(r['DrillingMe']), 'interp': 'profondeurs converties de pieds en mètres', '_log': cs}})
    nv = len(out)
    m = pyogrio.read_dataframe(os.path.join(base, 'Maine', 'Profondeur', 'Maine_Puits_Profondeur.shp')).to_crs('EPSG:4326')
    for g, r in zip(m.geometry, m.to_dict('records')):
        if not dans(g.x, g.y, EMPRISE_USA): continue
        pr, ob = num(r['WELL_DEPTH']), num(r['OVERBURDEN'])
        pr = pr * P if pr else None; ob = ob * P if ob is not None else None
        cs = []
        if ob is not None and pr:
            if ob > 0: cs.append({'a': 0, 'b': round(min(ob, pr), 2), 'c': 'q', 'd': 'Overburden (dépôts meubles)'})
            if pr > ob: cs.append({'a': round(ob, 2), 'b': round(pr, 2), 'c': 'r', 'd': 'Bedrock (roc)'})
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(g.x, 6), round(g.y, 6)]},
                    'properties': {'ref': txt(r['WELLNO']), 'src_code': 'maine', 'source': 'Maine Geological Survey — Water Well Database', 'localisation': txt(r['WELL_LOCAT']),
                                   'prof': round(pr, 2) if pr else None, 'prof_roc': round(ob, 2) if ob is not None else None, 'debit_gpm': num(r['WELL_YIELD']),
                                   'usage': txt(r['WELL_USE']), 'type': txt(r['WELL_TYPE']), 'interp': 'profondeurs converties de pieds en mètres', '_log': cs}})
    print('USA :', nv, 'puits du Vermont,', len(out) - nv, 'du Maine (dans l\'emprise)')
    return out


# ---------- doublons ----------
def xy_m(feats):
    a = np.array([f['geometry']['coordinates'] for f in feats]) if feats else np.zeros((0, 2))
    return np.c_[a[:, 0] * 111320 * math.cos(math.radians(45.6)), a[:, 1] * 110950] if len(a) else a


def proches(a, b, r):
    """pour chaque point de a : indice du plus proche de b à moins de r m, sinon -1 (grille)."""
    res = np.full(len(a), -1)
    if not len(a) or not len(b): return res
    cell = {}
    for j, (x, y) in enumerate(b): cell.setdefault((int(x // r), int(y // r)), []).append(j)
    for i, (x, y) in enumerate(a):
        cx, cy, best = int(x // r), int(y // r), (r, -1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for j in cell.get((cx + dx, cy + dy), ()):
                    d = math.hypot(b[j][0] - x, b[j][1] - y)
                    if d < best[0]: best = (d, j)
        res[i] = best[1]
    return res


def main(src):
    interp = saint_francois(src) + chaudiere(src)
    bruts = hydro_bruts(src) + mtq_bruts(src) + menv_chaudiere(src)
    # 1) description d'origine à moins de 30 m d'un log interprété : jointe au log interprété (2e log de la fiche),
    #    ou log principal si la compilation n'a pas d'épaisseurs pour ce point ; elle n'est pas publiée à part.
    k = proches(xy_m(bruts), xy_m(interp), 30)
    # même référence (les coordonnées d'origine de McCormack sont décalées d'environ 230 m, NAD27) : jointure par nom d'abord
    cle = lambda s: re.sub(r'\W+', '', sansac(s or ''))
    par_ref = {}
    for j, f in enumerate(interp):
        p = f['properties']
        if (p.get('source_code') or '').startswith('Rapport G Simard') and p.get('id_coupe'):
            p['ref'] = 'Rapport G Simard 1970 ' + p['id_coupe']
        par_ref.setdefault(cle(p.get('ref')), j)
    for i, f in enumerate(bruts):
        j = par_ref.get(cle(f['properties'].get('ref')))
        if j is not None: k[i] = j
    xb, xi = xy_m(bruts), xy_m(interp); choix = {}
    for i, j in enumerate(k):
        if j < 0: continue
        dist = 0 if cle(bruts[i]['properties'].get('ref')) == cle(interp[j]['properties'].get('ref')) else math.hypot(*(xb[i] - xi[j]))
        if not bruts[i]['properties'].get('_log'): dist += 1000          # préférer une description qui a un log
        if j not in choix or dist < choix[j][0]: choix[j] = (dist, i)
    n_rempl = n_joint = 0
    for j, (_, i) in choix.items():
        pi, pb = interp[j]['properties'], bruts[i]['properties']
        if not pb.get('_log'): continue
        if pi.get('_log'):
            pi['strat_orig_json'] = json.dumps(pb['_log'], ensure_ascii=False, separators=(',', ':')); n_joint += 1
        else:
            for c in ('prof', 'prof_roc'): pi.pop(c, None)
            if not num(pi.get('tot')): pi.pop('tot', None)
            pi['_log'] = pb['_log']; pi['interp'] = "description d'origine (pas d'épaisseurs d'unités dans la compilation)"; n_rempl += 1
        pi['source_orig'] = pb['source'] + (' — ' + pb['ref'] if pb.get('ref') else '')
    print('Descriptions jointes à un log interprété :', n_joint, '; servant de log principal :', n_rempl, '; écartées (< 30 m) :', int((k >= 0).sum()))
    bruts = [f for f, j in zip(bruts, k) if j < 0]
    feats = interp + bruts
    # 2) doublons exacts internes (même point, même réf.)
    vu, uniq = set(), []
    for f in feats:
        c = (round(f['geometry']['coordinates'][0], 5), round(f['geometry']['coordinates'][1], 5), f['properties'].get('ref'))
        if c not in vu: vu.add(c); uniq.append(f)
    print('Doublons internes retirés :', len(feats) - len(uniq)); feats = uniq
    # 3) déjà publiés dans l'atlas (PACES, Shilts, SIGEOM) : même endroit (< 15 m) et même profondeur (± 1 m)
    pub = []
    for fn in ('forages_paces.geojson', 'forages_shilts.geojson', 'forages_sigeom.geojson'):
        pub += json.load(open(os.path.join(COUCHES, fn), encoding='utf-8'))['features']
    for f in feats: finir(f['properties'])
    k = proches(xy_m(feats), xy_m(pub), 15); garde = []
    for f, j in zip(feats, k):
        if j >= 0:
            p0, p1 = num(f['properties'].get('prof')), num(pub[j]['properties'].get('prof'))
            if p0 is not None and p1 is not None and abs(p0 - p1) <= 1: continue
        garde.append(f)
    print('Déjà publiés dans l\'atlas (écartés) :', len(feats) - len(garde)); feats = garde
    # 4) ordre : interprétés d'abord
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(COUCHES, 'forages_these.geojson'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    n = {}
    for f in feats: n[f['properties']['src_code']] = n.get(f['properties']['src_code'], 0) + 1
    print('forages_these.geojson :', len(feats), n)
    us = usa(src)
    for f in us: finir(f['properties'])
    import geopandas as gpd
    g = gpd.GeoDataFrame.from_features(us, crs='EPSG:4326')
    dest = os.path.join(COUCHES, 'usa.pmtiles')
    if os.path.exists(dest): os.remove(dest)
    pyogrio.write_dataframe(g.to_crs('EPSG:3857'), dest, driver='PMTiles', layer='usa',
                            dataset_options={'MINZOOM': 7, 'MAXZOOM': 14, 'MAX_SIZE': 4000000, 'MAX_FEATURES': 400000, 'NAME': 'usa', 'DESCRIPTION': 'Atlas PACES Estrie-Beauce'})
    maj_3d(feats, us)
    nu = {}
    for f in us: nu[f['properties']['src_code']] = nu.get(f['properties']['src_code'], 0) + 1
    print('usa.pmtiles :', len(us), nu)
    return n, nu


# ---------- vue 3D et coupes : ajout à data/3d/forages_3d.json ----------
SOURCES_3D = [('these_theses', 'Thèses et rapports — coupes et forages (compilation Caron)', '#6d4c41', ('theses',)),
              ('these_hydro', 'Rapports hydrogéologiques (McCormack, Simard, MENV/MDDEP)', '#00897b', ('hydro',)),
              ('these_mtq', 'Sondages géotechniques du MTQ', '#5c6bc0', ('mtq',)),
              ('usa', 'Puits du Vermont et du Maine', '#7f8c8d', ('vermont', 'maine'))]


def maj_3d(feats, us):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from forages_3d import facies
    F = facies(); dest = os.path.join(RACINE, 'data', '3d', 'forages_3d.json')
    J = json.load(open(dest, encoding='utf-8'))
    ids = {s[0] for s in SOURCES_3D} | {'usa_vermont', 'usa_maine'}
    garde = [k for k, s in enumerate(J['sources']) if s['id'] not in ids]
    remap = {k: n for n, k in enumerate(garde)}
    J['f'] = [[remap[f[0]]] + f[1:] for f in J['f'] if f[0] in remap]
    J['sources'] = [J['sources'][k] for k in garde]
    idx = {c[0]: i for i, c in enumerate(J['codes'])}

    def ci(c):
        if not c: c = '?'
        if c not in F and c != '?':
            b = re.sub(r'\d+$', '', c); c = b if b in F else ('r' if c[0] == 'r' else '?')
        if c not in idx:
            idx[c] = len(J['codes']); col, lib, u = F.get(c, ['#cfd8dc', 'Non codé', '']); J['codes'].append([c, col, lib, u])
        return idx[c]
    tous = feats + us
    for sid, nom, coul, code in SOURCES_3D:
        si = len(J['sources']); n = 0
        for f in tous:
            p = f['properties']
            if p.get('src_code') not in code or not p.get('strat_json'): continue
            cs = json.loads(p['strat_json']); prof = num(p.get('prof')) or num(p.get('tot'))
            segs = []
            for k, c in enumerate(cs):
                a0 = num(c.get('a')) or 0; b0 = num(c.get('b'))
                if b0 is None: b0 = num(cs[k + 1].get('a')) if k + 1 < len(cs) and num(cs[k + 1].get('a')) is not None else max(a0 + 2, prof or 0)
                if b0 <= a0: continue
                i = ci(c.get('c'))
                if segs and segs[-1] == i and abs(segs[-2] - a0) < 0.05: segs[-2] = round(b0, 1)
                else: segs += [round(a0, 1), round(b0, 1), i]
            if not segs: continue
            lon, lat = f['geometry']['coordinates'][:2]
            J['f'].append([si, round(lon, 5), round(lat, 5), round(max(prof or 0, segs[-2]), 1), None, None, str(p.get('ref') or ''), segs]); n += 1
        J['sources'].append({'id': sid, 'nom': nom, 'couleur': coul, 'n': n})
    json.dump(J, open(dest, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('forages_3d.json :', os.path.getsize(dest), 'octets ;', {s['id']: s['n'] for s in J['sources']})


if __name__ == '__main__':
    main(sys.argv[1])
