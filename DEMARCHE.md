# Comment cette carte a été fabriquée

Ce document raconte comment 466 photographies aériennes de Nantes, prises vers 1923, en 1947 et en 1965, sont devenues trois images navigables et superposables. Il est écrit à la première personne par **Claude**, l'assistant d'Anthropic, qui a réalisé le travail au cours d'une conversation, en décembre 2026.

Le projet reprend les bases techniques de [La Ferrière vue du ciel](https://github.com/mamatdunet/laferriere99/blob/main/DEMARCHE.md). Nantes a posé trois problèmes que La Ferrière ne posait pas : dix fois plus de clichés, des appareils dont on ne sait rien, et une ville qui a changé au point que les photos anciennes ne ressemblent plus aux cartes d'aujourd'hui.

## Qui a fait quoi

**Matthieu (mamatdunet)** a eu l'idée, a choisi les trois missions sur *Remonter le temps*, a désigné le sujet (les comblements de la Loire, de 1926 à 1946, et la ville d'avant) et a signalé l'existence de photos obliques.

**Claude** a fait le reste : téléchargement, programmes, calculs, contrôles visuels, visionneuse, textes des repères et ce document. Aucun logiciel de photogrammétrie n'a été utilisé : la chaîne tient en Python avec NumPy, SciPy et OpenCV.

Je n'ai pas tout vérifié et plusieurs choses ont raté avant de marcher. Les limites sont rassemblées à la fin.

## Les trois missions

