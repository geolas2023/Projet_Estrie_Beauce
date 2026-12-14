"""Extrait et nettoie les figures de la thèse d'O. Caron (UQAM, 2013 ; Archipel D2412) pour la salle de lecture.

Pour chaque figure :
 1. la page est rendue à 300 ppp (pdftoppm) : le texte et les traits de la numérisation
    (masque JBIG2 à 300 ppp) restent nets ;
 2. elle est recadrée entre deux ordonnées (en points PDF), au-dessus de la légende ;
 3. la numérisation est nettoyée : niveaux (fond de papier ramené au blanc pur, noirs plus francs),
    gris pâles et taches du fond blanchis, cadre de page et traits isolés en bordure retirés,
    recadrage serré, légère accentuation ;
 4. l'image est enregistrée en WebP (2400 px de large au plus) dans le dossier de sortie.

Le contenu des figures n'est pas modifié : seuls le fond, le contraste et la netteté changent.

Usage : python tools/extraire_figures_these.py D2412.pdf data/salle/gayhurst [nom ...]
Prérequis : poppler (pdftoppm), Pillow, numpy."""
import os, subprocess, sys, tempfile
from PIL import Image, ImageFilter
import numpy as np

PPP = 300
K = PPP / 72
LARGEUR_MAX = 2400

# page du PDF : (haut, bas, nom, type) — numéro de page imprimé = page du PDF - 33
# type : 'carte' (aplats de couleur), 'trait' (schémas, tableaux), 'photo' (planches de photos)
FIGURES = {
    36: (212, 530, 'f1-1_localisation', 'carte'),
    58: (150, 620, 'f1-8_coupe_synthese', 'trait'),
    59: (130, 780, 't1-1_unites', 'trait'),
    65: (95, 625, 'f1-12_phases_370_430', 'carte'),
    69: (95, 554, 'f1-15_lac_gayhurst_370', 'carte'),
    89: (95, 672, 'f2-1_formations_superficielles', 'carte'),
    141: (52, 606, 'f2-27_coupe_new_mexico', 'carte'),
    142: (95, 623, 'f2-28_photos_new_mexico', 'photo'),
    148: (155, 657, 'f2-30_localisation_coupe_type', 'carte'),
    150: (60, 621, 'f2-31_photos_coupe_type', 'photo'),
    151: (95, 563, 'f2-32_log_coupe_type', 'trait'),
    157: (171, 649, 'f2-35_photos_moe_m', 'photo'),
    176: (348, 679, 'f2-46_trois_facies', 'photo'),
    207: (60, 676, 'f3-9_isopaque', 'carte'),
    240: (95, 624, 'f4-1_extension_max', 'carte'),
    297: (60, 620, 'f5-5_localisation_coupes', 'carte'),
    298: (60, 605, 'f5-6_correlations', 'trait'),
    305: (95, 650, 'f5-10_delta_gayhurst', 'photo'),
    310: (60, 689, 'f5-12_epaisseur_pre_lennoxville', 'carte'),
    312: (60, 668, 'f5-14_coupe_schematique', 'trait'),
    315: (95, 634, 'f5-15_cadre_ages_irsl', 'trait'),
    319: (95, 629, 'f5-16_paleogeographie', 'carte'),
    320: (357, 676, 'f5-17_exutoires', 'carte'),
}


def niveaux(a, kind):
    """Ramène le papier au blanc et renforce les noirs, canal par canal (corrige aussi le jaunissement)."""
    a = a.astype(np.float32)
    lum = a.mean(2)
    clair = lum > np.percentile(lum, 60)
    out = np.empty_like(a)
    for c in range(3):
        ch = a[..., c]
        blanc = np.percentile(ch[clair], 90) if clair.any() else 255
        noir = np.percentile(ch, 0.5)
        blanc = max(blanc, noir + 60)
        out[..., c] = (ch - noir) / (blanc - noir) * 255
    out = np.clip(out, 0, 255)
    if kind != 'photo':  # gamma léger : traits et textes plus foncés, aplats inchangés
        out = 255 * (out / 255) ** 1.12
    return out


def blanchir_fond(a, kind):
    """Les pixels presque blancs et peu colorés deviennent blanc pur (grain du papier, taches)."""
    mx, mn = a.max(2), a.min(2)
    seuil = 228 if kind == 'trait' else 238
    fond = (mn > seuil) & ((mx - mn) < 22)
    a[fond] = 255
    return a, fond


def retirer_bordures(img):
    """Recadrage serré ; enlève le cadre de page et les traits isolés le long des bords."""
    g = np.asarray(img.convert('L')) < 200
    h, w = g.shape

    def bornes(profil, n, longueur):
        actif = profil > max(3, 0.002 * longueur)
        idx = np.where(actif)[0]
        if not len(idx):
            return 0, n
        a, b = idx[0], idx[-1] + 1
        # bande mince et isolée au bord (trait de cadre, bord de page) : on la saute
        for _ in range(3):
            bande = a
            while bande < b and actif[bande]:
                bande += 1
            trou = bande
            while trou < b and not actif[trou]:
                trou += 1
            if bande - a <= 0.012 * n and trou - bande >= 0.006 * n and a < 0.12 * n:
                a = trou
            else:
                break
        for _ in range(3):
            bande = b - 1
            while bande > a and actif[bande]:
                bande -= 1
            trou = bande
            while trou > a and not actif[trou]:
                trou -= 1
            if (b - 1 - bande) <= 0.012 * n and bande - trou >= 0.006 * n and b > 0.88 * n:
                b = trou + 1
            else:
                break
        return a, b

    x0, x1 = bornes(g.sum(0), w, h)
    y0, y1 = bornes(g[:, x0:x1].sum(1), h, x1 - x0)
    x0, x1 = bornes(g[y0:y1].sum(0), w, y1 - y0)
    m = int(0.015 * max(x1 - x0, y1 - y0))
    return img.crop((max(x0 - m, 0), max(y0 - m, 0), min(x1 + m, w), min(y1 + m, h)))


def nettoyer(img, kind):
    a = niveaux(np.asarray(img.convert('RGB')), kind)
    a, fond = blanchir_fond(a, kind)
    img = Image.fromarray(a.astype(np.uint8))
    if kind != 'photo':
        # adoucit le grain de numérisation dans les aplats, sans toucher au blanc
        lisse = img.filter(ImageFilter.MedianFilter(3))
        masque = Image.fromarray(((~fond) * 255).astype(np.uint8))
        img = Image.composite(lisse, img, masque)
    img = retirer_bordures(img)
    if img.width > LARGEUR_MAX:
        img = img.resize((LARGEUR_MAX, round(img.height * LARGEUR_MAX / img.width)), Image.LANCZOS)
    rayon, force = {'photo': (1.2, 45), 'carte': (1.0, 60), 'trait': (1.0, 90)}[kind]
    return img.filter(ImageFilter.UnsharpMask(radius=rayon, percent=force, threshold=2))


def main():
    pdf, sortie, *noms = sys.argv[1:]
    os.makedirs(sortie, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for p, (haut, bas, nom, kind) in FIGURES.items():
            if noms and nom not in noms:
                continue
            base = os.path.join(tmp, 'p%d' % p)
            subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', str(PPP), '-png', '-singlefile', pdf, base], check=True)
            img = Image.open(base + '.png').convert('RGB')
            img = img.crop((0, int(haut * K), img.width, int(bas * K)))
            img = nettoyer(img, kind)
            img.save(os.path.join(sortie, nom + '.webp'), quality=88 if kind == 'photo' else 90, method=6)
            print(nom, img.size)


if __name__ == '__main__':
    main()
