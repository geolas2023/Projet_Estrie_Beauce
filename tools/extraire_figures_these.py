"""Extrait les figures de la thèse d'O. Caron (UQAM, 2013 ; Archipel D2412) pour la salle de lecture.
Chaque page est rendue à 200 ppp (pdftoppm), recadrée entre deux ordonnées (en points PDF,
au-dessus de la légende), puis enregistrée en WebP dans data/salle/gayhurst/.
Usage : python tools/extraire_figures_these.py D2412.pdf data/salle/gayhurst"""
import os, subprocess, sys, tempfile
from PIL import Image
import numpy as np
PDF, SORTIE = sys.argv[1], sys.argv[2]
os.makedirs(SORTIE, exist_ok=True)
# page du PDF : (haut, bas, nom)  — numéro de page imprimé = page du PDF - 33
C={36:(212,530,'f1-1_localisation'),58:(150,620,'f1-8_coupe_synthese'),59:(130,780,'t1-1_unites'),
65:(95,625,'f1-12_phases_370_430'),69:(95,554,'f1-15_lac_gayhurst_370'),89:(95,672,'f2-1_formations_superficielles'),
148:(155,657,'f2-30_localisation_coupe_type'),150:(60,621,'f2-31_photos_coupe_type'),151:(95,563,'f2-32_log_coupe_type'),
157:(171,649,'f2-35_photos_moe_m'),176:(348,679,'f2-46_trois_facies'),
207:(60,676,'f3-9_isopaque'),240:(95,624,'f4-1_extension_max'),297:(60,620,'f5-5_localisation_coupes'),
298:(60,605,'f5-6_correlations'),305:(95,650,'f5-10_delta_gayhurst'),
310:(60,689,'f5-12_epaisseur_pre_lennoxville'),312:(60,668,'f5-14_coupe_schematique'),315:(95,634,'f5-15_cadre_ages_irsl'),
319:(95,629,'f5-16_paleogeographie'),320:(357,676,'f5-17_exutoires')}
K = 200 / 72
with tempfile.TemporaryDirectory() as tmp:
  for p,(t,b,n) in C.items():
    base = os.path.join(tmp, 'p%d' % p)
    subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', '200', '-png', '-singlefile', PDF, base], check=True)
    im = Image.open(base + '.png').convert('RGB')
    im = im.crop((0, int(t*K), im.width, int(b*K)))
    a = np.asarray(im.convert('L')) < 215
    rows = np.where(a.sum(1) > 3)[0]; cols = np.where(a.sum(0) > 3)[0]
    if len(rows): im = im.crop((max(cols[0]-15,0), max(rows[0]-15,0), min(cols[-1]+15,im.width), min(rows[-1]+15,im.height)))
    if im.width > 2000: im = im.resize((2000, int(im.height*2000/im.width)), Image.LANCZOS)
    im.save(os.path.join(SORTIE, n + '.webp'), quality=82)
    print(n, im.size)
