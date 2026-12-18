# Nantes remonte le temps

Trois orthomosaïques navigables de Nantes, assemblées à partir de photographies aériennes conservées par l'IGN : vers 1923 (93 clichés, avant les comblements de la Loire), 1947 (129 clichés au 1/1500, juste après) et le 8 août 1965 (209 clichés au 1/2000). On passe de l'une à l'autre et on les compare, au rideau ou par transparence, entre elles ou avec les fonds actuels. Vingt-cinq photos obliques de 1919 à 1951 sont posées sur la carte.

L'idée et le choix des missions viennent de Matthieu (mamatdunet). La réalisation est l'œuvre de Claude, l'assistant d'Anthropic. La démarche, y compris ce qui n'a pas marché et ce qui reste fragile, est racontée dans **[DEMARCHE.md](DEMARCHE.md)**.

- **Source** : IGN, [Remonter le temps](https://remonterletemps.ign.fr/), missions 1223-0801, 1223-0881 et 93PHQ3331.
- **Résolution** : 40 cm par pixel pour 1923 (celle des scans) ; pour 1947 et 1965, 5 cm sur le centre (2,7 km sur 2,3) et 10 cm autour, les scans en montrant 3 à 4.
- **Projection** : Lambert-93. Les trois dates se superposent à deux ou trois mètres près.

## Contenu

- `index.html` : la visionneuse (Leaflet), servie telle quelle comme site statique.
- `visite.js` : les étapes de la visite commentée ; `visite-moteur.js` : son déroulement (lecture automatique, sous-titres, lieux mis en lumière, photos obliques). `audio/` : la voix off, une piste par étape, et `audio/reperes.js`, l'instant où commence chaque phrase ; fabriqués avec ElevenLabs par `fabrication/voix.py` (voix de Claire Estelle, identifiant `6vTyAgAT8PncODBcLjRf`, modèle Eleven v3), à relancer après toute retouche de `visite.js`.
- `lieux.js` : les repères (`LIEUX`) et les photos obliques (`OBLIQUES`) ; `obliques/` : les images.
- `tiles1923/`, `tiles1947/`, `tiles1965/` et leurs index `.js` : pyramides de tuiles de 2 048 px sur une grille commune (niveau 8 = 5 cm par pixel, présent sur le centre seulement).
- `demarche.html`, `sources.html` : fabriquées à partir de `DEMARCHE.md` et `SOURCES.md` par `fabrication/pages.py` (`pip install markdown`).
- `fabrication/` : les programmes.

Aucune étape de construction : le dépôt se déploie comme un site statique.
