#!/usr/bin/env python3
"""Recalcula as estatísticas de um run do pipeline SEM chamar o LLM (2026-11-10).

- ANTES: consolidação com o código anterior às correções de 2026-11-10
  (arquivo/pre/extrair_grafo_estruturado_v2_pre_CONSOL_*.py) sobre o checkpoint original.
- DEPOIS: para cada chunk do índice do run, os detectores ATUAIS rodam offline
  (extrator e validador LLM substituídos: o extrator devolve grafo vazio e o
  validador levanta erro), e o resultado é fundido com o que o LLM já produziu
  no run (relações só-LLM e vereditos guardados no checkpoint). Chunk em que o LLM
  falhou no run entra só com os detectores (reprocessar_llm). Depois, a
  consolidação atual (detector literal protegido + política de candidatas).

Saída em <pasta>_recalculo/ (o run original não é alterado; NÃO é checkpoint oficial).

Uso: python tools/recalcular_run.py --pasta pipeline_gen_1_24 --indice ingestao/indice_chunks_gen_1_24.json
"""

import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import extrair_grafo_estruturado_v2 as pipeline  # noqa: E402


def carregar_pipeline_antigo():
    # (2026-12-20, pedido do usuário) as cópias _pre_* saíram de baseline/ para arquivo/pre/ (tools/mover_pre.sh,
    # rodado pelo usuário); só arquivo/pre/
    caminho = sorted(ROOT.glob("arquivo/pre/extrair_grafo_estruturado_v2_pre_CONSOL_*.py"))[0]
    spec = importlib.util.spec_from_file_location("pipeline_pre_consol", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo, caminho.name


def tripla(r):
    return r["origem"], r["relacao"], r["destino"]


def deterministicas_offline(indice, item):
    def sem_validador(*_a, **_k):
        raise ConnectionError("recalculo offline: validador LLM nao chamado")
    with mock.patch.object(pipeline, "extrair_chunk", return_value=(pipeline.GrafoExtraido(), 0.0)), \
            mock.patch.object(pipeline, "validar_relacao", side_effect=sem_validador), \
            mock.patch.object(pipeline, "chamar_estruturado", side_effect=AssertionError("LLM chamado")):
        return pipeline.processar_chunk(indice, item)


def recalcular(checkpoint, indice):
    novo = {"versao": checkpoint.get("versao"), "recalculo": True, "chunks": {}}
    for posicao, item in enumerate(indice):
        chunk_id = pipeline.hash_chunk(item)
        antigo = checkpoint["chunks"].get(chunk_id)
        det = deterministicas_offline(posicao, item)
        det["falhas_llm"] = []  # o "erro" do validador acima é artificial
        det["reprocessar_llm"] = False
        if not antigo or antigo.get("status") != "CONCLUIDO":
            det["falhas_llm"] = [{"etapa": "extracao",
                                  "erro": (antigo or {}).get("erro", "chunk ausente no run")}]
            det["reprocessar_llm"] = True
            for r in det["relationships"]:
                r["validacao_llm_pendente"] = True
            novo["chunks"][chunk_id] = det
            continue
        antigas = {tripla(r): r for r in antigo.get("relationships", [])}
        rels = []
        for r in det["relationships"]:
            anterior = antigas.pop(tripla(r), None)
            if anterior and "llm" in anterior.get("origens_candidata", []):
                r["origens_candidata"] = sorted(set(r["origens_candidata"]) | {"llm"})
            if anterior and anterior.get("metodo_validacao") == "llm_validator":
                # Veredito do validador já obtido no run (não chamamos o LLM de novo).
                r.pop("validacao_llm_pendente", None)
                if anterior["classificacao"] == "SUPPORTED":
                    r["metodo_validacao"] = "llm_validator"
                else:
                    r["metodo_validacao"] = "deterministic_literal_detector"
                    r["validacao_llm_divergente"] = {"classificacao": anterior["classificacao"],
                                                     "justificativa": anterior.get("justificativa", "")}
            rels.append(r)
        # O que sobrou do run e não é de detector atual: relações só-LLM (vereditos guardados).
        for r in antigas.values():
            if not any(o != "llm" for o in r.get("origens_candidata", [])):
                rels.append(r)
        novo["chunks"][chunk_id] = {**antigo, "relationships": rels,
                                    "atributos_entidade": det["atributos_entidade"],
                                    "eventos_coordenados": det["eventos_coordenados"],
                                    "nodes": det["nodes"] + antigo.get("nodes", []),
                                    "falhas_llm": [], "reprocessar_llm": False}
    return novo


def estatisticas(supported, uncertain, rejeitadas, candidatas, falhas, checkpoint):
    origem = Counter()
    for r in supported:
        dets = [o for o in r.get("origens_candidata", []) if o != "llm"]
        if not dets:
            origem["só LLM"] += 1
        for o in dets:
            origem[o] += 1
    concl = [c for c in checkpoint["chunks"].values() if c.get("status") == "CONCLUIDO"]
    return {
        "chunks_concluidos": len(concl),
        "chunks_falha": len(falhas),
        "chunks_reprocessar_llm": sorted(c["metadata"]["reference"] for c in concl if c.get("reprocessar_llm")),
        "supported": len(supported),
        "supported_por_origem": dict(origem.most_common()),
        "uncertain": len(uncertain),
        "rejeitadas": len(rejeitadas),
        "candidatas": len(candidatas),
        "conflitos_tipo_detector": sum(1 for r in rejeitadas
                                       if r.get("metodo_final") == "deterministic_type_conflict"),
        "supported": len(supported),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pasta", default="pipeline_gen_1_24")
    p.add_argument("--indice", default="ingestao/indice_chunks_gen_1_24.json")
    p.add_argument("--saida", default="", help="pasta de saída (padrão: <pasta>_recalculo)")
    args = p.parse_args()
    pasta = ROOT / args.pasta
    checkpoint = json.loads((pasta / "checkpoint_extracao_validacao.json").read_text(encoding="utf-8"))
    indice = json.loads((ROOT / args.indice).read_text(encoding="utf-8"))

    antigo, nome_antigo = carregar_pipeline_antigo()
    _, s0, u0, r0, f0 = antigo.consolidar(checkpoint)
    antes = estatisticas(s0, u0, r0, [], f0, checkpoint)

    novo = recalcular(checkpoint, indice)
    _, s1, u1, r1, f1, c1 = pipeline.consolidar(novo)
    depois = estatisticas(s1, u1, r1, c1, f1, novo)

    saida = ROOT / (args.saida or f"{args.pasta}_recalculo")
    saida.mkdir(exist_ok=True)
    for nome, dado in (("checkpoint_recalculado.json", novo), ("relacoes_supported.json", s1),
                       ("relacoes_candidatas.json", c1), ("relacoes_rejeitadas.json", r1),
                       ("relacoes_uncertain.json", u1)):
        (saida / nome).write_text(json.dumps(dado, ensure_ascii=False, indent=1), encoding="utf-8")
    sup0, sup1 = {tripla(r) for r in s0}, {tripla(r) for r in s1}
    resumo = {"antes": antes, "depois": depois, "pipeline_antes": nome_antigo,
              "supported_entraram": sorted(" ".join(t) for t in sup1 - sup0),
              "supported_sairam": sorted(" ".join(t) for t in sup0 - sup1)}
    (saida / "resumo_recalculo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    print(json.dumps({k: v for k, v in resumo.items() if k in ("antes", "depois")},
                     ensure_ascii=False, indent=1))
    print(f"entraram {len(sup1 - sup0)} / saíram {len(sup0 - sup1)} SUPPORTED -> {saida}")


if __name__ == "__main__":
    main()
