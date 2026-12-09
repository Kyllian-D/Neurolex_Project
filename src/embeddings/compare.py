"""
Étape 3 — Test d'optimisation : impact de la taille des passages.

Pour chaque configuration (taille, chevauchement), on découpe le corpus,
on vectorise, puis on pose les questions de validation (docs/questions.json).
Une question est « réussie au rang k » si l'un des k passages les plus
proches vient du bon document ET contient la réponse attendue (mot_cle).

Indicateurs :
- Top-1 : la bonne réponse est dans le 1er passage retrouvé
- Top-5 : la bonne réponse est dans les 5 premiers
- MRR   : moyenne de 1/rang de la première bonne réponse (1 = parfait)

Résultats affichés et enregistrés dans docs/comparaison_chunking.md.

Lancement :
    python -m src.embeddings.compare
"""

import json
import time
import unicodedata
from datetime import date
from pathlib import Path

from src.embeddings.chunking import charger_documents, decouper_corpus
from src.embeddings.embedder import MODELE_PAR_DEFAUT, top_k

RACINE = Path(__file__).resolve().parents[2]
FICHIER_QUESTIONS = RACINE / "docs" / "questions.json"
FICHIER_SOURCES = RACINE / "docs" / "sources.json"
FICHIER_RAPPORT = RACINE / "docs" / "comparaison_chunking.md"

CONFIGURATIONS = [(300, 60), (500, 100), (1000, 200)]
K = 5


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFD", texte.lower().replace("’", "'"))
    texte = "".join(c for c in texte if unicodedata.category(c) != "Mn")
    return " ".join(texte.split())


def charger_questions() -> list[dict]:
    """Questions + (doc_id, mot_cle) attendus pour chacune."""
    sources = json.loads(FICHIER_SOURCES.read_text(encoding="utf-8"))
    id_par_fichier = {unicodedata.normalize("NFC", s["fichier"]): s["id"] for s in sources}
    questions = json.loads(FICHIER_QUESTIONS.read_text(encoding="utf-8"))
    for q in questions:
        q["attendus"] = [
            (id_par_fichier[unicodedata.normalize("NFC", s["fichier"])], normaliser(s["mot_cle"]))
            for s in q["sources"]
        ]
    return questions


def rang_bonne_reponse(resultats, passages, attendus) -> int | None:
    """Rang (1..K) du premier passage pertinent, ou None."""
    for rang, (i, _) in enumerate(resultats, start=1):
        p = passages[i]
        texte = normaliser(p["texte"])
        if any(p["doc_id"] == doc and mot in texte for doc, mot in attendus):
            return rang
    return None


def evaluer(embedder, documents, questions, taille, chevauchement) -> dict:
    passages = decouper_corpus(documents, taille, chevauchement)
    debut = time.time()
    vecteurs = embedder.encoder_passages([p["texte"] for p in passages])
    duree = time.time() - debut

    details, rangs = [], []
    for q in questions:
        resultats = top_k(embedder.encoder_question(q["question"]), vecteurs, K)
        meilleur = passages[resultats[0][0]]
        if not q["attendus"]:  # question hors corpus : on note juste le meilleur score
            details.append((q["id"], None, resultats[0][1], meilleur["doc_id"], True))
            continue
        rang = rang_bonne_reponse(resultats, passages, q["attendus"])
        rangs.append(rang)
        details.append((q["id"], rang, resultats[0][1], meilleur["doc_id"], False))

    n = len(rangs)
    return {
        "taille": taille, "chevauchement": chevauchement,
        "nb_passages": len(passages),
        "longueur_moy": sum(len(p["texte"]) for p in passages) / len(passages),
        "duree": duree,
        "top1": sum(r == 1 for r in rangs) / n,
        "top5": sum(r is not None for r in rangs) / n,
        "mrr": sum(1 / r for r in rangs if r) / n,
        "details": details,
    }


def rapport(resultats: list[dict], nom_modele: str) -> str:
    lignes = [
        "# Comparaison des tailles de découpage (étape 3)",
        "",
        f"Modèle : `{nom_modele}` · {date.today().isoformat()} · "
        f"{len(resultats[0]['details']) - 1} questions évaluées (la question hors corpus est exclue des scores)",
        "",
        "| Taille | Chevauchement | Passages | Longueur moy. | Top-1 | Top-5 | MRR | Durée (s) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in resultats:
        lignes.append(
            f"| {r['taille']} | {r['chevauchement']} | {r['nb_passages']} | {r['longueur_moy']:.0f} | "
            f"{r['top1']:.0%} | {r['top5']:.0%} | {r['mrr']:.2f} | {r['duree']:.0f} |")

    lignes += ["", "## Détail par question", "",
               "Rang de la bonne réponse dans le Top-5 (– = absente), puis score et document du 1er passage.", "",
               "| Question | " + " | ".join(f"{r['taille']} car." for r in resultats) + " |",
               "|---|" + "---|" * len(resultats)]
    for j, (qid, *_rest) in enumerate(resultats[0]["details"]):
        cellules = []
        for r in resultats:
            _, rang, score, doc, hors_corpus = r["details"][j]
            rang_txt = "hors corpus" if hors_corpus else (str(rang) if rang else "–")
            cellules.append(f"{rang_txt} ({score:.2f}, {doc})")
        lignes.append(f"| Q{qid} | " + " | ".join(cellules) + " |")
    return "\n".join(lignes) + "\n"


def comparer(embedder, configurations=CONFIGURATIONS) -> list[dict]:
    documents = charger_documents()
    questions = charger_questions()
    resultats = []
    for taille, chevauchement in configurations:
        print(f"\n=== Taille {taille}, chevauchement {chevauchement}")
        r = evaluer(embedder, documents, questions, taille, chevauchement)
        print(f"{r['nb_passages']} passages · Top-1 {r['top1']:.0%} · Top-5 {r['top5']:.0%} · MRR {r['mrr']:.2f}")
        resultats.append(r)
    texte = rapport(resultats, embedder.nom)
    FICHIER_RAPPORT.write_text(texte, encoding="utf-8")
    print("\n" + texte)
    print(f"Rapport enregistré : {FICHIER_RAPPORT}")
    return resultats


def main():
    from src.embeddings.embedder import Embedder
    comparer(Embedder(MODELE_PAR_DEFAUT))


if __name__ == "__main__":
    main()
