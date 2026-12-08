/* Configuration du portail PACES Estrie-Beauce.
   C'est le seul fichier à modifier pour changer l'emprise, les titres ou la projection.
   Toutes les pages (carte, 3D, salle de lecture) le chargent en premier. */
window.ATLAS_CONFIG = {
  // Textes
  sigle: 'PACES Estrie-Beauce',
  region: 'Estrie et Beauce',
  credits: 'Olivier J. Caron · GeoLAS',
  institution: 'Département de géographie, UQAM',

  // Emprise d'ouverture de la carte [ouest, sud, est, nord] en degrés (WGS84).
  // Couvre l'Estrie (dont Brome-Missisquoi et La Haute-Yamaska) et la Beauce (Nouvelle-Beauce, Robert-Cliche, Beauce-Centre, Beauce-Sartigan).
  bounds: [-72.65, 44.50, -70.30, 46.21],

  // Emprise utilisée pour filtrer les données ouvertes en ligne (archéologie, patrimoine) : un peu plus large.
  filtre: [-73.25, 44.95, -69.95, 46.75],

  // Tuile de vignette pour les boutons de fond de carte (z, x, y) : centrée sur Sherbrooke.
  vignette: { z: 9, x: 153, y: 183 },

  // Projection des données 3D et des coupes : MTM fuseau 7 (NAD83 SCRS, EPSG:2949).
  // Si vos grilles sont en MTM 8 (EPSG:2950), mettez lon0: -73.5. Le fichier data/3d/meta.json peut aussi l'imposer.
  projection: { nom: 'MTM7', epsg: 2949, lon0: -70.5, k0: 0.9999, x0: 304800 },

  // Point de vue d'ouverture en 3D (lon, lat) : Sherbrooke. null = centre des grilles.
  centre3d: [-71.89, 45.40],

  // Dépôt où pousser les tuiles 3D haute résolution (branche « tuiles »), si vous en produisez.
  tuiles3d: 'https://raw.githubusercontent.com/geolas2023/Projet_Estrie_Beauce/tuiles/relief3d/',
};
