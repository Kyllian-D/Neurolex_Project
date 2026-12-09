"""
Étape 3 — Vectorisation locale des passages avec sentence-transformers.

Le modèle est téléchargé une seule fois depuis Hugging Face (dans le cache
~/.cache/huggingface), puis tout s'exécute en local, sans API payante.

Modèle par défaut : intfloat/multilingual-e5-small
- multilingue (corpus en français), léger (~470 Mo), vecteurs de 384 dimensions ;
- les modèles e5 attendent un préfixe : "query: " pour une question,
  "passage: " pour un texte du corpus.

Les vecteurs sont normalisés (norme 1) : la similarité cosinus se calcule
alors par un simple produit scalaire.
"""

import numpy as np

MODELE_PAR_DEFAUT = "intfloat/multilingual-e5-small"


class Embedder:
    def __init__(self, nom_modele: str = MODELE_PAR_DEFAUT):
        from sentence_transformers import SentenceTransformer

        self.nom = nom_modele
        self.modele = SentenceTransformer(nom_modele)
        self.prefixes = "e5" in nom_modele.lower()

    @property
    def dimension(self) -> int:
        return self.modele.get_sentence_embedding_dimension()

    def encoder_passages(self, textes: list[str], batch_size: int = 32) -> np.ndarray:
        if self.prefixes:
            textes = [f"passage: {t}" for t in textes]
        return self.modele.encode(
            textes, batch_size=batch_size, normalize_embeddings=True,
            convert_to_numpy=True, show_progress_bar=True,
        )

    def encoder_question(self, question: str) -> np.ndarray:
        if self.prefixes:
            question = f"query: {question}"
        return self.modele.encode(question, normalize_embeddings=True, convert_to_numpy=True)


def top_k(vecteur_question: np.ndarray, vecteurs: np.ndarray, k: int = 5) -> list[tuple[int, float]]:
    """Indices et scores des k passages les plus proches (similarité cosinus)."""
    scores = vecteurs @ vecteur_question
    meilleurs = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in meilleurs]
