# Forages et puits de la base de données des rapports PACES Estrie (BD_Rapports_PACES-ESTRIE.xlsx) -> data/couches/forages_paces.geojson
# Feuilles lues : LocalisaObjet (localisation, objet, captage, infrastructure), TableStrati (stratigraphie),
# NiveauEau, Pompage, AireAlim ; listes de codes : en-tête de LocalisaObjet et libLithoCode (codes de faciès CGC).
# Les champs personnels (nom du propriétaire, adresse) ne sont pas exportés, comme pour l'atlas de la CMM.
# Usage : python tools/forages_paces_vers_geojson.py BD_Rapports_PACES-ESTRIE.xlsx data/couches/forages_paces.geojson
import json, math, re, sys, datetime as dt
import pandas as pd
from pyproj import Transformer

SRC, OUT = sys.argv[1], sys.argv[2]
x = pd.ExcelFile(SRC)
REF = re.compile(r'^ESTRIE-\d+')

def lignes(feuille):
    d = x.parse(feuille, header=None)
    i = d.index[d[0].astype(str).str.match(REF)]
    if not len(i): return [], d.iloc[:0]
    h = [str(v).strip() if isinstance(v, str) else None for v in d.iloc[i[0] - 1].tolist()]
    return h, d.loc[i[0]:][d.loc[i[0]:, 0].astype(str).str.match(REF)]

def val(v):
    if v is None or (isinstance(v, float) and math.isnan(v)): return None
    if isinstance(v, (pd.Timestamp, dt.datetime, dt.date)): return v.strftime('%Y-%m-%d')
    if isinstance(v, float): return round(v, 4)
    if isinstance(v, str): v = v.strip(); return v or None
    return v

# ---- listes de codes (paires code / libellé dans l'en-tête de LocalisaObjet) ----
l0 = x.parse('LocalisaObjet', header=None)
LIB = {}
for j, nom in enumerate(l0.iloc[0].tolist()):
    if isinstance(nom, str) and nom.lower().startswith('lib'):
        LIB[nom] = {str(c).strip(): str(t).strip() for c, t in zip(l0.iloc[1:30, j], l0.iloc[1:30, j + 1]) if pd.notna(c) and pd.notna(t)}
MAN = {  # codes sans liste dans le classeur
    'captage': {'Tubul': 'Puits tubulaire', 'Aut': 'Autre', 'SourceA': 'Source aménagée', 'Surf': 'Puits de surface'},
    'installation': {'Hydro': 'Forage hydrogéologique', 'Geoth': 'Forage géothermique', 'PuitsMun': 'Puits municipal', 'PuitsDom': 'Puits domestique',
                     'Pomp': 'Puits de pompage', 'Obs': "Puits d'observation", 'Piezo': 'Piézomètre', 'Geotech': 'Forage géotechnique'},
    'proprio': {'MUN': 'Municipal', 'PRI': 'Privé', 'AUT': 'Autre'},
    'nappe': {'Libre': 'Libre', 'Cap': 'Captive', 'SemiCap': 'Semi-captive', 'Art': 'Artésienne', 'Inc': 'Inconnue'},
}
def dec(lib, code):
    c = val(code)
    if c is None: return None
    t = (LIB.get(lib) or MAN.get(lib) or {}).get(str(c))
    return f'{t} ({c})' if t and t != c else str(c)

lc = x.parse('libLithoCode', header=None).iloc[2:, :2].dropna()
FACIES = {str(a).strip(): str(b).strip() for a, b in zip(lc[0], lc[1])}
FACIES.update({'r': 'Roc', 'q': 'Dépôts meubles (non précisé)', 'Vd': 'Vide'})

