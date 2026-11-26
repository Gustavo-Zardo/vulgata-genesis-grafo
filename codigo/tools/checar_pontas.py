#!/usr/bin/env python3
"""Checagem de evidência por ponta (decisão do usuário, 2026-11-10).

Falha (exit 1) se alguma ocorrência SUPPORTED do checkpoint não tiver as DUAS pontas evidenciadas:
campo "pontas" com origem e destino, cada um com forma literal dentro da evidência e evidência literal no
versículo citado da edição (tools/evidencia_pontas.ponta_valida). Relações não SUPPORTED (CANDIDATA/LLM)
também recebem "pontas" no pipeline, mas só entram na contagem informativa.

Uso: python tools/checar_pontas.py --checkpoint baseline/checkpoint_GEN_1_50_v6.json [--relatorio PONTAS_GEN_1_50.md]
     python tools/checar_pontas.py --checkpoint <ck> --recalcular   (calcula as pontas na hora, p/ checkpoint antigo)
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import extrair_grafo_estruturado_v2 as pipeline  # noqa: E402
from tools.evidencia_pontas import pontas_da_relacao, ponta_valida  # noqa: E402


def ocorrencias(ck, recalcular=False):
    for chave, dado in ck["chunks"].items():
        for r in dado.get("relationships", []):
            if r.get("classificacao") != "SUPPORTED" or not pipeline.tem_detector(r):
                continue
            pontas = pontas_da_relacao(r) if recalcular else (r.get("pontas") or {})
            yield chave, dado, r, pontas


def checar(ck, recalcular=False):
    falhas, fontes, total = [], Counter(), 0
    for _, dado, r, pontas in ocorrencias(ck, recalcular):
        total += 1
        for lado in ("origem", "destino"):
            p = pontas.get(lado)
            if ponta_valida(p):
                fontes[p["fonte"]] += 1
            else:
                falhas.append((lado, r, p))
    return total, fontes, falhas


def relatorio(ck, caminho, recalcular=False):
    linhas = ["# Evidência por ponta — ocorrências SUPPORTED", "",
              f"Gerado por `tools/checar_pontas.py --relatorio` sobre `{ck.get('oficial', {}).get('nome', '?')}`. "
              "Para cada ponta: forma literal, versículo e trecho literal da edição; fonte = onde foi achada "
              "(evidencia_relacao, atributo_detector, versiculo, versiculo_anterior, versiculo_seguinte).", "",
              "| # | Relação | Versículo | Origem: forma, versículo (fonte) | Destino: forma, versículo (fonte) |",
              "|---|---|---|---|---|"]
    vizinhos = []
    for i, (_, _, r, pontas) in enumerate(ocorrencias(ck, recalcular), 1):
        cel = []
        for lado in ("origem", "destino"):
            p = pontas.get(lado)
            if not ponta_valida(p):
                cel.append("**FALTA**")
                continue
            cel.append(f"«{p['forma']}» {p['referencia']} ({p['fonte']})")
            if p["fonte"] not in ("evidencia_relacao", "atributo_detector"):
                vizinhos.append((r, lado, p))
        linhas.append(f"| {i} | {r['origem']} {r['relacao']} {r['destino']} | "
                      f"{', '.join(r.get('referencias_versiculo', []))} | {cel[0]} | {cel[1]} |")
    linhas += ["", f"## Pontas achadas fora da evidência da relação ({len(vizinhos)})", "",
               "| Relação | Ponta | Versículo | Trecho literal | Fonte |", "|---|---|---|---|---|"]
    linhas += [f"| {r['origem']} {r['relacao']} {r['destino']} ({', '.join(r.get('referencias_versiculo', []))}) | "
               f"{lado} | {p['referencia']} | «{p['evidencia']}» | {p['fonte']} |" for r, lado, p in vizinhos]
    Path(caminho).write_text("\n".join(linhas) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--recalcular", action="store_true")
    ap.add_argument("--relatorio", default="")
    args = ap.parse_args()
    ck = json.loads((ROOT / args.checkpoint).read_text(encoding="utf-8"))
    total, fontes, falhas = checar(ck, args.recalcular)
    print(f"OCORRENCIAS SUPPORTED: {total}")
    print(f"PONTAS OK: {sum(fontes.values())} {dict(fontes)}")
    print(f"PONTAS SEM EVIDENCIA: {len(falhas)}")
    for lado, r, _ in falhas:
        print(f"  FALTA {lado}: {r['origem']} {r['relacao']} {r['destino']} {r.get('referencias_versiculo')}")
    if args.relatorio:
        relatorio(ck, ROOT / args.relatorio, args.recalcular)
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
