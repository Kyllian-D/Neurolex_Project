"""
Étape 3 — Découpe le corpus et calcule les vecteurs de tous les passages.

Sorties dans data/embeddings/ :
- passages.json : texte + métadonnées de chaque passage
- vecteurs.npy  : matrice (nb_passages x dimension)
- infos.json    : modèle, taille de découpage, statistiques

Lancement :
    python -m src.embeddings.run
    python -m src.embeddings.run --taille 800 --chevauchement 150
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from src.embeddings.chunking import charger_documents, decouper_corpus
from src.embeddings.embedder import MODELE_PAR_DEFAUT, Embedder

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_SORTIE = RACINE / "data" / "embeddings"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--taille", type=int, default=500)
    parser.add_argument("--chevauchement", type=int, default=100)
    parser.add_argument("--modele", default=MODELE_PAR_DEFAUT)
    args = parser.parse_args()

    documents = charger_documents()
    passages = decouper_corpus(documents, args.taille, args.chevauchement)
    longueurs = [len(p["texte"]) for p in passages]
    print(f"{len(documents)} documents -> {len(passages)} passages "
          f"(longueur moyenne {sum(longueurs) / len(longueurs):.0f} car.)")

    print(f"Chargement du modèle {args.modele} ...")
    embedder = Embedder(args.modele)
    debut = time.time()
    vecteurs = embedder.encoder_passages([p["texte"] for p in passages])
    duree = time.time() - debut
    print(f"{len(passages)} vecteurs de dimension {vecteurs.shape[1]} en {duree:.0f} s")

    DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)
    np.save(DOSSIER_SORTIE / "vecteurs.npy", vecteurs.astype(np.float32))
    (DOSSIER_SORTIE / "passages.json").write_text(
        json.dumps(passages, ensure_ascii=False, indent=1), encoding="utf-8")
    (DOSSIER_SORTIE / "infos.json").write_text(json.dumps({
        "modele": args.modele,
        "dimension": int(vecteurs.shape[1]),
        "taille": args.taille,
        "chevauchement": args.chevauchement,
        "nb_documents": len(documents),
        "nb_passages": len(passages),
        "duree_secondes": round(duree, 1),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Enregistré dans {DOSSIER_SORTIE}")


if __name__ == "__main__":
    main()
