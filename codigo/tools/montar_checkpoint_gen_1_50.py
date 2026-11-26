#!/usr/bin/env python3
"""Monta o checkpoint de Gênesis 1–50 para o oficial v4/v5 (decisão do usuário, 2026-11-10). Sem LLM.

Uso: python tools/montar_checkpoint_gen_1_50.py [--pasta pipeline_gen_1_24_recalculo_v5]  (padrão: _v4)

- Gen 1–24: run gravado (pipeline_gen_1_24) recalculado offline com os detectores atuais
  (tools/recalcular_run.py -> pipeline_gen_1_24_recalculo_v4/checkpoint_recalculado.json).
- Gen 25–50: só a camada determinística (tools/deterministico_livro.py; o LLM nunca rodou nesse trecho):
  chunks marcados reprocessar_llm=True / llm_nunca_rodou=True.
Saída: pipeline_gen_1_24_recalculo_v4/checkpoint_gen_1_50.json (entrada de tools/gerar_checkpoint_oficial.py).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import deterministico_livro as dl  # noqa: E402

PASTA = ROOT / "pipeline_gen_1_24_recalculo_v4"


def main():
    import argparse
    global PASTA
    ap = argparse.ArgumentParser()
    ap.add_argument("--pasta", default=PASTA.name)
    PASTA = ROOT / ap.parse_args().pasta
    subprocess.run([sys.executable, str(ROOT / "tools" / "recalcular_run.py"), "--saida", PASTA.name],
                   check=True, cwd=ROOT, stdout=subprocess.DEVNULL)
    ck = json.loads((PASTA / "checkpoint_recalculado.json").read_text(encoding="utf-8"))
    chunks = [c for c in dl.chunks_do_livro("Genesis") if c["metadata"]["chapter"] >= 25]
    det = dl.processar_offline(chunks)
    for chave, dado in det["chunks"].items():
        dado["reprocessar_llm"] = True
        dado["llm_nunca_rodou"] = True
        ck["chunks"][chave] = dado
    caps = sorted({int(re.search(r" (\d+):", d["metadata"]["reference"]).group(1)) for d in ck["chunks"].values()})
    (PASTA / "checkpoint_gen_1_50.json").write_text(json.dumps(ck, ensure_ascii=False), encoding="utf-8")
    print(f"{len(ck['chunks'])} chunks, capítulos {caps[0]}–{caps[-1]} -> {PASTA / 'checkpoint_gen_1_50.json'}")


if __name__ == "__main__":
    main()
