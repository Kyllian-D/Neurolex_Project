"""
Étape 2 — Nettoyage et normalisation du texte extrait.
"""

import re
from collections import Counter

import ftfy


def supprimer_entetes_pieds(pages: list[dict], seuil: float = 0.5) -> list[dict]:
    """Supprime les lignes qui se répètent sur plus de `seuil` (50 %) des pages :
    ce sont presque toujours des en-têtes ou pieds de page (titre du rapport, © ...)."""
    if len(pages) < 3:
        return pages

    compteur = Counter()
    for p in pages:
        lignes_uniques = {l.strip() for l in p["texte"].splitlines() if l.strip()}
        compteur.update(lignes_uniques)

    repetees = {ligne for ligne, n in compteur.items() if n / len(pages) > seuil}

    for p in pages:
        p["texte"] = "\n".join(
            l for l in p["texte"].splitlines() if l.strip() not in repetees
        )
    return pages


def nettoyer_texte(texte: str) -> str:
    """Normalise une chaîne de caractères."""
    # 1. Répare l'encodage cassé (ex : "CinÃ©ma" -> "Cinéma")
    texte = ftfy.fix_text(texte)

    # 2. Uniformise les fins de ligne et supprime les caractères invisibles
    texte = texte.replace("\r\n", "\n").replace("\r", "\n")
    texte = texte.replace("\u00a0", " ").replace("\u200b", "")

    # 3. Supprime les numéros de page isolés ("12", "- 12 -", "Page 12", "12/40")
    texte = re.sub(r"^\s*(page\s*)?[-–]?\s*\d{1,4}\s*(/\s*\d{1,4})?\s*[-–]?\s*$",
                   "", texte, flags=re.IGNORECASE | re.MULTILINE)

    # 4. Supprime les renvois de notes Wikipédia : [1], [12], [réf. nécessaire]
    texte = re.sub(r" ?\[(\d{1,3}|réf\. nécessaire|modifier[^\]]*)\]", "", texte)

    # 5. Recolle les mots coupés en fin de ligne ("ciné-\nma" -> "cinéma")
    texte = re.sub(r"(\w)-\n(\w)", r"\1\2", texte)
    #    ... et ceux coupés par le signe « ¬ » des pages numérisées ("dos¬ sier" -> "dossier")
    texte = re.sub(r"(\w)¬\s*(\w)", r"\1\2", texte)

    # 6. Fusionne les sauts de ligne en milieu de phrase
    #    (un saut simple non précédé d'une ponctuation forte devient un espace)
    texte = re.sub(r"(?<![.!?:;])\n(?!\n)", " ", texte)

    # 7. Espaces multiples -> un seul espace ; espaces en début/fin de ligne
    texte = re.sub(r"[ \t]+", " ", texte)
    texte = re.sub(r" *\n *", "\n", texte)

    # 8. Plus de deux sauts de ligne -> un seul paragraphe vide
    texte = re.sub(r"\n{3,}", "\n\n", texte)

    return texte.strip()


def nettoyer_pages(pages: list[dict]) -> list[dict]:
    """Applique tout le nettoyage et retire les pages devenues vides."""
    pages = supprimer_entetes_pieds(pages)
    resultat = []
    for p in pages:
        texte = nettoyer_texte(p["texte"])
        if texte:
            resultat.append({"page": p["page"], "texte": texte})
    return resultat
