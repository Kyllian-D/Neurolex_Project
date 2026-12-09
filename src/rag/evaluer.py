"""
Étape 5 — Pose les 10 questions de validation au RAG et enregistre
les réponses dans docs/evaluation_rag.md (à relire et noter à la main).

    python -m src.rag.evaluer                 (API arrêtée)
    python -m src.rag.evaluer --modele llama3.2
"""

import argparse
import json
from datetime import date
from pathlib import Path

from src.database.vector_store import VectorStore
from src.embeddings.embedder import Embedder
from src.rag.generator import MODELE_PAR_DEFAUT
from src.rag.pipeline import MODE_PAR_DEFAUT, MODES, RAG

RACINE = Path(__file__).resolve().parents[2]
FICHIER_QUESTIONS = RACINE / "docs" / "questions.json"
FICHIER_RAPPORT = RACINE / "docs" / "evaluation_rag.md"


def evaluer(rag: RAG, modele: str = MODELE_PAR_DEFAUT, k: int = 5, mode: str = MODE_PAR_DEFAUT) -> str:
    questions = json.loads(FICHIER_QUESTIONS.read_text(encoding="utf-8"))
    lignes = [
        "# Évaluation du pipeline RAG (étape 5)", "",
        f"LLM : `{modele}` · recherche {mode} · Top-{k} passages · {date.today().isoformat()}", "",
        "Colonne « Juste ? » à remplir après relecture : juste, partiel ou faux.", "",
    ]
    for q in questions:
        print(f"Q{q['id']} ...", flush=True)
        r = rag.repondre(q["question"], k, modele, mode)
        attendues = ", ".join(s["fichier"] for s in q["sources"]) or "aucune (hors corpus)"
        citees = ", ".join(
            f"[{s['numero']}] {s['fichier']}" + (f" p.{s['page']}" if s["page"] else "") for s in r["sources"]
        ) or "aucune"
        lignes += [
            f"## Q{q['id']} — {q['question']}", "",
            f"- **Réponse attendue** : {q['reponse_attendue']}",
            f"- **Source attendue** : {attendues}",
            f"- **Réponse obtenue** : {r['reponse']}",
            f"- **Sources citées** : {citees}",
            f"- **Durée** : {r['duree_secondes']} s",
            "- **Juste ?** : ",
            "",
        ]
    return "\n".join(lignes)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modele", default=MODELE_PAR_DEFAUT)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--mode", default=MODE_PAR_DEFAUT, choices=MODES)
    args = parser.parse_args()

    store = VectorStore()
    try:
        texte = evaluer(RAG(Embedder(), store), args.modele, args.k, args.mode)
    finally:
        store.fermer()
    FICHIER_RAPPORT.write_text(texte, encoding="utf-8")
    print(f"\nRapport enregistré : {FICHIER_RAPPORT}")


if __name__ == "__main__":
    main()
