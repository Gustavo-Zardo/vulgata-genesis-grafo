#!/usr/bin/env python3
"""Chunks OFICIAIS de Gênesis 1–50 (decisão do usuário, 2026-11-10): o índice de Gen 1–24
(ingestao/indice_chunks_gen_1_24.json) fica como histórico; o conjunto oficial é este.

Mesmos chunks do checkpoint v7 (tools/deterministico_livro.chunks_do_livro: texto corrigido da edição
Tweedale, até 8 versículos / 2000 caracteres, sem misturar capítulos). Sem embeddings: o arquivo
ingestao/indice_chunks_gen_1_50.json (embeddinggemma) depende de liberação do Ollama (PLANO_FASE_CONSULTA.md, E4).

Uso: python tools/gerar_chunks_gen_1_50.py [--check]
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import deterministico_livro as dl  # noqa: E402

SAIDA = ROOT / "ingestao" / "chunks_gen_1_50.json"


def gerar():
    chunks = []
    for c in dl.chunks_do_livro("Genesis"):
        chunks.append({"id": c["metadata"]["reference"], "text": c["text"], "metadata": c["metadata"],
                       "sha256": hashlib.sha256(c["text"].encode("utf-8")).hexdigest()})
    return {"descricao": "Chunks oficiais de Gênesis 1–50 (texto corrigido, sem embeddings); mesmos do checkpoint v7.",
            "fonte": "ingestao/versiculos_biblia.json via tools/deterministico_livro.chunks_do_livro",
            "total": len(chunks), "chunks": chunks}


def main(argv):
    novo = json.dumps(gerar(), ensure_ascii=False, indent=1) + "\n"
    if "--check" in argv:
        ok = SAIDA.exists() and SAIDA.read_text(encoding="utf-8") == novo
        print("chunks_gen_1_50.json", "OK" if ok else "DESATUALIZADO")
        return 0 if ok else 1
    SAIDA.write_text(novo, encoding="utf-8")
    print(f"{SAIDA.relative_to(ROOT)}: {json.loads(novo)['total']} chunks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
