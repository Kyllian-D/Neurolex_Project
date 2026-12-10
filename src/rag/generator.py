"""
Étape 5 — Génération de la réponse par un LLM local via Ollama.

Ollama doit tourner sur le poste (il démarre automatiquement après
installation) et le modèle doit être téléchargé :  ollama pull mistral

Le prompt impose au modèle :
- de répondre UNIQUEMENT à partir des extraits fournis ;
- de dire qu'il ne sait pas si la réponse n'y est pas (anti-hallucination) ;
- de citer ses sources avec le numéro de l'extrait, ex. [2].
"""

import re
import time

import requests

OLLAMA_URL = "http://localhost:11434"
MODELE_PAR_DEFAUT = "mistral"
REPONSE_INCONNUE = "Je ne sais pas : cette information n'est pas dans le corpus."

CONSIGNES = f"""Tu es un assistant spécialisé en histoire du cinéma.
Réponds en français, de façon précise et concise, UNIQUEMENT à partir des extraits fournis.
N'utilise jamais tes connaissances personnelles.
Si la réponse ne se trouve pas dans les extraits, réponds exactement : « {REPONSE_INCONNUE} »
Après chaque information, cite l'extrait utilisé avec son numéro entre crochets, par exemple [2]."""


def decrire_source(p: dict) -> str:
    page = f", page {p['page']}" if p.get("page") else ""
    return f"{p['fichier']}{page}"


def construire_prompt(question: str, passages: list[dict]) -> str:
    extraits = "\n\n".join(
        f"[{i}] (source : {decrire_source(p)})\n{p['texte']}" for i, p in enumerate(passages, start=1)
    )
    return f"Extraits :\n\n{extraits}\n\nQuestion : {question}"


def appeler_ollama(prompt: str, modele: str = MODELE_PAR_DEFAUT, url: str = OLLAMA_URL) -> str:
    try:
        r = requests.post(f"{url}/api/chat", timeout=600, json={
            "model": modele,
            "stream": False,
            "options": {"temperature": 0, "seed": 42},  # toujours la même réponse
            "messages": [
                {"role": "system", "content": CONSIGNES},
                {"role": "user", "content": prompt},
            ],
        })
    except requests.ConnectionError:
        raise RuntimeError("Ollama ne répond pas : vérifier qu'il est installé et lancé (ollama serve).")
    if r.status_code == 404:
        raise RuntimeError(f"Modèle '{modele}' introuvable : lancer « ollama pull {modele} ».")
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def generer(question: str, passages: list[dict], modele: str = MODELE_PAR_DEFAUT) -> dict:
    debut = time.time()
    reponse = appeler_ollama(construire_prompt(question, passages), modele)

    # Sources réellement citées par le modèle : numéros [n] présents dans la réponse
    # Numéros cités : « [2] », mais aussi les citations groupées « [1, 3] »
    numeros = [int(n) for groupe in re.findall(r"\[([\d,\s]+)\]", reponse) for n in re.findall(r"\d+", groupe)]
    cites = sorted({n for n in numeros if 1 <= n <= len(passages)})
    sources = [{
        "numero": n,
        "fichier": passages[n - 1]["fichier"],
        "titre": passages[n - 1]["titre"],
        "page": passages[n - 1]["page"],
        "score": passages[n - 1]["score"],
        "extrait": passages[n - 1]["texte"],
    } for n in cites]

    return {
        "question": question,
        "reponse": reponse,
        "sources": sources,
        "modele": modele,
        "duree_secondes": round(time.time() - debut, 1),
    }
