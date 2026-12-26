"""Renderização dos fragmentos HTML devolvidos pelo servidor (htmx).

Os fragmentos são injetados em `#resultado` (ver static/index.html), por isso
não têm <html>/<body> e usam apenas classes Tailwind (CDN na página).
"""

from html import escape
from typing import Any, Dict, List, Optional

# Rótulos em português para as chaves de metadata das coleções
# ("docs" -> title/source_doc/id; "movekit" -> exercise_name/... ver CONFIG em rag_pipeline.py)
ROTULOS_METADATA = {
    "title": "Documento",
    "source_doc": "Fonte",
    "exercise_name": "Exercício",
    "exercise_name_pt": "Exercício (PT)",
    "primary_muscle": "Músculo principal",
    "movement_pattern": "Padrão de movimento",
    "difficulty": "Dificuldade",
    "equipment": "Equipamento",
    "is_unilateral": "Unilateral",
}

# Campos usados como título do card, na ordem de preferência
CAMPOS_TITULO = ("exercise_name_pt", "exercise_name", "title")

# Chaves de metadata que não viram chips (o id já aparece no cabeçalho do card)
CAMPOS_IGNORADOS = {"id"}


def _cor_similaridade(similarity: float) -> tuple[str, str]:
    """Retorna (classe de cor do texto, classe de cor da barra) pela similaridade."""
    if similarity >= 0.80:
        return "text-emerald-300", "bg-emerald-400"
    if similarity >= 0.60:
        return "text-indigo-300", "bg-indigo-400"
    if similarity >= 0.40:
        return "text-amber-300", "bg-amber-400"
    return "text-rose-300", "bg-rose-400"


def _formatar_valor(valor: Any) -> str:
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    return str(valor)


def _render_chips(metadata: Dict[str, Any], titulo: str) -> str:
    """Renderiza os metadados como chips, pulando valores vazios/repetidos."""
    ordem = list(ROTULOS_METADATA) + [c for c in metadata if c not in ROTULOS_METADATA]
    chips = []

    for chave in ordem:
        if chave in CAMPOS_IGNORADOS or chave not in metadata:
            continue

        valor = metadata[chave]
        if valor is None or valor == "":
            continue

        texto = _formatar_valor(valor)
        if texto == titulo:  # não repete o título já exibido no topo do card
            continue

        rotulo = ROTULOS_METADATA.get(chave, chave)
        chips.append(
            '<span class="inline-flex items-center gap-1 rounded-full bg-slate-800/80 px-2.5 py-1 '
            'text-xs text-slate-300 ring-1 ring-white/10">'
            f'<span class="text-slate-500">{escape(rotulo)}:</span> {escape(texto)}'
            "</span>"
        )

    if not chips:
        return ""

    return '<div class="flex flex-wrap gap-2">' + "".join(chips) + "</div>"


def _render_card(posicao: int, resultado: Dict[str, Any]) -> str:
    metadata = resultado.get("metadata") or {}
    conteudo = resultado.get("content") or ""
    doc_id = str(resultado.get("id") or "")
    similarity = float(resultado.get("similarity") or 0.0)

    percentual = max(0, min(100, round(similarity * 100)))
    cor_texto, cor_barra = _cor_similaridade(similarity)

    titulo = next(
        (str(metadata[c]) for c in CAMPOS_TITULO if metadata.get(c)),
        doc_id or f"Resultado {posicao}",
    )
    chips = _render_chips(metadata, titulo)

    return (
        '<article class="overflow-hidden rounded-2xl bg-slate-900/70 shadow-xl '
        'shadow-indigo-950/30 ring-1 ring-white/10">'

        # Cabeçalho do card: posição, título, id e similaridade
        '<div class="flex items-start justify-between gap-4 p-5 pb-3">'
        '<div class="min-w-0">'
        '<div class="flex items-center gap-2">'
        '<span class="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full '
        f'bg-indigo-500/20 text-xs font-bold text-indigo-300 ring-1 ring-indigo-400/30">{posicao}</span>'
        f'<h3 class="truncate text-base font-semibold text-slate-100" title="{escape(titulo)}">'
        f"{escape(titulo)}</h3>"
        "</div>"
        f'<p class="mt-1 truncate font-mono text-[11px] text-slate-500" title="{escape(doc_id)}">'
        f"{escape(doc_id)}</p>"
        "</div>"
        '<div class="shrink-0 text-right">'
        f'<p class="text-sm font-semibold {cor_texto}">{percentual}%</p>'
        '<p class="text-[10px] uppercase tracking-wider text-slate-500">similaridade</p>'
        "</div>"
        "</div>"

        # Barra de similaridade
        '<div class="h-1.5 w-full bg-slate-800">'
        f'<div class="h-1.5 rounded-r-full {cor_barra}" style="width: {percentual}%"></div>'
        "</div>"

        # Metadados + conteúdo do chunk
        '<div class="space-y-3 p-5">'
        f"{chips}"
        '<div class="max-h-72 overflow-y-auto rounded-xl bg-slate-950/70 p-4 ring-1 ring-white/5">'
        '<p class="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-300">'
        f"{escape(conteudo)}</p>"
        "</div>"
        "</div>"
        "</article>"
    )


def render_resultados(
    consulta: str,
    colecao: str,
    resultados: List[Dict[str, Any]],
    duracao: Optional[float] = None,
) -> str:
    """Fragmento HTML com os resultados retornados por run_complete_rag_pipeline."""
    total = len(resultados)

    badges = [
        '<span class="rounded-full bg-indigo-500/15 px-3 py-1 font-medium text-indigo-300 '
        f'ring-1 ring-indigo-400/30">coleção: {escape(colecao)}</span>',
        '<span class="rounded-full bg-slate-800 px-3 py-1 text-slate-300 ring-1 ring-white/10">'
        f"{total} resultado{'s' if total != 1 else ''}</span>",
    ]
    if duracao is not None:
        badges.append(
            '<span class="rounded-full bg-slate-800 px-3 py-1 text-slate-300 ring-1 ring-white/10">'
            f"{duracao:.2f}s</span>"
        )

    cabecalho = (
        '<header class="flex flex-wrap items-end justify-between gap-3">'
        "<div>"
        '<h2 class="text-lg font-semibold tracking-tight text-slate-100">Resultados da busca</h2>'
        '<p class="mt-0.5 text-sm text-slate-400">Consulta: '
        f'<span class="font-medium text-slate-200">&ldquo;{escape(consulta)}&rdquo;</span></p>'
        "</div>"
        f'<div class="flex flex-wrap items-center gap-2 text-xs">{"".join(badges)}</div>'
        "</header>"
    )

    if not resultados:
        corpo = (
            '<div class="rounded-2xl border border-dashed border-slate-700 bg-slate-900/40 p-8 text-center">'
            '<p class="text-sm font-medium text-slate-300">Nenhum resultado encontrado</p>'
            '<p class="mt-1 text-xs text-slate-500">Tente outra consulta ou outra coleção.</p>'
            "</div>"
        )
    else:
        cards = "".join(
            _render_card(posicao, resultado)
            for posicao, resultado in enumerate(resultados, start=1)
        )
        corpo = f'<div class="space-y-4">{cards}</div>'

    return f'<section class="space-y-4">{cabecalho}{corpo}</section>'


def render_erro(mensagem: str) -> str:
    """Fragmento HTML de erro, exibido na mesma área dos resultados."""
    return (
        '<div class="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 '
        f'text-sm text-red-200">{escape(mensagem)}</div>'
    )
