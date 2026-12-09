"""
Étape 2 — Contrôle qualité : vérifie que les réponses des questions de
validation (docs/questions.json) se retrouvent dans le texte extrait,
à la bonne page pour les PDF.

Pour chaque source d'une question, le champ "mot_cle" est un extrait exact
de la réponse (ex : "Jules Carpentier"). S'il est introuvable, c'est que
l'extraction ou le nettoyage a abîmé le texte.

Lancement :
    python -m src.ingestion.verifier_questions
"""

import json
import unicodedata
from pathlib import Path

from src.ingestion.run import DOSSIER_PROCESSED, charger_metadonnees, identifiant

RACINE = Path(__file__).resolve().parents[2]
FICHIER_QUESTIONS = RACINE / "docs" / "questions.json"


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, espaces simples : comparaison tolérante."""
    texte = unicodedata.normalize("NFD", texte.lower().replace("’", "'"))
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return " ".join(texte.split())


def main():
    questions = json.loads(FICHIER_QUESTIONS.read_text(encoding="utf-8"))
    metadonnees = charger_metadonnees()
    total, trouves = 0, 0

    for q in questions:
        if not q["sources"]:
            print(f"  --  Q{q['id']:<2} hors corpus (rien à vérifier)")
            continue

        for src in q["sources"]:
            total += 1
            doc_id = identifiant(Path(src["fichier"]), metadonnees)
            chemin = DOSSIER_PROCESSED / f"{doc_id}.json"
            if not chemin.exists():
                print(f"  ??  Q{q['id']:<2} {doc_id}.json absent (lancer run.py)")
                continue

            doc = json.loads(chemin.read_text(encoding="utf-8"))
            mot = normaliser(src["mot_cle"])
            pages = [p["page"] for p in doc["pages"] if mot in normaliser(p["texte"])]

            if not pages:
                print(f"  KO  Q{q['id']:<2} « {src['mot_cle']} » introuvable dans {doc_id}")
            elif src.get("page") and src["page"] not in pages:
                print(f"  ~~  Q{q['id']:<2} « {src['mot_cle']} » trouvé page {pages}, attendu page {src['page']}")
            else:
                trouves += 1
                ou = f" (page {src['page']})" if src.get("page") else ""
                print(f"  OK  Q{q['id']:<2} « {src['mot_cle']} » dans {doc_id}{ou}")

    print(f"\n{trouves}/{total} réponses retrouvées dans le texte extrait.")


if __name__ == "__main__":
    main()
