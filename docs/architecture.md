# Architecture de référence

## 1. Découpage par rôles (inspiration Prometheus)

Le flux de traitement sépare strictement la validation des données, l'arbitrage décisionnel et l'exécution opérationnelle :

| Rôle | Responsabilité principale | Décisions associées |
| :--- | :--- | :--- |
| `controle` | Vérifier le contrat JSON, la complétude (`>= 0,70`), la confiance bayésienne (`>= 0,65`) et l'absence de contradiction. | `revue_humaine` |
| `collecte` | Normaliser les attributs entrants issus des canaux de retour vers le vocabulaire ontologique commun. | Entrée du flux |
| `tri` | Orienter rapidement les produits fonctionnels ou à remise en état mineure. | `remise_en_stock` |
| `traitement` | Arbitrer entre réparation rentable et valorisation matière selon l'utilité attendue. | `reparation`, `recyclage` |
| `elimination` | Encadrer la mise au rebut contrôlée lorsque la sécurité ou la dégradation empêche toute valorisation. | `elimination` |

## 2. Couplage probabiliste, multicritère et mémoire de cas

1. **Contrat ontologique (`data/schema.json`)** : impose des types, bornes et énumérations stricts (`product_category`, `declared_condition`, `defect_code`, `bayesian_state_probs`) afin d'éviter les interprétations ambiguës entre systèmes.
2. **Estimation probabiliste et diagramme d'influence MCDM** : représente l'incertitude sur l'état réel du produit (`reutilisable`, `reparable`, `recyclable`, `a_eliminer`) et calcule une utilité attendue pondérée combinant marge nette (valeur résiduelle moins coût de réparation), délai de traitement et gain environnemental circulaire.
3. **Mémoire de cas CBR (`data/historical_cases.json`)** : retrouve les 2 dossiers historiques les plus proches par similarité pondérée (catégorie, état déclaré, code panne, garantie, valeur résiduelle et distance L1 entre distributions bayésiennes) pour justifier chaque recommandation.
4. **Extension distribuée (MSBN)** : la fonction `compare_centralized_bn_vs_msbn` illustre comment une décomposition sans perte préserve les distributions marginales exactes tout en gardant les tables locales privées par domaine métier.

## 3. Gouvernance et alignement avec les principes de la Loi 25 (Québec)

* **Minimisation et données synthétiques** : aucun renseignement personnel n'est requis ni stocké dans le schéma de décision (`RET-XXXX` uniquement).
* **Explicabilité par conception** : chaque sortie expose le rôle attribué, les scores MCDM par option, les cas CBR similaires et le motif textuel.
* **Supervision humaine (*human-in-the-loop*)** : toute donnée incomplète, incertaine ou contradictoire force l'état `revue_humaine` avant toute action opérationnelle.
