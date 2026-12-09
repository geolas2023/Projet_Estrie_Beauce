"""Coupes et forages de la CGC (Shilts et Smith) -> data/couches/forages_shilts.geojson

Usage : python tools/forages_shilts_vers_geojson.py Sharon_Shilts_GSC.shp Articles_Bill_2015.shp data/couches/forages_shilts.geojson

La source donne l'épaisseur (m) de chaque unité, sans ordre explicite : le log est reconstitué dans l'ordre
des colonnes de la table, qui suit l'ordre stratigraphique (du haut vers le bas). Codes « u_* » : voir FACIES
dans assets/couches.js (couleurs de la légende CGC).
"""
import json, math, re, sys
import pyogrio

UNITES = [('O', 'u_O'), ('C', 'u_C'), ('Ap', 'u_Ap'), ('AT', 'u_At'), ('MGd', 'u_MGd'), ('MGb', 'u_MGb'), ('Mga', 'u_MGa'),
          ('LGd', 'u_LGd'), ('LGb', 'u_LGb'), ('LGa', 'u_LGa'), ('GS', 'u_Gs'), ('GX', 'u_Gx'), ('Gxi', 'u_Gxi'), ('Gxt', 'u_GxT'),
          ('G', 'u_G'), ('T', 'u_T'), ('GH', 'u_GH'), ('TC', 'u_TC'), ('MASW', 'u_MASW'), ('PW_PT', 'u_PW')]


def num(v):
    try: v = float(v)
    except (TypeError, ValueError): return None
    return None if math.isnan(v) else round(v, 2)


def main(shp, shp_art, dest):
    d = pyogrio.read_dataframe(shp).to_crs('EPSG:4326')
    art = set(pyogrio.read_dataframe(shp_art).NOM.astype(str))
    feats = []
    for r in d.itertuples(index=False):
        a = 0.0; cs = []
        for col, code in UNITES:
            ep = num(getattr(r, col))
            if ep and ep > 0:
                cs.append({'a': round(a, 2), 'b': round(a + ep, 2), 'c': code}); a += ep
        roc = str(r.ROC or '').strip().lower() == 'oui'
        if roc: cs.append({'a': round(a, 2), 'b': None, 'c': 'u_R', 'd': 'Roc atteint à la base de la coupe'})
        nom = str(r.NOM)
        m = re.search(r'(19\d\d)', nom)
        p = {'ref': nom, 'src_code': 'CGC', 'localisation': (r.Localisati or None) if isinstance(r.Localisati, str) else None,
             'annee': m.group(1) if m else None, 'tot': num(r.TOT), 'prof': num(r.TOT), 'roc': 'oui' if roc else 'non',
             'prof_roc': round(a, 2) if roc else None, 'article2015': 'oui' if nom in art else None,
             'x_utm': num(r.X__m_), 'y_utm': num(r.Y__m_), 'fuseau': int(r.FUSEAU) if num(r.FUSEAU) else None, 'source': r.SOURCE,
             'strat_json': json.dumps(cs, ensure_ascii=False, separators=(',', ':')) if cs else None}
        feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(r.geometry.x, 6), round(r.geometry.y, 6)]},
                      'properties': {k: v for k, v in p.items() if v is not None}})
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(dest, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(feats), 'coupes,', sum(1 for f in feats if 'article2015' in f['properties']), 'citées dans les articles 2015')


if __name__ == '__main__':
    main(*sys.argv[1:4])
