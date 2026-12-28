# ADR-001 : Architecture hybride (règles déterministes + bayésien/MCDM + CBR) plutôt qu'un LLM seul

* **Statut** : Acceptée
* **Portée** : Routage des dossiers de retour en logistique inverse (`src/prototype_router.py`)

## Contexte

Les dossiers de retour arrivent souvent avec des champs incomplets, des diagnostics absents ou des contradictions entre l'état déclaré et le code panne observé. Les décisions engagent des coûts directs, des délais logistiques et des obligations environnementales qui doivent rester auditables.

## Options envisagées

1. **LLM seul de bout en bout** : rapide à prototyper pour du texte libre, mais non déterministe, coûteux à l'échelle, difficile à auditer et exposé aux décisions arbitraires lorsque des données manquent.
2. **Arbre de règles statiques seul** : prévisible et peu coûteux, mais rigide dès que plusieurs critères s'opposent ou que l'état réel du produit n'est connu qu'en probabilité.
3. **Architecture hybride (retenue)** : contrat JSON strict et garde-fous déterministes en entrée, utilité multicritère pondérée par probabilités bayésiennes, et récupération des cas historiques similaires (CBR) pour l'explicabilité.

## Décision

Retenir l'option 3 comme noyau décisionnel. Un modèle de langage peut être ajouté en périphérie (par exemple pour extraire un code panne depuis une note libre ou exposer la base de cas via MCP), mais ne contourne jamais la validation de schéma ni les seuils d'escalade humaine (`completeness_score < 0.70`, `confidence_score < 0.65` ou contradiction d'entrée).

## Compromis assumés

* **Avantages** : reproductibilité totale, latence négligeable, coût d'inférence nul en mode local et justification traçable pour chaque dossier.
* **Limites** : les poids de similarité CBR et d'utilité MCDM devront être recalibrés périodiquement sur des données opérationnelles réelles avant une mise en production.
