"""
Étape 5 — Pipeline RAG complet :
question -> 5 passages les plus pertinents -> prompt -> Mistral (Ollama) -> réponse + sources.

Deux modes de recherche :
- "semantique" : par le sens uniquement (vecteurs e5 dans Qdrant) ;
- "hybride"    : le classement par le sens et le classement par mots-clés (BM25)
                 sont fusionnés. C'est le mode par défaut (meilleur résultat mesuré).

Fusion RRF (Reciprocal Rank Fusion) : chaque passage reçoit poids / (60 + rang)
dans chaque classement, puis on additionne. On fusionne des rangs et non des
scores, car un cosinus (0 à 1) et un score BM25 (0 à 30) n'ont pas la même
échelle. Le sens compte double : c'est la méthode la plus fiable sur ce corpus,
les mots-clés servent à rattraper les noms propres et les titres.
"""

import numpy as np

from src.rag.bm25 import BM25
from src.rag.generator import MODELE_PAR_DEFAUT, generer

MODES = ("hybride", "semantique")
MODE_PAR_DEFAUT = "hybride"
POIDS_SENS_DEFAUT = 2.0
RRF_K = 60


def fusion_rrf(classements: list, k: int | None = None, poids: list[float] | None = None,
               rrf_k: int = RRF_K) -> list[int]:
    """Fusionne plusieurs classements (indices du meilleur au moins bon).
    `poids` donne plus d'importance à un classement (ex. [2, 1] : le sens compte double)."""
    poids = poids or [1.0] * len(classements)
    scores: dict[int, float] = {}
    for classement, w in zip(classements, poids):
        for rang, i in enumerate(classement, start=1):
            scores[int(i)] = scores.get(int(i), 0.0) + w / (rrf_k + rang)
    ordre = sorted(scores, key=scores.get, reverse=True)
    return ordre if k is None else ordre[:k]


class RAG:
    def __init__(self, embedder, store):
        self.embedder = embedder
        self.store = store
        self._corpus = None  # passages + vecteurs + index BM25, chargés à la première recherche hybride

    def reinitialiser(self) -> None:
        """À appeler après une réindexation, pour recharger le corpus."""
        self._corpus = None

    def _charger(self):
        if self._corpus is None:
            passages, vecteurs = self.store.tout_charger()
            if not passages:
                raise RuntimeError("La base est vide : lancer d'abord l'indexation (POST /index).")
            self._corpus = (passages, vecteurs, BM25([p["texte"] for p in passages]))
        return self._corpus

    def rechercher(self, question: str, k: int = 5, mode: str = MODE_PAR_DEFAUT,
                   poids_sens: float = POIDS_SENS_DEFAUT) -> list[dict]:
        """Les k passages les plus pertinents. poids_sens : importance du sens face aux
        mots-clés dans le mode hybride (1 = égalité, 2 = le sens compte double)."""
        if mode not in MODES:
            raise ValueError(f"Mode inconnu : {mode} (choix : {', '.join(MODES)})")

        if mode == "semantique":
            return self.store.rechercher(self.embedder.encoder_question(question), k)

        passages, vecteurs, bm25 = self._charger()
        similarites = vecteurs @ self.embedder.encoder_question(question)  # cosinus (vecteurs normalisés)
        scores_bm25 = bm25.scores(question)

        profondeur = max(50, 10 * k)  # on fusionne les 50 premiers de chaque méthode
        classement_sens = np.argsort(-similarites)[:profondeur]
        classement_mots = [i for i in np.argsort(-scores_bm25)[:profondeur] if scores_bm25[i] > 0]
        meilleurs = fusion_rrf([classement_sens, classement_mots], k, poids=[poids_sens, 1.0])

        return [{**passages[i], "score": round(float(similarites[i]), 4),
                 "score_bm25": round(float(scores_bm25[i]), 2)} for i in meilleurs]

    def repondre(self, question: str, k: int = 5, modele: str = MODELE_PAR_DEFAUT,
                 mode: str = MODE_PAR_DEFAUT) -> dict:
        passages = self.rechercher(question, k, mode)
        resultat = generer(question, passages, modele)
        resultat["mode_recherche"] = mode
        resultat["passages_retrouves"] = [
            {"numero": i, "fichier": p["fichier"], "page": p["page"], "score": p["score"]}
            for i, p in enumerate(passages, start=1)
        ]
        return resultat
