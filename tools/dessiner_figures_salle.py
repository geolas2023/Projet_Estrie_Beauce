"""Redessine en SVG, en français, trois figures de la thèse d'O. Caron (UQAM, 2013) pour la salle de lecture :
 - le cadre lithostratigraphique des vallées appalachiennes avec les âges IRSL (d'après la figure 5.15) ;
 - la coupe de New Mexico, rivière Eaton Nord (d'après la figure 2.27 A) ;
 - la coupe de la Fruiterie, rivière Coaticook (d'après la figure 5.6).
Les unités, les épaisseurs et les âges sont ceux des figures d'origine ; seuls le dessin et la langue changent.

Usage : python tools/dessiner_figures_salle.py data/salle/gayhurst"""
import os, sys

POLICE = "Inter, 'Helvetica Neue', Arial, sans-serif"
ENCRE, GRIS, PALE = '#1d2b33', '#5b6b73', '#8a989f'

# Couleurs des unités (mêmes teintes que la légende de la thèse)
COUL = {
    'org': '#5b4636', 'alluv': '#e9e4d4', 'memph': '#d9d3ec', 'till': '#ffffff',
    'f3': '#6b3fa0', 'f2': '#f4e04d', 'f1t': '#3346a8', 'f1o': '#e07b2a',
    'chaud': '#f1f3f4', 'massa': '#cfe3c4', 'johnv': '#eceff1', 'prej': '#f3e3c3', 'roc': '#c9c9c9',
}


def motifs():
    """Motifs de remplissage (till, sable, varves, graviers...)."""
    return f'''
  <pattern id="till" width="34" height="30" patternUnits="userSpaceOnUse">
    <rect width="34" height="30" fill="#fff"/>
    <path d="M6 12 l5 -8 l5 8 z M22 27 l5 -8 l5 8 z" fill="none" stroke="{ENCRE}" stroke-width="1.4"/>
  </pattern>
  <pattern id="tillgris" width="34" height="30" patternUnits="userSpaceOnUse">
    <rect width="34" height="30" fill="{COUL['chaud']}"/>
    <path d="M6 12 l5 -8 l5 8 z M22 27 l5 -8 l5 8 z" fill="{GRIS}" stroke="{GRIS}" stroke-width="1"/>
  </pattern>
  <pattern id="tillnoir" width="34" height="30" patternUnits="userSpaceOnUse">
    <rect width="34" height="30" fill="{COUL['johnv']}"/>
    <path d="M6 12 l5 -8 l5 8 z M22 27 l5 -8 l5 8 z" fill="{ENCRE}"/>
  </pattern>
  <pattern id="sable" width="14" height="14" patternUnits="userSpaceOnUse">
    <rect width="14" height="14" fill="#fbf6e6"/>
    <circle cx="3" cy="4" r="1.1" fill="{GRIS}"/><circle cx="10" cy="10" r="1.1" fill="{GRIS}"/>
  </pattern>
  <pattern id="sablelamine" width="18" height="16" patternUnits="userSpaceOnUse">
    <rect width="18" height="16" fill="#fbf6e6"/>
    <circle cx="4" cy="4" r="1.1" fill="{GRIS}"/><circle cx="13" cy="4" r="1.1" fill="{GRIS}"/>
    <path d="M1 11 h7 M10 11 h7" stroke="{GRIS}" stroke-width="1.2"/>
  </pattern>
  <pattern id="sabledeforme" width="46" height="40" patternUnits="userSpaceOnUse">
    <rect width="46" height="40" fill="#fbf6e6"/>
    <circle cx="6" cy="6" r="1.2" fill="{ENCRE}"/><circle cx="30" cy="22" r="1.2" fill="{ENCRE}"/><circle cx="16" cy="34" r="1.2" fill="{ENCRE}"/>
    <path d="M4 22 q6 -9 12 -2 M26 8 q5 8 12 1 M32 34 q4 -6 10 -1" fill="none" stroke="{ENCRE}" stroke-width="1.3"/>
  </pattern>
  <pattern id="sablejaune" width="14" height="14" patternUnits="userSpaceOnUse">
    <rect width="14" height="14" fill="{COUL['f2']}"/>
    <circle cx="3" cy="4" r="1.1" fill="{ENCRE}"/><circle cx="10" cy="10" r="1.1" fill="{ENCRE}"/>
  </pattern>
  <pattern id="varves" width="20" height="7" patternUnits="userSpaceOnUse">
    <rect width="20" height="7" fill="{COUL['f1t']}"/>
    <path d="M0 2 h20" stroke="#9fb0ff" stroke-width="1.2"/>
  </pattern>
  <pattern id="varvesf3" width="20" height="6" patternUnits="userSpaceOnUse">
    <rect width="20" height="6" fill="{COUL['f3']}"/>
    <path d="M0 2 h20" stroke="#cdb5f0" stroke-width="1"/>
  </pattern>
  <pattern id="varvesgris" width="20" height="7" patternUnits="userSpaceOnUse">
    <rect width="20" height="7" fill="#eef0f7"/>
    <path d="M0 2 h20" stroke="{GRIS}" stroke-width="1.2"/>
  </pattern>
  <pattern id="memph" width="20" height="9" patternUnits="userSpaceOnUse">
    <rect width="20" height="9" fill="{COUL['memph']}"/>
    <path d="M0 3 h20" stroke="#8f86b8" stroke-width="1.1"/>
  </pattern>
  <pattern id="gravier" width="26" height="22" patternUnits="userSpaceOnUse">
    <rect width="26" height="22" fill="{COUL['f1o']}"/>
    <ellipse cx="6" cy="6" rx="3.6" ry="2.6" fill="none" stroke="#5a2a07" stroke-width="1.3"/>
    <ellipse cx="18" cy="15" rx="3" ry="2.2" fill="none" stroke="#5a2a07" stroke-width="1.3"/>
    <circle cx="19" cy="4" r="1.2" fill="#5a2a07"/><circle cx="7" cy="17" r="1.2" fill="#5a2a07"/>
  </pattern>
  <pattern id="sablegravier" width="26" height="22" patternUnits="userSpaceOnUse">
    <rect width="26" height="22" fill="#f4b27a"/>
    <circle cx="5" cy="5" r="1.1" fill="#5a2a07"/><circle cx="14" cy="9" r="1.1" fill="#5a2a07"/><circle cx="22" cy="4" r="1.1" fill="#5a2a07"/>
    <ellipse cx="9" cy="17" rx="2.6" ry="1.9" fill="none" stroke="#5a2a07" stroke-width="1.2"/>
    <circle cx="20" cy="17" r="1.1" fill="#5a2a07"/>
  </pattern>
  <pattern id="graviergris" width="26" height="22" patternUnits="userSpaceOnUse">
    <rect width="26" height="22" fill="{COUL['massa']}"/>
    <ellipse cx="6" cy="6" rx="3.6" ry="2.6" fill="none" stroke="#3f5a33" stroke-width="1.2"/>
    <circle cx="19" cy="14" r="1.2" fill="#3f5a33"/><circle cx="9" cy="17" r="1.1" fill="#3f5a33"/>
  </pattern>
  <pattern id="graviersable" width="26" height="22" patternUnits="userSpaceOnUse">
    <rect width="26" height="22" fill="{COUL['prej']}"/>
    <ellipse cx="7" cy="7" rx="3.4" ry="2.4" fill="none" stroke="#7a5a22" stroke-width="1.2"/>
    <circle cx="19" cy="15" r="1.2" fill="#7a5a22"/>
  </pattern>
  <pattern id="eboulis" width="12" height="12" patternUnits="userSpaceOnUse">
    <rect width="12" height="12" fill="#f3f3f3"/>
    <path d="M0 12 L12 0" stroke="#b5bcc0" stroke-width="1.2"/>
  </pattern>
  <pattern id="roc" width="16" height="16" patternUnits="userSpaceOnUse">
    <rect width="16" height="16" fill="{COUL['roc']}"/>
    <path d="M0 16 L16 0 M-4 4 L4 -4 M12 20 L20 12" stroke="#8e8e8e" stroke-width="1.4"/>
  </pattern>
  <pattern id="tourbe" width="14" height="8" patternUnits="userSpaceOnUse">
    <rect width="14" height="8" fill="{COUL['org']}"/><path d="M0 4 h6" stroke="#8c7563" stroke-width="1.5"/>
  </pattern>
'''


