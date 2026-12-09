"""
Amélioration — Recherche par mots-clés (BM25).

BM25 est l'algorithme de classement des moteurs de recherche « classiques ».
Pour chaque mot de la question présent dans un passage, il ajoute un score qui
dépend de trois choses :
- la fréquence du mot dans le passage (plus il apparaît, mieux c'est, avec un
  plafond : 10 fois n'est pas 10 fois mieux qu'une fois) ;
- la rareté du mot dans le corpus (IDF) : « Carpentier » compte beaucoup plus
  que « cinéma », qui est partout ;
- la longueur du passage : un mot trouvé dans un passage court pèse plus.

Il complète la recherche par le sens (vecteurs), qui est forte pour les
reformulations mais faible sur les noms propres, les dates et les titres exacts.
"""

import re
import unicodedata

import numpy as np

MOTS_VIDES = set("""
a ai au aux avec avoir c ce ces cet cette ceux d dans de des du elle elles en est et etait ete etre
eu fait il ils j je l la le les leur leurs lui m ma mais me meme mes moi mon n ne ni nos notre nous
on ont ou par pas pour qu que qui s sa sans se ses si son sont sur t ta te tes toi ton tu un une
vos votre vous y quel quelle quels quelles quand comment combien pourquoi lequel laquelle lesquels
""".split())


def tokeniser(texte: str) -> list[str]:
    """Minuscules, sans accents, sans mots vides ; pluriel simple retiré (films -> film)."""
    texte = unicodedata.normalize("NFD", texte.lower())
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    mots = re.findall(r"[a-z0-9]+", texte)
    resultat = []
    for m in mots:
        if m in MOTS_VIDES or (len(m) < 2 and not m.isdigit()):
            continue
        if len(m) > 4 and m.endswith("s") and not m.isdigit():
            m = m[:-1]
        resultat.append(m)
    return resultat


class BM25:
    def __init__(self, textes: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [tokeniser(t) for t in textes]
        self.longueurs = np.array([len(d) for d in self.docs], dtype=float)
        self.longueur_moyenne = self.longueurs.mean() if len(self.docs) else 0.0

        # Index inversé : mot -> {numéro de passage: nombre d'occurrences}
        self.index: dict[str, dict[int, int]] = {}
        for i, doc in enumerate(self.docs):
            for mot in doc:
                self.index.setdefault(mot, {}).setdefault(i, 0)
                self.index[mot][i] += 1

        n = len(self.docs)
        self.idf = {mot: np.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for mot, p in self.index.items()}

    def scores(self, question: str) -> np.ndarray:
        """Score BM25 de chaque passage pour la question (0 si aucun mot en commun)."""
        scores = np.zeros(len(self.docs))
        for mot in set(tokeniser(question)):
            if mot not in self.index:
                continue
            for i, tf in self.index[mot].items():
                normalisation = self.k1 * (1 - self.b + self.b * self.longueurs[i] / self.longueur_moyenne)
                scores[i] += self.idf[mot] * tf * (self.k1 + 1) / (tf + normalisation)
        return scores
