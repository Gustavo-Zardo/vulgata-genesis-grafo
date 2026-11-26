#!/usr/bin/env python3
"""Varredura das citações do corpo nas respostas por código (sem LLM), para todas as pessoas do grafo de referência.

Criada no teste real da Pipe 0.1.235640 (2026-11-26): «Zelfa é serva de Lia (Gn 29:23: «Liam filiam suam introduxit ad
eum»)» citava um versículo que não tem Zelfa. Para cada nome-base de pessoa do grafo, faz o perfil e as perguntas de
lista/parentesco, guarda (pergunta, linha do corpo, citações «Gn C:V: «…»») e, com --comparar, conta as citações que
mudaram entre duas varreduras.

Uso:
  python tools/varrer_citacoes.py --saida A.json
  python tools/varrer_citacoes.py --comparar A.json B.json
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PERGUNTAS = ("Quem foi {n}?", "Quem é o pai de {n}?", "Quem é a mãe de {n}?", "Quem são os filhos de {n}?",
             "Quem foi a mulher de {n}?", "Quem foi o marido de {n}?", "De quem {n} era serva?",
             "Quem eram os irmãos de {n}?", "Quem deu o nome a {n}?", "Onde {n} foi sepultado?", "Onde {n} morreu?",
             "{n} foi rei de onde?")
RX_CIT = re.compile(r"Gn \d+:\d+: (?:segundo a fala de [^«]*)?«[^»]*»")


def consulta():
    from consulta.grafo import GrafoMemoria
    from consulta.llm import LLMFalso
    from consulta.recuperacao import RecuperadorLexico
    from consulta.responder import Consulta
    return Consulta(GrafoMemoria(), RecuperadorLexico(), LLMFalso(lambda m: "NÃO DEVIA CHAMAR O MODELO"))


def nomes_base(q):
    """Um nome latino por pessoa (id sem o sufixo de homônimo), em ordem."""
    return sorted({e.id.split("@")[0] for e in q.grafo.entidades(q.grafo.ids()) if e.tipo == "persona"})


def varrer(q=None):
    q = q or consulta()
    saida = {}
    for n in nomes_base(q):
        for p in PERGUNTAS:
            pergunta = p.format(n=n)
            r = q.perguntar(pergunta)
            if r.modo in ("llm", "conclusoes", "reserva", "sugestao", "ajuda") or r.modo.endswith("_sem_nome"):
                continue
            corpo = r.texto.split("\n---\n")[0]
            linhas = [[l, RX_CIT.findall(l)] for l in corpo.splitlines() if RX_CIT.search(l)]
            if linhas:
                saida[pergunta] = linhas
    return saida


def comparar(a, b):
    """(citações que saíram, citações que entraram, perguntas com mudança, linhas com mudança)."""
    saiu = entrou = perguntas = linhas = 0
    for k in sorted(set(a) | set(b)):
        ca = Counter(c for _, cs in a.get(k, []) for c in cs)
        cb = Counter(c for _, cs in b.get(k, []) for c in cs)
        s, e = sum((ca - cb).values()), sum((cb - ca).values())
        saiu, entrou = saiu + s, entrou + e
        if s or e:
            perguntas += 1
            la = Counter(l for l, _ in a.get(k, []))
            lb = Counter(l for l, _ in b.get(k, []))
            linhas += sum((la - lb).values())
    return saiu, entrou, perguntas, linhas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida")
    ap.add_argument("--comparar", nargs=2)
    args = ap.parse_args()
    if args.comparar:
        a, b = (json.loads(Path(x).read_text(encoding="utf-8")) for x in args.comparar)
        saiu, entrou, perguntas, linhas = comparar(a, b)
        print(f"citações que saíram: {saiu}; que entraram: {entrou}; perguntas com mudança: {perguntas}; "
              f"linhas mudadas: {linhas}")
        return
    v = varrer()
    total = sum(len(cs) for ls in v.values() for _, cs in ls)
    Path(args.saida).write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(v)} perguntas com citações, {total} citações -> {args.saida}")


if __name__ == "__main__":
    main()
