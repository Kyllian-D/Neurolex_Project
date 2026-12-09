"""
Étape 4 — Base de données vectorielle locale (Qdrant, mode embarqué).

Pourquoi Qdrant ?
- base vectorielle open-source, utilisable en mode « local » : les données
  sont stockées dans un dossier (data/qdrant/), sans serveur ni Docker ;
- recherche par similarité cosinus, avec un « payload » (métadonnées)
  stocké à côté de chaque vecteur : fichier, page, titre, texte ;
- s'installe sur Python 3.15 / Windows (contrairement à Chroma et FAISS,
  qui n'ont pas encore de version compatible sur ce poste).

Limite du mode local : un seul programme peut ouvrir la base à la fois
(par exemple l'API, ou le script d'indexation, mais pas les deux).
"""

from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_QDRANT = RACINE / "data" / "qdrant"
COLLECTION = "cinema"


class VectorStore:
    def __init__(self, chemin: Path = DOSSIER_QDRANT, collection: str = COLLECTION):
        chemin.mkdir(parents=True, exist_ok=True)
        self.client = QdrantClient(path=str(chemin))
        self.collection = collection

    def recreer(self, dimension: int) -> None:
        """Supprime puis recrée la collection (réindexation complète)."""
        if self.client.collection_exists(self.collection):
            self.client.delete_collection(self.collection)
        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=models.VectorParams(size=dimension, distance=models.Distance.COSINE),
        )

    def ajouter(self, passages: list[dict], vecteurs: np.ndarray, lot: int = 256) -> int:
        """Enregistre chaque passage : vecteur + texte + métadonnées."""
        for debut in range(0, len(passages), lot):
            points = [
                models.PointStruct(id=i, vector=vecteurs[i].tolist(), payload=passages[i])
                for i in range(debut, min(debut + lot, len(passages)))
            ]
            self.client.upsert(collection_name=self.collection, points=points)
        return len(passages)

    def rechercher(self, vecteur: np.ndarray, k: int = 5) -> list[dict]:
        """Les k passages les plus proches, avec leur score de similarité."""
        if not self.client.collection_exists(self.collection):
            raise RuntimeError("La base est vide : lancer d'abord l'indexation (POST /index).")
        resultats = self.client.query_points(
            collection_name=self.collection, query=vecteur.tolist(), limit=k, with_payload=True,
        ).points
        return [{**r.payload, "score": round(float(r.score), 4)} for r in resultats]

    def tout_charger(self) -> tuple[list[dict], np.ndarray]:
        """Tous les passages et leurs vecteurs, dans l'ordre d'indexation."""
        if not self.client.collection_exists(self.collection):
            return [], np.zeros((0, 0), dtype=np.float32)
        points, suite = [], None
        while True:
            lot, suite = self.client.scroll(self.collection, limit=1000, offset=suite,
                                            with_payload=True, with_vectors=True)
            points += lot
            if suite is None:
                break
        points.sort(key=lambda p: p.id)
        return [p.payload for p in points], np.array([p.vector for p in points], dtype=np.float32)

    def compter(self) -> int:
        if not self.client.collection_exists(self.collection):
            return 0
        return self.client.count(self.collection).count

    def fermer(self) -> None:
        self.client.close()
