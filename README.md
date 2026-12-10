# NeuroLex RAG

Kyllian Delompre · M1 Informatique · Hyper Médias · Projet individuel, novembre - décembre 2026

(Résumé de mon fichier Word « NeuroLex RAG - Explication du projet », complété par la recherche hybride.)

## Le projet

NeuroLex RAG est une application web 100 % locale qui répond à des questions sur l'histoire du cinéma, des frères Lumière (1895) à la Nouvelle Vague, à partir d'un corpus de 21 documents. Elle retrouve les passages qui parlent de la question, puis un modèle de langage rédige la réponse à partir de ces passages uniquement, en citant le fichier et la page.

| Étape | Outils | Rôle |
|---|---|---|
| 1 - Corpus | Git, JSON | 21 documents (8 PDF, 5 HTML, 4 Word, 4 TXT) et 10 questions de test |
| 2 - Lecture | pdfplumber, trafilatura, BeautifulSoup, python-docx, ftfy | Extraire et nettoyer le texte, un JSON par document |
| 3 - Vecteurs | sentence-transformers, multilingual-e5-small | Découper en passages et traduire leur sens en nombres |
| 4 - Base et API | Qdrant, FastAPI, Uvicorn | Stocker les vecteurs, exposer les fonctions |
| 5 - Réponse | BM25, RRF, Ollama, Mistral 7B | Recherche hybride et réponse avec sources |
| 6 et 7 - Interface | Streamlit, Plotly | Chat et graphiques sur le corpus |
| 8 - Finalisation | pytest | 21 tests automatiques |

## Découpage et vectorisation

Chaque page est découpée en passages de 500 caractères, avec un chevauchement de 100 caractères. La coupe se fait en fin de phrase, et un passage ne mélange jamais deux pages. Le corpus donne 2 429 passages.

Chaque passage est transformé en vecteur de 384 nombres par le modèle multilingual-e5-small. Ce modèle est multilingue, léger et tourne en local. Deux textes de même sens obtiennent des vecteurs proches. La proximité se mesure par la similarité cosinus. Les vecteurs sont stockés dans Qdrant, en local, avec le texte, le fichier et la page.

J'ai comparé trois tailles de passage. Le Top-5 indique si le passage qui contient la réponse est dans les 5 premiers.

| Taille | Top-1 | Top-5 |
|---|---|---|
| 300 caractères | 22 % | 67 % |
| **500 caractères** | 44 % | 89 % |
| 1 000 caractères | 56 % | 78 % |

## Recherche par le sens

1. La question est transformée en vecteur avec le même modèle.
2. Qdrant renvoie les passages les plus proches.

Cette recherche est forte pour les reformulations : elle trouve « les frères Lumière déposent le brevet » pour « qui a inventé le cinéma ? ». Mais elle peut rater un passage qui contient exactement le nom ou la date demandés.

## Recherche hybride (sens + mots-clés)

Pour corriger ce défaut, deux recherches tournent en parallèle, puis leurs résultats sont fusionnés :

1. **Par le sens** : les 50 passages les plus proches dans Qdrant.
2. **Par mots-clés (BM25)** : les 50 passages qui contiennent le mieux les mots de la question.
3. **Fusion RRF** : un seul classement final.
4. Les 5 premiers passages sont envoyés à Mistral.

**BM25** est l'algorithme classique des moteurs de recherche textuels. Je l'ai codé moi-même (src/rag/bm25.py). Il donne un score à chaque passage selon trois règles :

- plus un mot de la question apparaît dans le passage, plus le score monte, mais de moins en moins à chaque répétition ;
- un mot rare (« Langlois ») compte beaucoup plus qu'un mot fréquent (« film ») ;
- un passage long est un peu pénalisé.

**RRF (Reciprocal Rank Fusion)** sert à fusionner les deux classements. Les scores des deux recherches ne sont pas comparables : un cosinus va de 0 à 1, alors qu'un score BM25 n'a pas de limite. RRF ne regarde donc que le rang de chaque passage. Chaque passage reçoit poids / (60 + rang) pour chaque liste où il apparaît, et on additionne. Un passage bien classé dans les deux listes passe devant (src/rag/pipeline.py).

**Réglage.** J'ai testé plusieurs poids sur les 9 questions du corpus (docs/comparaison_recherche.md) :

| Réglage | Top-1 | Top-5 | MRR |
|---|---|---|---|
| Sens seul | 44 % | 89 % | 0,65 |
| Mots-clés seuls | 33 % | 67 % | 0,48 |
| Hybride 1:1 | 33 % | 100 % | 0,61 |
| **Hybride 2:1 (retenu)** | 44 % | 100 % | 0,66 |

Avec le sens deux fois plus important que les mots-clés, le passage qui contient la réponse est toujours envoyé au modèle. Le mode hybride est le mode par défaut. On peut repasser en « Par le sens » dans la barre latérale.

## Réponse avec Mistral

Les 5 passages sont numérotés de [1] à [5] et envoyés à Mistral 7B, qui tourne en local avec Ollama. La consigne lui demande :

- de répondre seulement avec ces extraits ;
- de citer [n] après chaque information ;
- de répondre « Je ne sais pas » si l'information n'y est pas.

La température est à 0 avec un seed fixe, pour que la même question donne toujours la même réponse.

**Résultat** : 9 réponses justes sur 10 (docs/evaluation_rag.md). La question hors corpus obtient bien « Je ne sais pas ». La question 9 reste partielle : la recherche trouve les bons passages, mais Mistral donne 1959 au lieu de 1960 pour À bout de souffle.

## Lancer l'application

Installation (une seule fois) :

```
pip install -r requirements.txt
ollama pull mistral
python -m src.ingestion.run
python -m src.embeddings.run
python -m src.database.indexer
```

Lancement, dans deux terminaux :

```
uvicorn src.api.main:app
streamlit run src/frontend/app.py
```

L'interface s'ouvre à l'adresse http://localhost:8501.
