"""
Étape 3 — Découpage des textes en passages (chunks) avec chevauchement.

Choix :
- on découpe page par page : un passage ne mélange jamais deux pages,
  ce qui permet de citer « fichier + page » à l'étape 6 ;
- on coupe de préférence après une fin de phrase, sinon sur un espace,
  pour ne jamais couper un mot ;
- chaque passage reprend les `chevauchement` derniers caractères du
  précédent, pour ne pas perdre une idée coupée en deux.
"""

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_PROCESSED = RACINE / "data" / "processed"

FIN_DE_PHRASE = re.compile(r"[.!?…»)](\s)")


def decouper(texte: str, taille: int = 500, chevauchement: int = 100) -> list[str]:
    """Découpe `texte` en morceaux d'environ `taille` caractères avec chevauchement."""
    if chevauchement >= taille:
        raise ValueError("Le chevauchement doit être plus petit que la taille.")

    texte = " ".join(texte.split())  # un seul espace entre les mots
    n = len(texte)
    if n <= taille:
        return [texte] if texte else []

    morceaux, debut = [], 0
    while debut < n:
        fin = min(debut + taille, n)

        if fin < n:
            # 1) dernière fin de phrase dans la seconde moitié de la fenêtre
            zone = texte[debut + taille // 2: fin]
            fins = [m.start(1) for m in FIN_DE_PHRASE.finditer(zone)]
            if fins:
                fin = debut + taille // 2 + fins[-1]
            else:
                # 2) sinon, dernier espace (on ne coupe pas un mot)
                espace = texte.rfind(" ", debut + taille // 2, fin)
                if espace != -1:
                    fin = espace

        morceau = texte[debut:fin].strip()
        if morceau:
            morceaux.append(morceau)
        if fin >= n:
            break

        # Début du passage suivant : on recule de `chevauchement`,
        # puis on avance jusqu'au début d'un mot.
        suivant = max(fin - chevauchement, debut + 1)
        espace = texte.find(" ", suivant, fin)
        debut = espace + 1 if espace != -1 else suivant

    return morceaux


def charger_documents(dossier: Path = DOSSIER_PROCESSED) -> list[dict]:
    """Charge les JSON produits par l'étape 2."""
    fichiers = sorted(dossier.glob("*.json"))
    if not fichiers:
        raise FileNotFoundError(f"Aucun JSON dans {dossier} : lancer d'abord l'étape 2.")
    return [json.loads(f.read_text(encoding="utf-8")) for f in fichiers]


def decouper_corpus(documents: list[dict], taille: int = 500, chevauchement: int = 100) -> list[dict]:
    """Renvoie la liste de tous les passages, chacun avec ses métadonnées."""
    passages = []
    for doc in documents:
        for page in doc["pages"]:
            for i, morceau in enumerate(decouper(page["texte"], taille, chevauchement)):
                num_page = page["page"] if page["page"] is not None else 0
                passages.append({
                    "id": f"{doc['id']}_p{num_page}_c{i}",
                    "doc_id": doc["id"],
                    "fichier": doc["fichier"],
                    "titre": doc["titre"],
                    "format": doc["format"],
                    "page": page["page"],
                    "texte": morceau,
                })
    return passages
