"""Cartes paléogéographiques du lac proglaciaire Gayhurst, redessinées pour la salle de lecture.

Les cartes de la thèse d'O. Caron (UQAM, 2013) sont des numérisations trop floues. Elles sont refaites ici :
 - relief : MNT Copernicus GLO-90 (© DLR e.V. 2010-2014 et © Airbus Defence and Space GmbH 2014-2018,
   fourni dans le cadre de COPERNICUS par l'Agence spatiale européenne), reprojeté en UTM 19 NAD83 ;
 - lac : terres sous 370 m (phase basse) ou 430 m (phase haute), du côté libre de glace, reliées au lac de la thèse ;
 - front glaciaire : repris de la figure 5.16 de la thèse, calée sur le relief (ajustement de l'échelle et de
   l'origine qui fait coïncider le lac de la figure avec les terres sous 370 m et 430 m du MNT), puis lissé ;
 - frontière, rivières et lacs : Natural Earth (domaine public).

Usage :
  python tools/cartes_gayhurst.py D2412.pdf CACHE SORTIE
CACHE reçoit les tuiles Copernicus et Natural Earth téléchargées (environ 160 Mo) ; SORTIE reçoit les images WebP.
Prérequis : poppler (pdftoppm), numpy, scipy, matplotlib, rasterio, pyproj, Pillow."""
import json, os, subprocess, sys, urllib.request
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from PIL import Image
from pyproj import Transformer
from scipy import ndimage

import rasterio
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import from_bounds

UTM = 'EPSG:26919'
T = Transformer.from_crs(4326, 26919, always_xy=True)
ENCRE, GRIS, PALE = '#1d2b33', '#5b6b73', '#8a989f'
LAC, LAC_BORD = np.array([0.36, 0.62, 0.86]), '#1f4e79'
GLACE, GLACE_BORD = np.array([0.93, 0.96, 0.985]), '#6f8ea8'
FRONTIERE = '#7a2e2e'
plt.rcParams['font.family'] = ['Inter', 'DejaVu Sans']

# Calage de la figure 5.16 (page 319 du PDF, rendue à 300 ppp) : cadre des panneaux A et B, en pixels,
# taille d'un pixel au sol (m) et coin supérieur gauche du cadre en UTM 19.
CADRES = {'A': (842, 510, 1780, 1488), 'B': (846, 1576, 1788, 2560)}
ECH, X_ORIG, Y_ORIG = 172.5, 231250, 5148500

VILLES = [(-71.89, 45.40, 'Sherbrooke'), (-70.885, 45.578, 'Lac-Mégantic'), (-70.67, 46.12, 'Saint-Georges'),
          (-71.80, 45.13, 'Coaticook'), (-71.30, 46.09, 'Thetford Mines'), (-71.67, 45.49, 'East Angus'),
          (-70.87, 45.38, 'Woburn')]
COUPE_TYPE = (-70.79, 45.695)   # figure 2.30 : 45°41' N, 70°47' O
MONT_MEGANTIC = (-71.1525, 45.4558)


# ------------------------------------------------------------------ données
def telecharger(url, chemin):
    if not os.path.exists(chemin):
        try:
            urllib.request.urlretrieve(url, chemin)
        except Exception:
            return False
    return True


