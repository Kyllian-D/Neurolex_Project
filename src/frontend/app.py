"""
Étapes 6 et 7 — Interface web NeuroLex RAG (Streamlit), esthétique « vieux cinéma ».

Deux onglets :
- Salle de projection : poser une question, réponse du LLM local + sources (fichier et page)
- Archives du corpus  : indicateurs et graphiques sur le corpus

Lancement (2 terminaux, depuis la racine du projet) :
    1) uvicorn src.api.main:app        (l'API doit tourner pour les questions)
    2) streamlit run src/frontend/app.py
Le thème (couleurs) est défini dans .streamlit/config.toml, le style dans style.css.
"""

import html
import sys
from pathlib import Path

import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # pour importer src.*
from src.frontend import dataviz  # noqa: E402

DOSSIER = Path(__file__).resolve().parent
AVATARS = {"user": ":material/theaters:", "assistant": ":material/movie:"}

st.set_page_config(page_title="NeuroLex RAG", layout="wide")
st.markdown(f"<style>{(DOSSIER / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def pellicule() -> None:
    st.markdown('<div class="pellicule"></div>', unsafe_allow_html=True)


def en_html(texte: str) -> str:
    """Texte (venant du LLM ou de l'utilisateur) sécurisé avant insertion dans le HTML."""
    return html.escape(texte).replace("\n", "<br>")


# ---------- Fronton ----------

pellicule()
st.markdown("""
<div class="fronton">
  <div class="titre">NEUROLEX</div>
  <div class="sous-titre">Le cinéma, des frères Lumière à la Nouvelle Vague</div>
</div>""", unsafe_allow_html=True)
pellicule()


@st.cache_data(ttl=60)
def modeles_installes() -> list[str]:
    """Modèles réellement téléchargés dans Ollama (ollama pull ...)."""
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        noms = sorted(m["name"].removesuffix(":latest") for m in r.json().get("models", []))
        return noms or ["mistral"]
    except requests.RequestException:
        return ["mistral"]


# ---------- Barre latérale : la cabine de projection ----------

with st.sidebar:
    st.markdown('<div class="cabine">CABINE DE PROJECTION</div>', unsafe_allow_html=True)
    pellicule()

    api_url = st.text_input("Adresse de l'API", "http://127.0.0.1:8000")
    modele = st.selectbox("Modèle (Ollama)", modeles_installes())
    k = st.slider("Passages transmis au modèle", 1, 10, 5)
    MODES = {"Hybride (sens + mots-clés)": "hybride", "Par le sens": "semantique"}
    mode = MODES[st.selectbox("Recherche", list(MODES))]

    try:
        etat = requests.get(f"{api_url}/", timeout=3).json()
        st.markdown(f'<div class="statut ok">Projecteur prêt<br><span>{etat["passages_indexes"]} passages '
                    'indexés</span></div>', unsafe_allow_html=True)
    except requests.RequestException:
        st.markdown('<div class="statut ko">Projecteur éteint<br><span>Lancer l\'API : '
                    'uvicorn src.api.main:app</span></div>', unsafe_allow_html=True)

    if st.button("Rembobiner la conversation", width="stretch"):
        st.session_state.historique = []


# ---------- Fonctions d'affichage ----------

def afficher_reponse(reponse: dict) -> None:
    st.markdown(f'<div class="intertitre">{en_html(reponse["reponse"])}</div>', unsafe_allow_html=True)
    if reponse["sources"]:
        for s in reponse["sources"]:
            page = f" · page {s['page']}" if s["page"] else ""
            with st.expander(f"[{s['numero']}] {s['titre']} — {s['fichier']}{page}"):
                st.caption(f"Score de similarité : {s['score']:.2f}")
                st.write(s["extrait"])
    else:
        st.markdown('<div class="mention">Aucune source citée.</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="mention">{en_html(reponse["modele"])} · {reponse["duree_secondes"]} s</div>',
                unsafe_allow_html=True)


def afficher_question(texte: str) -> None:
    st.markdown(f'<div class="question">{en_html(texte)}</div>', unsafe_allow_html=True)


def interroger(question: str) -> dict:
    r = requests.post(f"{api_url}/chat", json={"question": question, "k": k, "modele": modele, "mode": mode}, timeout=600)
    if r.status_code != 200:
        raise RuntimeError(r.json().get("detail", r.text))
    return r.json()


onglet_chat, onglet_analyse = st.tabs(["Salle de projection", "Archives du corpus"])


# ---------- Onglet 1 : la salle de projection (étape 6) ----------

with onglet_chat:
    st.session_state.setdefault("historique", [])

    # Dans un onglet, le champ de saisie s'affiche là où il est appelé : on réserve
    # d'abord la zone de conversation, pour que la saisie reste en dessous.
    conversation = st.container()
    question = st.chat_input("Votre question…")

    with conversation:
        if not st.session_state.historique and not question:
            st.markdown('<div class="intertitre">Posez votre question sur l\'histoire du cinéma.<br>'
                        '<i>Par exemple : « Qui a fondé la Cinémathèque française ? »</i></div>',
                        unsafe_allow_html=True)

        for message in st.session_state.historique:
            with st.chat_message(message["role"], avatar=AVATARS[message["role"]]):
                if message["role"] == "user":
                    afficher_question(message["texte"])
                else:
                    afficher_reponse(message["reponse"])

    if question:
        with conversation:
            st.session_state.historique.append({"role": "user", "texte": question})
            with st.chat_message("user", avatar=AVATARS["user"]):
                afficher_question(question)

            reponse = None
            with st.chat_message("assistant", avatar=AVATARS["assistant"]):
                with st.spinner("Projection en cours : recherche dans les archives…"):
                    try:
                        reponse = interroger(question)
                    except (requests.RequestException, RuntimeError) as e:
                        st.error(f"Erreur : {e}")
                if reponse:
                    afficher_reponse(reponse)
            if reponse:
                st.session_state.historique.append({"role": "assistant", "texte": reponse["reponse"], "reponse": reponse})


# ---------- Onglet 2 : les archives (étape 7) ----------

@st.cache_data
def donnees():
    return dataviz.charger_documents(), dataviz.charger_passages(), dataviz.charger_vecteurs()


with onglet_analyse:
    try:
        docs, passages, vecteurs = donnees()
    except FileNotFoundError:
        st.warning("Données absentes : lancer d'abord les étapes 2 et 3.")
    else:
        colonnes = st.columns(4)
        for col, (nom, valeur) in zip(colonnes, dataviz.indicateurs(docs, passages).items()):
            col.metric(nom, f"{valeur:,}".replace(",", " "))

        pellicule()
        c1, c2 = st.columns(2)
        c1.plotly_chart(dataviz.fig_formats(docs), width="stretch")
        c2.plotly_chart(dataviz.fig_annees(docs), width="stretch")

        c3, c4 = st.columns(2)
        c3.plotly_chart(dataviz.fig_mots_frequents(docs), width="stretch")
        c4.plotly_chart(dataviz.fig_taille_documents(docs), width="stretch")

        st.plotly_chart(dataviz.fig_longueur_passages(passages), width="stretch")

        pellicule()
        st.plotly_chart(dataviz.fig_carte_semantique(passages, vecteurs), width="stretch")
        st.markdown('<div class="legende">Chaque point est un passage. Deux points proches parlent du même sujet : '
                    'les vecteurs (384 dimensions) sont projetés en deux dimensions par analyse en composantes '
                    'principales.</div>', unsafe_allow_html=True)
