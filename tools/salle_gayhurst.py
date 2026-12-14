"""Ajoute à data/salle/diapos.json la présentation de la Formation de Gayhurst
tirée de la thèse de doctorat d'Olivier Caron (UQAM, 2013).
Usage : python tools/salle_gayhurst.py data/salle/diapos.json"""
import json, sys

T = "Caron (2013)"
def src(fig, page, extra=""):
    return f"Source : {T}, {fig}, p. {page}{extra}."

G = "gayhurst/"
diapos = [
 {"titre": "La Formation de Gayhurst et le cadre stratigraphique",
  "image": G + "f1-1_localisation.webp",
  "texte": [
   "Cette section présente la succession des sédiments quaternaires des Cantons-de-l'Est et de la Beauce, et en particulier la Formation de Gayhurst : les dépôts d'un grand lac retenu par la glace il y a environ 45 000 à 55 000 ans.",
   "Elle reprend le texte et les figures de la thèse de doctorat d'Olivier Caron, qui couvre plus de 17 000 km² dans les bassins versants des rivières Saint-François et Chaudière : cartographie, coupes stratigraphiques, modèle 3D, datation et paléogéographie.",
   src("figure 1.1", 3, " (localisation de la région d'étude)")]},

 {"titre": "Le cadre stratigraphique régional",
  "image": G + "r5-15_cadre_stratigraphique.svg",
  "medias": [G + "f1-8_coupe_synthese.webp"],
  "texte": [
   "Sous nos pieds, la Beauce et les Cantons-de-l'Est conservent une succession de tills, de sédiments de lacs glaciaires et de sédiments de rivières. Chaque avancée du glacier a laissé un till ; chaque recul a laissé des lacs, puis des rivières.",
   "Les dépôts les plus anciens sont préservés surtout au fond des vallées, sous le till de surface. Ils peuvent dépasser 40 m d'épaisseur.",
   "La partie haute du roc, à gauche, représente l'anticlinorium des monts Notre-Dame, limite entre les Basses-Terres du Saint-Laurent et les Appalaches.",
   "En haut, le cadre redessiné en français d'après la figure 5.15, avec les âges obtenus dans la thèse. En bas, la coupe synthèse d'origine.",
   src("figures 5.15 (redessinée) et 1.8", "282 et 25", ", tirées de Caron et Lamothe, 2007")]},

 {"titre": "Les unités, de la plus ancienne à la plus récente",
  "image": G + "t1-1_unites.webp",
  "texte": [
   "• Sédiments pré-Johnville (pré-Illinoien) : graviers de rivières d'un intervalle sans glace, datés à environ 190 000 ans à la rivière Grande-Coulée (Balescu et al., 2001).",
   "• Till de Johnville (Illinoien) : till gris graveleux, avec roches du Bouclier canadien (gneiss) apportées par l'inlandsis laurentidien.",
   "• Formation de Massawippi (Sangamonien, dernier interglaciaire) : sédiments de rivières et de lacs, débris organiques, bois. Le drainage coule librement vers le Saint-Laurent.",
   "• Till de Chaudière (début du Wisconsinien) : till surtout de roches locales, écoulement vers l'ouest et le sud-ouest.",
   "• Formation de Gayhurst (Wisconsinien moyen) : sédiments d'un lac proglaciaire entre les glaciations Chaudière et Lennoxville.",
   "• Till de Lennoxville (Wisconsinien supérieur) : le till de surface, qui recouvre toute la région, avec à sa base la Lentille de Drolet en Haute-Chaudière.",
   "• Après la glace (depuis environ 14 000 ans) : lacs glaciaires tardifs (Memphrémagog), mer de Champlain, alluvions et tourbières.",
   src("tableau 1.1", 26, " (d'après Parent, 1987a, 1987b et Lamothe et al., 1992)")]},

 {"titre": "Ce qu'on voit en surface",
  "image": G + "f2-1_formations_superficielles.webp",
  "texte": [
   "La carte des formations superficielles des deux bassins versants montre surtout le Till de Lennoxville, les dépôts fluvioglaciaires des moraines et des eskers, les sédiments des lacs glaciaires tardifs et ceux de la mer de Champlain au nord-ouest.",
   "Les formations anciennes, dont le Gayhurst, n'affleurent que dans quelques coupes le long des rivières. Il faut les forages et le modèle 3D pour suivre leur extension.",
   src("figure 2.1", 56)]},

 {"titre": "Pourquoi un lac à cet endroit ?",
  "image": G + "f4-1_extension_max.webp",
  "texte": [
   "Les rivières Saint-François et Chaudière coulent vers le nord-ouest, vers le Saint-Laurent. Quand le glacier occupe la vallée du Saint-Laurent et le piémont, il bloque cet écoulement : les eaux s'accumulent contre la glace et forment des lacs glaciaires dans les vallées appalachiennes.",
   "Cela s'est produit à chaque avancée et à chaque recul du glacier. Le lac Gayhurst est le plus étendu de ces lacs anciens. La figure montre son extension maximale.",
   src("figure 4.1", 207)]},

 {"titre": "Le lac proglaciaire Gayhurst : ce qu'on en savait",
  "image": G + "f1-15_lac_gayhurst_370.webp",
  "texte": [
   "McDonald et Shilts (1971) ont défini la Formation de Gayhurst. Le lac était retenu au sud par les montagnes Frontalières et au nord par la marge du glacier, à la limite entre les Basses-Terres et les Appalaches.",
   "Shilts (1981) a décrit la coupe type près de Lac-Drolet et de Saint-Samuel-de-Gayhurst : des varves à la base, un delta sableux au milieu, puis des varves fines au sommet, sous le Till de Lennoxville.",
   "La datation restait incertaine : environ 27 000 à 29 000 ans selon Shilts, puis 30 000 à 45 000 ans par luminescence (Hardy, 1997).",
   src("figure 1.15", 36, " (modifiée de McDonald et Shilts, 1971)")]},

 {"titre": "Deux niveaux de lac : 370 m puis 430 m",
  "image": G + "f1-12_phases_370_430.webp",
  "texte": [
   "Phase basse, vers 370 ± 5 m : le glacier est au plus loin de son recul. Le lac se vide par les cols les plus bas, vers l'est (lac Fortin–lac Joli, lac Veilleux, rivières Famine et Daaquam vers le fleuve Saint-Jean).",
   "Phase haute, vers 430 m : le glacier avance de nouveau, bouche les exutoires bas, et le niveau monte d'environ 50 m. L'eau passe alors par les cols de 430 m au sud de Woburn. Le delta de Lac-Drolet est noyé.",
   "Shilts (1981) estime la vitesse d'avancée du glacier à environ 60 à 160 m par an, d'après le nombre de varves déposées sur le delta.",
   src("figure 1.12", 32, " (modifiée de Shilts, 1981)")]},

 {"titre": "La coupe type de Gayhurst",
  "image": G + "f2-30_localisation_coupe_type.webp",
  "texte": [
   "La coupe type est sur la rive ouest de la rivière Chaudière, dans l'ancien canton de Saint-Samuel-de-Gayhurst, près d'un petit barrage hydroélectrique abandonné dans les années 1950. Elle est à 403 m d'altitude, fait environ 200 m de long et 40 m de haut.",
   "Les forages faits sur le site du barrage (Shilts, 1981) ont permis de compter de 3 500 à 4 000 couplets de varves : si ces couplets sont annuels, le lac a duré au moins 3 500 ans.",
   src("figure 2.30", 115)]},

 {"titre": "La coupe type en photos",
  "image": G + "f2-31_photos_coupe_type.webp",
  "texte": [
   "• A : varves déformées à la base de la coupe",
   "• B : rythmites centimétriques sous le delta",
   "• C : concrétions des varves de la base",
   "• D : lits obliques du delta, qui avancent vers le nord",
   "• E : contact entre le delta et le membre supérieur",
   "• F : glissements sous-aquatiques dans les varves d'englaciation",
   "• G : galet de délestage (tombé d'un glaçon flottant) dans les varves du sommet",
   "• H : till argileux de la Lentille de Drolet",
   "• I : échantillon de datation IRSL dans le delta",
   src("figure 2.31", 117)]},

 {"titre": "La succession à la coupe type",
  "image": G + "r2-32_coupe_type.svg",
  "medias": [G + "f2-32_log_coupe_type.webp"],
  "texte": [
   "De bas en haut : des silts et argiles rythmés avec concrétions (membre inférieur), environ 18 m de sables deltaïques bien triés à lits obliques vers le nord (membre deltaïque), puis des varves fines d'avancée glaciaire (membre supérieur), sous la Lentille de Drolet et le Till de Lennoxville.",
   "Les couplets passent d'environ 0,5 cm sur le delta à 3 cm sous le till : le glacier se rapproche. Les varves du sommet ne contiennent que quelques diatomées, aucun ostracode ni débris végétal : un milieu presque stérile.",
   src("figure 2.32", 118, " (redessinée en haut, originale en bas)")]},

 {"titre": "Le delta de Gayhurst",
  "image": G + "f5-10_delta_gayhurst.webp",
  "texte": [
   "Le delta a été construit par une paléo-rivière Chaudière qui se jetait dans le lac. Son sommet donne le niveau du lac pendant la phase basse, environ 370 m.",
   "L'absence de grands lits frontaux suggère un delta qui s'est construit lentement sur un fond de lac en pente douce, comme le delta actuel de la rivière Arnold dans le lac Mégantic.",
   "Un delta semblable existe dans la vallée de la rivière Drolet, 2 km au nord. Le modèle 3D de la thèse confirme l'étendue de ce paléoenvironnement.",
   src("figure 5.10", 272)]},

 {"titre": "Trois faciès pour la Formation de Gayhurst",
  "image": G + "r2-46_trois_facies.svg",
  "texte": [
   "La thèse propose une nouvelle subdivision de la Formation de Gayhurst en trois membres :",
   "• Faciès I : sables et graviers fluvioglaciaires laissés par la fonte du glacier Chaudière, puis rythmites déposées au fond du lac pendant le recul de la glace. Ces rythmites peuvent atteindre 100 m d'épaisseur dans la vallée de la Chaudière.",
   "• Faciès II : sables deltaïques, de 22 à 47 m d'épaisseur près de la coupe type, déposés pendant que le niveau du lac montait.",
   "• Faciès III : varves distales minces (moins de 1 cm) de silt et d'argile, déposées pendant l'avancée du glacier Lennoxville, quand le lac atteint 430 m.",
   "Au total, les sédiments de Gayhurst dépassent par endroits 100 m d'épaisseur.",
   src("figure 2.46", 143, " (redessinée)")]},

 {"titre": "De nouvelles coupes dans les deux bassins",
  "image": G + "f5-5_localisation_coupes.webp",
  "texte": [
   "Les travaux de terrain (dont les camps de terrain de l'UQAM) ont permis de trouver 19 nouvelles coupes. Les plus importantes :",
   "• rivière Tomifobia à Stanstead : sables et graviers fluvioglaciaires du glacier Chaudière sous des rythmites, qu'on attribuait auparavant à la seule déglaciation finale (Boissonnault, 1983) ;",
   "• rivière Niger : sédiments fluvioglaciaires enfouis sous des varves et le till de surface ;",
   "• Saint-Georges-de-Beauce : épandage sous-aquatique recouvert de rythmites déposées sous environ 200 m d'eau ;",
   "• rivière Moe (coupes M et J) : la succession complète Chaudière–Gayhurst–Lennoxville, avec jusqu'à 985 varves comptées à la coupe J ;",
   "• rivière Coaticook (la Fruiterie) et rivière Eaton Nord (New Mexico) : voir plus loin.",
   "Pour la première fois, un grand volume de sédiments fluvioglaciaires du glacier Chaudière est reconnu dans le bassin de la Saint-François (Tomifobia, Niger, Coaticook).",
   src("figure 5.5", 264)]},

 {"titre": "La coupe M de la rivière Moe",
  "image": G + "f2-35_photos_moe_m.webp",
  "texte": [
   "Sur la rive nord de la rivière Moe, à environ 7,5 km au nord-est de Coaticook, cette coupe de 36 m expose trois tills séparés par des sables et des rythmites.",
   "• À la base, un till riche en roches du Bouclier (environ 22 % de gneiss), probablement le Till de Johnville ;",
   "• des sables d'environ 10 m (Formation de Massawippi ?) ;",
   "• le Till de Chaudière (16 m) ;",
   "• environ 3 m de varves du Gayhurst (au moins 400 ans), puis 5 m de sables d'exondation du lac ;",
   "• le Till de Lennoxville au sommet.",
   src("figure 2.35", 124)]},

 {"titre": "La coupe de New Mexico, rivière Eaton Nord",
  "image": G + "r-coupe_new_mexico.svg",
  "medias": [G + "f2-28_photos_new_mexico.webp", G + "f2-27_coupe_new_mexico.webp"],
  "texte": [
   "Mise à nu en 1997 par un glissement de terrain le long de la rivière Eaton Nord, la coupe de New Mexico mesure environ 130 m de large et 50 m de haut. C'est la plus simple sur le plan stratigraphique, mais la plus complexe par ses déformations glaciaires.",
   "• Au sommet, les sables et silts de la Formation de Memphrémagog, déposés dans le lac glaciaire de la fin de la déglaciation.",
   "• En dessous, plus de 10 m de Till de Lennoxville, à fabrique orientée vers le sud-est.",
   "• Puis plus de 25 m de silts et de sables fins interstratifiés, très déformés dans la partie haute. Ils sont attribués à la Formation de Gayhurst grâce à un âge de luminescence d'environ 50 ka, très reproductible (Lamothe et al., 2000).",
   "Le sommet de ces sables, vers 300 m d'altitude, est bien sous le niveau de 370 m du lac. Ils se sont donc probablement déposés devant un delta, pendant que le lac montait parce que la glace bloquait un exutoire régional.",
   "En bas : photos de la coupe (A, 1998, tirée de Lamothe et al., 2000 ; B, 2010), puis la figure d'origine avec la carte et les analyses pétrographiques.",
   src("figures 2.27 (colonne A redessinée) et 2.28", "108-109")]},

 {"titre": "La coupe de la Fruiterie, rivière Coaticook",
  "image": G + "r-coupe_coaticook.svg",
  "texte": [
   "Dans la vallée de la rivière Coaticook, la coupe de la Fruiterie expose, sous le Till de Lennoxville, le faciès I de la Formation de Gayhurst : des rythmites déposées au fond du lac, sur une épaisse accumulation de graviers et de sables fluvioglaciaires.",
   "Ces sables et graviers ont été laissés par les eaux de fonte du glacier Chaudière lors de son recul. Ils remplissent les vallées enfouies orientées vers le sud-ouest, comme celles de la Niger, de la Coaticook et de l'Eaton.",
   "Avec les coupes de la Tomifobia et de la Niger, Coaticook est l'un des sites où la thèse reconnaît pour la première fois un important volume de sédiments fluvioglaciaires du glacier Chaudière dans le bassin de la Saint-François. On les attribuait auparavant à la seule déglaciation finale.",
   src("figure 5.6", 265, " (colonne « Coaticook Fruiterie section » redessinée) ; sections 2.5.1, 5.9.2.2 et 6.1.1")]},

 {"titre": "Corrélations le long des vallées",
  "image": G + "f5-6_correlations.webp",
  "texte": [
   "Les coupes mesurées le long des vallées de la Saint-François et de la Chaudière se corrèlent : on retrouve partout la même trilogie Till de Chaudière, Formation de Gayhurst, Till de Lennoxville, avec par endroits les unités plus anciennes en dessous.",
   src("figure 5.6", 265)]},

 {"titre": "Dater le Gayhurst par luminescence",
  "image": G + "r5-15_cadre_stratigraphique.svg",
  "medias": [G + "f5-15_cadre_ages_irsl.webp"],
  "texte": [
   "La thèse a daté les sédiments par luminescence stimulée par infrarouge (IRSL), au laboratoire Lux de l'UQAM, sur des varves (lits d'hiver) et sur des sables.",
   "• Sables du delta, coupe type : 45 ± 5 ka. Échantillon bien remis à zéro, jugé très fiable. C'est la première datation absolue qui confirme que le Gayhurst date du Wisconsinien moyen.",
   "• Varves du sommet (faciès III), coupe type : 56 ± 6 ka.",
   "• Sables deltaïques de New Mexico et de la rivière Moe : environ 50 ka.",
   "• Varves sur le Till de Chaudière à Eaton Corner : 85 ± 2 ka, début de la glaciation Chaudière.",
   "• Formation de Massawippi (rivière des Plante) : 102 ± 12 ka (Lamothe, non publié).",
   "• Varves de déglaciation de la Missisquoi : 24 ± 2 ka, trop vieilles d'environ 10 ka parce que les grains n'ont pas été bien remis à zéro. Cela montre les limites de la méthode sur les varves proches de la glace.",
   "Conclusion : la phase du delta a probablement eu lieu entre 40 000 et 50 000 ans.",
   src("figure 5.15", 282, " (redessinée en français en haut, originale en bas)")]},

 {"titre": "Paléogéographie : la phase basse et la phase haute",
  "image": G + "c5-16a_lac_370m.webp",
  "medias": [G + "c5-16b_lac_430m.webp"],
  "texte": [
   "A : après le recul du glacier Chaudière, la glace est au pied des Appalaches. Le lac se tient vers 370 m. Les eaux de fonte ont laissé d'épais sables et graviers dans les vallées enfouies orientées vers le sud-ouest (Niger, Coaticook, Eaton, Samson, Chaudière).",
   "B : l'inlandsis laurentidien avance de nouveau vers le sud-est. Il bouche les exutoires bas et le lac monte brusquement à 430 m. Les varves minces du faciès III enregistrent cette avancée, qui mettra en place le Till de Lennoxville.",
   "Cartes redessinées sur le relief actuel (MNT Copernicus) : le lac couvre les terres sous 370 m puis 430 m, devant le front glaciaire tracé dans la thèse. Le relief n'est pas corrigé du rebond glacio-isostatique.",
   src("figure 5.16", 286, " (redessinée)")]},

 {"titre": "Où l'eau du lac s'écoulait-elle ?",
  "image": G + "c5-17_exutoires.webp",
  "texte": [
   "Si la vallée du Saint-Laurent est restée couverte de glace, l'eau du lac devait sortir par le sud ou l'est :",
   "• vers 427 m, au sud, dans le bassin de la rivière Dead (Maine) ;",
   "• vers 397 m, par les rivières Daaquam et Famine, vers le fleuve Saint-Jean (Nouveau-Brunswick) ;",
   "• vers 305 m, à l'ouest, par un col à La Guadeloupe vers le bassin de la Saint-François ;",
   "• et, à l'échelle régionale, par la dépression d'Island Pond et la vallée du Connecticut (Vermont, New Hampshire), où d'épais sables et graviers sont préservés sous le till.",
   "Le trajet exact reste à confirmer. L'enjeu dépasse la région : un tel apport d'eau douce a pu influencer la circulation de l'Atlantique Nord et le climat.",
   src("figure 5.17", 287, " (redessinée à l'échelle régionale)")]},

 {"titre": "Le modèle 3D : épaisseur des sédiments",
  "image": G + "f3-9_isopaque.webp",
  "medias": [G + "f5-12_epaisseur_pre_lennoxville.webp"],
  "texte": [
   "Le modèle 3D de la thèse intègre forages, affleurements rocheux, coupes stratigraphiques et coupes géologiques interprétées.",
   "En haut : épaisseur totale des sédiments quaternaires. En bas : épaisseur des sédiments plus anciens que le Till de Lennoxville. Ces sédiments anciens sont confinés dans les vallées tributaires et sous les plaines alluviales, et une grande partie de leur volume appartient à la Formation de Gayhurst.",
   src("figures 3.9 et 5.12", "174 et 277")]},

 {"titre": "Une coupe à travers les deux bassins",
  "image": G + "f5-14_coupe_schematique.webp",
  "texte": [
   "La coupe schématique à travers les bassins de la Saint-François et de la Chaudière montre les vallées enfouies dans le roc, remplies de sédiments anciens et recouvertes par le till de surface.",
   "Tracer de telles coupes a permis de résoudre plusieurs problèmes de géométrie dans le modèle 3D. On peut en tracer d'autres avec l'outil « Tracer une coupe » de la page 3D.",
   src("figure 5.14", 279)]},

 {"titre": "Ce qui reste à éclaircir",
  "texte": [
   "Deux hypothèses s'opposent pour relier les Appalaches et les Basses-Terres du Saint-Laurent :",
   "• Hypothèse A (Lamothe et al., 1992) : le glacier s'est fortement réduit au Wisconsinien moyen. Le lac Gayhurst a pu se vider vers les Basses-Terres et correspondre en partie aux Varves grises des Sédiments de Saint-Pierre. Les dates d'environ 44 000 à 50 000 ans obtenues dans les Basses-Terres (rivière Bécancour ; Godbout et Lamothe) et le grand volume de sédiments fluvioglaciaires vont dans ce sens.",
   "• Hypothèse B (McDonald et Shilts, 1971) : le lac ne s'est jamais vidé entre les glaciations Chaudière et Lennoxville, et la succession Chaudière–Gayhurst–Lennoxville correspond au seul Till de Gentilly des Basses-Terres. On n'observe en effet ni discordance ni sol ancien dans le Gayhurst.",
   "La thèse juge l'hypothèse A la plus probable, sans pouvoir écarter la B. Il faudrait de nouveaux forages stratigraphiques au Vermont et dans la vallée de la rivière Saint-Jean pour trancher.",
   src("sections 5.10 et 6.1.4", "288-289 et 295-296")]},

 {"titre": "Référence",
  "texte": [
   "Caron, Olivier (2013). Synthèse et modèle cartographique 3D des formations quaternaires pour les bassins-versants des rivières Chaudière et Saint-François : géochronologie, stratigraphie et paléogéographie wisconsinienne du sud du Québec. Thèse de doctorat en sciences de la terre et de l'atmosphère, Université du Québec à Montréal, 391 p.",
   "Plusieurs figures sont reprises ou modifiées par l'auteur à partir de travaux antérieurs (McDonald et Shilts, 1971 ; Shilts, 1981 ; Parent, 1987 ; Parent et Occhietti, 1999 ; Caron et Lamothe, 2007). La source de chaque figure est indiquée sous la diapositive. Plusieurs figures ont été redessinées en français : les cartes du lac sur le relief actuel (MNT Copernicus GLO-90) et les coupes et schémas en dessin vectoriel. Les autres figures des chapitres IV et V restent en anglais, comme dans la thèse."]},
]

f = sys.argv[1]
d = json.load(open(f, encoding="utf-8"))
titres = {s["titre"] for s in diapos}
ds = [s for s in d["diapos"] if s.get("titre") not in titres]
# la présentation se place après l'introduction, avant « Contenu à venir »
d["diapos"] = ds[:1] + diapos + ds[1:]
json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(d["diapos"]), "diapositives")