def mnt(cache, res, lonlat):
    """Mosaïque Copernicus GLO-90 reprojetée en UTM 19 (m) sur l'emprise lonlat = (O, S, E, N)."""
    chemin = os.path.join(cache, 'mnt_utm19_%dm_%s.tif' % (res, '_'.join('%g' % v for v in lonlat)))
    if os.path.exists(chemin):
        return chemin
    o, s_, e, n = lonlat
    tuiles = []
    for lat in range(int(np.floor(s_)), int(np.floor(n)) + 1):
        for lon in range(int(np.ceil(-e)), int(np.ceil(-o)) + 1):
            nom = 'Copernicus_DSM_COG_30_N%02d_00_W%03d_00_DEM' % (lat, lon)
            f = os.path.join(cache, nom + '.tif')
            if telecharger('https://copernicus-dem-90m.s3.amazonaws.com/%s/%s.tif' % (nom, nom), f):
                tuiles.append(rasterio.open(f))
    m, t = merge(tuiles, bounds=(o - 0.3, s_ - 0.3, e + 0.3, n + 0.3))
    x0, y0, x1, y1 = transform_bounds('EPSG:4326', UTM, o, s_, e, n)
    W, H = int((x1 - x0) / res), int((y1 - y0) / res)
    tr = from_origin(x0, y1, res, res)
    z = np.zeros((H, W), np.float32)
    reproject(m[0], z, src_transform=t, src_crs=tuiles[0].crs, dst_transform=tr, dst_crs=UTM, resampling=Resampling.bilinear)
    with rasterio.open(chemin, 'w', driver='GTiff', height=H, width=W, count=1, dtype='float32', crs=UTM, transform=tr, compress='deflate') as d:
        d.write(z, 1)
    return chemin


def natural_earth(cache, nom):
    f = os.path.join(cache, nom + '.geojson')
    telecharger('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/%s.geojson' % nom, f)
    return json.load(open(f, encoding='utf-8'))['features']


def masques_these(pdf, cache):
    """Glacier et lac des panneaux A et B de la figure 5.16."""
    base = os.path.join(cache, 'p319')
    if not os.path.exists(base + '.png'):
        subprocess.run(['pdftoppm', '-f', '319', '-l', '319', '-r', '300', '-png', '-singlefile', pdf, base], check=True)
    page = Image.open(base + '.png').convert('RGB')
    out = {}
    for k, box in CADRES.items():
        g = ndimage.gaussian_filter(np.asarray(page.crop(box)).astype(float), (3, 3, 0))
        glace = (g.mean(2) > 178) & ((g.max(2) - g.min(2)) < 28)
        glace = ndimage.binary_closing(ndimage.binary_opening(glace, iterations=6), iterations=10)
        lab, n = ndimage.label(glace)
        glace = lab == (np.argmax(ndimage.sum(glace, lab, range(1, n + 1))) + 1)
        glace = ndimage.binary_fill_holes(glace).astype(float)
        glace[:90, :90] = 1.0   # lettre du panneau, en pleine glace
        bleu = (g[..., 2] > g[..., 0] + 45) & (g[..., 2] > g[..., 1] + 5)
        out[k] = (ndimage.gaussian_filter(glace, 12), bleu)
    return out


def echantillonner(masque, X, Y, ordre=1):
    fi, fj = (X - X_ORIG) / ECH, (Y_ORIG - Y) / ECH
    return ndimage.map_coordinates(masque.astype(float), [fj, fi], order=ordre, mode='nearest')


# ------------------------------------------------------------------ dessin
def relief_rgb(z, res, ve=2.5):
    ls = LightSource(315, 40)
    hs = ls.hillshade(z, vert_exag=ve, dx=res, dy=res)
    terre = LinearSegmentedColormap.from_list('t', ['#c9d6b4', '#e7e2c4', '#d9c6a2', '#bfa68a', '#efe9e3'])
    rgb = terre(np.clip((z - 150) / 900, 0, 1))[..., :3] * (0.55 + 0.55 * hs[..., None])
    return np.clip(rgb, 0, 1), hs


def lignes_ne(ax, feats, emprise, **kw):
    o, s_, e, n = emprise
    for ft in feats:
        g = ft['geometry']
        if not g:
            continue
        cs = g['coordinates']
        L = {'LineString': [cs], 'MultiLineString': cs, 'Polygon': cs}.get(g['type'], [l for p in cs for l in p] if g['type'] == 'MultiPolygon' else [])
        for l in L:
            a = np.array(l)
            if a.ndim != 2 or not ((a[:, 0] > o) & (a[:, 0] < e) & (a[:, 1] > s_) & (a[:, 1] < n)).any():
                continue
            x, y = T.transform(a[:, 0], a[:, 1])
            ax.plot(x, y, **kw)