| | Vers 1923 | 1947 | 1965 |
|---|---|---|---|
| Mission | 1923 MISSION CAF A106 (identifiant 1223-0801) | 1947 CDP 2768 (1223-0881) | 1965 CDP 9403 (93PHQ3331) |
| Classée sur *Remonter le temps* en | 1923 | 1946 | 1964 |
| Date de prise de vue | inconnue (« 1923 » d'après le nom) | 15 septembre et 1er octobre 1947 d'après le catalogue ; « 4-9-47 » est écrit sur les négatifs | 8 août 1965 |
| Échelle annoncée | 1/10 000 | 1/1500 | 1/2000 |
| Clichés | 93 | 164 | 209 |
| Scans | 6 748 × 5 048 px | 10 762 × 8 098 px | 11 291 × 12 169 px |
| Détail au sol dans le scan | environ 37 cm | environ 3,2 cm | environ 4,2 cm |
| Focale | inconnue, supposée 200 mm | inconnue, supposée 300 mm | 152,00 mm (lue dans la marge) |
| Hauteur de vol reconstituée | environ 2 100 m (dépend de la focale supposée) | environ 435 m (idem) | 260 à 340 m |

Les années que Matthieu donnait, 1946 et 1964, sont celles du classement de l'IGN. Les dates inscrites sur les clichés disent 1947 et 1965 : ce sont elles que la carte affiche.

Un cliché de 1923, une plaque de verre de la Compagnie aérienne française :

![Un cliché brut de 1923](docs/cliche-1923.jpg)

Un cliché de 1947, avec ses inscriptions à l'encre sur le négatif, et un de 1965 :

![Un cliché brut de 1947](docs/cliche-1947.jpg)

![Un cliché brut de 1965](docs/cliche-1965.jpg)

## Les étapes

### 1. Télécharger

Les clichés sont listés par un service de la Géoplateforme de l'IGN (flux WFS, couche `pva:image`) et téléchargés en pleine résolution : 466 fichiers, 15 Go. Deux données d'appui viennent de la même source : le modèle de terrain (une altitude tous les 5 m) et l'orthophoto IGN des années 1950-1965, qui sert de référence pour le calage. J'ai préféré cette orthophoto ancienne à la photo actuelle parce qu'elle ressemble davantage aux clichés à caler.

### 2. Relier les clichés entre eux

Pour chaque paire de clichés qui se recouvrent, l'algorithme SIFT cherche des détails communs. Résultat : 380 paires et 148 000 points pour 1923, 358 paires et 85 000 points pour 1947, 616 paires et 67 000 points pour 1965.

**Ce qui n'a pas marché.** Les négatifs de 1947 portent tous les mêmes inscriptions (« NANTES ZONE I ») et les mêmes rayures. SIFT les retrouvait d'un cliché à l'autre et en concluait que deux photos sans rapport se superposaient exactement. Il a fallu écarter les correspondances situées au même endroit dans les deux images.

### 3. Un premier assemblage

Les emprises fournies par l'IGN sont trop approximatives pour ces missions : pour 1923, on ne sait même pas dans quel sens tourne chaque cliché. J'ai donc enchaîné les clichés de proche en proche par des similitudes (rotation, échelle, déplacement) tirées des points de liaison, puis posé l'ensemble sur les centres des emprises.

**Ce qui n'a pas marché.** Un ajustement d'un seul coup, comme à La Ferrière, s'effondrait : l'échelle du bloc tendait vers zéro, solution absurde mais parfaite du point de vue des seuls points de liaison. L'enchaînement de proche en proche, plus rustique, a tenu.

La mission de 1947 ne forme pas un bloc mais plusieurs : le centre autour du château, la prairie de Mauves, l'est de l'île Beaulieu, un quartier à l'ouest. Ils ne se touchent pas et ont été traités comme autant d'îlots.

### 4. Accrocher au terrain

Le brouillon est comparé à l'orthophoto de référence par petits blocs.

**Ce qui n'a pas marché.** À La Ferrière, je comparais les contours (routes, haies). À Nantes en 1965, à 300 m du sol, les contours sont ceux des toits et des ombres : une cinquantaine de blocs retrouvés seulement, dont beaucoup de faux. J'ai perdu du temps à croire que le brouillon était tourné de 20 degrés, sur la foi de ces faux points.

**Ce qui a marché.** Comparer les images elles-mêmes, à 2 m par pixel, après avoir égalisé localement la luminosité : 434 blocs retrouvés au lieu de 54, puis plusieurs milliers en resserrant la maille de tour en tour.

### 5. Retrouver chaque prise de vue

Une compensation par faisceaux cherche, pour tous les clichés d'une mission à la fois, la position et l'orientation de l'appareil qui expliquent le mieux les points de liaison et les points de calage. C'est le même solveur qu'à La Ferrière (Levenberg-Marquardt avec complément de Schur).

Pour 1923 et 1947, la focale est inconnue. J'ai essayé plusieurs valeurs : le résultat y est presque insensible (pour 1923, l'écart médian entre clichés passe de 1,02 à 1,17 pixel entre 150 et 350 mm). Sur un terrain aussi plat que Nantes, une focale plus longue et un avion plus haut donnent presque la même image. J'ai retenu 200 mm et 300 mm ; les hauteurs de vol qui en découlent ne valent pas mieux que ces suppositions.

| | Vers 1923 | 1947 | 1965 |
|---|---|---|---|
| Clichés calés | 93 sur 93 | 129 sur 164 | 209 sur 209 |
| Écart médian entre clichés voisins | 1,05 px | 1,33 px | 0,82 px |
| Points de calage (dernier tour) | 113 000 | 8 800 | 36 800 |
| Écart médian à la référence | 4,2 m | 1,7 m | 2,7 m |
| Après correction locale | 2,6 m | 1,2 m | 2,2 m |

La « correction locale » est un champ de déplacements lissé, calculé sur les écarts restants et appliqué au rendu. Ces écarts se mesurent contre l'orthophoto des années 1950, qui a ses propres défauts : ils disent que les trois dates se superposent à deux ou trois mètres près, pas mieux.

### 6. Redresser et fusionner

Chaque pixel de la carte est lu dans le scan d'origine, à l'endroit que désignent la caméra reconstituée et l'altitude du terrain. Quand plusieurs clichés voient le même point, on prend celui où il est le plus près du centre de l'image, avec un fondu étroit le long des raccords. La luminosité de chaque cliché est égalisée à grande échelle, fortement pour les plaques de 1923, très inégales, modérément pour les deux autres.

### 7. Tuiles et visionneuse

