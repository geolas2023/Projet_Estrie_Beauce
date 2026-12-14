# PACES Estrie-Beauce — Géologie du Quaternaire

Portail web du PACES (Programme d'acquisition de connaissances sur les eaux souterraines) pour l'Estrie et la Beauce, produit par GeoLAS (UQAM). Il reprend la structure, le code et l'apparence de l'atlas [PACES CMM](https://geolas2023.github.io/PACES_CMM/), adaptés à la région.

**Site :** https://geolas2023.github.io/Projet_Estrie_Beauce/

## Pages

| Page | Fichier | Contenu |
|---|---|---|
| Carte interactive | `index.html` | Carte du Quaternaire (légende CGC), forages, hydrographie, couches thématiques, relief LiDAR, cartes anciennes, archéologie, outil de coupe |
| Environnement 3D | `3d.html` | Surface du sol, bâtiments, toit du roc, épaisseur des sédiments, tranches, coupes |
| Salle de lecture | `salle-de-lecture.html` | Diapositives, figures et vidéos du projet, avec mode diaporama |

## État actuel

Le portail est prêt et en attente des données du projet :

- **Carte** : fonds de carte, toponymie et tous les onglets fonctionnent. La légende annonce la carte du Quaternaire à venir.
- **3D** : modèle géologique sédiments + roc, comme l'atlas de la CMM. Surface : MNT 10 m du projet (`MNTtif1.tif`) ; toit du roc = MNT − épaisseur des sédiments (isopaque PACES, 50 m). Grille de base à 150 m pour toute la région, tuiles 10 m chargées près de la caméra et par l'outil de coupe (branche `tuiles`). Tranches verticales et horizontale, « Tracer une coupe » (PNG, CSV). À refaire avec le LiDAR 1 m quand il sera disponible.
- **Salle de lecture** : introduction, puis présentation de la Formation de Gayhurst et du cadre stratigraphique des Cantons-de-l'Est et de la Beauce (24 diapositives tirées de la thèse de doctorat d'O. Caron, UQAM, 2013 ; figures nettoyées à 300 ppp et trois figures redessinées en français).

**Où mettre chaque donnée : voir [`data/README.md`](data/README.md).**

## Configuration

Un seul fichier règle l'emprise, les titres et la projection : [`assets/config.js`](assets/config.js).

- `bounds` : emprise d'ouverture de la carte (actuellement l'Estrie, dont Brome-Missisquoi et La Haute-Yamaska, et la Beauce)
- `projection` : fuseau MTM des grilles 3D et des coupes (MTM 7, EPSG:2949, par défaut)
- `centre3d` : point de vue d'ouverture en 3D (Sherbrooke)

## Accès

Comme l'atlas de la CMM, les pages sont **protégées par le même mot de passe temporaire** (`assets/garde.js`) et ne sont pas indexées (`robots.txt`, balise `noindex`). Un appareil déjà autorisé sur l'atlas de la CMM l'est aussi ici. Pour ouvrir le site au public, retirer la ligne `<script src="assets/garde.js…">` des trois pages HTML.

## Structure

```
index.html, 3d.html, salle-de-lecture.html
assets/
  config.js        réglages de la région
  app.js           carte : symbologie, légende, fonds de carte, fiches
  couches.js       forages, hydrographie, thèmes, relief
  historique.js    cartes anciennes (swipe avant/après)
  archeo.js        archéologie et patrimoine (données ouvertes)
  coupe.js         coupe géologique (carte et 3D)
  scene3d.js       environnement 3D (three.js)
  salle.js         salle de lecture
  style.css, page.css, garde.js, img/
data/              données (voir data/README.md)
tools/             scripts de préparation (QGIS, GDAL, Python)
```

## Outils

| Script | Rôle |
|---|---|
| `tools/gpkg_vers_topojson.py` | GeoPackage de la carte du Quaternaire → `data/carte_quaternaire.topojson` |
| `tools/extraire_blocs_mnt.py`, `tools/modele3d_estrie.py` | Modèle 3D actuel : MNT 10 m + isopaque → toit du roc, grille de base, tuiles 10 m (branche `tuiles`), GeoTIFF 10 m |
| `tools/extraire_figures_these.py`, `tools/dessiner_figures_salle.py`, `tools/cartes_gayhurst.py`, `tools/salle_gayhurst.py` | Figures de la thèse (D2412.pdf) nettoyées → `data/salle/gayhurst/*.webp` ; figures redessinées en SVG (cadre stratigraphique, coupe type, trois faciès, coupes de New Mexico et de Coaticook) ; cartes du lac à 370 m et 430 m et des exutoires redessinées sur le MNT Copernicus GLO-90 (`python tools/cartes_gayhurst.py D2412.pdf CACHE data/salle/gayhurst`) ; diapositives Gayhurst dans `data/salle/diapos.json` |
| `tools/forages_these_vers_geojson.py` | Forages et coupes du dossier FORAGES_DATAS (thèse d'O. Caron : compilations STRAT_SECTIONS et Chaudière, McCormack, Simard, MENV/MDDEP, MTQ, puits du Vermont et du Maine) → `data/couches/forages_these.geojson`, `usa.pmtiles`, et ajout à `data/3d/forages_3d.json`. À relancer après `tools/forages_3d.py` |
| `tools/preparer_3d.py` | MNT + isopaque (ou roc) → grilles de la page 3D (version générique) |
| `tools/mnt_provisoire_terrarium.py` | Relief provisoire de la page 3D (déjà exécuté) |
| `tools/exporter_atlas.py`, `tools/tuiler_*.py`, `tools/decouper_cartes_historiques.py`, `tools/catalogue_historique.py`, `tools/extraire_pptx_salle.py`, `tools/tuiles_3d_*.py` | Repris tels quels du projet CMM : **les chemins (`E:\01_CMM\…`) et les noms de couches en tête de chaque script sont à adapter** aux données de l'Estrie et de la Beauce |

Bibliothèques (CDN) : MapLibre GL JS 4.7, PMTiles 3.2, topojson-client 3.1, three.js 0.170. Fonds de carte : Esri, CARTO, OpenFreeMap (OpenStreetMap).