def etiquette(ax, lon, lat, txt, dx=1800, dy=0, size=10.5, w='bold', c=ENCRE, point=True, ha='left', style='normal'):
    x, y = T.transform(lon, lat)
    if point:
        ax.plot(x, y, 'o', ms=4.5, color=ENCRE, mec='white', mew=1, zorder=7)
    t = ax.text(x + dx, y + dy, txt, fontsize=size, fontweight=w, color=c, zorder=8, ha=ha, va='center', style=style)
    t.set_path_effects([pe.withStroke(linewidth=3, foreground='white', alpha=0.85)])
    return t


def echelle_nord(ax, X0, X1, Y0, Y1, pas=10000, n=4):
    sx, sy = X0 + 0.62 * (X1 - X0), Y0 + 0.045 * (Y1 - Y0)
    hgt = (Y1 - Y0) * 0.008
    for i in range(n):
        ax.add_patch(Rectangle((sx + i * pas, sy), pas, hgt, facecolor=ENCRE if i % 2 == 0 else 'white', edgecolor=ENCRE, lw=0.8, zorder=10))
    for i in range(n + 1):
        t = ax.text(sx + i * pas, sy + 2.2 * hgt, str(i * pas // 1000), ha='center', fontsize=9, zorder=10)
        t.set_path_effects([pe.withStroke(linewidth=3, foreground='white')])
    t = ax.text(sx + n * pas + pas * 0.2, sy + hgt / 2, 'km', fontsize=9, va='center', zorder=10)
    t.set_path_effects([pe.withStroke(linewidth=3, foreground='white')])
    nx, ny = X1 - 0.05 * (X1 - X0), Y1 - 0.09 * (Y1 - Y0)
    d = (Y1 - Y0) * 0.04
    ax.annotate('', xy=(nx, ny + d), xytext=(nx, ny - d * 0.4), arrowprops=dict(arrowstyle='-|>', lw=2, color=ENCRE, mutation_scale=22), zorder=10)
    ax.text(nx, ny + d * 1.2, 'N', ha='center', fontsize=13, fontweight='bold', zorder=10)


def carte_phase(phase, chemin_mnt, masques, ne, sortie):
    niveau = {'A': 370, 'B': 430}[phase]
    X0, X1 = X_ORIG + 6000, X_ORIG + 938 * ECH - 6000
    Y0, Y1 = Y_ORIG - 978 * ECH + 6000, Y_ORIG - 6000
    r = rasterio.open(chemin_mnt)
    w = from_bounds(X0, Y0, X1, Y1, r.transform)
    z = r.read(1, window=w).astype(float); z[z < 0] = 0
    wt = r.window_transform(w); res = wt.a
    H, W = z.shape
    yy, xx = np.mgrid[0:H, 0:W]
    X, Y = wt.c + (xx + 0.5) * wt.a, wt.f + (yy + 0.5) * wt.e
    glace_s, bleu = masques[phase]
    glace = echantillonner(glace_s, X, Y) > 0.5
    bleu = echantillonner(bleu, X, Y, 0) > 0.5
    bas = (z < niveau) & ~glace
    lab, n = ndimage.label(bas)
    ov = ndimage.sum(bleu, lab, range(1, n + 1)); sz = ndimage.sum(bas, lab, range(1, n + 1))
    garder = np.zeros(n + 1, bool); garder[1:] = (ov / np.maximum(sz, 1) > 0.35) & (sz > 30)
    lac = garder[lab]
    rgb, hs = relief_rgb(z, res)
    rgb[glace] = GLACE * (0.86 + 0.14 * hs[glace][:, None])
    rgb[lac] = LAC * (0.82 + 0.18 * hs[lac][:, None])

    fig = plt.figure(figsize=(12, 12.4), dpi=170)
    ax = fig.add_axes([0.04, 0.08, 0.92, 0.84])
    ax.imshow(rgb, extent=(X0, X1, Y0, Y1), interpolation='bilinear')
    ax.contour(lac.astype(float), [0.5], colors=[LAC_BORD], linewidths=0.7, extent=(X0, X1, Y0, Y1), origin='upper')
    ax.contour(glace.astype(float), [0.5], colors=[GLACE_BORD], linewidths=1.6, extent=(X0, X1, Y0, Y1), origin='upper')
    emprise = (-73, 44.5, -69.5, 47)
    riv = [f for f in ne['rivieres'] if (f['properties'].get('name') or '') in ('Chaudière', 'Saint-François', 'St. Francis')]
    lignes_ne(ax, riv, emprise, color='#3f6f96', lw=0.9, alpha=0.55, zorder=4)
    lignes_ne(ax, ne['frontiere'], emprise, color=FRONTIERE, lw=1.3, ls=(0, (6, 3)), zorder=5)
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color('#33424a')
    for lon, lat, nom in VILLES:
        etiquette(ax, lon, lat, nom, w=600)
    x, y = T.transform(*COUPE_TYPE)
    ax.plot(x, y, '*', ms=17, color='#c0392b', mec='white', mew=1.2, zorder=9)
    t = ax.text(x + 2600, y + 1500, 'Coupe type\nde Gayhurst', fontsize=10.5, fontweight='bold', color='#9b2c20', zorder=9, va='center')
    t.set_path_effects([pe.withStroke(linewidth=3, foreground='white')])
    etiquette(ax, MONT_MEGANTIC[0], MONT_MEGANTIC[1], 'mont Mégantic', dx=0, dy=-3500, size=9.5, w='normal', c='#33424a', point=False, ha='center', style='italic')
    gx, gy = {'A': (0.16, 0.80), 'B': (0.22, 0.62)}[phase]
    ax.text(gx, gy, 'GLACIER\nLAURENTIDIEN', transform=ax.transAxes, fontsize=17, fontweight='bold', color='#5a7790', ha='center', va='center', linespacing=1.2)
    lx, ly = {'A': (0.47, 0.62), 'B': (0.73, 0.74)}[phase]
    t = ax.text(lx, ly, 'Lac Gayhurst', transform=ax.transAxes, fontsize=17, fontweight='bold', style='italic', color='#123a5e', ha='center')
    t.set_path_effects([pe.withStroke(linewidth=4, foreground=(1, 1, 1, 0.6))])
    for txt, lon, lat in (('QUÉBEC', -71.55, 45.25), ('ÉTATS-UNIS', -71.35, 44.97)):
        etiquette(ax, lon, lat, txt, dx=0, size=11, c=FRONTIERE, point=False, ha='center')
    echelle_nord(ax, X0, X1, Y0, Y1)
    titre = {'A': 'Lac proglaciaire Gayhurst : phase basse, niveau vers 370 m',
             'B': 'Lac proglaciaire Gayhurst : phase haute, niveau vers 430 m'}[phase]
    sous = {'A': "Après le recul du glacier Chaudière, la glace se tient au pied des Appalaches (Wisconsinien moyen, vers 45 000 ans)",
            'B': "L'inlandsis avance de nouveau vers le sud-est et bouche les exutoires bas : le lac monte de 370 m à environ 430 m"}[phase]
    fig.text(0.04, 0.965, titre, fontsize=19, fontweight='bold', color=ENCRE)
    fig.text(0.04, 0.94, sous, fontsize=12.5, color=GRIS)
    h = [Patch(facecolor=LAC, edgecolor=LAC_BORD, label='Lac Gayhurst (terres sous %d m)' % niveau),
         Patch(facecolor=GLACE, edgecolor=GLACE_BORD, lw=1.5, label="Glacier (front d'après la thèse)"),
         Line2D([], [], color=FRONTIERE, lw=1.3, ls=(0, (6, 3)), label='Frontière Québec – États-Unis'),
         Line2D([], [], marker='*', color='w', markerfacecolor='#c0392b', markersize=15, label='Coupe type de Gayhurst')]
    fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.035, 0.012), ncol=4, frameon=False, fontsize=11, handlelength=1.8, columnspacing=1.6)
    fig.text(0.96, 0.003, "Redessiné d'après Caron (2013), fig. 5.16 %s · relief : MNT Copernicus GLO-90 (© DLR, Airbus, ESA) · relief actuel, sans correction du rebond glacio-isostatique" % phase,
             fontsize=8.5, color=PALE, ha='right', style='italic')
    enregistrer(fig, sortie)


