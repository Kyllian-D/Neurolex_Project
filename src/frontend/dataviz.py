"""
Étape 7 — Analyse exploratoire du corpus : indicateurs et graphiques Plotly.

Les données viennent des fichiers produits par le pipeline :
- data/processed/*.json      (étape 2) : documents nettoyés
- data/embeddings/passages.json + vecteurs.npy (étape 3) : passages et vecteurs
"""

import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_PROCESSED = RACINE / "data" / "processed"
DOSSIER_EMBEDDINGS = RACINE / "data" / "embeddings"

# Palette « vieux cinéma » : or, sépia, bordeaux, sur fond de salle obscure
OR, SEPIA, BORDEAUX, BRUN = "#C9A227", "#E8DCC0", "#7A1F1F", "#8C6A3F"
COULEURS_FORMATS = {"pdf": BORDEAUX, "html": OR, "docx": BRUN, "txt": SEPIA}
PALETTE_DOCUMENTS = px.colors.qualitative.Antique + px.colors.qualitative.Pastel1


def appliquer_style(fig):
    """Fond transparent, typographie à empattements, grille discrète."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Cormorant Garamond, Georgia, serif", size=15, color=SEPIA),
        title=dict(font=dict(family="Limelight, Georgia, serif", size=19, color=OR), x=0.02),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#221C15", font_family="Georgia, serif", bordercolor=OR),
        margin=dict(t=60, l=10, r=10, b=10),
    )
    fig.update_xaxes(gridcolor="rgba(232,220,192,0.10)", zeroline=False)
    fig.update_yaxes(gridcolor="rgba(232,220,192,0.10)", zeroline=False)
    return fig

MOTS_VIDES = set("""
a à afin ai ainsi alors après au aucun aussi autre autres aux avant avec avoir bien c ca ça car ce
cela celle celles celui cependant ces cet cette ceux chaque chez ci comme comment d dans de des deux
dont du elle elles en encore entre est et été être eu fait faire fois font furent fut il ils j je
l la le les leur leurs lors lui m ma mais me même mêmes mes moins mon n ne ni nos notre nous on ont
ou où par parce pas peu peut plus plusieurs pour pourquoi qu quand que quel quelle quelles quels qui
s sa sans se selon ses si son sont sous sur t ta tandis te tel telle tels tes toi ton tous tout
toute toutes très tu un une vers via voir vos votre vous y ans an année années premier première
premiers aussi ainsi depuis dès devient entre jusqu lequel laquelle lesquels dit date ici où
modifier code isbn page pages p consulté lire ligne wikipédia article références notes voir https http www
""".split())


# ---------- Chargement ----------

def charger_documents() -> pd.DataFrame:
    lignes = []
    for f in sorted(DOSSIER_PROCESSED.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        texte = " ".join(p["texte"] for p in d["pages"])
        lignes.append({
            "id": d["id"], "titre": d["titre"], "format": d["format"],
            "pages": d["nb_pages"], "caracteres": d["nb_caracteres"],
            "mots": len(texte.split()), "texte": texte,
        })
    return pd.DataFrame(lignes)


def charger_passages() -> pd.DataFrame:
    passages = json.loads((DOSSIER_EMBEDDINGS / "passages.json").read_text(encoding="utf-8"))
    df = pd.DataFrame(passages)
    df["longueur"] = df["texte"].str.len()
    return df


def charger_vecteurs() -> np.ndarray:
    return np.load(DOSSIER_EMBEDDINGS / "vecteurs.npy")


# ---------- Indicateurs ----------

def indicateurs(docs: pd.DataFrame, passages: pd.DataFrame) -> dict:
    return {
        "Documents": len(docs),
        "Pages": int(docs["pages"].sum()),
        "Mots": int(docs["mots"].sum()),
        "Passages indexés": len(passages),
    }


def mots_frequents(docs: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    compteur = Counter()
    for texte in docs["texte"]:
        texte = re.sub(r"['’]", " ", texte.lower())  # « d'un » -> « d un » : on écarte les élisions
        mots = re.findall(r"[a-zàâäçéèêëîïôöùûüœ-]{4,}", texte)
        compteur.update(m.strip("-") for m in mots if m.strip("-") not in MOTS_VIDES)
    return pd.DataFrame(compteur.most_common(n), columns=["mot", "occurrences"])


def annees_citees(docs: pd.DataFrame) -> pd.DataFrame:
    """Années 1880-1979 citées dans le corpus, regroupées par décennie."""
    annees = []
    for texte in docs["texte"]:
        annees += [int(a) for a in re.findall(r"\b(18[89]\d|19[0-7]\d)\b", texte)]
    df = pd.DataFrame({"annee": annees})
    df["decennie"] = (df["annee"] // 10 * 10).astype(str) + "s"
    return df.groupby("decennie").size().reset_index(name="mentions")


# ---------- Graphiques ----------

def fig_formats(docs: pd.DataFrame):
    data = docs.groupby("format").size().reset_index(name="documents")
    fig = px.pie(data, names="format", values="documents", hole=0.45,
                 color="format", color_discrete_map=COULEURS_FORMATS,
                 title="Répartition des documents par format")
    fig.update_traces(marker=dict(line=dict(color="#14110D", width=2)))
    return appliquer_style(fig)


def fig_taille_documents(docs: pd.DataFrame):
    data = docs.sort_values("mots")
    return appliquer_style(px.bar(data, x="mots", y="titre", color="format", orientation="h",
                  color_discrete_map=COULEURS_FORMATS, height=600,
                  title="Taille des documents (nombre de mots)",
                  labels={"mots": "Mots", "titre": ""}))


def fig_longueur_passages(passages: pd.DataFrame):
    return appliquer_style(px.histogram(passages, x="longueur", nbins=40, color_discrete_sequence=[OR],
                        title="Distribution de la longueur des passages indexés",
                        labels={"longueur": "Longueur (caractères)"}).update_yaxes(title_text="Nombre de passages"))


def fig_mots_frequents(docs: pd.DataFrame, n: int = 20):
    data = mots_frequents(docs, n).sort_values("occurrences")
    return appliquer_style(px.bar(data, x="occurrences", y="mot", orientation="h", height=550,
                  color_discrete_sequence=[BRUN],
                  title=f"Les {n} mots les plus fréquents (hors mots courants)",
                  labels={"occurrences": "Occurrences", "mot": ""}))


def fig_annees(docs: pd.DataFrame):
    return appliquer_style(px.bar(annees_citees(docs), x="decennie", y="mentions",
                  color_discrete_sequence=[BORDEAUX],
                  title="Décennies les plus citées dans le corpus",
                  labels={"decennie": "Décennie", "mentions": "Mentions"}))


def fig_carte_semantique(passages: pd.DataFrame, vecteurs: np.ndarray):
    """Projection 2D des vecteurs (ACP) : les passages proches par le sens sont proches sur la carte."""
    centres = vecteurs - vecteurs.mean(axis=0)
    _, _, axes = np.linalg.svd(centres, full_matrices=False)
    coords = centres @ axes[:2].T
    data = passages.assign(x=coords[:, 0], y=coords[:, 1],
                           apercu=passages["texte"].str.slice(0, 120) + "…")
    return appliquer_style(px.scatter(data, x="x", y="y", color="doc_id", height=600, opacity=0.75,
                      color_discrete_sequence=PALETTE_DOCUMENTS,
                      hover_data={"titre": True, "page": True, "apercu": True, "x": False, "y": False, "doc_id": False},
                      title="Carte sémantique des passages (projection ACP des vecteurs)",
                      labels={"x": "Axe 1", "y": "Axe 2", "doc_id": "Document"}))
