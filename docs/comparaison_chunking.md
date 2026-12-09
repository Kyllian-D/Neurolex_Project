# Comparaison des tailles de découpage (étape 3)

Modèle : `intfloat/multilingual-e5-small` · 2026-11-19 · 9 questions évaluées (la question hors corpus est exclue des scores)

| Taille | Chevauchement | Passages | Longueur moy. | Top-1 | Top-5 | MRR | Durée (s) |
|---|---|---|---|---|---|---|---|
| 300 | 60 | 4066 | 250 | 22% | 67% | 0.39 | 154 |
| 500 | 100 | 2438 | 417 | 44% | 89% | 0.64 | 183 |
| 1000 | 200 | 1147 | 864 | 56% | 78% | 0.63 | 181 |

## Détail par question

Rang de la bonne réponse dans le Top-5 (– = absente), puis score et document du 1er passage.

| Question | 300 car. | 500 car. | 1000 car. |
|---|---|---|---|
| Q1 | 1 (0.87, cinematographe) | 1 (0.88, cinematographe) | 1 (0.87, cinematographe) |
| Q2 | 2 (0.90, histoire_cinema) | 2 (0.89, histoire_cinema) | 1 (0.87, lumiere) |
| Q3 | 2 (0.92, lumiere) | 2 (0.92, lumiere) | – (0.90, lumiere) |
| Q4 | 1 (0.86, cinema_sonore) | 1 (0.86, cinema_sonore) | 5 (0.86, chanteur_de_jazz) |
| Q5 | – (0.87, metropolis) | 2 (0.87, metropolis) | 2 (0.87, metropolis) |
| Q6 | 4 (0.87, festival_cannes) | 1 (0.88, festival_cannes) | 1 (0.89, festival_cannes) |
| Q7 | 4 (0.88, cinematheque_francaise) | 1 (0.89, cinematheque_francaise) | 1 (0.89, cinematheque_francaise) |
| Q8 | – (0.87, nouvelle_vague) | 4 (0.87, article_nouvelle_vague) | 1 (0.86, nouvelle_vague) |
| Q9 | – (0.89, nouvelle_vague) | – (0.87, nouvelle_vague) | – (0.87, article_nouvelle_vague) |
| Q10 | hors corpus (0.87, godard) | hors corpus (0.87, godard) | hors corpus (0.86, godard) |

## Analyse et choix

**Taille retenue : 500 caractères, chevauchement de 100.**

- **300 caractères** : passages trop courts. La réponse est souvent séparée des mots de la question (Q5, Q8 absentes du Top-5) : manque de contexte.
- **1 000 caractères** : meilleur Top-1 (56 %), mais le Top-5 baisse (78 %). Les passages longs mélangent plusieurs sujets : bruit, et un seul passage « gagnant » écrase les autres (Q3, Q4).
- **500 caractères** : meilleur Top-5 (89 %) et meilleur MRR (0,64). Comme le pipeline RAG (étape 5) transmettra les 5 meilleurs passages au LLM, c'est le Top-5 qui compte le plus.

**Remarques sur l'évaluation**

- Les résultats sont identiques sur deux exécutions (18 et 19 novembre) : le test est reproductible.
- La mesure est stricte : un passage n'est compté juste que s'il vient du document indiqué dans `questions.json`. Pour Q2 et Q3, le 1er passage vient d'un autre document (`histoire_cinema`, `lumiere`) qui contient probablement aussi la réponse : la qualité réelle est un peu meilleure que les chiffres.
- Q9 (croisement de deux documents) n'est jamais retrouvée telle quelle : la recherche renvoie des passages généraux sur la Nouvelle Vague. Ce type de question dépendra de la capacité du LLM à combiner plusieurs passages (étape 5).
- La question hors corpus (Q10) obtient un score (0,87) aussi élevé que les bonnes réponses : avec e5, les scores sont tous compris entre 0,85 et 0,92. On ne peut donc pas détecter une question hors sujet par un seuil de score ; c'est le prompt de l'étape 5 qui devra gérer ce cas.
