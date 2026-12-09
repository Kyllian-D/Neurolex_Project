"""
Étape 8 — Tests automatiques (rapides, sans modèle d'IA ni Ollama).

Lancement :  pytest
"""

import json
from pathlib import Path

import pytest

from src.embeddings.chunking import decouper
from src.ingestion.cleaning import nettoyer_texte, supprimer_entetes_pieds
from src.ingestion.parsers import parse
import src.rag.generator as generator

RACINE = Path(__file__).resolve().parents[1]


# ---------- Étape 2 : nettoyage ----------

def test_espaces_et_lignes_vides():
    assert nettoyer_texte("Le   cinéma\n\n\n\nmuet") == "Le cinéma\n\nmuet"


def test_encodage_repare():
    assert nettoyer_texte("CinÃ©ma") == "Cinéma"


def test_mots_coupes_recolles():
    assert nettoyer_texte("ciné-\nmatographe") == "cinématographe"


def test_coupure_numerisation():
    assert nettoyer_texte("un vaste dos¬ sier Méliès") == "un vaste dossier Méliès"


def test_notes_wikipedia_supprimees():
    assert nettoyer_texte("le 28 décembre 1895 [12].") == "le 28 décembre 1895."


def test_entetes_repetes_supprimes():
    pages = [{"page": i, "texte": f"Rapport CNC\nContenu {i}"} for i in range(1, 5)]
    assert all("Rapport CNC" not in p["texte"] for p in supprimer_entetes_pieds(pages))


def test_parse_txt(tmp_path):
    f = tmp_path / "essai.txt"
    f.write_text("Les frères Lumière", encoding="cp1252")  # encodage Windows
    assert parse(f)[0]["texte"] == "Les frères Lumière"


def test_html_dates_conservees(tmp_path):
    f = tmp_path / "essai.html"
    f.write_text("<html><body><article><p>La séance du <time>28 décembre 1895</time> au Salon indien "
                 "du Grand Café a réuni trente-trois spectateurs pour la première projection publique.</p>"
                 "</article></body></html>", encoding="utf-8")
    assert "28 décembre 1895" in parse(f)[0]["texte"]


def test_corpus_traite():
    """Les 21 documents du corpus ont bien été extraits (étape 2 lancée)."""
    fichiers = list((RACINE / "data" / "processed").glob("*.json"))
    if not fichiers:
        pytest.skip("Lancer d'abord : python -m src.ingestion.run")
    assert len(fichiers) == 21


# ---------- Étape 3 : découpage ----------

def test_decoupage_taille_et_chevauchement():
    texte = "Le cinéma muet est né en 1895. " * 60
    morceaux = decouper(texte, 200, 50)
    assert all(len(m) <= 200 for m in morceaux)
    for a, b in zip(morceaux, morceaux[1:]):
        assert a.split()[-1] in b  # la fin d'un passage est reprise dans le suivant


def test_decoupage_texte_court():
    assert decouper("court", 500, 100) == ["court"]


def test_chevauchement_invalide():
    with pytest.raises(ValueError):
        decouper("texte", 100, 100)


# ---------- Étape 5 : prompt et sources ----------

PASSAGES = [
    {"fichier": "cinematheque_francaise.txt", "titre": "Cinémathèque française", "page": None,
     "score": 0.9, "texte": "La Cinémathèque française est cofondée en 1936 par Henri Langlois."},
    {"fichier": "Nouvelle_Vague.pdf", "titre": "Nouvelle Vague", "page": 3, "score": 0.8,
     "texte": "Truffaut réalise Les Quatre Cents Coups en 1959."},
]


def test_prompt_contient_extraits_numerotes():
    prompt = generator.construire_prompt("Qui a fondé la Cinémathèque ?", PASSAGES)
    assert "[1] (source : cinematheque_francaise.txt)" in prompt
    assert "[2] (source : Nouvelle_Vague.pdf, page 3)" in prompt


def test_sources_citees_extraites(monkeypatch):
    monkeypatch.setattr(generator, "appeler_ollama", lambda prompt, modele: "Henri Langlois [1].")
    r = generator.generer("Qui a fondé la Cinémathèque ?", PASSAGES)
    assert [s["fichier"] for s in r["sources"]] == ["cinematheque_francaise.txt"]


def test_hors_corpus_sans_source(monkeypatch):
    monkeypatch.setattr(generator, "appeler_ollama", lambda prompt, modele: generator.REPONSE_INCONNUE)
    assert generator.generer("Palme d'or 2024 ?", PASSAGES)["sources"] == []


def test_questions_validation():
    """Le fichier de validation contient 10 questions, dont une hors corpus."""
    questions = json.loads((RACINE / "docs" / "questions.json").read_text(encoding="utf-8"))
    assert len(questions) == 10
    assert sum(1 for q in questions if not q["sources"]) == 1


# ---------- Amélioration : recherche hybride ----------

from src.rag.bm25 import BM25, tokeniser
from src.rag.pipeline import fusion_rrf


def test_tokeniser():
    assert tokeniser("Quels sont les premiers films de Truffaut ?") == ["premier", "film", "truffaut"]


def test_bm25_mot_rare_en_premier():
    textes = ["Le cinéma muet et le cinéma parlant.",
              "L'ingénieur Jules Carpentier aide Louis Lumière.",
              "Le cinéma de la Nouvelle Vague."]
    scores = BM25(textes).scores("Qui est Carpentier ?")
    assert scores.argmax() == 1 and scores[0] == 0


def test_fusion_rrf():
    # le passage 2 est bien classé par les deux méthodes : il passe en tête
    assert fusion_rrf([[1, 2, 3], [2, 4, 1]], k=3) == [2, 1, 4]


def test_fusion_ponderee():
    # sans poids, les deux premiers (1 et 4) sont à égalité ; avec un poids 2, le 1er classement l'emporte
    assert fusion_rrf([[1, 3], [4, 5]], k=1, poids=[2, 1]) == [1]
    assert fusion_rrf([[1, 3], [4, 5]], k=1, poids=[1, 2]) == [4]



def test_citations_groupees(monkeypatch):
    monkeypatch.setattr(generator, "appeler_ollama", lambda prompt, modele: "Jules Carpentier [1, 2].")
    r = generator.generer("Qui ?", PASSAGES)
    assert [s["numero"] for s in r["sources"]] == [1, 2]
