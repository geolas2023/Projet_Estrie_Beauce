"""Forages pour la vue 3D et les coupes -> data/3d/forages_3d.json

Note : relancer ensuite tools/forages_these_vers_geojson.py, qui ajoute les forages de la thèse (FORAGES_DATAS) et les puits
du Vermont et du Maine à ce fichier.

Usage :
  python tools/forages_3d.py --sih Puits_SIH.gdb --emprise emprise.wkt

Lit data/couches/forages_paces.geojson, forages_sigeom.geojson et forages_shilts.geojson (déjà produits),
et les puits du SIH directement dans la géodatabase (mêmes règles que tools/forages_sih_sigeom.py ;
aucun champ personnel). Les couleurs des faciès sont lues dans FACIES de assets/couches.js (légende CGC).

Format compact :
  codes   : [[code, couleur, libellé, unité CGC], ...]
  sources : [{id, nom, couleur, n}, ...]
  f       : [[source, lon, lat, profondeur, azimut|null, plongée|null, référence, [a, b, i_code, a, b, i_code, ...]], ...]
            a, b : profondeurs le long du trou (m) ; i_code : index dans codes.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COUCHES = os.path.join(RACINE, 'data', 'couches')


def num(v):
    try: v = float(str(v).replace(',', '.'))
    except (TypeError, ValueError): return None
    return None if v != v else v


def facies():
    s = open(os.path.join(RACINE, 'assets', 'couches.js'), encoding='utf-8').read()
    t = {}
    for k, col, lib, u in re.findall(r"(\w+): \['([^']+)', '((?:[^'\\]|\\.)*)', '([^']*)'\]", s):
        t[k] = [col, lib.replace("\\'", "'"), u]
    return t


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--sih'); ap.add_argument('--emprise')
    ap.add_argument('--out', default=os.path.join(RACINE, 'data', '3d', 'forages_3d.json'))
    a = ap.parse_args()
    F = facies(); codes = []; idx = {}

    def ci(c):
        if not c: c = '?'
        if c not in F and c != '?':
            b = re.sub(r'\d+$', '', c)
            c = b if b in F else ('r' if c[0] == 'r' else '?')
        if c not in idx:
            idx[c] = len(codes); col, lib, u = F.get(c, ['#cfd8dc', 'Non codé', ''])
            codes.append([c, col, lib, u])
        return idx[c]

    sources, out = [], []

    def ajouter(sid, nom, couleur, feats, ref_k='ref', az=None, pl=None):
        si = len(sources); n = 0
        for f in feats:
            p = f['properties']
            try: cs = json.loads(p.get('strat_json') or '[]')
            except ValueError: cs = []
            if not cs: continue
            prof = num(p.get('prof')) or num(p.get('tot'))
            segs = []
            for k, c in enumerate(cs):
                a0 = num(c.get('a')) or 0; b0 = num(c.get('b'))
                if b0 is None: b0 = num(cs[k + 1].get('a')) if k + 1 < len(cs) and num(cs[k + 1].get('a')) is not None else max(a0 + 2, prof or 0)
                if b0 <= a0: continue
                i = ci(c.get('c'))
                if segs and segs[-1] == i and abs(segs[-2] - a0) < 0.05: segs[-2] = round(b0, 1)   # fusionner les couches identiques contiguës
                else: segs += [round(a0, 1), round(b0, 1), i]
            if not segs: continue
            lon, lat = f['geometry']['coordinates'][:2]
            out.append([si, round(lon, 5), round(lat, 5), round(prof or segs[-2], 1), num(p.get(az)) if az else None, num(p.get(pl)) if pl else None,
                        str(p.get(ref_k) or ''), segs]); n += 1
        sources.append({'id': sid, 'nom': nom, 'couleur': couleur, 'n': n})

    lire = lambda f: json.load(open(os.path.join(COUCHES, f)))['features']
    pac = lire('forages_paces.geojson')
    ajouter('paces_consultants', 'PACES — rapports de consultants', '#0a5a70', [f for f in pac if f['properties'].get('src_code') == 'Consultants'])
    ajouter('paces_mrn', 'PACES — rapports du MRN', '#e0a800', [f for f in pac if f['properties'].get('src_code') == 'MRN'])
    ajouter('shilts_cgc', 'CGC — coupes de Shilts et Smith', '#c0392b', lire('forages_shilts.geojson'))
    ajouter('sigeom', 'SIGEOM — forages au diamant', '#8e3b9e', lire('forages_sigeom.geojson'), az='azimut', pl='plongee')
    if a.sih:
        import shapely
        from forages_sih_sigeom import sih
        g = sih(a.sih, shapely.from_wkt(open(a.emprise).read()))
        feats = [{'geometry': {'coordinates': [pt.x, pt.y]}, 'properties': {'ref': r.cle, 'prof': r.prof if r.prof == r.prof else None, 'strat_json': r.strat_json if isinstance(r.strat_json, str) else None}}
                 for pt, r in zip(g.geometry, g.itertuples(index=False))]
        ajouter('sih', 'SIH — puits et forages (MELCCFP)', '#2b6cb0', feats)
    json.dump({'codes': codes, 'sources': sources, 'f': out}, open(a.out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(os.path.getsize(a.out), 'octets ;', {s['id']: s['n'] for s in sources}, ';', len(codes), 'codes')


if __name__ == '__main__':
    main()
