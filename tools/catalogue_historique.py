import json, re, sys, os
prog = json.load(open(sys.argv[1])); dispo = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None
LIEUX = {"RivPrairieKahnawake": "Rivière-des-Prairies à Kahnawake", "entreSTLamb_Bross": "Entre Saint-Lambert et Brossard",
         "PontJC": "Pont Jacques-Cartier", "MHM": "Mercier–Hochelaga-Maisonneuve", "PET": "Pierre-Elliott-Trudeau",
         "Aut40": "A-40", "Aut13": "A-13", "Aut19": "A-19", "PieIX": "Pie-IX", "PieIx": "Pie-IX", "Indistriel": "Industriel",
         "BordduLac": "Bord-du-Lac", "MonteeLiesse": "Montée-de-Liesse", "MonteLiesse": "Montée-de-Liesse", "IleVisitation": "Île-de-la-Visitation",
         "StJoseph": "Saint-Joseph", "St_Joseph": "Saint-Joseph", "BrockNord": "Brock Nord", "6eAv": "6e Avenue", "8eAv": "8e Avenue"}
def joli(c):
    n = c['nom']
    s = re.sub(r"_(tif|jpg)(_1)?$", "", n, flags=re.I)
    s = re.sub(r"^(T|Mosa|MOSA_|Mosaique_)(?=\d{4}|_)", "", s)
    s = re.sub(r"_(GeoRef|georeferencee)(_[Cc]orrect|_passable)?|_(Correct|passable)$", "", s)
    s = re.sub(r"_(TPSpline|ThinPSpline|Thin_plate_spline|Thin|POLY2|Polynominal2|Lanczos|CubicBS\w*|CBSpline\d+|CROP|moinsEau|tif|0)(?=_|$)", "", s)
    s = re.sub(r"_+(\d{4})(_|$)", r" \1 ", s)
    for k, v in LIEUX.items(): s = re.sub(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", v, s)
    s = s.replace("___", " — ").replace("_", " ")
    s = re.sub(r"\s+", " ", s).strip(" -—")
    if c.get('annee'): s = re.sub(r"(^|\s)%d(\s|$)" % c['annee'], " ", s).strip()
    m = re.match(r"^(A\d{4,5})\s+(\d{3})", s)
    if m: s = "Photo aérienne %s-%s" % (m.group(1), m.group(2)) + s[m.end():]
    s = re.sub(r"\bEsthetique Demi Reso test6\b", "(demi-résolution)", s)
    s = s.replace("tiers de la resolution des originaux", "(tiers de la résolution)")
    s = s.replace("Island of Montreal Murray", "Île de Montréal (Murray)").replace("RiverFront Montreal Downton", "Front fluvial de Montréal (Downton)")
    s = s.replace("Sitwell Jervois", "Plan Sitwell et Jervois").replace("Mosaique", "Mosaïque")
    if re.match(r"^(Mosa|MOSA)(?!ique)", n) and not s.lower().startswith("mosa"): s = "Mosaïque — " + s
    return s[0].upper() + s[1:] if s else n
COMPOSITES = {'T1947_parc_nature_Industriel_PieIx_Gouin_GeoRef_correct','T1947_Indistriel_PieIX_Aut40_Aut19_GeoRef_Correct','T1947_Gouin_PieIX_Aut19_IleVisitation_GeoRef_correct','T1947_Aut19_Aut40_Acadie_Gouin_GeoRef_correct'}
TITRES = {
 'T1947_Dolines_Authion_Lepailleur_Fleuve_Vimont_Correct': "Dolines — Authion, Lepailleur, fleuve, Vimont",
 'T1958_Dolines_Authion_Lepailleur_Fleuve_Vimont_passable': "Dolines — Authion, Lepailleur, fleuve, Vimont",
 'T1962_Mosaique_Est_Montreal_Esthetique_Demi_Reso_test6': "Mosaïque de l'est de Montréal (demi-résolution)",
 'T1954_MonteeLiesse_BrockNord_StJoseph_BordduLac_GeoRef_Correct': "Montée-de-Liesse, Brock Nord, Saint-Joseph, Bord-du-Lac",
 'T1954_Cedar_Fleuve_8eAv_Lapierre_GeoRef_Correct': "Cedar, fleuve, 8e Avenue, Lapierre",
 'T1954_BrockNord_6eAv_Fleuve_St_Joseph_GeoRef_Correct': "Brock Nord, 6e Avenue, fleuve, Saint-Joseph",
 'T1954_Aut40_Sherbrooke_Lapierre_MonteLiesse_GeoRef_Correct': "A-40, Sherbrooke, Lapierre, Montée-de-Liesse",
 'T1954_Aut13_Acadie_Aut40_MonteeLiesse_GeoRef_Correct': "A-13, Acadie, A-40, Montée-de-Liesse",
 'T1947_Shops_Angus_Vieux_Rosemont_GeoRef_Correct': "Shops Angus et Vieux-Rosemont",
 'T1930_Bourret_Lansdowne_Angrignon_Avon_GeoRef_Correct': "Bourret, Lansdowne, Angrignon, Avon",
 'T1954_Bois_de_la_Reparation_GeoRef_correct': "Bois-de-la-Réparation",
 'T1947_Sherbrooke_Dickson_Hochelaga_Viau_GeoRef_passable': "Sherbrooke, Dickson, Hochelaga, Viau",
 'T1947_parc_nature_Industriel_PieIx_Gouin_GeoRef_correct': "Parc-nature, Industriel, Pie-IX, Gouin",
 'T1947_Indistriel_PieIX_Aut40_Aut19_GeoRef_Correct': "Industriel, Pie-IX, A-40, A-19",
 'T1947_Gouin_PieIX_Aut19_IleVisitation_GeoRef_correct': "Gouin, Pie-IX, A-19, Île-de-la-Visitation",
 'T1947_Aut19_Aut40_Acadie_Gouin_GeoRef_correct': "A-19, A-40, Acadie, Gouin",
 'T1869_Sitwell_Jervois_georeferencee': "Plan de Sitwell et Jervois",
}
cartes = []
for c in prog['cartes']:
    if dispo is not None and c['fichier'] not in dispo: continue
    if not (44 < c['bounds'][1] < 47 and -80 < c['bounds'][0] < -70): continue  # non géoréférencée
    q = 'passable' if 'passable' in c['nom'] else ('correct' if re.search('correct', c['nom'], re.I) else None)
    cartes.append({"id": c['id'], "titre": TITRES.get(c['id']) or joli(c), "annee": c['annee'], "fichier": c['fichier'], "bounds": c['bounds'],
                   "pixel_m": c['pixel_m'], "minzoom": c['minzoom'], "maxzoom": c['maxzoom'], "octets": c['octets'],
                   **({"qualite": "géoréf. " + q} if q else {})})
    if not c.get('nodata_auto') and c['nom'].startswith('T1947_') and c['annee'] == 1947 and 'GeoRef' in c['nom'] and c['id'] in COMPOSITES:
        cartes[-1]['qualite'] = 'composite (photo 1947 sur imagerie récente)'
json.dump({"base_url": sys.argv[2], "cartes": cartes}, sys.stdout, ensure_ascii=False, indent=1)
