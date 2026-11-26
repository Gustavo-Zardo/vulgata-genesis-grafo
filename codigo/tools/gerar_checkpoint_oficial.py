#!/usr/bin/env python3
"""Gera o checkpoint oficial v2 de Gênesis 1–24 (decisão do usuário, 2026-11-10).

Entrada: pipeline_gen_1_24_recalculo/checkpoint_recalculado.json (tools/recalcular_run.py:
run de 2026-11-10 + detectores atuais offline, sem LLM).
Aplica a política final também NO NÍVEL DO CHUNK, para que a regressão (que lê
os chunks) veja o grafo final:
  - ids sem trema (sem_diacriticos);
  - relação só do LLM: classificação final da consolidação (CANDIDATA ou
    UNSUPPORTED por conflito de tipo); o veredito bruto fica em
    classificacao_chunk_original;
  - triplas de detector inalteradas (SUPPORTED).
Saída: pipeline_gen_1_24_recalculo/checkpoint_GEN_1_24_v2.json. A cópia para
baseline/ é feita à parte, com `cp -n` (nunca sobrescreve).

Uso: python tools/gerar_checkpoint_oficial.py
"""

import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import extrair_grafo_estruturado_v2 as pipeline  # noqa: E402
from tools.nomes_latinos import sem_diacriticos  # noqa: E402

ENTRADA = ROOT / "pipeline_gen_1_24_recalculo" / "checkpoint_recalculado.json"
SAIDA = ROOT / "pipeline_gen_1_24_recalculo" / "checkpoint_GEN_1_24_v2.json"


def gerar(checkpoint, nome="checkpoint_GEN_1_24_v2", fonte=None):
    _, sup, unc, rej, _, cand = pipeline.consolidar(checkpoint)
    final = {(r["origem"], r["relacao"], r["destino"]): r for r in sup + unc + rej + cand}
    novo = copy.deepcopy(checkpoint)
    novo.pop("recalculo", None)
    novo["oficial"] = {
        "nome": nome,
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fonte": fonte or "run 2026-11-10 (pipeline_gen_1_24) recalculado sem LLM (tools/recalcular_run.py)",
        "indice": "ingestao/indice_chunks_gen_1_24.json (Gen 1:1–24:67, texto corrigido)",
        "politica": "SUPPORTED só com detector; só-LLM aceita = CANDIDATA; conflito de tipo = vale o detector; "
                    "ids sem trema; detector literal não é removido por rejeição do LLM",
        "pendente": "Genesis 22:17-24: LLM falhou (reprocessar_llm) — só detectores",
    }
    for dado in novo["chunks"].values():
        for r in dado.get("relationships", []):
            r["origem"], r["destino"] = sem_diacriticos(r["origem"]), sem_diacriticos(r["destino"])
            if pipeline.tem_detector(r):
                continue
            # Política por OCORRÊNCIA (só-LLM nunca é SUPPORTED, mesmo que a tripla
            # tenha detector em outro chunk): conflito de tipo -> UNSUPPORTED;
            # aceita/incerta -> CANDIDATA; rejeitada -> fica.
            f = final.get((r["origem"], r["relacao"], r["destino"])) or {}
            if f.get("metodo_final") == "deterministic_type_conflict":
                novo_status = "UNSUPPORTED"
            elif r["classificacao"] in ("SUPPORTED", "UNCERTAIN"):
                novo_status = "CANDIDATA"
            else:
                continue
            r["classificacao_chunk_original"] = r["classificacao"]
            r["classificacao"] = novo_status
            for campo in ("metodo_final", "conflito_tipo_detector"):
                if campo in f:
                    r[campo] = f[campo]
    return novo


def main():
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--entrada", default=str(ENTRADA))
    p.add_argument("--nome", default="checkpoint_GEN_1_24_v2")
    p.add_argument("--fonte", default=None)
    args = p.parse_args()
    entrada = Path(args.entrada)
    saida = entrada.parent / f"{args.nome}.json"
    novo = gerar(json.loads(entrada.read_text(encoding="utf-8")), args.nome, args.fonte)
    saida.write_text(json.dumps(novo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(novo['chunks'])} chunks -> {saida}")


if __name__ == "__main__":
    main()
