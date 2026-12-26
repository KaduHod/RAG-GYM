import time
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form
from fastapi.responses import FileResponse, HTMLResponse
from rag_pipeline import CONFIG, run_complete_rag_pipeline
from render import render_erro, render_resultados

app = FastAPI()

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

# Chaves válidas de CONFIG em rag_pipeline.py
COLECOES_VALIDAS = {"docs", "movekit"}


@app.get("/")
def raiz():
    return {"status": "online", "mensagem": "Servidor rodando!"}


@app.get("/itens/{item_id}")
def ler_item(item_id: int, filtro: str | None = None):
    return {"item_id": item_id, "filtro": filtro}


@app.get("/formulario", response_class=FileResponse)
def formulario():
    """Renderiza a página HTML com o formulário (TailwindCSS + htmx)."""
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/enviar")
def enviar_texto(
    texto: Annotated[str | None, Form()] = None,
    colecao: Annotated[str | None, Form()] = None,
):
    """Recebe o texto e a coleção enviados pelo formulário e devolve um fragmento HTML (htmx)."""
    conteudo = (texto or "").strip()
    selecao = (colecao or "").strip()


    if not conteudo:
        return HTMLResponse(
            render_erro("Por favor, informe um texto antes de enviar."),
            status_code=422,
        )

    if selecao not in COLECOES_VALIDAS:
        return HTMLResponse(
            render_erro('Coleção inválida. Escolha entre "docs" ou "movekit".'),
            status_code=422,
        )

    inicio = time.perf_counter()
    try:
        results = run_complete_rag_pipeline(conteudo, CONFIG[selecao])
    except Exception as erro:  # falha ao carregar modelo/consultar o ChromaDB
        return HTMLResponse(
            render_erro(f"Erro ao executar a busca: {erro}"),
            status_code=500,
        )
    duracao = time.perf_counter() - inicio

    return HTMLResponse(render_resultados(conteudo, selecao, results, duracao))
