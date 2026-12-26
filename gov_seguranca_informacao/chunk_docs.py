#!/usr/bin/env python3
import os
import sys
import json
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter
import pdfplumber

def pdf_to_str(path) -> str:
    partes = []
    with pdfplumber.open(path) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text()
            if texto:
                partes.append(texto)
    return "\n".join(partes)

def get_documents(path):
    resultado = {}
    for arquivo in path.iterdir():
        if arquivo.is_file() and arquivo.suffix.lower() == ".pdf":
            try:
                resultado[arquivo.name] = pdf_to_str(arquivo)
            except Exception as e:
                print(f"Erro ao ler {arquivo.name}: {e}")
                resultado[arquivo.name] = ""
    return resultado

def load_and_chunk_documents(docs, chunk_size=500, overlap=50):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,  # What is the chunk size?
        chunk_overlap=50,  # What is the overlap?
        length_function=len,
        separators=["\n\n", "\n", " ", ""]
    )

    # Chunk all documents
    all_chunks = []
    for doc, texto in docs.items():
        chunks = text_splitter.split_text(texto)
        for i, chunk in enumerate(chunks):
            all_chunks.append({
                "id": f"{doc}_chunk_{i}",
                "content": chunk,
                "metadata": {
                    "title": doc,
                    "source_doc": doc,
                    "id": f"{doc}_chunk_{i}",
                }
            })

    return all_chunks


if __name__ == "__main__":
    chunk_size = "chunk_size=" in sys.argv or (
        len(sys.argv) > 1 and sys.argv[1] == "chunk_size="
    )
    overlap = "overlap=" in sys.argv or (
        len(sys.argv) > 1 and sys.argv[1] == "overlap="
    )
    chunk_size = chunk_size if chunk_size else 500
    overlap = overlap if overlap else 50
    path = Path("/home/carlos/projetos/rag/gov_seguranca_informacao/documents")
    result = get_documents(path)
    chunks = load_and_chunk_documents(result, chunk_size, overlap)
    with open("/home/carlos/projetos/rag/gov_seguranca_informacao/gov_docs_para_embedding.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
