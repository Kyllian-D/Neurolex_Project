"""
Étape 2 — Parseurs : un lecteur par format de fichier.

Chaque parseur renvoie une liste de « pages » :
    [{"page": 1, "texte": "..."}, {"page": 2, "texte": "..."}]
Pour les formats sans notion de page (HTML, DOCX, TXT), on renvoie une
seule entrée avec "page": None.
"""

from pathlib import Path

import docx
import pdfplumber
import trafilatura
from bs4 import BeautifulSoup


def lire_fichier_texte(path: Path) -> str:
    """Lit un fichier texte en essayant plusieurs encodages courants."""
    for encodage in ("utf-8", "cp1252", "latin-1"):
        try:
            return path.read_text(encoding=encodage)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def parse_pdf(path: Path) -> list[dict]:
    """Extrait le texte page par page (on garde le numéro de page pour citer les sources).

    use_text_flow=True : on lit les caractères dans l'ordre où ils sont écrits dans
    le PDF, au lieu de les trier par position. Sans cette option, deux lignes d'une
    page scannée un peu penchée se mélangent lettre par lettre, et la légende d'une
    image peut se glisser au milieu d'un paragraphe."""
    pages = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            pages.append({"page": i, "texte": page.extract_text(use_text_flow=True) or ""})
    return pages


def parse_html(path: Path) -> list[dict]:
    """Isole le contenu principal (sans menus, pubs, scripts) avec trafilatura.
    Si trafilatura échoue, repli sur BeautifulSoup."""
    html = lire_fichier_texte(path)

    # Prétraitement : Wikipédia place les dates dans des balises <time> que
    # trafilatura supprime avec leur contenu ("le  au Salon indien").
    # On remplace chaque <time> par son texte, et on retire les appels de notes.
    soup = BeautifulSoup(html, "html.parser")
    for balise in soup.find_all("time"):
        balise.replace_with(balise.get_text())
    for note in soup.select("sup.reference, sup.mw-ref"):
        note.decompose()
    html = str(soup)

    texte = trafilatura.extract(html, include_comments=False, include_tables=True)

    if not texte:
        soup = BeautifulSoup(html, "html.parser")
        for balise in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
            balise.decompose()
        texte = soup.get_text(separator="\n")

    return [{"page": None, "texte": texte}]


def parse_docx(path: Path) -> list[dict]:
    """Lit les paragraphes et les tableaux d'un document Word."""
    document = docx.Document(path)
    blocs = [p.text for p in document.paragraphs]
    for table in document.tables:
        for ligne in table.rows:
            blocs.append(" | ".join(cellule.text for cellule in ligne.cells))
    return [{"page": None, "texte": "\n".join(blocs)}]


def parse_txt(path: Path) -> list[dict]:
    return [{"page": None, "texte": lire_fichier_texte(path)}]


# Association extension -> parseur
PARSERS = {
    ".pdf": parse_pdf,
    ".html": parse_html,
    ".htm": parse_html,
    ".docx": parse_docx,
    ".txt": parse_txt,
}


def parse(path: Path) -> list[dict]:
    """Choisit automatiquement le bon parseur selon l'extension."""
    parser = PARSERS.get(path.suffix.lower())
    if parser is None:
        raise ValueError(f"Format non pris en charge : {path.suffix}")
    return parser(path)
