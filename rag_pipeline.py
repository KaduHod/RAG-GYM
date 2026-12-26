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
from dotenv import load_dotenv

# 1. Carrega o .env ANTES de qualquer import que leia as variáveis
load_dotenv()

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

CONFIG = {
    "movekit": {
        # "model": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
        "model": "Qwen/Qwen3-Embedding-0.6B",
        "collection": "movekit",
        "doc_path": "movekit/movekit.documents.json"
    },
    "docs": {
        "model": "cnmoro/portuguese-multilingual-e5-small",
        "collection": "gov_seguranca_informacao",
        "doc_path": "gov_seguranca_informacao/gov_docs_para_embedding.json"
    }
}

def set_up_model(model):
    return SentenceTransformer(
        model,
        device=DEVICE,
        token=os.environ.get("HUGGING_FACE_TOKEN")
    )



def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)

# ========================================
# SECTION 2: VECTOR DATABASE SETUP
# ========================================

def setup_vector_database(config, model, limpar_base=False):
    client = chromadb.PersistentClient(path="./chroma_db")
    if limpar_base:
        client.delete_collection(config['collection'])

    collection = client.get_or_create_collection(config['collection'])
    if collection.count() != 0:
        return collection

    chunks = read_json(config['doc_path'])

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

def run_complete_rag_pipeline(query: str, config, limpar_base=False):
    model = set_up_model(config['model'])
    collection = setup_vector_database(config, model, limpar_base)
    query_embedding = process_user_query(query, model)
    filters = build_chroma_filters(query)
    if filters["has_negation"]:
        top_k = 10
    else:
        top_k = 4

    search_results = search_vector_database(collection, query_embedding, top_k, filters['where_document'])

    return search_results

if __name__ == "__main__":
    limpar = "limpar_base=1" in sys.argv or (
        len(sys.argv) > 1 and sys.argv[1] == "limpar_base=1"
    )
    while True:
        query = input("Qual a sua pesquisa? (ou 'sair' para encerrar): ")

        if query.lower() == "sair":
            print("Encerrando...")
            break

        resultados = run_complete_rag_pipeline(query, CONFIG['movekit'], limpar)
        for result in resultados:
            print("######################")
            for chave, valor in result['metadata'].items():
                print(f"{chave}: {valor}")

            print('-------------------')
            print(result['content'])
            similaridade = result['similarity']
            print(f'-------- {similaridade} ---------')
            print()