def front_prolonge(glace_s, longueur=170000):
    """Front glaciaire de la phase A en UTM, prolongé en ligne droite à ses deux bouts."""
    cs = plt.figure().add_subplot().contour(glace_s, [0.5])
    plt.close('all')
    seg = max(cs.allsegs[0], key=len)
    X = X_ORIG + seg[:, 0] * ECH; Y = Y_ORIG - seg[:, 1] * ECH
    # on garde le plus long tronçon continu loin du cadre (le vrai front, pas le bord de l'image)
    marge = 3000
    ok = (X > X_ORIG + marge) & (X < X_ORIG + 938 * ECH - marge) & (Y < Y_ORIG - marge) & (Y > Y_ORIG - 978 * ECH + marge)
    ok = np.r_[ok, ok]   # le contour est fermé : on le parcourt deux fois pour joindre les bouts
    lab, n = ndimage.label(ok)
    k = np.argmax(ndimage.sum(ok, lab, range(1, n + 1))) + 1
    idx = np.nonzero(lab == k)[0] % len(X)
    P = np.c_[X[idx], Y[idx]]
    if P[0, 1] > P[-1, 1]:
        P = P[::-1]   # du sud vers le nord

    def bout(a, b):
        d = (a - b) / np.linalg.norm(a - b)
        return a + d * longueur
    return np.vstack([bout(P[0], P[min(40, len(P) - 1)]), P, bout(P[-1], P[max(-41, -len(P))])])


