# NeuroLex RAG — Histoire du cinéma

Assistant conversationnel 100 % local pour explorer un corpus sur l'histoire du cinéma,
des frères Lumière (1895) à la Nouvelle Vague (années 1960).

## Corpus

- 20 à 30 documents aux formats PDF, HTML, DOCX et TXT, rangés dans `data/raw/`
- Métadonnées de chaque document : `docs/sources.json`
- Questions de validation : `docs/questions.json`

## Arborescence

```
data/raw/    documents bruts (jamais modifiés)
docs/        métadonnées et questions de validation
src/         code (à partir de l'étape 2)
```

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
```