def svg(w, h, corps):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="{POLICE}" fill="{ENCRE}">\n<defs>{motifs()}</defs>\n'
            f'<rect width="{w}" height="{h}" fill="#fff"/>\n{corps}\n</svg>\n')


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def texte(x, y, s, taille=20, poids=400, ancre='start', coul=ENCRE, style=''):
    return (f'<text x="{x}" y="{y}" font-size="{taille}" font-weight="{poids}" text-anchor="{ancre}" '
            f'fill="{coul}"{" font-style=%s" % chr(34) + style + chr(34) if style else ""}>{esc(s)}</text>')


def lignes(x, y, ls, taille=18, interligne=1.3, **kw):
    return '\n'.join(texte(x, y + i * taille * interligne, l, taille, **kw) for i, l in enumerate(ls))


def colonne(x, largeur, haut, bas_px, unites, echelle):
    """Dessine une colonne : unites = [(epaisseur, motif, titre, [description], accolade)]"""
    out, y = [], haut
    for ep, motif, _t, _d, _a in unites:
        hpx = ep * echelle
        out.append(f'<rect x="{x}" y="{y:.1f}" width="{largeur}" height="{hpx:.1f}" fill="url(#{motif})" stroke="{ENCRE}" stroke-width="1.6"/>')
        y += hpx
    return '\n'.join(out), y