def carte_exutoires(chemin_mnt, masques, ne, sortie):
    """Exutoires possibles du lac Gayhurst (figure 5.17 et section 5.9.2.2)."""
    o, s_, e, n = -73.3, 44.15, -68.9, 47.05
    r = rasterio.open(chemin_mnt)
    X0, Y0, X1, Y1 = transform_bounds('EPSG:4326', UTM, o, s_, e, n)
    X0, X1 = X0 + 20000, X1 - 20000
    Y0, Y1 = Y0 + 15000, Y1 - 15000
    w = from_bounds(X0, Y0, X1, Y1, r.transform)
    z = r.read(1, window=w).astype(float); z[z < 0] = 0
    wt = r.window_transform(w); res = wt.a
    H, W = z.shape
    yy, xx = np.mgrid[0:H, 0:W]
    X, Y = wt.c + (xx + 0.5) * wt.a, wt.f + (yy + 0.5) * wt.e
    # glacier : côté nord-ouest du front prolongé
    F = front_prolonge(masques['A'][0])
    from matplotlib.path import Path
    poly = np.vstack([F, [F[-1][0] - 400000, F[-1][1] + 400000], [F[0][0] - 400000, F[0][1] - 100000]])
    glace = Path(poly).contains_points(np.c_[X.ravel(), Y.ravel()]).reshape(H, W)
    dans = (X > X_ORIG) & (X < X_ORIG + 938 * ECH) & (Y < Y_ORIG) & (Y > Y_ORIG - 978 * ECH)
    bleu = (echantillonner(masques['A'][1], X, Y, 0) > 0.5) & dans
    # le lac n'est cartographié dans la thèse que dans le cadre de la figure 5.16 : on s'y limite
    bas = (z < 370) & ~glace & dans
    lab, nl = ndimage.label(bas)
    ov = ndimage.sum(bleu, lab, range(1, nl + 1)); sz = ndimage.sum(bas, lab, range(1, nl + 1))
    garder = np.zeros(nl + 1, bool); garder[1:] = (ov / np.maximum(sz, 1) > 0.3) & (sz > 10)
    lac = garder[lab]
    rgb, hs = relief_rgb(z, res, ve=4)
    mer = z <= 1
    rgb[mer] = np.array([0.80, 0.88, 0.94])
    rgb[glace] = GLACE * (0.86 + 0.14 * hs[glace][:, None])
    rgb[lac] = LAC * (0.82 + 0.18 * hs[lac][:, None])
    fig = plt.figure(figsize=(12, 12.6), dpi=170)
    ax = fig.add_axes([0.04, 0.08, 0.92, 0.84])
    ax.imshow(rgb, extent=(X0, X1, Y0, Y1), interpolation='bilinear')
    ax.contour(glace.astype(float), [0.5], colors=[GLACE_BORD], linewidths=1.6, extent=(X0, X1, Y0, Y1), origin='upper')
    ax.contour(lac.astype(float), [0.5], colors=[LAC_BORD], linewidths=0.6, extent=(X0, X1, Y0, Y1), origin='upper')
    emprise = (o, s_, e, n)
    lignes_ne(ax, ne['rivieres'] + ne['rivieres2'], emprise, color='#3f6f96', lw=0.9, alpha=0.6, zorder=4)
    lignes_ne(ax, ne['lacs'], emprise, color='#3f6f96', lw=0.6, alpha=0.6, zorder=4)
    lignes_ne(ax, ne['frontiere'], emprise, color=FRONTIERE, lw=1.3, ls=(0, (6, 3)), zorder=5)
    lignes_ne(ax, ne['etats'], emprise, color=FRONTIERE, lw=0.8, ls=(0, (2, 3)), alpha=0.7, zorder=5)
    xa, xb, ya, yb = X_ORIG, X_ORIG + 938 * ECH, Y_ORIG - 978 * ECH, Y_ORIG
    ax.plot([xa, xb, xb, xa, xa], [ya, ya, yb, yb, ya], color=ENCRE, lw=1.0, ls=(0, (4, 3)), alpha=0.75, zorder=6)
    t = ax.text(xb - 2000, ya + 2500, 'cadre des cartes 370 m / 430 m', fontsize=9, color=ENCRE, ha='right', va='bottom', style='italic', zorder=6)
    t.set_path_effects([pe.withStroke(linewidth=3, foreground='white')])
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_xticks([]); ax.set_yticks([])

    def fleche(p0, p1, txt, dx=0, dy=0, ha='left', rad=0.15):
        a, b = T.transform(*p0), T.transform(*p1)
        ax.annotate('', xy=b, xytext=a, zorder=11,
                    arrowprops=dict(arrowstyle='-|>', lw=3.2, color='#c0392b', mutation_scale=26, connectionstyle='arc3,rad=%g' % rad))
        t = ax.text(b[0] + dx, b[1] + dy, txt, fontsize=11, fontweight='bold', color='#9b2c20', ha=ha, va='center', zorder=12)
        t.set_path_effects([pe.withStroke(linewidth=3.5, foreground='white')])
    fleche((-70.42, 45.40), (-70.05, 44.95), 'Vers la rivière Dead (Maine)\ncol vers 427 m', dx=6000)
    fleche((-70.30, 46.25), (-69.55, 46.55), 'Vers le fleuve Saint-Jean\npar les rivières Daaquam et Famine\n(vers 397 m)', dx=-15000, dy=20000, ha='right')
    fleche((-71.78, 44.88), (-71.75, 44.35), 'Vers la vallée du Connecticut\npar Island Pond (Vermont)', dx=6000)
    x, y = T.transform(-70.93, 45.95)
    ax.plot(x, y, 'D', ms=8, color='#c0392b', mec='white', mew=1.2, zorder=12)
    t = ax.text(x + 5000, y - 2500, 'Col de La Guadeloupe (~305 m)\nvers la Saint-François', fontsize=10, fontweight='bold', color='#9b2c20', zorder=12, va='center')
    t.set_path_effects([pe.withStroke(linewidth=3, foreground='white')])
    for lon, lat, nom in [(-71.89, 45.40, 'Sherbrooke'), (-70.885, 45.578, 'Lac-Mégantic'), (-70.67, 46.12, 'Saint-Georges'), (-71.21, 46.81, 'Québec')]:
        etiquette(ax, lon, lat, nom, w=600, dx=3000)
    x, y = T.transform(*COUPE_TYPE)
    ax.plot(x, y, '*', ms=16, color='#c0392b', mec='white', mew=1.2, zorder=9)
    for txt, lon, lat in (('QUÉBEC', -71.9, 45.85), ('MAINE', -69.6, 45.3), ('VERMONT', -72.6, 44.55), ('N.-H.', -71.45, 44.62)):
        etiquette(ax, lon, lat, txt, dx=0, size=11, c=FRONTIERE, point=False, ha='center')
    ax.text(0.17, 0.89, 'GLACIER\nLAURENTIDIEN', transform=ax.transAxes, fontsize=16, fontweight='bold', color='#5a7790', ha='center', va='center')
    echelle_nord(ax, X0, X1, Y0, Y1, pas=25000, n=4)
    fig.text(0.04, 0.965, 'Où le lac Gayhurst se vidait-il ?', fontsize=19, fontweight='bold', color=ENCRE)
    fig.text(0.04, 0.94, "Exutoires possibles vers le Maine, le Nouveau-Brunswick et la Nouvelle-Angleterre, la vallée du Saint-Laurent étant bloquée par la glace", fontsize=12.5, color=GRIS)
    h = [Patch(facecolor=LAC, edgecolor=LAC_BORD, label='Lac Gayhurst, phase 370 m (dans le cadre)'),
         Patch(facecolor=GLACE, edgecolor=GLACE_BORD, lw=1.5, label='Glacier'),
         Line2D([], [], color='#c0392b', lw=3, label='Exutoire possible'),
         Line2D([], [], color=FRONTIERE, lw=1.3, ls=(0, (6, 3)), label='Frontière')]
    fig.legend(handles=h, loc='lower left', bbox_to_anchor=(0.035, 0.012), ncol=4, frameon=False, fontsize=11, handlelength=1.8, columnspacing=1.6)
    fig.text(0.96, 0.003, "Redessiné d'après Caron (2013), fig. 5.17 et section 5.9.2.2 · front glaciaire de la fig. 5.16 A, prolongé en ligne droite hors du cadre · MNT Copernicus GLO-90 (© DLR, Airbus, ESA) · Natural Earth",
             fontsize=8.2, color=PALE, ha='right', style='italic')
    enregistrer(fig, sortie)


