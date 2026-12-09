"""
Étapes 4 et 5 — API REST du projet (FastAPI).

Lancement (depuis la racine du projet) :
    uvicorn src.api.main:app --reload

Documentation interactive : http://127.0.0.1:8000/docs

Routes :
    GET  /            état de l'API (nombre de passages indexés)
    GET  /documents   liste des documents du corpus
    POST /index       indexe le corpus (parsing -> découpage -> vecteurs -> Qdrant)
    POST /search      recherche sémantique : les passages les plus proches d'une question
    POST /chat        RAG : réponse du LLM local + sources citées
"""

import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from typing import Literal

from pydantic import BaseModel, Field

from src.database.indexer import indexer
from src.database.vector_store import VectorStore
from src.embeddings.embedder import Embedder
from src.rag.generator import MODELE_PAR_DEFAUT
from src.rag.pipeline import MODE_PAR_DEFAUT, RAG

RACINE = Path(__file__).resolve().parents[2]
DOSSIER_PROCESSED = RACINE / "data" / "processed"

# Objets chargés une seule fois au démarrage (le modèle met quelques secondes à charger)
etat: dict = {}


@asynccontextmanager
async def cycle_de_vie(app: FastAPI):
    etat["embedder"] = Embedder()
    etat["store"] = VectorStore()
    etat["rag"] = RAG(etat["embedder"], etat["store"])
    yield
    etat["store"].fermer()


app = FastAPI(
    title="NeuroLex RAG",
    description="Assistant local pour explorer un corpus sur l'histoire du cinéma.",
    version="0.5",
    lifespan=cycle_de_vie,
)


# ---------- Modèles de requêtes ----------

class IndexRequest(BaseModel):
    taille: int = Field(500, ge=100, le=3000, description="Taille des passages en caractères")
    chevauchement: int = Field(100, ge=0, le=1000)
    reparse: bool = Field(False, description="Relancer aussi le parsing de data/raw (étape 2)")


class SearchRequest(BaseModel):
    question: str = Field(..., min_length=3, examples=["Qui a fondé la Cinémathèque française ?"])
    k: int = Field(5, ge=1, le=20, description="Nombre de passages à renvoyer")
    mode: Literal["hybride", "semantique"] = Field(
        MODE_PAR_DEFAUT, description="Recherche : hybride (sens + mots-clés) ou semantique (sens seul)")


class ChatRequest(SearchRequest):
    modele: str = Field(MODELE_PAR_DEFAUT, description="Modèle Ollama")


# ---------- Routes ----------

@app.get("/")
def accueil():
    return {
        "application": "NeuroLex RAG",
        "statut": "ok",
        "modele_embedding": etat["embedder"].nom,
        "passages_indexes": etat["store"].compter(),
    }


@app.get("/documents")
def documents():
    docs = []
    for f in sorted(DOSSIER_PROCESSED.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        docs.append({k: d[k] for k in ("id", "fichier", "titre", "format", "nb_pages", "nb_caracteres")})
    return {"nb_documents": len(docs), "documents": docs}


@app.post("/index")
def index(req: IndexRequest):
    if req.chevauchement >= req.taille:
        raise HTTPException(422, "Le chevauchement doit être plus petit que la taille.")
    resultat = indexer(etat["embedder"], etat["store"], req.taille, req.chevauchement, req.reparse)
    etat["rag"].reinitialiser()
    return resultat


@app.post("/search")
def search(req: SearchRequest):
    try:
        return {"question": req.question, "resultats": etat["rag"].rechercher(req.question, req.k, req.mode)}
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@app.post("/chat")
def chat(req: ChatRequest):
    try:
        return etat["rag"].repondre(req.question, req.k, req.modele, req.mode)
    except RuntimeError as e:  # base vide, Ollama arrêté ou modèle absent
        raise HTTPException(503, str(e))
