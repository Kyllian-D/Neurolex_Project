"""
Étape 2 — Script principal du pipeline d'ingestion.

Lit tous les documents de data/raw/, extrait et nettoie le texte,
puis écrit un fichier JSON par document dans data/processed/.

Lancement (depuis la racine du projet) :
    python -m src.ingestion.run
"""

import json
import re
import unicodedata
from datetime import date
from pathlib import Path

from src.ingestion.cleaning import nettoyer_pages
from src.ingestion.parsers import PARSERS, parse

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_RAW = RACINE / "data" / "raw"
DOSSIER_PROCESSED = RACINE / "data" / "processed"
FICHIER_SOURCES = RACINE / "docs" / "sources.json"


def charger_metadonnees() -> dict:
    """Charge docs/sources.json (id, titre, URL...) indexé par nom de fichier."""
    if not FICHIER_SOURCES.exists():
        return {}
    sources = json.loads(FICHIER_SOURCES.read_text(encoding="utf-8"))
    return {unicodedata.normalize("NFC", s["fichier"]): s for s in sources}


def slug(nom: str) -> str:
    """'Citizen Kane — Wikipédia' -> 'citizen_kane_wikipedia' (repli si absent de sources.json)."""
    nom = unicodedata.normalize("NFD", nom.lower())
    nom = "".join(c for c in nom if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", nom).strip("_")


def identifiant(path: Path, metadonnees: dict) -> str:
    """Utilise l'id de sources.json (ex : 'lumiere'), sinon un nom simplifié."""
    meta = metadonnees.get(unicodedata.normalize("NFC", path.name))
    return meta["id"] if meta else slug(path.stem)


def traiter_document(path: Path, metadonnees: dict) -> dict:
    pages = nettoyer_pages(parse(path))
    meta = metadonnees.get(unicodedata.normalize("NFC", path.name), {})
    return {
        "id": identifiant(path, metadonnees),
        "fichier": path.name,
        "format": path.suffix.lower().lstrip("."),
        "titre": meta.get("titre", path.stem),
        "source": meta.get("source"),
        "date_extraction": date.today().isoformat(),
        "nb_pages": len(pages),
        "nb_caracteres": sum(len(p["texte"]) for p in pages),
        "pages": pages,
    }


def main():
    DOSSIER_PROCESSED.mkdir(parents=True, exist_ok=True)
    metadonnees = charger_metadonnees()

    fichiers = sorted(f for f in DOSSIER_RAW.iterdir() if f.suffix.lower() in PARSERS)
    if not fichiers:
        print(f"Aucun document trouvé dans {DOSSIER_RAW}")
        return

    ok, erreurs = 0, []
    for path in fichiers:
        try:
            doc = traiter_document(path, metadonnees)
            sortie = DOSSIER_PROCESSED / f"{doc['id']}.json"
            sortie.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  OK  {doc['id']:<25} {doc['format']:<5} {doc['nb_pages']:>3} page(s) {doc['nb_caracteres']:>8} car.")
            ok += 1
        except Exception as e:
            erreurs.append(path.name)
            print(f"  ERR {path.name:<40} {e}")

    print(f"\n{ok}/{len(fichiers)} documents traités -> {DOSSIER_PROCESSED}")
    if erreurs:
        print("En erreur :", ", ".join(erreurs))


if __name__ == "__main__":
    main()