def enregistrer(fig, sortie):
    tmp = sortie + '.png'
    fig.savefig(tmp, dpi=170, facecolor='white')
    plt.close(fig)
    Image.open(tmp).convert('RGB').save(sortie, quality=88, method=6)
    os.remove(tmp)
    print(os.path.basename(sortie))


def main():
    pdf, cache, sortie = sys.argv[1:4]
    os.makedirs(cache, exist_ok=True); os.makedirs(sortie, exist_ok=True)
    ne = {'frontiere': natural_earth(cache, 'ne_10m_admin_0_boundary_lines_land'),
          'etats': natural_earth(cache, 'ne_10m_admin_1_states_provinces_lines'),
          'rivieres': natural_earth(cache, 'ne_10m_rivers_north_america'),
          'rivieres2': natural_earth(cache, 'ne_10m_rivers_lake_centerlines'),
          'lacs': natural_earth(cache, 'ne_10m_lakes_north_america')}
    masques = masques_these(pdf, cache)
    m100 = mnt(cache, 100, (-73.0, 44.55, -69.7, 46.95))
    carte_phase('A', m100, masques, ne, os.path.join(sortie, 'c5-16a_lac_370m.webp'))
    carte_phase('B', m100, masques, ne, os.path.join(sortie, 'c5-16b_lac_430m.webp'))
    m200 = mnt(cache, 200, (-74.8, 43.3, -68.3, 47.7))
    carte_exutoires(m200, masques, ne, os.path.join(sortie, 'c5-17_exutoires.webp'))


if __name__ == '__main__':
    main()
