#!/usr/bin/env python3

import os
from re import search
import time
from typing import List, Dict, Any
__import__('pysqlite3')
import sys
sys.modules['sqlite3'] = sys.modules.pop('pysqlite3')
import chromadb
from sentence_transformers import SentenceTransformer
import numpy as np
import json
import torch
from negacao import build_chroma_filters

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

model = SentenceTransformer(
    MODEL_NAME,
    device=DEVICE
)


def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

# ========================================
# SECTION 2: VECTOR DATABASE SETUP
# ========================================

def setup_vector_database(model):
    client = chromadb.PersistentClient(path="./chroma_db")
    collection = client.get_or_create_collection('exercises_data')
    if collection.count() != 0:
        return collection

    chunks = read_json('dados_para_criar_embeddings.json')

    ids = [chunk["id"] for chunk in chunks]
    documents = [chunk["content"] for chunk in chunks]
    metadatas = [chunk['metadata'] for chunk in chunks]

    embeddings = model.encode(
        documents,
        batch_size=64,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    collection.upsert(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings.tolist()
    )

    return collection

# ========================================
# SECTION 3: QUERY PROCESSING
# ========================================

def process_user_query(query: str, model):
    query_embedding = model.encode(
        query.strip(),
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return query_embedding


# ========================================
# SECTION 4: VECTOR SEARCH
# ========================================

def search_vector_database(collection, query_embedding, top_k: int = 3, where_document=None):
    query_kwargs = {
        "query_embeddings": [query_embedding.tolist()],
        "n_results": top_k,
    }

    if where_document is not None:
        query_kwargs["where_document"] = where_document

    results = collection.query(**query_kwargs)

    search_results = []

    for i, (doc_id, distance, content, metadata) in enumerate(zip(
        results['ids'][0],
        results['distances'][0],
        results['documents'][0],
        results['metadatas'][0]
    )):
        similarity = 1 - distance  # Convert distance to similarity
        search_results.append({
            'id': doc_id,
            'content': content,
            'metadata': metadata,
            'similarity': similarity
        })

    return search_results

def run_complete_rag_pipeline(query: str, model):
    collection = setup_vector_database(model)

    query_embedding = process_user_query(query, model)

    filters = build_chroma_filters(query)
    if filters["has_negation"]:
        # aplicar filtro no ChromaDB
        # talvez usar um top_k maior, já que alguns serão excluídos
        top_k = 10
    else:
        top_k = 4

    search_results = search_vector_database(collection, query_embedding, top_k, filters['where_document'])

    return search_results

# ========================================
# MAIN EXECUTION
# ========================================

if __name__ == "__main__":
    while True:
        query = input("Qual a sua pesquisa? (ou 'sair' para encerrar): ")

        if query.lower() == "sair":
            print("Encerrando...")
            break

        resultados = run_complete_rag_pipeline(query, model)
        for result in resultados:
            print(result['metadata']['exercise_name'])
            print(result['similarity'])
            print()
