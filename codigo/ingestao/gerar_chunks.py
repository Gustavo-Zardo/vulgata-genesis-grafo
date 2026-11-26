#!/usr/bin/env python3
"""Chunks da Bíblia inteira a partir de ingestao/versiculos_biblia.json (2026-11-09).

Mesma regra de ingestao_original/criar_chunks_semanticos.py (até 8 versículos e
2000 caracteres por chunk, sem misturar capítulos, sem cortar versículo), sem
misturar livros. Usa o texto CORRIGIDO (trema + letra separada).
Saída: ingestao/chunks_biblia.json no formato do indice_chunks.json, SEM o campo
"embedding" (Ollama não liberado). NÃO substitui o indice_chunks.json.

Uso: python ingestao/gerar_chunks.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRADA = ROOT / "ingestao" / "versiculos_biblia.json"
SAIDA = ROOT / "ingestao" / "chunks_biblia.json"

MAX_VERSICULOS = 8
MAX_CARACTERES = 2000
FONTE = "books/vulgate.pdf"


def criar_chunk(grupo):
    livro, capitulo = grupo[0]["livro"], grupo[0]["capitulo"]
    ini, fim = grupo[0]["versiculo"], grupo[-1]["versiculo"]
    paginas = sorted({p for r in grupo for p in r["paginas"]})
    return {
        "text": " ".join(f"{r['versiculo']} {r['texto']}" for r in grupo),
        "metadata": {
            "source": FONTE, "book": livro, "chapter": capitulo,
            "verse_start": ini, "verse_end": fim,
            "reference": f"{livro} {capitulo}:{ini}-{fim}",
            "pages_pdf": paginas,
        },
    }


def criar_chunks(registros):
    chunks, grupo, tamanho, chave_atual = [], [], 0, None
    for r in registros:
        chave = (r["livro"], r["capitulo"])
        tam = len(f"{r['versiculo']} {r['texto']}")
        if grupo and (
            chave != chave_atual
            or len(grupo) >= MAX_VERSICULOS
            or tamanho + tam > MAX_CARACTERES
        ):
            chunks.append(criar_chunk(grupo))
            grupo, tamanho = [], 0
        grupo.append(r)
        tamanho += tam + 1
        chave_atual = chave
    if grupo:
        chunks.append(criar_chunk(grupo))
    for numero, chunk in enumerate(chunks, start=1):
        chunk["id"] = numero
    return [{"id": c["id"], "text": c["text"], "metadata": c["metadata"]} for c in chunks]


def main():
    dados = json.loads(ENTRADA.read_text(encoding="utf-8"))
    chunks = criar_chunks(dados["versiculos"])
    SAIDA.write_text(json.dumps(chunks, ensure_ascii=False), encoding="utf-8")
    print(f"{len(chunks)} chunks -> {SAIDA}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
