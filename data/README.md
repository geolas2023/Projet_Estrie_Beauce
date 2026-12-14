# Où déposer les données

Chaque page lit ses données dans `data/`. Un fichier absent ne bloque rien : la page s'ouvre et affiche « à venir » à l'endroit concerné. Pour ajouter une donnée, on dépose le fichier au bon endroit, puis on le pousse sur GitHub. Le site se met à jour en une ou deux minutes.

Projection des grilles 3D : **NAD83 SCRS / MTM 7 (EPSG:2949)** par défaut. Pour en changer, modifier `projection` dans `assets/config.js` (et refaire les grilles avec `--epsg`).

## Résumé

| Donnée | Fichier(s) à déposer | Page | Outil pour le produire |
|---|---|---|---|
| Carte du Quaternaire | `data/carte_quaternaire.topojson` | Carte, onglet Légende | `tools/gpkg_vers_topojson.py` |
| Légende CGC (couleurs, descriptions) | `data/legende.json` (déjà là) | Carte | à modifier seulement pour ajouter des codes |
| Forages, sondages, observations | `data/couches/forages.pmtiles` + `data/couches/index.json` | Carte, onglet Forages | `tools/exporter_atlas.py` (QGIS) |
| Forages de la thèse (FORAGES_DATAS) et puits du Vermont et du Maine | `data/couches/forages_these.geojson`, `usa.pmtiles` + `index.json` ; `data/3d/forages_3d.json` | Carte (onglet Forages, fiches, coupes) et 3D | `tools/forages_these_vers_geojson.py` |
| Hydrographie | `data/couches/hydro.pmtiles` | Carte, onglet Affichage | `tools/exporter_atlas.py` |
| Couches thématiques (MRC, socle, isopaques…) | `data/couches/thematiques.pmtiles` | Carte, onglet Affichage | `tools/exporter_atlas.py` |
| Relief ombré et MNT LiDAR | `data/couches/rasters/*.pmtiles` + `index.json` | Carte, onglet Affichage | `tools/tuiler_relief.py`, `tools/tuiler_mnt.py` |
| Cartes anciennes, photos aériennes | `data/historique/*.pmtiles` + `data/cartes_historiques.json` | Carte, onglet Cartes anciennes | `tools/decouper_cartes_historiques.py`, `tools/catalogue_historique.py` |
| Rapports archéologiques (facultatif) | `data/archeo/bna_rapports.geojson` | Carte, onglet Archéologie | — |
| Surface, toit du roc, épaisseur | `data/3d/mnt_40m.i16`, `roc_40m.i16`, `ombrage.jpg`, `meta.json` | 3D, et coupes de la carte | `tools/preparer_3d.py` |
| Diapositives, figures, vidéos | `data/salle/diapos.json` + images `.webp`/`.jpg`, vidéos `.mp4` | Salle de lecture | `tools/extraire_pptx_salle.py` (depuis un PowerPoint) |

## Carte du Quaternaire

- Fichier : `data/carte_quaternaire.topojson`, en WGS84, avec un objet nommé `carte` (le premier objet est pris sinon).
- Champs : `CODE_CGC` (obligatoire, ex. `Tc`, `MGa`, `Ap`, `Eau`) et `AIRE_M2` (superficie en m², pour la légende). Champs facultatifs affichés dans la fiche : `CODE`, `MAT_IRDA`, `REGLE_CGC`, `CHG_CGC` (`oui` = reclassé, surlignable), `NB_POLY`, `SOL1`, `IDENTIF`.
- Les couleurs viennent de `data/legende.json` (légende CGC v11, la même que pour la CMM). Le nombre de polygones et la superficie par classe sont calculés automatiquement. Un code absent de la légende s'affiche en gris dans « Autres codes ».
- Depuis un GeoPackage exporté d'ArcGIS Pro ou de QGIS (en MTM 7) :

  ```
  python tools/gpkg_vers_topojson.py carte.gpkg data/carte_quaternaire.topojson 1 -70.5 carte_quaternaire
  ```
  (tolérance de simplification 1 m ; `-73.5` si les données sont en MTM 8.)

## Forages et couches vectorielles

`data/couches/index.json` dit quels fichiers existent. Exemple quand les trois archives sont déposées :

```json
{
  "fichiers": ["forages", "hydro", "thematiques"],
  "forages": [
    { "id": "sih", "nom": "Puits et forages (SIH)", "org": "MELCCFP", "couleur": "#0a5a70", "full": "sih", "lite": "sih_lite" },
    { "id": "observations", "nom": "Observations de terrain", "org": "GeoLAS", "couleur": "#e0a800", "full": "observations" }
  ]
}
```