# ---------------------------------------------------------------- coupe de New Mexico (figure 2.27 A)
def coupe_new_mexico():
    W, H = 1500, 1660
    top, ech, x, lg = 190, 25.5, 300, 170
    # profondeurs lues sur la figure 2.27 A (en m sous le sommet de la coupe)
    U = [
        (0, 3.3, 'sable', 'memph'), (3.3, 7.6, 'sablelamine', 'memph'),
        (7.6, 21.5, 'till', 'till'),
        (21.5, 24.0, 'sablelamine', 'gay'), (24.0, 33.7, 'sabledeforme', 'gay'),
        (33.7, 38.0, 'sable', 'gay'), (38.0, 44.8, 'sablelamine', 'gay'), (44.8, 47.4, 'varvesgris', 'gay'),
    ]
    c = []
    c.append(texte(60, 70, 'Coupe de New Mexico, rivière Eaton Nord', 40, 800))
    c.append(texte(60, 112, "Formation de Gayhurst sous le Till de Lennoxville · sommet de la coupe vers 314 m d'altitude", 21, 400, coul=GRIS))
    # échelle verticale
    for m in range(0, 51, 5):
        yy = top + m * ech
        if m > 48:
            break
        c.append(f'<line x1="{x-18}" y1="{yy}" x2="{x-4}" y2="{yy}" stroke="{ENCRE}" stroke-width="1.5"/>')
        c.append(texte(x - 26, yy + 7, str(m), 19, 600, 'end'))
    c.append(f'<line x1="{x-4}" y1="{top}" x2="{x-4}" y2="{top+48*ech}" stroke="{ENCRE}" stroke-width="1.5"/>')
    c.append(f'<text transform="translate({x-92},{top+24*ech}) rotate(-90)" font-size="20" font-weight="600" text-anchor="middle">Profondeur sous le sommet (m)</text>')
    for a, b, motif, _ in U:
        c.append(f'<rect x="{x}" y="{top+a*ech:.1f}" width="{lg}" height="{(b-a)*ech:.1f}" fill="url(#{motif})" stroke="{ENCRE}" stroke-width="1.4"/>')
    # surface de cisaillement et galets de silt (figure d'origine)
    ys = top + 33.7 * ech
    c.append(f'<path d="M{x-14} {ys+8} q{lg/2} -26 {lg+30} -18" fill="none" stroke="{ENCRE}" stroke-width="2.4"/>')
    c.append(f'<path d="M{x+lg+16} {ys-14} l14 -3 l-9 11 z" fill="{ENCRE}"/>')
    for d in (26.7, 31.6):
        c.append(f'<ellipse cx="{x+lg*0.42}" cy="{top+d*ech}" rx="9" ry="6" fill="{ENCRE}" transform="rotate(-20 {x+lg*0.42} {top+d*ech})"/>')
    # bande des faciès de la Formation de Gayhurst (d'après la figure 5.6)
    for a, b, coul, nom in ((21.5, 36.8, COUL['f2'], 'II'), (36.8, 47.4, COUL['f1t'], 'I')):
        c.append(f'<rect x="{x+lg+6}" y="{top+a*ech:.1f}" width="22" height="{(b-a)*ech:.1f}" fill="{coul}" stroke="{ENCRE}" stroke-width="1.2"/>')
        c.append(texte(x + lg + 17, top + (a + b) / 2 * ech + 7, nom, 18, 800, 'middle', ENCRE if nom == 'II' else '#fff'))
    # échantillon de luminescence : sables fins, 15 m sous le contact avec le till
    ye = top + 36.5 * ech
    c.append(f'<circle cx="{x+lg*0.7}" cy="{ye}" r="8" fill="#c0392b" stroke="#fff" stroke-width="2"/>')
    c.append(f'<line x1="{x+lg*0.7}" y1="{ye}" x2="{x-14}" y2="{ye}" stroke="#c0392b" stroke-width="2"/>')
    c.append(lignes(x - 22, ye - 2, ['Luminescence', '≈ 50 ka'], 17, ancre='end', coul='#9b2c20', poids=700))
    # éboulis à la base
    yb = top + 47.4 * ech
    c.append(f'<rect x="{x}" y="{yb}" width="{lg}" height="34" fill="url(#eboulis)" stroke="{ENCRE}" stroke-width="1.4" stroke-dasharray="6 4"/>')
    c.append(texte(x + lg / 2, yb + 24, 'éboulis', 17, 600, 'middle', GRIS))
    c.append(f'<path d="M{x+lg+30} {yb+6} l9 0 l-4.5 8 z" fill="{ENCRE}"/>')
    c.append(texte(x + lg + 48, yb + 15, 'niveau de la rivière ; Till de Chaudière ? en dessous', 18, 500, coul=GRIS))
    # accolades des formations
    def accolade(a, b, titre, sous, coul):
        y0, y1 = top + a * ech, top + b * ech
        xa = x + lg + 44
        out = [f'<path d="M{xa} {y0+4} h12 v{(y1-y0)-8} h-12" fill="none" stroke="{coul}" stroke-width="3"/>']
        out.append(texte(xa + 30, (y0 + y1) / 2 - (len(sous) * 13) + 6, titre, 26, 800, coul=coul))
        out.append(lignes(xa + 30, (y0 + y1) / 2 - (len(sous) * 13) + 38, sous, 18, coul=GRIS))
        return '\n'.join(out)
    c.append(accolade(0, 7.6, 'Formation de Memphrémagog', ['Sables puis silts et sables lités du lac', 'glaciaire tardif (fin de la déglaciation)'], '#5a4f8f'))
    c.append(accolade(7.6, 21.5, 'Till de Lennoxville', ['Plus de 10 m ; argileux à la base, plus caillouteux', 'au sommet. Fabrique vers le SE ; calcaire fossilifère', "du lac Aylmer, roches ultramafiques, rares roches", 'du Bouclier (Hardy, 1997 ; Rameseder, 2001)'], ENCRE))
    c.append(accolade(21.5, 47.4, 'Formation de Gayhurst', ['Plus de 25 m de silts et de sables fins interstratifiés :', "• au sommet, sables et silts à litage parallèle ;", "• au milieu, sables fins très bien triés, lamines de silt,", "  figures de charge et d'expulsion d'eau, fortes", "  déformations (lit mobile sous le glacier ?) ;", "• à la base, silt gris d'apparence massive et rythmites.", "Mise en place en position prodeltaïque, pendant la", "montée du lac (sommet vers 300 m, sous le niveau 370 m).", "Âge de luminescence d'environ 50 ka sur les sables", "fins (Lamothe et al., 2000).", "Bande colorée : faciès II (sables) et faciès I (rythmites),", "selon la corrélation de la figure 5.6."], '#b8860b'))
    # légende
    ly = 1480
    leg = [('sable', 'Sable'), ('sablelamine', 'Sable et silt lités'), ('sabledeforme', 'Sable fin déformé'),
           ('varvesgris', 'Silt et argile rythmés'), ('till', 'Till')]
    for i, (m, t) in enumerate(leg):
        lx = 60 + (i % 3) * 470
        yy = ly + (i // 3) * 46
        c.append(f'<rect x="{lx}" y="{yy}" width="46" height="30" fill="url(#{m})" stroke="{ENCRE}" stroke-width="1.2"/>')
        c.append(texte(lx + 60, yy + 22, t, 19))
    c.append(f'<path d="M{60} {ly+112} q20 -10 46 -4" fill="none" stroke="{ENCRE}" stroke-width="2.4"/>')
    c.append(texte(120, ly + 116, 'Surface de cisaillement', 19))
    c.append(f'<ellipse cx="{560+23}" cy="{ly+106}" rx="9" ry="6" fill="{ENCRE}"/>')
    c.append(texte(620, ly + 116, 'Galet ou boule de silt', 19))
    c.append(texte(60, H - 22, "Redessiné d'après Caron (2013), figure 2.27 A, p. 108.", 17, 400, coul=PALE, style='italic'))
    return svg(W, H, '\n'.join(c))


# ---------------------------------------------------------------- coupe de la Fruiterie, Coaticook (figure 5.6)
def coupe_coaticook():
    W, H = 1500, 1260
    top, x, lg = 200, 330, 170
    # proportions relevées sur la figure 5.6 (échelle verticale de la figure exagérée : épaisseurs relatives)
    U = [(0.249, 'till'), (0.175, 'varves'), (0.319, 'gravier'), (0.257, 'sablegravier')]
    total = 880
    c = []
    c.append(texte(60, 70, 'Coupe de la Fruiterie, rivière Coaticook', 40, 800))
    c.append(texte(60, 112, "Formation de Gayhurst (faciès I) sous le Till de Lennoxville · sommet de la coupe vers 322 m d'altitude", 21, 400, coul=GRIS))
    y = top
    bornes = []
    for frac, m in U:
        h = frac * total
        c.append(f'<rect x="{x}" y="{y:.1f}" width="{lg}" height="{h:.1f}" fill="url(#{m})" stroke="{ENCRE}" stroke-width="1.4"/>')
        bornes.append((y, y + h))
        y += h
    c.append(f'<rect x="{x}" y="{y}" width="{lg}" height="34" fill="url(#eboulis)" stroke="{ENCRE}" stroke-width="1.4" stroke-dasharray="6 4"/>')
    c.append(texte(x + lg / 2, y + 24, 'éboulis', 17, 600, 'middle', GRIS))
    # flèche du sommet vers la base
    c.append(f'<line x1="{x-60}" y1="{top+total-10}" x2="{x-60}" y2="{top+20}" stroke="{PALE}" stroke-width="3"/>')
    c.append(f'<path d="M{x-71} {top+30} l11 -22 l11 22 z" fill="{PALE}"/>')
    c.append(f'<text transform="translate({x-82},{top+total/2}) rotate(-90)" font-size="19" font-weight="600" text-anchor="middle" fill="{GRIS}">Du plus ancien (base) au plus récent (sommet)</text>')
    c.append(texte(x - 16, top + 7, '322 m', 19, 700, 'end'))

    def accolade(i0, i1, titre, sous, coul):
        y0, y1 = bornes[i0][0], bornes[i1][1]
        xa = x + lg + 24
        out = [f'<path d="M{xa} {y0+4} h12 v{(y1-y0)-8} h-12" fill="none" stroke="{coul}" stroke-width="3"/>']
        out.append(texte(xa + 30, (y0 + y1) / 2 - len(sous) * 12 + 4, titre, 26, 800, coul=coul))
        out.append(lignes(xa + 30, (y0 + y1) / 2 - len(sous) * 12 + 36, sous, 18, coul=GRIS))
        return '\n'.join(out)
    c.append(accolade(0, 0, 'Till de Lennoxville', ['Till de surface, mis en place par la dernière', 'avancée glaciaire (Wisconsinien supérieur).'], ENCRE))
    c.append(accolade(1, 1, 'Faciès I · rythmites', ['Silts, argiles et sables rythmés déposés au fond', 'du lac Gayhurst pendant le recul du glacier', 'Chaudière (courants de turbidité).'], COUL['f1t']))
    c.append(accolade(2, 3, 'Faciès I · épandage fluvioglaciaire', ["Épaisse accumulation de graviers et de sables laissée", "par les eaux de fonte du glacier Chaudière, au fond", "de la vallée enfouie de la Coaticook. Graviers grossiers", "en haut, sables et graviers lités en bas.", "Avec Tomifobia et Niger, c'est l'un des premiers sites", "où ces sédiments sont reconnus dans le bassin de la", "Saint-François."], '#c05f12'))
    ly = H - 120
    leg = [('till', 'Till'), ('varves', 'Rythmites (faciès I)'), ('gravier', 'Graviers grossiers'), ('sablegravier', 'Sables et graviers')]
    for i, (m, t) in enumerate(leg):
        lx = 60 + i * 350
        c.append(f'<rect x="{lx}" y="{ly}" width="46" height="30" fill="url(#{m})" stroke="{ENCRE}" stroke-width="1.2"/>')
        c.append(texte(lx + 60, ly + 22, t, 19))
    c.append(texte(60, H - 44, "Épaisseurs relatives : sur la figure d'origine, l'échelle verticale des colonnes est exagérée.", 17, 400, coul=GRIS))
    c.append(texte(60, H - 18, "Redessiné d'après Caron (2013), figure 5.6, p. 265.", 17, 400, coul=PALE, style='italic'))
    return svg(W, H, '\n'.join(c))


# ---------------------------------------------------------------- cadre stratigraphique et âges (figure 5.15)
def cadre():
    W, H = 1500, 1250
    x, lg, top = 380, 230, 170
    # (hauteur, motif, unité, période, [âges])
    U = [
        (52, 'tourbe', 'Tourbe et alluvions', 'Holocène', []),
        (88, 'memph', 'Sédiments des lacs glaciaires\npost-Lennoxville', 'Wisconsinien supérieur',
         ['12,4 ± 0,9 ka · sable (Normandeau, 2010)', '24 ± 2 ka · varves (âge trop vieux :', 'grains mal remis à zéro)']),
        (120, 'till', 'Till de Lennoxville\n(Lentille de Drolet à la base)', None, []),
        (62, 'varvesf3', 'Formation de Gayhurst\nfaciès III · varves', 'Wisconsinien moyen', ['56 ± 6 ka · varves, coupe type']),
        (78, 'sablejaune', 'Formation de Gayhurst\nfaciès II · delta', None, ['45 ± 5 ka · sable du delta, coupe type', 'env. 50 ka · New Mexico, rivière Moe']),
        (78, 'varves', 'Formation de Gayhurst\nfaciès I · rythmites et épandages', None, []),
        (110, 'tillgris', 'Till de Chaudière', 'Wisconsinien inférieur', ['85 ± 2 ka · varves sous le till,', 'Eaton Corner (début de la glaciation)']),
        (86, 'graviergris', 'Formation de Massawippi', 'Sangamonien\n(dernier interglaciaire)', ['102 ± 12 ka · sable, rivière des Plante', '(Lamothe, non publié)']),
        (100, 'tillnoir', 'Till de Johnville', 'Illinoien', []),
        (86, 'graviersable', 'Sédiments pré-Johnville', 'Pré-Illinoien', ['188 ± 28 ka · sable, rivière Grande-Coulée', '(Balescu et al., 2001)']),
        (70, 'roc', 'Roc paléozoïque', '', []),
    ]
    c = []
    c.append(texte(60, 70, 'Le cadre stratigraphique des vallées appalachiennes', 40, 800))
    c.append(texte(60, 112, 'Unités du Quaternaire de la Saint-François et de la Chaudière, et âges obtenus par luminescence (IRSL)', 21, 400, coul=GRIS))
    c.append(texte(x - 40, top - 22, 'Période', 19, 700, 'end', GRIS))
    c.append(texte(x + lg / 2, top - 22, 'Unités', 19, 700, 'middle', GRIS))
    c.append(texte(x + lg + 372, top - 22, 'Âges (ka = milliers d’années)', 19, 700, 'start', GRIS))
    y = top
    periodes = []
    for h, motif, nom, per, ages in U:
        c.append(f'<rect x="{x}" y="{y}" width="{lg}" height="{h}" fill="url(#{motif})" stroke="{ENCRE}" stroke-width="1.6"/>')
        ls = nom.split('\n')
        ty = y + h / 2 - (len(ls) - 1) * 12 + 7
        gay = 'Gayhurst' in nom
        for i, l in enumerate(ls):
            c.append(texte(x + lg + 22, ty + i * 24, l, 20 if i else 21, 800 if (i == 0) else 500, coul=('#6b4e00' if gay and i == 0 else ENCRE)))
        if ages:
            ay = y + h / 2
            c.append(f'<line x1="{x+lg+372}" y1="{ay}" x2="{x+lg+398}" y2="{ay}" stroke="#c0392b" stroke-width="2.5"/>')
            c.append(f'<circle cx="{x+lg+372}" cy="{ay}" r="5" fill="#c0392b"/>')
            for i, a in enumerate(ages):
                c.append(texte(x + lg + 408, ay - (len(ages) - 1) * 11 + 7 + i * 23, a, 19 if i == 0 else 17, 700 if i == 0 else 400, coul='#9b2c20' if i == 0 else GRIS))
        if per is not None:
            periodes.append([y, y + h, per])
        else:
            periodes[-1][1] = y + h
        y += h
    for y0, y1, per in periodes:
        if not per:
            continue
        c.append(f'<line x1="{x-28}" y1="{y0+3}" x2="{x-28}" y2="{y1-3}" stroke="{PALE}" stroke-width="3"/>')
        ls = per.split('\n')
        for i, l in enumerate(ls):
            c.append(texte(x - 42, (y0 + y1) / 2 - (len(ls) - 1) * 11 + 7 + i * 22, l, 19 if i == 0 else 16, 700 if i == 0 else 400, 'end', ENCRE if i == 0 else GRIS))
    # repère des épisodes glaciaires
    c.append(texte(60, H - 70, "Chaque till correspond à une avancée du glacier ; les sédiments entre deux tills, à un recul (lacs glaciaires) ou à un interglaciaire.", 18, 400, coul=GRIS))
    c.append(texte(60, H - 44, "Épaisseurs non à l'échelle. Les âges des varves sont semi-quantitatifs (voir la thèse, chapitre IV).", 18, 400, coul=GRIS))
    c.append(texte(60, H - 16, "Redessiné d'après Caron (2013), figure 5.15, p. 282 (modifiée de Caron et Lamothe, 2007).", 17, 400, coul=PALE, style='italic'))
    return svg(W, H, '\n'.join(c))



# ---------------------------------------------------------------- coupe type de Gayhurst (figure 2.32)
def coupe_type():
    W, H = 1500, 1700
    top, ech, x, lg = 200, 26.0, 330, 150
    # profondeurs (m) lues sur la figure 2.32
    U = [(0, 10, 'tillgris'), (10, 12.5, 'varvesf3'), (12.5, 16.9, 'varvesf3'),
         (16.9, 24, 'sablejaune'), (24, 39, 'sablejaune'), (39, 43.6, 'eboulis'), (43.6, 48, 'varves')]
    c = [texte(60, 70, 'La coupe type de la Formation de Gayhurst', 40, 800),
         texte(60, 112, "Rive ouest de la rivière Chaudière, près de Lac-Drolet et de Saint-Samuel-de-Gayhurst · sommet vers 403 m", 21, 400, coul=GRIS)]
    for m in range(0, 49, 5):
        yy = top + m * ech
        c.append(f'<line x1="{x-18}" y1="{yy}" x2="{x-4}" y2="{yy}" stroke="{ENCRE}" stroke-width="1.5"/>')
        c.append(texte(x - 26, yy + 7, str(m), 19, 600, 'end'))
    c.append(f'<line x1="{x-4}" y1="{top}" x2="{x-4}" y2="{top+48*ech}" stroke="{ENCRE}" stroke-width="1.5"/>')
    c.append(f'<text transform="translate({x-200},{top+24*ech}) rotate(-90)" font-size="20" font-weight="600" text-anchor="middle">Profondeur sous le sommet (m)</text>')
    for a, b, m in U:
        c.append(f'<rect x="{x}" y="{top+a*ech:.1f}" width="{lg}" height="{(b-a)*ech:.1f}" fill="url(#{m})" stroke="{ENCRE}" stroke-width="1.4"/>')
    # glissement : lamines plissées
    y0 = top + 39 * ech
    for k in range(4):
        c.append(f'<path d="M{x+6} {y0+18+k*24} q{lg*0.25} -22 {lg*0.5} 0 t{lg*0.5-12} 0" fill="none" stroke="{ENCRE}" stroke-width="1.6"/>')
    for d in (45.0, 46.8):
        c.append(f'<ellipse cx="{x+lg*0.35}" cy="{top+d*ech}" rx="10" ry="5" fill="{ENCRE}"/>')
    # niveau de la rivière
    yb = top + 48 * ech
    c.append(f'<path d="M{x+lg+14} {yb+4} l10 0 l-5 9 z" fill="{ENCRE}"/>')
    c.append(texte(x + lg + 32, yb + 13, 'niveau bas de la rivière Chaudière', 17, 500, coul=GRIS))
    # échantillon de datation
    ye = top + 19.1 * ech
    c.append(f'<circle cx="{x+lg*0.45}" cy="{ye}" r="10" fill="#c0392b" stroke="#fff" stroke-width="2.5"/>')
    c.append(f'<line x1="{x+lg*0.45}" y1="{ye}" x2="{x-14}" y2="{ye}" stroke="#c0392b" stroke-width="2.2"/>')
    c.append(lignes(x - 22, ye - 8, ['Datation IRSL', '45 ± 5 ka'], 17, ancre='end', coul='#9b2c20', poids=700))
    # descriptions des unités
    xd = x + lg + 40
    def desc(a, b, titre, ls, coul=ENCRE):
        ym = top + (a + b) / 2 * ech
        out = [f'<line x1="{x+lg+6}" y1="{top+a*ech+3:.1f}" x2="{x+lg+6}" y2="{top+b*ech-3:.1f}" stroke="{coul}" stroke-width="4"/>']
        n = len(ls)
        out.append(texte(xd, ym - n * 11 + 2, titre, 21, 800, coul=coul))
        out.append(lignes(xd, ym - n * 11 + 28, ls, 17, coul=GRIS))
        return '\n'.join(out)
    c.append(desc(0, 10, 'Lentille de Drolet (Till de Lennoxville)', ['Till très argileux mis en place par une avancée précoce', "de l'inlandsis ; fabrique vers le sud (Shilts, 1981)."], ENCRE))
    c.append(desc(10, 16.9, 'Membre supérieur · faciès III', ["Varves d'avancée glaciaire : couplets silt-argile qui", "s'épaississent vers le haut (0,5 à 3 cm), galets de", 'délestage, quelques diatomées. Varves : 56 ± 6 ka.'], COUL['f3']))
    c.append(desc(16.9, 39, 'Membre deltaïque · faciès II', ['Sables bien triés, gravier fin et sable grossier au', 'sommet ; lits obliques inclinés vers le nord-est et', "l'est-nord-est ; paléocourants vers le nord.", "Delta construit par une paléo-Chaudière dans le", 'lac, vers 370 m (phase basse).'], '#a07800'))
    c.append(desc(39, 43.6, 'Glissement', ['Sédiments plissés par un glissement sous-aquatique.'], GRIS))
    c.append(desc(43.6, 48, 'Membre inférieur · faciès I', ['Couplets silt-argile laminés avec concrétions ;', "jusqu'à 25 m d'épaisseur dans les forages voisins."], COUL['f1t']))
    # granulométrie (petits histogrammes)
    gx, gy = 1080, 180
    c.append(texte(gx, gy, 'Granulométrie (%)', 20, 800))
    def barres(y, titre, series):
        out = [texte(gx, y, titre, 16, 700, coul=GRIS)]
        cats = ['Argile', 'Silt', 'Sable']
        for i, cat in enumerate(cats):
            yy = y + 16 + i * 30
            out.append(texte(gx, yy + 15, cat, 15, 500))
            for k, (val, coul) in enumerate(series):
                bw = val * 2.6
                out.append(f'<rect x="{gx+62}" y="{yy+k*12}" width="{max(bw,1.5):.1f}" height="11" fill="{coul}"/>')
                out.append(texte(gx + 68 + bw, yy + k * 12 + 10, f'{val:.0f}'.replace('.', ','), 12, 600, coul=coul))
        return '\n'.join(out)
    c.append(barres(gy + 36, 'Lentille de Drolet', [(40.7, ENCRE), (57.5, ENCRE), (1.7, ENCRE)][:1]) if False else '')
    # données : (argile, silt, sable)
    def hist(y, titre, lignes_, legende):
        out = [texte(gx, y, titre, 16, 700, coul=GRIS)]
        for i, cat in enumerate(['Argile', 'Silt', 'Sable']):
            yy = y + 18 + i * (14 * len(lignes_) + 12)
            out.append(texte(gx, yy + 7 * len(lignes_) + 4, cat, 15, 500))
            for k, (vals, coul) in enumerate(lignes_):
                v = vals[i]; bw = v * 2.6
                out.append(f'<rect x="{gx+62}" y="{yy+k*14}" width="{max(bw,1.5):.1f}" height="12" fill="{coul}" rx="1"/>')
                out.append(texte(gx + 68 + bw, yy + k * 14 + 11, f'{v:.0f}' if v >= 1 else '< 1', 12, 600, coul=coul))
        if legende:
            ly = y + 18 + 3 * (14 * len(lignes_) + 12)
            for k, (t, coul) in enumerate(legende):
                out.append(f'<rect x="{gx+k*150}" y="{ly}" width="14" height="14" fill="{coul}"/>')
                out.append(texte(gx + 20 + k * 150, ly + 12, t, 14))
        return '\n'.join(out)
    c.append(hist(gy + 40, 'Lentille de Drolet', [((40.7, 57.5, 1.7), ENCRE)], None))
    c.append(hist(gy + 210, 'Varves du membre supérieur', [((75.1, 24.8, 0.1), COUL['f1t']), ((67.2, 32.7, 0.1), '#c0392b')], [("lits d'hiver", COUL['f1t']), ("lits d'été", '#c0392b')]))
    # paléocourants
    px, py, R = 1180, 860, 90
    c.append(texte(gx, py - R - 40, 'Paléocourants du delta (N = 9)', 20, 800))
    for k in (1, 2, 3):
        c.append(f'<circle cx="{px}" cy="{py}" r="{R*k/3:.0f}" fill="none" stroke="{PALE}" stroke-width="1"/>')
    c.append(f'<line x1="{px-R-10}" y1="{py}" x2="{px+R+10}" y2="{py}" stroke="{PALE}"/><line x1="{px}" y1="{py-R-10}" x2="{px}" y2="{py+R+10}" stroke="{PALE}"/>')
    import math
    a1, a2 = math.radians(-20), math.radians(25)
    c.append(f'<path d="M{px} {py} L{px+R*math.sin(a1):.1f} {py-R*math.cos(a1):.1f} A{R} {R} 0 0 1 {px+R*math.sin(a2):.1f} {py-R*math.cos(a2):.1f} Z" fill="#3346a8" opacity="0.25"/>')
    c.append(f'<line x1="{px}" y1="{py}" x2="{px}" y2="{py-R+8}" stroke="#3346a8" stroke-width="5"/><path d="M{px-11} {py-R+14} l11 -22 l11 22 z" fill="#3346a8"/>')
    c.append(texte(px, py - R - 14, 'N', 17, 800, 'middle'))
    c.append(lignes(gx, py + R + 40, ['Mesures entre le nord-nord-ouest et le nord-nord-est :', "la paléo-Chaudière coulait vers le nord, comme aujourd'hui."], 15, coul=GRIS))
    ly = H - 120
    leg = [('tillgris', 'Till'), ('varvesf3', 'Varves (faciès III)'), ('sablejaune', 'Sable deltaïque (faciès II)'), ('varves', 'Couplets silt-argile (faciès I)')]
    for i, (m, t) in enumerate(leg):
        lx = 60 + i * 350
        c.append(f'<rect x="{lx}" y="{ly}" width="46" height="30" fill="url(#{m})" stroke="{ENCRE}" stroke-width="1.2"/>')
        c.append(texte(lx + 58, ly + 22, t, 18))
    c.append(texte(60, H - 44, "Pourcentages de granulométrie repris de la figure d'origine ; la rosace des paléocourants y est résumée par son secteur dominant.", 17, 400, coul=GRIS))
    c.append(texte(60, H - 18, "Redessiné d'après Caron (2013), figure 2.32, p. 118 (d'après Shilts, 1981, et cette étude).", 17, 400, coul=PALE, style='italic'))
    return svg(W, H, '\n'.join(c))


# ---------------------------------------------------------------- les trois faciès (figure 2.46)
def trois_facies():
    W, H = 1500, 1150
    x, lg, top = 300, 200, 180
    U = [  # (hauteur, motif, titre, couleur, [description])
        (120, 'till', 'Till de Lennoxville', ENCRE, ["Avancée finale du glacier (Wisconsinien supérieur)."]),
        (150, 'varvesf3', 'Faciès III · varves d’avancée glaciaire', COUL['f3'],
         ["Couplets minces (moins de 1 cm) de silt et d'argile, réguliers, drapés sur le relief ;",
          "galets de délestage, parfois des diatomées et des concrétions ; moins de 1 % de sable.",
          "Déposés loin de la glace quand le glacier Lennoxville avance et que le lac monte à 430 m."]),
        (180, 'sablejaune', 'Faciès II · sables deltaïques', '#a07800',
         ["Sables fins à la base, sables grossiers et lentilles de gravier au sommet (granoclassement",
          "inverse) ; 22 à 47 m près de la coupe type. Delta construit pendant que le niveau du lac",
          "montait. Coupe type, rivière Eugénie, coupe M de la rivière Moe, New Mexico."]),
        (160, 'varves', 'Faciès I · rythmites glaciolacustres', COUL['f1t'],
         ["Silt, argile et sable rythmés, coupés de diamictons de coulées et de glissements ;",
          "courants de turbidité venus de la marge glaciaire ; concrétions. Jusqu'à 100 m",
          "d'épaisseur dans la vallée de la Chaudière."]),
        (150, 'gravier', 'Faciès I · sables et graviers fluvioglaciaires', '#c05f12',
         ["Épandages et eskers laissés par la fonte du glacier Chaudière, au contact de la glace",
          "ou devant elle : Tomifobia, Coaticook, Niger, Eaton, Saint-Georges."]),
        (110, 'tillgris', 'Till de Chaudière', GRIS, ["Glaciation du début du Wisconsinien."]),
    ]
    c = [texte(60, 70, 'Les trois faciès de la Formation de Gayhurst', 40, 800),
         texte(60, 112, "Coupe composite : du recul du glacier Chaudière à l'avancée du glacier Lennoxville", 21, 400, coul=GRIS)]
    y = top
    for h, m, titre, coul, ls in U:
        c.append(f'<rect x="{x}" y="{y}" width="{lg}" height="{h}" fill="url(#{m})" stroke="{ENCRE}" stroke-width="1.6"/>')
        c.append(f'<line x1="{x+lg+14}" y1="{y+4}" x2="{x+lg+14}" y2="{y+h-4}" stroke="{coul}" stroke-width="5"/>')
        ym = y + h / 2 - len(ls) * 11
        c.append(texte(x + lg + 36, ym + 4, titre, 23, 800, coul=coul))
        c.append(lignes(x + lg + 36, ym + 32, ls, 17, coul=GRIS))
        y += h
    # accolade Gayhurst
    y0, y1 = top + 120, top + 120 + 150 + 180 + 160 + 150
    c.append(f'<path d="M{x-30} {y0+4} h-14 v{y1-y0-8} h14" fill="none" stroke="#b8860b" stroke-width="3.5"/>')
    c.append(f'<text transform="translate({x-62},{(y0+y1)/2}) rotate(-90)" font-size="24" font-weight="800" text-anchor="middle" fill="#b8860b">Formation de Gayhurst</text>')
    # flèche du temps
    c.append(f'<line x1="{x-150}" y1="{y-10}" x2="{x-150}" y2="{top+20}" stroke="{PALE}" stroke-width="3"/>')
    c.append(f'<path d="M{x-161} {top+30} l11 -22 l11 22 z" fill="{PALE}"/>')
    c.append(f'<text transform="translate({x-170},{(top+y)/2}) rotate(-90)" font-size="19" font-weight="600" text-anchor="middle" fill="{GRIS}">temps</text>')
    c.append(texte(60, H - 44, "Épaisseurs non à l'échelle : les sédiments de Gayhurst dépassent par endroits 100 m d'épaisseur.", 17, 400, coul=GRIS))
    c.append(texte(60, H - 18, "Redessiné d'après Caron (2013), figure 2.46, p. 143, et section 2.5.", 17, 400, coul=PALE, style='italic'))
    return svg(W, H, '\n'.join(c))

if __name__ == '__main__':
    sortie = sys.argv[1]
    os.makedirs(sortie, exist_ok=True)
    for nom, f in (('r5-15_cadre_stratigraphique', cadre), ('r-coupe_new_mexico', coupe_new_mexico), ('r-coupe_coaticook', coupe_coaticook), ('r2-32_coupe_type', coupe_type), ('r2-46_trois_facies', trois_facies)):
        open(os.path.join(sortie, nom + '.svg'), 'w', encoding='utf-8').write(f())
        print(nom + '.svg')