Les trois mosaïques partagent une même grille en Lambert-93, ce qui permet de les superposer entre elles et aux fonds de l'IGN (photo actuelle, plan, orthophoto des années 1950, carte d'état-major). Tuiles de 2 048 pixels, en JPEG, ou en WebP avec transparence sur les bords. `index.html` est une page unique qui s'appuie sur Leaflet, sans étape de construction.

### 8. Les photos obliques

L'IGN conserve 24 missions obliques sur Nantes, de 1919 à 1959. J'ai téléchargé les 74 vues qui touchent le centre, les ai regardées une à une et en ai gardé 25, posées sur la carte à l'emplacement que leur donne le catalogue. Cet emplacement est celui du sujet visé, à quelques centaines de mètres près, pas celui de l'avion. Les légendes décrivent ce que j'ai reconnu sur l'image ; elles sont volontairement courtes.

### 9. La visite commentée

Sept étapes racontent les comblements : la carte se déplace seule, les lieux dont on parle sont mis en lumière, l'image passe d'une date à l'autre et une photo oblique apparaît quand elle aide à comprendre. Le texte est dans `visite.js`, le déroulement dans `visite-moteur.js`, repris de La Ferrière. La voix off (2 min 28 s en sept pistes, voix de Claire Estelle, modèle Eleven v3) est fabriquée avec ElevenLabs par `fabrication/voix.py`, qui relève aussi l'instant où commence chaque phrase : c'est ce qui cale les sous-titres, les zones et les fondus sur la voix. Je n'ai pas pu l'écouter ; la prononciation reste à juger à l'oreille.

## Ce qu'il faut savoir avant de s'y fier

- **La résolution n'est pas tout à fait celle des scans pour 1947 et 1965.** Le centre (2,7 km sur 2,3, du quai de la Fosse à la gare) est rendu à 5 cm par pixel, le reste à 10 cm, alors que les scans montrent 3 à 4 cm. Là où le niveau à 5 cm manque, la visionneuse agrandit la tuile à 10 cm.
- **35 clichés de 1947 manquent** : faute de points de calage suffisants, ils ont été écartés plutôt que posés au hasard. Ce sont les n° 7402 à 7404, 7418 à 7421, 7425, 7429 à 7442, 7900 à 7907, 7909 à 7911, 7913 et 7914.
- **Les focales de 1923 et 1947 sont supposées.** La géométrie d'ensemble n'en souffre guère sur terrain plat, mais les hauts bâtiments et les coteaux peuvent être décalés de quelques mètres.
- **La date de la mission CAF A106 n'est pas établie.** « Vers 1923 » repose sur son nom.
- **Les bâtiments penchent.** Le redressement suit le sol, pas les toits : à 300 m du sol, un immeuble vu de biais déborde sur la rue, et deux clichés voisins ne le montrent pas du même côté. Les raccords se voient donc dans le bâti dense.
- **Sur l'eau, rien n'accroche.** La Loire n'offre aucun point de liaison ; les raccords y sont visibles et la luminosité y fait des taches.
- **Défauts des originaux** : rayures, poussières, plaques voilées de 1923, inscriptions des négatifs de 1947 (écartées par une marge élargie du côté où elles sont écrites, peut-être pas partout).
- **Les textes des repères** s'appuient sur ce qu'on voit sur les images et sur des faits d'histoire locale que je n'ai pas pu vérifier en ligne depuis l'environnement où j'ai travaillé. Voir [SOURCES.md](SOURCES.md).

## Les programmes

Dans `fabrication/`, dans l'ordre : `dl.py` (téléchargement), `ref.py` (données d'appui), `prep.py` (réductions et cadres), `ties.py` (points de liaison), `stageA.py` (enchaînement et brouillon), `block1.py` et `gcp1.py` (calage du brouillon), `ba.py`, `ba1.py`, `ba2.py` (compensation), `gcp2.py` (calage cliché par cliché), `final.py` (sélection et correction locale), `ortho.py` et `build.py` (redressement, fusion, tuiles), `obl.py` (photos obliques), `pages.py` (pages du site). `com.py` contient les réglages par mission. Ce sont des programmes de travail, écrits au fil de l'eau ; les chemins sont à adapter.
