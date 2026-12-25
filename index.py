#!/usr/bin/env python3

import os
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

def setup_vector_database(chunks: List[Dict], model):
    client = chromadb.PersistentClient(path="./chroma_db")
    collection = client.get_or_create_collection('exercises_data')
    if collection.count() != 0:
        return collection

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
    print("\n🔍 PROCESSANDO CONSULTA")

    query_embedding = model.encode(
        query.strip(),
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    print(f"🤖 Modelo: {MODEL_NAME}")
    print(f"📐 Dimensões: {query_embedding.shape}")

    return query_embedding


# ========================================
# SECTION 4: VECTOR SEARCH
# ========================================

def search_vector_database(collection, query_embedding, top_k: int = 3):
    # Perform vector search
    results = collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=top_k  # How many results are returned?
    )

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
    chunks = read_json('dados_embbedings.json')

    collection = setup_vector_database(chunks, model)

    query_embedding = process_user_query(query, model)

    search_results = search_vector_database(collection, query_embedding)

    print(search_results)

    return 1

# ========================================
# MAIN EXECUTION
# ========================================

if __name__ == "__main__":
    test_queries = [
        "Exercicio que tem o nome do Arnold", "Exercicio que trabalha o braço, principalmente o biceps", "Exercicio que usa o peso corporal"
    ]
    # Run demo for each query
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'='*60}")
        print(f"DEMO {i}: {query}")
        print(f"{'='*60}")

        try:
            run_complete_rag_pipeline(query, model)
        except Exception as e:
            print(f"❌ Error in demo {i}: {e}")

        if i < len(test_queries):
            input("\nPress Enter to continue to next demo...")

