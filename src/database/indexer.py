"""
Étape 4 — Pipeline d'indexation complet :
parsing (étape 2) -> découpage + vecteurs (étape 3) -> stockage dans Qdrant.

Si les vecteurs de l'étape 3 (data/embeddings/) existent déjà avec les mêmes
réglages, ils sont réutilisés pour gagner du temps.

Lancement en ligne de commande (API arrêtée) :
    python -m src.database.indexer
    python -m src.database.indexer --reparse --taille 500 --chevauchement 100
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from src.embeddings.chunking import charger_documents, decouper_corpus

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_EMBEDDINGS = RACINE / "data" / "embeddings"


def charger_cache(taille: int, chevauchement: int, nom_modele: str, nb_passages: int):
    """Vecteurs de l'étape 3 s'ils correspondent exactement aux réglages demandés."""
    infos_f = DOSSIER_EMBEDDINGS / "infos.json"
    if not infos_f.exists():
        return None
    infos = json.loads(infos_f.read_text(encoding="utf-8"))
    if (infos.get("taille"), infos.get("chevauchement"), infos.get("modele"), infos.get("nb_passages")) \
            != (taille, chevauchement, nom_modele, nb_passages):
        return None
    return np.load(DOSSIER_EMBEDDINGS / "vecteurs.npy")


def indexer(embedder, store, taille: int = 500, chevauchement: int = 100, reparse: bool = False) -> dict:
    debut = time.time()

    if reparse:  # relance l'étape 2 sur data/raw
        from src.ingestion.run import main as ingestion
        ingestion()

    documents = charger_documents()
    passages = decouper_corpus(documents, taille, chevauchement)

    vecteurs = charger_cache(taille, chevauchement, embedder.nom, len(passages))
    depuis_cache = vecteurs is not None
    if not depuis_cache:
        vecteurs = embedder.encoder_passages([p["texte"] for p in passages])

    store.recreer(int(vecteurs.shape[1]))
    nb = store.ajouter(passages, vecteurs)

    return {
        "nb_documents": len(documents),
        "nb_passages_indexes": nb,
        "dimension": int(vecteurs.shape[1]),
        "taille": taille,
        "chevauchement": chevauchement,
        "modele": embedder.nom,
        "vecteurs_reutilises": depuis_cache,
        "duree_secondes": round(time.time() - debut, 1),
    }


def main():
    from src.database.vector_store import VectorStore
    from src.embeddings.embedder import Embedder

    parser = argparse.ArgumentParser()
    parser.add_argument("--taille", type=int, default=500)
    parser.add_argument("--chevauchement", type=int, default=100)
    parser.add_argument("--reparse", action="store_true", help="relancer aussi l'étape 2")
    args = parser.parse_args()

    store = VectorStore()
    resultat = indexer(Embedder(), store, args.taille, args.chevauchement, args.reparse)
    store.fermer()
    print(json.dumps(resultat, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
