"""
Amélioration — Compare plusieurs réglages de recherche sur les questions de validation.

Réglages testés : recherche par le sens seule, et recherche hybride (sens + mots-clés BM25)
avec différents poids du sens dans la fusion (1 = égalité avec les mots-clés, 2 = compte double).

Même mesure qu'à l'étape 3 : la bonne réponse est-elle en 1re position (Top-1),
dans les 5 premiers passages (Top-5), et à quel rang en moyenne (MRR) ?
Pas besoin de Mistral : on évalue uniquement la recherche.

Lancement (API arrêtée) :
    python -m src.rag.comparer_recherche
Résultat : docs/comparaison_recherche.md
"""

from datetime import date
from pathlib import Path

from src.database.vector_store import VectorStore
from src.embeddings.compare import charger_questions, normaliser, rang_bonne_reponse
from src.embeddings.embedder import Embedder
from src.rag.pipeline import RAG

RACINE = Path(__file__).resolve().parents[2]
FICHIER_RAPPORT = RACINE / "docs" / "comparaison_recherche.md"
K = 5

# (nom affiché, mode, poids du sens)
REGLAGES = [
    ("Sens seul", "semantique", 1),
    ("Hybride 1:1", "hybride", 1),
    ("Hybride 2:1 (par défaut)", "hybride", 2),
    ("Hybride 3:1", "hybride", 3),
]


def rang_elements(passages: list[dict], elements: list[list[str]]) -> int | None:
    """Pour une question à plusieurs réponses : rang à partir duquel CHAQUE élément
    attendu (ex. ["Quatre Cents Coups", "1959"]) se trouve dans au moins un passage,
    quel que soit le document. None si un élément manque dans les k passages."""
    rangs = []
    for element in elements:
        mots = [normaliser(m) for m in element]
        rang = next((r for r, p in enumerate(passages, start=1)
                     if all(m in normaliser(p["texte"]) for m in mots)), None)
        if rang is None:
            return None
        rangs.append(rang)
    return max(rangs)


def evaluer(rag: RAG) -> list[dict]:
    questions = [q for q in charger_questions() if q["attendus"]]  # sans la question hors corpus
    resultats = []
    for nom, mode, poids in REGLAGES:
        rangs = []
        for q in questions:
            passages = rag.rechercher(q["question"], K, mode, poids_sens=poids)
            if q.get("elements"):  # question à plusieurs réponses (Q9)
                rangs.append(rang_elements(passages, q["elements"]))
            else:
                rangs.append(rang_bonne_reponse(list(enumerate(passages)), passages, q["attendus"]))
        n = len(rangs)
        resultats.append({
            "nom": nom,
            "rangs": dict(zip([q["id"] for q in questions], rangs)),
            "top1": sum(r == 1 for r in rangs) / n,
            "top5": sum(r is not None for r in rangs) / n,
            "mrr": sum(1 / r for r in rangs if r) / n,
        })
    return resultats


def rapport(resultats: list[dict]) -> str:
    meilleur = max(resultats, key=lambda r: (r["top5"], r["mrr"]))
    lignes = [
        "# Comparaison des réglages de recherche", "",
        f"{date.today().isoformat()} · passages de 500 caractères · Top-{K} · "
        "questions de validation (sans la question hors corpus)", "",
        "| Réglage | Top-1 | Top-5 | MRR |", "|---|---|---|---|",
    ]
    for r in resultats:
        nom = f"**{r['nom']}**" if r is meilleur else r["nom"]
        lignes.append(f"| {nom} | {r['top1']:.0%} | {r['top5']:.0%} | {r['mrr']:.2f} |")
    lignes += ["", f"Meilleur réglage (Top-5 puis MRR) : **{meilleur['nom']}**.", "",
               "## Détail par question", "",
               "Rang de la bonne réponse dans le Top-5 (– = absente). Pour Q9, qui demande deux réponses, "
               "rang à partir duquel les deux films (titre et année) sont présents, quel que soit le document.", "",
               "| Réglage | " + " | ".join(f"Q{qid}" for qid in resultats[0]["rangs"]) + " |",
               "|---|" + "---|" * len(resultats[0]["rangs"])]
    for r in resultats:
        lignes.append(f"| {r['nom']} | " + " | ".join(str(x or "–") for x in r["rangs"].values()) + " |")
    return "\n".join(lignes) + "\n"


def main():
    store = VectorStore()
    try:
        resultats = evaluer(RAG(Embedder(), store))
    finally:
        store.fermer()
    texte = rapport(resultats)
    FICHIER_RAPPORT.write_text(texte, encoding="utf-8")
    print(texte)
    print(f"Rapport enregistré : {FICHIER_RAPPORT}")


if __name__ == "__main__":
    main()
