#!/usr/bin/env python3
"""Embeddings dos chunks OFICIAIS de Gênesis 1–50 com embeddinggemma (PLANO_FASE_CONSULTA.md, etapa de embeddings).

NÃO EXECUTAR sem liberação do Ollama pelo usuário (CLAUDE.md: PROIBIDO sem pedido explícito; .claude/settings.json
também bloqueia OLLAMA_HOST/porta 11434).

Entrada: ingestao/chunks_gen_1_50.json (211 chunks = os do checkpoint v7; texto corrigido).
Saída:   ingestao/indice_chunks_gen_1_50.json (arquivo NOVO; o histórico indice_chunks_gen_1_24.json não é tocado):
         {"modelo", "dimensao", "prefixo_documento", "prefixo_pergunta", "fonte", "chunks": [{id, text, metadata,
          sha256, embedding}]}. A consulta (consulta/recuperacao.RecuperadorEmbeddings) usa o prefixo_pergunta gravado
         aqui, para documento e pergunta ficarem coerentes.
Retomada: cada embedding pronto vai para ingestao/indice_chunks_gen_1_50.parcial.jsonl (uma linha por chunk, com o
         sha256 do texto). Se o processo parar, rodar de novo continua de onde parou (só reaproveita linhas cujo sha256
         ainda bate com o chunk). Terminado, grava a saída de forma atômica (arquivo .tmp + rename) e apaga o parcial.

Uso (só com liberação):
  OLLAMA_HOST=http://localhost:11434 python ingestao/gerar_embeddings_gen_1_50.py
Modo de teste (NÃO chama o Ollama; embedding falso determinístico; nunca grava no caminho oficial):
  python ingestao/gerar_embeddings_gen_1_50.py --teste --saida /tmp/indice_teste.json
Opções: --lote N (padrão 8), --limite N (só os N primeiros chunks; para teste), --forcar (refaz saída já completa).
"""

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRADA = ROOT / "ingestao" / "chunks_gen_1_50.json"
SAIDA_OFICIAL = ROOT / "ingestao" / "indice_chunks_gen_1_50.json"
MODELO = "embeddinggemma"
DIMENSAO = 768
# Prompts recomendados para o embeddinggemma (conferir no model card antes de rodar; gravados na saída).
PREFIXO_DOCUMENTO = "title: none | text: "
PREFIXO_PERGUNTA = "task: search result | query: "
TENTATIVAS = 3


def embed_ollama(host, modelo, timeout=600):
    def embed(textos):
        corpo = json.dumps({"model": modelo, "input": textos}).encode("utf-8")
        req = urllib.request.Request(f"{host.rstrip('/')}/api/embed", data=corpo,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())["embeddings"]
    return embed


def embed_falso(textos):
    """Modo de teste: vetor determinístico de 768 dimensões a partir do sha256 do texto (sem rede)."""
    out = []
    for t in textos:
        semente = hashlib.sha256(t.encode("utf-8")).digest()
        out.append([((semente[i % 32] + i) % 256) / 255.0 - 0.5 for i in range(DIMENSAO)])
    return out


def _sha(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def carregar_parcial(parcial, chunks):
    """{id: embedding} das linhas do parcial cujo sha256 ainda bate com o chunk atual."""
    validos = {c["id"]: c["sha256"] for c in chunks}
    feitos = {}
    if parcial.exists():
        for linha in parcial.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(linha)
            except json.JSONDecodeError:
                continue  # última linha truncada por interrupção
            if validos.get(r.get("id")) == r.get("sha256") and len(r.get("embedding", [])) == DIMENSAO:
                feitos[r["id"]] = r["embedding"]
    return feitos


def gerar(chunks, saida, embed, lote=8, forcar=False, log=print):
    saida = Path(saida)
    parcial = saida.with_suffix(".parcial.jsonl")
    if saida.exists() and not forcar:
        dados = json.loads(saida.read_text(encoding="utf-8"))
        if len(dados.get("chunks", [])) == len(chunks):
            log(f"{saida} já completo ({len(chunks)} chunks); use --forcar para refazer.")
            return dados
    feitos = carregar_parcial(parcial, chunks)
    pendentes = [c for c in chunks if c["id"] not in feitos]
    log(f"{len(chunks)} chunks; {len(feitos)} retomados do parcial; {len(pendentes)} a fazer.")
    with parcial.open("a", encoding="utf-8") as f:
        for i in range(0, len(pendentes), lote):
            grupo = pendentes[i:i + lote]
            for tentativa in range(1, TENTATIVAS + 1):
                try:
                    vetores = embed([PREFIXO_DOCUMENTO + c["text"] for c in grupo])
                    break
                except (OSError, ValueError) as erro:  # rede/HTTP/JSON: tenta de novo; persiste o que já fez
                    if tentativa == TENTATIVAS:
                        raise
                    log(f"falha ({erro}); nova tentativa {tentativa + 1}/{TENTATIVAS}")
                    time.sleep(2 * tentativa)
            if len(vetores) != len(grupo) or any(len(v) != DIMENSAO for v in vetores):
                raise RuntimeError(f"resposta inesperada: {len(vetores)} vetores para {len(grupo)} chunks")
            for c, v in zip(grupo, vetores):
                f.write(json.dumps({"id": c["id"], "sha256": c["sha256"], "embedding": v}) + "\n")
                feitos[c["id"]] = v
            f.flush()
            os.fsync(f.fileno())
            log(f"{len(feitos)}/{len(chunks)}")
    dados = {"modelo": MODELO, "dimensao": DIMENSAO, "prefixo_documento": PREFIXO_DOCUMENTO,
             "prefixo_pergunta": PREFIXO_PERGUNTA, "fonte": "ingestao/chunks_gen_1_50.json",
             "chunks": [{"id": c["id"], "text": c["text"], "metadata": c["metadata"], "sha256": c["sha256"],
                         "embedding": feitos[c["id"]]} for c in chunks]}
    tmp = saida.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    tmp.replace(saida)
    parcial.unlink(missing_ok=True)
    log(f"{len(chunks)} chunks, dimensão {DIMENSAO} -> {saida}")
    return dados


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--teste", action="store_true", help="não chama o Ollama (embedding falso)")
    ap.add_argument("--saida", default="")
    ap.add_argument("--lote", type=int, default=8)
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--forcar", action="store_true")
    args = ap.parse_args(argv)
    saida = Path(args.saida) if args.saida else SAIDA_OFICIAL
    if args.teste and saida.resolve() == SAIDA_OFICIAL.resolve():
        raise SystemExit("--teste não grava no caminho oficial: passe --saida <arquivo de teste>.")
    if not args.teste and saida.resolve() != SAIDA_OFICIAL.resolve():
        raise SystemExit("execução real grava só em ingestao/indice_chunks_gen_1_50.json.")
    chunks = json.loads(ENTRADA.read_text(encoding="utf-8"))["chunks"]
    for c in chunks:
        if c["sha256"] != _sha(c["text"]):
            raise SystemExit(f"sha256 não confere no chunk {c['id']} (regerar com tools/gerar_chunks_gen_1_50.py)")
    if args.limite:
        chunks = chunks[:args.limite]
    embed = embed_falso if args.teste else embed_ollama(os.getenv("OLLAMA_HOST", "http://localhost:11434"), MODELO)
    gerar(chunks, saida, embed, lote=args.lote, forcar=args.forcar)
    return 0


if __name__ == "__main__":
    sys.exit(main())