- `full` est le nom de la couche dans `forages.pmtiles` ; `lite` (facultatif) une version allégée pour les petits zooms.
- Les champs lus dans la fiche : `prof` (profondeur, m) et `strat` (stratigraphie « 0–2,5 m : sable | 2,5–8 m : till | … »), plus tout autre attribut.
- Sans clé `forages`, `hydro` ou `themes`, les listes par défaut de `assets/couches.js` s'appliquent.
- Relief LiDAR : ajouter `"relief": { "fichier": "HILL.pmtiles", "bounds": [ouest, sud, est, nord] }` et/ou `"mnt": { "fichier": "MNT.pmtiles", ... }` (fichiers dans `data/couches/rasters/`). Un gros fichier peut être servi d'ailleurs avec `"url"` au lieu de `"fichier"`. Pour le MNT, `"legende"` (étiquettes réparties également sous la barre) et `"degrade"` (dégradé CSS) remplacent la légende par défaut.
- LiDAR du Québec (MRNF, Forêt ouverte) : `tools/lidar_quebec_telecharger.ps1` télécharge les feuillets, `tools/lidar_quebec_pipeline.ps1` vérifie, mosaïque (COG MTM 7) et lance `tools/tuiler_lidar_quebec.py`, qui produit `relief_lidar.pmtiles` (relief multidirectionnel 1 m) et `mnt_lidar.pmtiles` (MNT en couleurs), zooms 8 à 17, servis depuis Cloudflare R2.

## Cartes anciennes

Une archive PMTiles par carte dans `data/historique/`, et une entrée par carte dans `data/cartes_historiques.json` :

```json
{ "base_url": "data/historique/",
  "cartes": [ { "id": "Sherbrooke_1950", "titre": "Sherbrooke, photo aérienne", "annee": 1950,
                "fichier": "Sherbrooke_1950.pmtiles", "bounds": [-71.95, 45.37, -71.85, 45.43], "minzoom": 10, "maxzoom": 18 } ] }
```

## Page 3D

Fichiers dans `data/3d/` : `mnt_40m.i16`, `roc_40m.i16` (grille de base, 150 m ; le nom garde « 40m »), `ombrage.jpg`, `meta.json`, `t10_index.json` (index des tuiles 10 m servies par la branche `tuiles`, dossier `relief3d/t10/`).

Modèle actuel (`tools/modele3d_estrie.py`) : MNT 10 m du projet (`MNTtif1.tif`) et isopaque PACES (`F:\00_ESTRIE_BEAUCE\Github\isopaque`, 50 m). Les épaisseurs négatives de l'isopaque (14,5 % des cellules) sont ramenées à 0. Sur la grille de base seulement, une épaisseur d'affichage de 0,5 m minimum évite que le roc scintille à travers la surface ; les tuiles 10 m et les coupes gardent l'épaisseur exacte.

```
python tools/modele3d_estrie.py --blocs <dossier des part_XX.npz> --isopaque F:/00_ESTRIE_BEAUCE/Github/isopaque --depot . --tuiles <sortie>
```

Version générique (un seul MNT et une isopaque en GeoTIFF) :

```
python tools/preparer_3d.py --mnt MNT_LiDAR.tif --epaisseur isopaque.tif --pixel 100 --source "LiDAR MFFP ; isopaque PACES Estrie-Beauce"
```

- `--epaisseur` (épaisseur des sédiments, m) donne `roc = MNT − épaisseur`, ou `--roc` donne directement le toit du roc.
- `--pixel` : 40 m pour un secteur, 100 à 200 m pour toute la région (au-delà d'environ 1 500 × 1 500 cellules, la page devient lente).
- Le même jeu de grilles sert à l'outil « Tracer une coupe » de la carte.
- Clé Google 3D (façades photoréalistes) : `data/3d/config.json`, champ `googleKey` (facultatif).

## Salle de lecture

`data/salle/diapos.json` : une liste de diapositives, chacune avec `titre`, `texte` (liste de paragraphes ; une ligne qui commence par `•` devient une puce), et au besoin `image` (fichier dans `data/salle/`), `medias` (images ou vidéos `.mp4` supplémentaires) et `notes` (notes du présentateur).

```json
{ "diapos": [ { "titre": "Contexte", "texte": ["Paragraphe…", "• puce"], "image": "m01.webp", "notes": ["…"] } ] }
```

Les figures de la présentation sur la Formation de Gayhurst sont dans `data/salle/gayhurst/` (extraites et nettoyées par `tools/extraire_figures_these.py`, figures `r*.svg` redessinées par `tools/dessiner_figures_salle.py`, cartes `c*.webp` du lac Gayhurst redessinées sur le MNT Copernicus GLO-90 par `tools/cartes_gayhurst.py`, diapositives ajoutées par `tools/salle_gayhurst.py`).

Pour partir d'un PowerPoint : `tools/extraire_pptx_salle.py` extrait le texte, les notes, les images et les vidéos (chemins à ajuster en tête du script).
