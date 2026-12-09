# Tuiles 3D (branche « tuiles »)

Tuiles haute résolution de la page 3D, servies par raw.githubusercontent.com (voir `tuiles3d` dans `assets/config.js` de la branche principale).

- `relief3d/t10/NN_MM.i16` : MNT puis toit du roc, 257 × 257 sommets chacun, pas de 10 m, MTM 7 (Int16, décimètres, nodata −32768)
- `relief3d/t10/NN_MM.jpg` : relief ombré de la tuile

Produites par `tools/modele3d_estrie.py` (MNT 10 m MNTtif1.tif ; toit du roc = MNT − isopaque PACES Estrie-Beauce). Index : `data/3d/t10_index.json`.
