# NeuroLex RAG — Histoire du cinéma

Assistant qui répond à des questions sur l'histoire du cinéma (des frères Lumière à la Nouvelle Vague) à partir de 21 documents, en citant ses sources. Tout fonctionne en local, avec des outils libres et gratuits.

Projet individuel · M1 Informatique · Kyllian Delompre

## Fonctionnement

1. **Lecture** des documents (PDF, HTML, Word, TXT) et nettoyage du texte.
2. **Découpage** en passages de 500 caractères et **vectorisation** avec le modèle multilingual-e5-small.
3. **Stockage** dans la base vectorielle Qdrant.
4. **Recherche** des 5 passages les plus pertinents (recherche hybride : par le sens + par mots-clés).
5. **Réponse** rédigée par Mistral (via Ollama) à partir de ces passages, avec les sources.
6. **Interface** Streamlit : un chat et des graphiques sur le corpus.

## Installation

```bash
pip install -r requirements.txt
winget install Ollama.Ollama
ollama pull mistral
```

Construire la base (une seule fois, ou après avoir modifié les documents de `data/raw/`) :

```bash
python -m src.ingestion.run
python -m src.embeddings.run
python -m src.database.indexer
```

## Lancement

Dans deux terminaux :

```bash
uvicorn src.api.main:app
streamlit run src/frontend/app.py
```

L'interface s'ouvre sur http://localhost:8501 (documentation de l'API : http://127.0.0.1:8000/docs).

## Autres commandes

```bash
python -m src.rag.ask "Qui a fondé la Cinémathèque française ?"   # une question dans le terminal
python -m src.rag.evaluer                                         # les 10 questions de test
python -m src.rag.comparer_recherche                              # recherche par le sens / hybride
python -m src.embeddings.compare                                  # tailles de passages 300 / 500 / 1000
pytest                                                            # tests automatiques
```

L'API doit être arrêtée pour ces commandes (la base Qdrant locale n'accepte qu'un programme à la fois).

## Outils

| Rôle | Outil |
|---|---|
| Lecture des documents | pdfplumber, trafilatura, BeautifulSoup, python-docx |
| Vecteurs | sentence-transformers, multilingual-e5-small |
| Base vectorielle | Qdrant (mode local) |
| Recherche par mots-clés | BM25 (codé dans `src/rag/bm25.py`) |
| API | FastAPI, Uvicorn |
| Modèle de langage | Mistral 7B via Ollama |
| Interface et graphiques | Streamlit, Plotly |
| Tests | pytest |

## Résultats

- 21 documents traités, 2 429 passages indexés.
- Passages de 500 caractères : meilleur compromis (comparaison dans `docs/comparaison_chunking.md`).
- Recherche hybride (le sens compte double face aux mots-clés) : la réponse est dans les 5 passages pour les 9 questions du corpus, contre 8 avec la recherche par le sens seule (`docs/comparaison_recherche.md`).
- La question hors corpus obtient « Je ne sais pas » : le modèle n'invente pas.
- Détail des réponses : `docs/evaluation_rag.md`.

## Arborescence

```
data/raw/          documents d'origine
data/processed/    textes nettoyés
docs/              sources, questions de test, résultats
src/ingestion/     lecture et nettoyage
src/embeddings/    découpage et vecteurs
src/database/      base Qdrant
src/rag/           recherche et réponse
src/api/           API FastAPI
src/frontend/      interface Streamlit
tests/             tests automatiques
```
