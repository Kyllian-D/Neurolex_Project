# Comparaison des réglages de recherche

2026-12-10 · passages de 500 caractères · Top-5 · questions de validation (sans la question hors corpus)

| Réglage | Top-1 | Top-5 | MRR |
|---|---|---|---|
| Sens seul | 44% | 89% | 0.65 |
| Hybride 1:1 | 33% | 100% | 0.61 |
| **Hybride 2:1 (par défaut)** | 44% | 100% | 0.66 |
| Hybride 3:1 | 44% | 100% | 0.65 |

Meilleur réglage (Top-5 puis MRR) : **Hybride 2:1 (par défaut)**.

## Détail par question

Rang de la bonne réponse dans le Top-5 (– = absente). Pour Q9, qui demande deux réponses, rang à partir duquel les deux films (titre et année) sont présents, quel que soit le document.

| Réglage | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 |
|---|---|---|---|---|---|---|---|---|---|
| Sens seul | 1 | 2 | 2 | 1 | 2 | 1 | 1 | 3 | – |
| Hybride 1:1 | 2 | 1 | 2 | 2 | 3 | 1 | 1 | 3 | 3 |
| Hybride 2:1 (par défaut) | 1 | 1 | 2 | 2 | 3 | 1 | 1 | 3 | 4 |
| Hybride 3:1 | 1 | 1 | 2 | 2 | 3 | 1 | 1 | 3 | 5 |
