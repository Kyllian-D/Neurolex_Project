# Comparaison des réglages de recherche

2026-12-09 · passages de 500 caractères · Top-5 · questions de validation (sans la question hors corpus)

| Réglage | Top-1 | Top-5 | MRR |
|---|---|---|---|
| Sens seul | 44% | 89% | 0.65 |
| Mots-clés seuls | 33% | 67% | 0.48 |
| Hybride 1:1 | 33% | 100% | 0.61 |
| **Hybride 2:1** | 44% | 100% | 0.66 |
| Sens + 2 max par document | 44% | 89% | 0.65 |
| Hybride 2:1 + 2 max par document | 44% | 89% | 0.62 |
| Sens + découpage | 44% | 89% | 0.65 |
| Hybride 2:1 + découpage | 44% | 89% | 0.63 |

Meilleur réglage (Top-5 puis MRR) : **Hybride 2:1**.

## Détail par question

Rang de la bonne réponse dans le Top-5 (– = absente). Pour Q9, qui demande deux réponses, rang à partir duquel les deux films (titre et année) sont présents, quel que soit le document.

| Réglage | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 |
|---|---|---|---|---|---|---|---|---|---|
| Sens seul | 1 | 2 | 2 | 1 | 2 | 1 | 1 | 3 | – |
| Mots-clés seuls | – | 2 | 1 | 3 | – | 1 | 1 | 2 | – |
| Hybride 1:1 | 2 | 1 | 2 | 2 | 3 | 1 | 1 | 3 | 3 |
| Hybride 2:1 | 1 | 1 | 2 | 2 | 3 | 1 | 1 | 3 | 4 |
| Sens + 2 max par document | 1 | 2 | 2 | 1 | 2 | 1 | 1 | 3 | – |
| Hybride 2:1 + 2 max par document | 1 | 1 | 2 | 2 | 3 | 1 | 1 | – | 4 |
| Sens + découpage | 1 | 2 | 2 | 1 | 2 | 1 | 1 | 3 | – |
| Hybride 2:1 + découpage | 1 | 1 | 2 | 2 | 3 | 1 | 1 | 3 | – |
