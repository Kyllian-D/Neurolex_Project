"""
Étape 5 — Poser une question au RAG depuis le terminal (API arrêtée).

    python -m src.rag.ask "Qui a fondé la Cinémathèque française ?"
"""

import sys

from src.database.vector_store import VectorStore
from src.embeddings.embedder import Embedder
from src.rag.pipeline import RAG


def afficher(r: dict) -> None:
    print(f"\nQuestion : {r['question']}\n")
    print(r["reponse"])
    print("\nSources citées :")
    for s in r["sources"] or []:
        page = f", page {s['page']}" if s["page"] else ""
        print(f"  [{s['numero']}] {s['fichier']}{page} (score {s['score']})")
    if not r["sources"]:
        print("  (aucune)")
    print(f"\n{r['modele']} · {r['duree_secondes']} s")


def main():
    if len(sys.argv) < 2:
        print('Usage : python -m src.rag.ask "votre question"')
        return
    store = VectorStore()
    try:
        afficher(RAG(Embedder(), store).repondre(" ".join(sys.argv[1:])))
    finally:
        store.fermer()


if __name__ == "__main__":
    main()
