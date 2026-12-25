import re
from typing import List, Dict, Any

from numpy._core.multiarray import where

NEGATION_PATTERNS = [
    r"\bmenos\s+(?:o\s+|a\s+|os\s+|as\s+)?([a-záàâãéêíóôõúç\w\s]+?)(?=\s*(?:,|$|\.|;|e\s|\bou\b))",
    r"\b(?:exceto|excepto|salvo|tirando|fora)\s+(?:o\s+|a\s+|os\s+|as\s+)?([a-záàâãéêíóôõúç\w\s]+?)(?=\s*(?:,|$|\.|;|e\s|\bou\b))",
    r"\bnão\s+(?:quero|inclua|mostre|traga|preciso|coloque|liste)\s+(?:o\s+|a\s+|os\s+|as\s+)?([a-záàâãéêíóôõúç\w\s]+?)(?=\s*(?:,|$|\.|;|e\s|\bou\b))",
    r"\bsem\s+(?:o\s+|a\s+|os\s+|as\s+)?([a-záàâãéêíóôõúç\w\s]+?)(?=\s*(?:,|$|\.|;|e\s|\bou\b))",
    r"\b(?:excluindo|excluir)\s+(?:o\s+|a\s+|os\s+|as\s+)?([a-záàâãéêíóôõúç\w\s]+?)(?=\s*(?:,|$|\.|;|e\s|\bou\b))",
    r"\bque\s+não\s+(?:seja|sejam)\s+(?:o\s+|a\s+|os\s+|as\s+)?([a-záàâãéêíóôõúç\w\s]+?)(?=\s*(?:,|$|\.|;|e\s|\bou\b))",
]

STOPWORDS = {"qualquer", "qualquer um", "tudo", "nada", "isso", "aquilo", "ele", "ela"}


def extract_negation_terms(query: str) -> List[str]:
    """Extrai termos negados de uma consulta em português."""
    query_lower = query.lower().strip()
    terms = []

    for pattern in NEGATION_PATTERNS:
        matches = re.findall(pattern, query_lower)
        for match in matches:
            term = match.strip()
            term = re.sub(r"\s+", " ", term).strip(" ,.;")
            if term and term not in STOPWORDS and len(term) > 1:
                terms.append(term)

    seen = set()
    unique_terms = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            unique_terms.append(t)

    return unique_terms


def build_chroma_filters(query: str) -> Dict[str, Any]:
    """Constrói filtros para o ChromaDB a partir da consulta do usuário."""
    terms = extract_negation_terms(query)

    if not terms:
        return {
            "where_document": None,
            "excluded_terms": [],
            "has_negation": False,
        }

    if len(terms) == 1:
        where_document = {"$not_contains": terms[0]}
    else:
        where_document = {
            "$and": [{"$not_contains": t} for t in terms]
        }

    print(where_document)

    return {
        "where_document": where_document,
        "excluded_terms": terms,
        "has_negation": True,
    }
