#!/usr/bin/env python3
"""Só a camada determinística (sem LLM) sobre um livro inteiro (2026-11-10).

Entrada: ingestao/versiculos_biblia.json -> chunks gerados em memória com a MESMA regra
da ingestão (ingestao/gerar_chunks.criar_chunks). Cada chunk passa por
processar_chunk com o extrator LLM substituído por grafo vazio e o validador LLM
desligado (triplas de detector ficam SUPPORTED com validacao_llm_pendente quando o
tipo usaria o validador). Nada de Ollama, nada de Neo4j, nenhum checkpoint oficial.

Saída: <pasta>/checkpoint_deterministico.json, relacoes_supported.json,
nodes_normalizados.json, resumo.json e o relatório <relatorio>.md.

Uso: python tools/deterministico_livro.py --livro Genesis --corte 24 \
        --saida deterministico_gen_1_50 --relatorio DETERMINISTICO_GEN_1_50.md
"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "ingestao"))

import extrair_grafo_estruturado_v2 as pipeline  # noqa: E402
from gerar_chunks import criar_chunks  # noqa: E402

VERSICULOS = ROOT / "ingestao" / "versiculos_biblia.json"
NOME_PROPRIO = re.compile(r"\b[A-ZÆŒ][a-zæœëïü]+(?: ?¨[a-z]+)?")


def chunks_do_livro(livro):
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))
    return criar_chunks([v for v in dados["versiculos"] if v["livro"] == livro])


def processar_offline(chunks):
    def sem_validador(*_a, **_k):
        raise ConnectionError("camada determinística: validador LLM desligado")
    saida = {"chunks": {}}
    with mock.patch.object(pipeline, "extrair_chunk", return_value=(pipeline.GrafoExtraido(), 0.0)), \
            mock.patch.object(pipeline, "validar_relacao", side_effect=sem_validador), \
            mock.patch.object(pipeline, "chamar_estruturado", side_effect=AssertionError("LLM chamado")):
        for i, item in enumerate(chunks):
            r = pipeline.processar_chunk(i, item)
            r["falhas_llm"], r["reprocessar_llm"] = [], False  # falha artificial (LLM desligado de propósito)
            saida["chunks"][pipeline.hash_chunk(item)] = r
    return saida


def ocorrencias(checkpoint):
    """[(detector, capítulo, tripla/atributo, referência, evidência)] — uma por relação/atributo por chunk."""
    out = []
    for dado in checkpoint["chunks"].values():
        cap = dado["metadata"].get("chapter") or int(re.search(r" (\d+):", dado["metadata"]["reference"]).group(1))
        for r in dado["relationships"]:
            for origem in r["origens_candidata"]:
                if origem == "llm":
                    continue
                out.append((origem.replace("deterministic_", ""), cap,
                            f"{r['origem']} {r['relacao']} {r['destino']}",
                            ", ".join(r.get("referencias_versiculo", [])), " | ".join(r["evidencias"])))
        for a in dado.get("atributos_entidade", []):
            out.append((f"atributo:{a['atributo']}", cap, f"{a['entidade']} {a['atributo']}={a['valor']}",
                        ", ".join(a["referencias_versiculo"]), " | ".join(a["evidencias"])))
        for e in dado.get("eventos_coordenados", []):
            out.append(("evento_coordenado", cap, e["id"], e["referencia_versiculo"], " | ".join(e["evidencias"])))
    return out


def _no_lexico(nome):
    import lexico
    return lexico.no(nome)


# Moldes "frouxos": onde um detector DEVERIA olhar; o nome capturado fora do dicionário é suspeito.
GATILHOS = {
    "genuit": re.compile(r"(?P<antes>(?:[A-ZÆ][\w¨ ]{1,20}\s+)?)(?:[Gg]enuit(?:que)?|postquam genuit)\s+(?P<depois>[^.;:]{0,80})"),
    "filius_de": re.compile(r"[Ff]ilii\s+(?:autem\s+|vero\s+)?(?P<antes>[A-ZÆ]\w+)\s*[:,]\s*(?P<depois>[^.;]{0,120})"),
    "residencia/deslocamento": re.compile(
        r"(?P<antes>)(?:habitavit|moratus est|peregrinatus est|descendit|ascendit|perrexit|ingressus est|egressus est)"
        r"(?:que)?\s+(?P<depois>[^.;:]{0,60})"),
    "parentesco": re.compile(r"(?P<antes>[A-ZÆ]\w+[,]?\s+)(?:filia|fratris|fratri|frater|soror|pater|patris)\s+(?P<depois>[A-ZÆ]\w+)"),
    "nominavit": re.compile(r"(?P<antes>)vocavit(?:que)?\s+(?:[A-ZÆ]\w+\s+)?nomen\s+(?:ejus|filii\s+sui)[^.;:]{0,40}?(?P<depois>[A-ZÆ][\w¨ ]+)"),
    "morte": re.compile(r"(?P<antes>)(?:[Mm]ortuus|[Mm]ortua)(?:que)?\s+est\s+(?P<depois>[A-ZÆ]\w+)"),
}


def nomes_nao_reconhecidos(chunks, corte):
    """Nomes capturados pelos moldes frouxos que NÃO estão no léxico (tools/lexico.py)."""
    achados = defaultdict(Counter)
    exemplos = {}
    for item in chunks:
        cap = item["metadata"]["chapter"]
        if cap <= corte:
            continue
        for gatilho, regex in GATILHOS.items():
            for m in regex.finditer(item["text"]):
                trecho = m.group("antes") + " " + m.group("depois")
                for n in NOME_PROPRIO.findall(trecho):
                    if n in ("Et", "Porro", "Filii", "Hæc", "Hi", "Qui", "Quæ") or _no_lexico(n):
                        continue
                    achados[gatilho][n] += 1
                    exemplos.setdefault((gatilho, n), f"{item['metadata']['reference']}: «{m.group(0).strip()[:110]}»")
    return achados, exemplos


def homonimos_registrados(chunks, corte):
    import pessoas
    linhas = []
    for item in chunks:
        if item["metadata"]["chapter"] <= corte:
            continue
        for nome in pessoas.HOMONIMOS:
            for m in re.finditer(rf"\b{nome}\b", item["text"]):
                ctx = item["text"][max(0, m.start() - 50):m.end() + 50].replace("\n", " ")
                linhas.append((nome, item["metadata"]["reference"], ctx))
    return linhas


def possiveis_homonimos(checkpoint):
    """Mesmo nó como filho de pais diferentes (GENUIT/FILIUS_DE/FILIA_DE) -> possível homônimo."""
    pais = defaultdict(set)
    for dado in checkpoint["chunks"].values():
        for r in dado["relationships"]:
            if r["classificacao"] != "SUPPORTED":
                continue
            if r["relacao"] == "GENUIT":
                pais[r["destino"]].add((r["origem"], ", ".join(r.get("referencias_versiculo", []))))
            elif r["relacao"] in ("FILIUS_DE", "FILIA_DE"):
                pais[r["origem"]].add((r["destino"], ", ".join(r.get("referencias_versiculo", []))))
    return {f: sorted(p) for f, p in pais.items() if len({x for x, _ in p}) > 1}


def gerar_relatorio(args, checkpoint, chunks, oc, sup):
    corte = args.corte
    det = sorted({o[0] for o in oc})
    contagem = {d: (sum(1 for o in oc if o[0] == d and o[1] <= corte),
                    sum(1 for o in oc if o[0] == d and o[1] > corte)) for d in det}
    vers = Counter("a" if c["metadata"]["chapter"] <= corte else "b" for c in chunks
                   for _ in range(c["metadata"]["verse_end"] - c["metadata"]["verse_start"] + 1))
    L = [f"# Camada determinística — {args.livro} 1–50 (sem LLM)", "",
         f"Gerado por `tools/deterministico_livro.py` a partir de `ingestao/versiculos_biblia.json` "
         f"({len(chunks)} chunks pela regra da ingestão; {vers['a']} versículos em 1–{corte}, {vers['b']} em "
         f"{corte + 1}–50). Saída em `{args.saida}/` (NÃO é checkpoint oficial). Sem Ollama, sem Neo4j. Triplas cujo tipo "
         "usaria o validador LLM (named, produces, causes_appearance) ficam SUPPORTED com `validacao_llm_pendente`.", "",
         f"Total: {len(sup)} relações SUPPORTED distintas (todas de detector).", ""]
    notas = ROOT / args.saida / "NOTAS.md"
    if notas.exists():  # análise manual versionada (não é apagada ao regenerar)
        L += [notas.read_text(encoding="utf-8").strip(), ""]
    L += [
         f"## 1. Contagem por detector (ocorrências por chunk): {args.livro} 1–{corte} × {corte + 1}–50", "",
         f"| Detector | 1–{corte} | {corte + 1}–50 | Densidade {corte + 1}–50 / 1–{corte} (por versículo) |",
         "|---|---|---|---|"]
    for d in det:
        a, b = contagem[d]
        dens = (b / vers["b"]) / (a / vers["a"]) if a else (float("inf") if b else 0)
        dens_txt = "—" if not a and not b else ("só em 25–50" if not a else f"{dens:.2f}")
        L.append(f"| {d} | {a} | {b} | {dens_txt} |")
    L += ["", f"## 2. Amostra de até 10 relações por detector em {corte + 1}–50", ""]
    for d in det:
        itens = sorted({(o[3], o[2], o[4]) for o in oc if o[0] == d and o[1] > corte},
                       key=lambda x: [int(n) for n in re.findall(r"\d+", x[0])[:2]] or [0])
        if not itens:
            continue
        passo = max(1, len(itens) // 10)
        amostra = itens[::passo][:10]
        L += [f"### {d} ({len(itens)} em {corte + 1}–50; amostra de {len(amostra)})", "",
              "| Versículo | Relação | Evidência literal |", "|---|---|---|"]
        for ref, rel, ev in amostra:
            ev = ev.replace("|", "/")
            L.append(f"| {ref} | `{rel}` | «{ev[:170]}{'…' if len(ev) > 170 else ''}» |")
        L.append("")
    sem = [d for d in det if contagem[d][1] == 0]
    L += [f"Sem nenhuma ocorrência em {corte + 1}–50: {', '.join(sem) or '—'} (detectores de Gen 1–3 ou dicionários de "
          "nomes ainda restritos a Gen 1–24).", "", "## 3. Casos suspeitos", "",
          f"### 3.1 Nomes próprios não reconhecidos nos moldes (só {corte + 1}–50)", "",
          "Nomes capturados pelos moldes que NÃO estão no léxico automático (lexico/nomes.json) — em geral "
          "só aparecem em início de frase/lista. Contagem de menções e primeiro exemplo.", ""]
    achados, exemplos = nomes_nao_reconhecidos(chunks, corte)
    for gatilho, cont in achados.items():
        top = cont.most_common(15)
        L += [f"**{gatilho}** — {len(cont)} nomes distintos (top {len(top)}):", "",
              "| Nome | Menções | Primeiro exemplo |", "|---|---|---|"]
        L += [f"| {n} | {q} | {exemplos[(gatilho, n)].replace('|', '/')} |" for n, q in top]
        L.append("")
    hom = homonimos_registrados(chunks, corte)
    L += [f"### 3.2 Homônimos já registrados (tools/pessoas.py) mencionados em {corte + 1}–50", "",
          "Fora das passagens registradas o resolvedor devolve None: o detector NÃO gera tripla (conservador). "
          "Novas passagens precisam ser registradas.", ""]
    if hom:
        L += ["| Nome | Versículos | Contexto |", "|---|---|---|"]
        por_nome = defaultdict(list)
        for n, ref, ctx in hom:
            por_nome[n].append((ref, ctx))
        for n, lst in por_nome.items():
            L.append(f"| {n} | {len(lst)} chunk(s): {', '.join(sorted({r for r, _ in lst})[:6])} | «{lst[0][1]}» |")
    else:
        L.append("Nenhum.")
    ph = possiveis_homonimos(checkpoint)
    L += ["", "### 3.3 Possíveis homônimos NOVOS (mesmo nó com pais diferentes em GENUIT/FILIUS_DE/FILIA_DE)", ""]
    L += (["| Nó | Pais (versículos) |", "|---|---|"] +
          [f"| {f} | {'; '.join(f'{p} ({r})' for p, r in ps)} |" for f, ps in sorted(ph.items())]) if ph else ["Nenhum."]
    longas = [(o[0], o[3], o[2], len(o[4])) for o in oc if o[1] > corte and len(o[4]) > 140]
    L += ["", "### 3.4 Padrões que podem disparar demais", "",
          f"- Densidade por versículo em {corte + 1}–50 acima de 2× a de 1–{corte}: " +
          (", ".join(f"{d} ({(contagem[d][1] / vers['b']) / (contagem[d][0] / vers['a']):.1f}×)" for d in det
                     if contagem[d][0] and contagem[d][1] / vers["b"] > 2 * contagem[d][0] / vers["a"]) or "nenhum") + ".",
          f"- Evidências com mais de 140 caracteres em {corte + 1}–50 (sujeito distante do verbo, listas longas): "
          f"{len(longas)}.", ""]
    if longas:
        L += ["| Detector | Versículo | Relação | Tamanho |", "|---|---|---|---|"]
        L += [f"| {d} | {ref} | `{rel}` | {n} |" for d, ref, rel, n in longas[:20]]
    Path(ROOT / args.relatorio).write_text("\n".join(L) + "\n", encoding="utf-8")


def gerar_revisao_trecho(args, checkpoint):
    """Lista COMPLETA de pares e atributos do trecho após o corte (ex.: Gen 25–50) para conferência."""
    linhas_rel, linhas_attr = [], []
    for dado in checkpoint["chunks"].values():
        cap = dado["metadata"].get("chapter") or int(re.search(r" (\d+):", dado["metadata"]["reference"]).group(1))
        if cap <= args.corte:
            continue
        for r in dado["relationships"]:
            if r["classificacao"] != "SUPPORTED":
                continue
            mods = r.get("modalidades") or []
            fato = pipeline.conta_como_fato(r["relacao"], mods)
            linhas_rel.append((r["relacao"], ", ".join(r.get("referencias_versiculo", [])), r["origem"],
                               r["destino"], r.get("tipo_origem", ""), r.get("tipo_destino", ""),
                               " | ".join(r["evidencias"]), ", ".join(mods) or "—",
                               "**não**" if fato is False else "sim"))
        for a in dado.get("atributos_entidade", []):
            linhas_attr.append((a["atributo"], ", ".join(a["referencias_versiculo"]), a["entidade"], str(a["valor"]),
                                a.get("tipo_entidade", ""), " | ".join(a["evidencias"]),
                                ", ".join(a.get("modalidades") or ["narrada"]),
                                "sim" if pipeline.atributo_conta_como_fato(a) else "**não**"))

    def ordem(ref):
        n = re.findall(r"\d+", ref)
        return (int(n[0]), int(n[1])) if len(n) >= 2 else (0, 0)

    linhas_rel.sort(key=lambda l: (l[0], ordem(l[1])))
    L = [f"# Revisão {args.livro} {args.corte + 1}–50 — camada determinística (sem LLM)", "",
         f"Gerado por `tools/deterministico_livro.py` ({args.saida}/). Lista COMPLETA dos pares SUPPORTED de "
         f"{args.livro} {args.corte + 1}–50 para conferência; tipos por ocorrência (decisão 2026-11-10). "
         "Não é checkpoint oficial.", "",
         f"Total: {len(linhas_rel)} relações, {len(linhas_attr)} atributos de entidade. Não contam como fato "
         f"(fala_humana; decisão 2026-11-10): {sum(1 for l in linhas_rel if l[-1] != 'sim')} relação(ões), "
         f"{sum(1 for l in linhas_attr if l[-1] != 'sim')} atributo(s) — coluna Fato.", ""]
    decisoes = ROOT / args.saida / "DECISOES_REVISAO.md"  # situação das decisões do usuário sobre esta revisão
    if decisoes.exists():
        L += [decisoes.read_text(encoding="utf-8").rstrip(), ""]
    por_tipo = Counter(l[0] for l in linhas_rel)
    L += ["| Tipo | Pares |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(por_tipo.items())] + [""]
    for tipo in sorted(por_tipo):
        L += [f"## {tipo} ({por_tipo[tipo]})", "",
              "| # | Versículo | Origem (tipo) | Destino (tipo) | Evidência literal | Modalidade | Fato |",
              "|---|---|---|---|---|---|---|"]
        for i, (_, ref, o, d, to, td, ev, mod, fato) in enumerate([l for l in linhas_rel if l[0] == tipo], 1):
            L.append(f"| {i} | {ref} | {o} ({to}) | {d} ({td}) | «{ev.replace('|', '/')}» | {mod} | {fato} |")
        L.append("")
    if linhas_attr:
        L += ["## Atributos de entidade", "",
              "| Atributo | Versículo | Entidade (tipo) | Valor | Evidência | Modalidade | Fato |",
              "|---|---|---|---|---|---|---|"]
        L += [f"| {a} | {ref} | {e} ({te}) | {v} | «{ev}» | {mod} | {fato} |"
              for a, ref, e, v, te, ev, mod, fato in sorted(linhas_attr)]
    Path(ROOT / args.revisao).write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--livro", default="Genesis")
    p.add_argument("--corte", type=int, default=24, help="último capítulo do trecho já revisado")
    p.add_argument("--saida", default="deterministico_gen_1_50")
    p.add_argument("--relatorio", default="DETERMINISTICO_GEN_1_50.md")
    p.add_argument("--revisao", default="REVISAO_GEN_25_50.md")
    args = p.parse_args()
    chunks = chunks_do_livro(args.livro)
    checkpoint = processar_offline(chunks)
    nodes, sup, unc, rej, falhas, cand = pipeline.consolidar(checkpoint)
    pasta = ROOT / args.saida
    pasta.mkdir(exist_ok=True)
    for nome, dado in (("checkpoint_deterministico.json", checkpoint), ("relacoes_supported.json", sup),
                       ("nodes_normalizados.json", nodes)):
        (pasta / nome).write_text(json.dumps(dado, ensure_ascii=False, indent=1), encoding="utf-8")
    oc = ocorrencias(checkpoint)
    resumo = {"livro": args.livro, "chunks": len(chunks), "supported": len(sup),
              "por_tipo": dict(Counter(r["relacao"] for r in sup).most_common()),
              "nao_supported": len(unc) + len(rej) + len(cand), "falhas": len(falhas)}
    (pasta / "resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    gerar_relatorio(args, checkpoint, chunks, oc, sup)
    gerar_revisao_trecho(args, checkpoint)
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main()
