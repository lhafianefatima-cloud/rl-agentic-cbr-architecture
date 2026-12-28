# Architecture hybride d'aide à la décision pour la logistique inverse (`rl-agentic-cbr-architecture`)

Vitrine d'architecture IA et de valorisation des données dédiée au routage explicable des retours produits sous incertitude (**remise en stock**, **réparation**, **recyclage**, **élimination** ou **escalade humaine**).

## Vue d'ensemble de l'architecture

```mermaid
flowchart LR
    A[Dossier entrant] --> B[Contrat ontologique JSON<br/>data/schema.json]
    B --> C[Contrôle qualité & cohérence<br/>Rôle : controle]
    C -->|Incomplet ou contradictoire| H[Revue humaine]
    C -->|Valide| D[Incertitude bayésienne &<br/>utilité multicritère MCDM]
    D --> E[Mémoire de cas CBR<br/>data/historical_cases.json]
    E --> F[Décision explicable & rôle Prometheus<br/>tri / traitement / élimination]
```

## Structure du dépôt

* `data/schema.json` : contrat de données ontologique (JSON Schema Draft 2020-12), données synthétiques uniquement.
* `data/historical_cases.json` : base de mémoire de 12 cas synthétiques couvrant les 5 décisions possibles.
* `src/prototype_router.py` : routeur autonome (bibliothèque standard Python uniquement, aucune clé API requise) incluant la vérification mathématique de décomposition sans perte entre réseau bayésien centralisé et sous-réseaux distribués (MSBN).
* `evals/test_scenarios.py` : 6 scénarios de validation métier et test d'égalité des marginales (`< 1e-12`).
* `docs/architecture.md` : découpage des rôles, logique probabiliste/multicritère et principes de gouvernance (Loi 25).
* `docs/adr-001-hybrid-cbr.md` : fiche de décision d'architecture (*Architecture Decision Record*).

## Exécution rapide

```bash
python3 evals/test_scenarios.py
```

Pour tester le routage d'un cas individuel :

```bash
python3 src/prototype_router.py
```

## Fondations scientifiques associées

1. **Structuration ontologique** — F. Lhafiane, A. Elbyed & M. Bouchoum, *Reverse logistics information management using ontological approach*, World Academy of Science, Engineering and Technology, International Science Index 98.
2. **Orchestration multi-agents par rôles** — F. Lhafiane, A. Elbyed & M. Bouchoum (2015), *Multi-Agent System Architecture Oriented Prometheus Methodology Design for Reverse Logistics*, International Journal of Computer and Information Engineering, 9(8), 1914–1920 (`10.5281/zenodo.1108136`).
3. **Incertitude bayésienne et diagramme d'influence MCDM** — Fatima Lhafiane, Elbyed Abdeltif & M. Bouchoum (janvier 2016), *A bayesian network based on MCDM framework for reverse logistics*.
4. **Raisonnement hybride CBR-BDI** — Fatima Lhafiane, Abdeltif Elbyed & Mouhcine Adam (janvier 2019), *Designing CBR-BDI Agent for Implementing Reverse Logistics System: Volume 5: Advanced Intelligent Systems for Computing Sciences*, AI2SD'2018, pp. 633–646 (`10.1007/978-3-030-11928-7_57`).