# ---- localisation ----
H, D = lignes('LocalisaObjet')
qc = Transformer.from_crs(32198, 4326, always_xy=True)
col = {h: k for k, h in enumerate(H) if h}
def c(r, nom, k=None): return val(r[col[nom]] if k is None else r[k])
objets = {}
for _, r in D.iterrows():
    ref = r[0].strip(); X, Y = c(r, 'X Nad83'), c(r, 'Y Nad83')
    if X is None or Y is None or c(r, 'Type coordonnées') != 'QcLamb83': continue
    lon, lat = qc.transform(float(X), float(Y))
    nom_obj = c(r, 'Nom Objet (mettre nom proprio si aucun)')
    if nom_obj and not re.match(r'^[A-Z]{1,6}[- ]?\d[\w-]*$|^Puits\s*(#|n°|no\b|\d|municipal)', str(nom_obj), re.I): nom_obj = None   # nom de personne -> retiré
    p = {
        'ref': ref, 'nom': nom_obj,
        'type': {'PUITS': 'Puits', 'TROU': 'Forage ou sondage (trou non aménagé)', 'PIEZO': 'Piézomètre', 'SOURC': 'Source', 'AFFL': 'Affleurement'}.get(c(r, 'Type Observation'), c(r, 'Type Observation')),
        'source': dec('lib_src_donnees', c(r, 'Source des données')), 'src_code': c(r, 'Source des données'), 'rapport': c(r, 'Accession number End Note'),
        'compilateur': dec('libCompil', c(r, 'Compilateur')),
        'ville': c(r, 'Municipalité'),
        'coord_source': dec('libScrTypeCoord', c(r, 'Source des coordonnées')),
        'captage': dec('captage', c(r, 'Type Captage')), 'installation': dec('installation', c(r, 'Type Installation')),
        'utilisation': dec('libCaptUtil', c(r, 'Utilisation')), 'proprio': dec('proprio', c(r, 'Type proprio')),
        'aquifere': dec('libCaptAquifere', c(r, 'Aquifère')), 'nappe': dec('nappe', c(r, 'Nappe')),
        'aqueduc': {'o': 'oui', 'n': 'non'}.get(c(r, 'Relié à un aqueduc (o/n)')),
        'methode': dec('libInfraMetFor', c(r, 'Méthode de forage')), 'prof': c(r, 'Prof. (m)'), 'diam_cm': c(r, None, 25),
        'massif': {'o': 'oui', 'n': 'non'}.get(c(r, 'Massif filtrant (o/n)')), 'annee': c(r, 'Date construction (aaaa)'),
        'puisatier': c(r, 'No ou Nom du puisatier'),
        'venues_eau': '; '.join(filter(None, [c(r, None, 30) and f'{c(r, None, 30)} m', c(r, None, 31)])) or None,
        'crepine': dec('libInfraCrep', c(r, 'Type Crépine')), 'crepine_bas': c(r, 'Profondeur Bas crépine pr sol(m)'),
        'crepine_long': c(r, 'Long. Totale crépine (m)'), 'crepine_roc': c(r, 'Long. dans roc (m)'), 'crepine_diam': c(r, None, 36),
        'crepine_note': c(r, None, 37), 'margelle': dec('libMargType', c(r, 'Type Margelle')), 'margelle_h': c(r, 'Haut sol (m)'),
        'tubage': c(r, 'Longueur du tubage (m)'), 'notes': c(r, 'Notes'), 'x_qc': round(float(X), 1), 'y_qc': round(float(Y), 1),
    }
    if isinstance(p['annee'], float): p['annee'] = int(p['annee'])
    objets[ref] = {'lonlat': (round(lon, 6), round(lat, 6)), 'p': p}

# ---- stratigraphie ----
t = x.parse('TableStrati', header=None)
t = t[t[0].astype(str).str.match(REF)]
for ref, g in t.groupby(0, sort=False):
    o = objets.get(ref.strip())
    if not o: continue
    couches = []
    for _, r in g.iterrows():
        a, b = val(r[2]), val(r[3])
        try: a = float(a)
        except (TypeError, ValueError): a = None
        try: b = float(b)
        except (TypeError, ValueError): b = None
        code = (val(r[4]) or '').replace('-', '_').split(' ')[0].split('&')[0].strip() or None
        code2 = val(r[5])
        m = val(r[1]); m = m if isinstance(m, str) and not m.isdigit() else None
        couches.append({'a': a, 'b': b, 'c': code, 'c2': code2, 'm': m, 'd': val(r[6])})
    couches.sort(key=lambda k: (k['a'] is None, k['a'] or 0))
    o['p']['strat_json'] = json.dumps([{k: v for k, v in cc.items() if v is not None} for cc in couches], ensure_ascii=False)
    roc = [cc['a'] for cc in couches if cc['c'] and cc['c'].startswith('r') and cc['a'] is not None]
    if roc: o['p']['prof_roc'] = min(roc)
    fond = max([cc['b'] or cc['a'] or 0 for cc in couches] + [0])
    o['p']['prof_strat'] = fond
    if o['p']['prof'] is None and fond: o['p']['prof'] = fond
    o['p']['ep_dm'] = o['p'].get('prof_roc')
    o['p']['n_couches'] = len(couches)

# ---- niveaux d'eau, pompage, aire d'alimentation ----
H, N = lignes('NiveauEau')
for ref, g in N.groupby(0):
    o = objets.get(ref.strip())
    if not o: continue
    m = [f"{val(r[7])} m ({val(r[3]) or 'date inconnue'})" for _, r in g.iterrows() if val(r[7]) is not None]
    if m: o['p']['niveau'] = ' ; '.join(m)
H, P = lignes('Pompage')
for ref, g in P.groupby(0):
    o = objets.get(ref.strip())
    if not o: continue
    es = []
    for _, r in g.iterrows():
        parts = [f'débit {val(r[7]) * 1000:.2f} L/s' if isinstance(val(r[7]), (int, float)) and val(r[7]) else None,
                 f'durée {val(r[6])} h' if val(r[6]) is not None else None,
                 f'T = {val(r[16]):.2e} m²/s' if isinstance(val(r[16]), (int, float)) and val(r[16]) else None,
                 f'K = {val(r[17]):.2e} m/s' if isinstance(val(r[17]), (int, float)) and val(r[17]) else None,
                 f'niv. statique {val(r[8])} m' if val(r[8]) is not None else None]
        es.append(', '.join(filter(None, parts)))
    es = [e for e in es if e]
    if es: o['p']['essais'] = ' | '.join(es)
H, A = lignes('AireAlim')
for _, r in A.iterrows():
    o = objets.get(str(r[0]).strip())
    if o and isinstance(val(r[2]), (int, float)): o['p']['k_aire'] = f'{val(r[2]):.2e} m/s'

feat = [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': list(o['lonlat'])},
         'properties': {k: v for k, v in o['p'].items() if v is not None}} for o in objets.values()]
json.dump({'type': 'FeatureCollection', 'features': feat}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(feat), 'points ;', sum('strat_json' in f['properties'] for f in feat), 'avec stratigraphie')
