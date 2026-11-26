#!/usr/bin/env python3
"""Léxico automático de nomes próprios (decisões do usuário, 2026-11-10).

Fonte: ingestao/versiculos_biblia.json (texto corrigido, Bíblia inteira).

Critério (classificação POR OCORRÊNCIA):
  1. maiúscula no meio da frase = ocorrência de nome; minúscula = palavra comum; maiúscula
     em início de frase ou de fala (após ". ? ! :" ou 1ª palavra do versículo quando o
     anterior termina frase) = ocorrência ignorada;
  2. uma forma entra no léxico se tiver AO MENOS UMA ocorrência maiúscula no meio da frase
     (homógrafos — "Abram"/"abram" 'serva', "Aram"/"aram" 'altar' — entram; as ocorrências
     minúsculas ficam registradas em "minusculas" e não contam como nome);
  3. agrupa formas declinadas: mesmo radical (>= 3 letras) e diferença só por terminações
     latinas da lista TERMINACOES; a forma canônica é a mais frequente;
  4. frequência, primeira ocorrência e livros; contexto (após preposição de lugar, junto de
     termo de parentesco, terminação gentílica) -> "tipos_possiveis" (persona/locus/gens, sem
     fixar um; "indeterminado" sem contexto). O tipo de cada OCORRÊNCIA é decidido no detector.

Saídas: lexico/nomes.json e LEXICO_NOMES.md (casos ambíguos para revisão).
Uso: python tools/gerar_lexico.py
"""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from nomes_latinos import sem_diacriticos  # noqa: E402

VERSICULOS = ROOT / "ingestao" / "versiculos_biblia.json"
SAIDA_JSON = ROOT / "lexico" / "nomes.json"
SAIDA_MD = ROOT / "LEXICO_NOMES.md"

PALAVRA = re.compile(r"[A-Za-zÆŒæœËÏÜëïüÀ-ÿ]+")
FIM_FRASE = re.compile(r"[.?!:]\s*$")
# Paradigmas de declinação (radical >= 3 letras): só se agrupam formas do MESMO paradigma.
PARADIGMAS = {
    "1a": ("a", "æ", "ae", "am", "as", "arum"),  # sem "is": a ponte -is juntava Judæa (terra) e Judæi (povo)
    "2a": ("us", "i", "o", "um", "e", "orum", "os", "is"),
    "3a": ("is", "i", "em", "e", "es", "ibus", "um"),
    "4a": ("us", "u", "um", "ui"),
}
# Forma-base (>= 4 letras, nome indeclinável no nominativo) + terminação de caso: Bathuel/Bathuelis, Saul/Sauli.
# Base indeclinável (>= 4 letras) + terminação de caso. Sem "æ" (Adam x Adama), sem "us" e sem "i"
# (decisão 2026-11-10: nunca fundir indeclinável com declinada em -us/-a — Jacob x Jacobus, Joseph x
# Josephus; "i" juntava Arod/Arodi, Saul/Sauli).
ACRESCIMOS = ("is", "em", "e", "o", "um")
# Paradigmas que agrupam por radical SÓ se o nominativo estiver atestado (3a declinação não agrupa por
# paradigma: juntava Suni/Sunem, Heri/Herem).
NOMINATIVO = {"1a": "a", "2a": "us", "4a": "us"}
PRIMEIRO_LIVRO_NT = "Matthæus"
# Pares que NUNCA se agrupam (decisão do usuário): a Vulgata distingue as pessoas.
NAO_AGRUPAR = {
    frozenset({"Putiphar", "Putiphare"}),  # eunuco (37:36, 39:1) x sacerdote pai de Aseneth (41:45, 41:50, 46:20)
    frozenset({"Hiram", "Hira"}),          # Hiram rei de Tiro x Hiras/Hira, o odolamita (Gen 38)
    frozenset({"Hiram", "Hiras"}),
}


def _separados(a, b):
    """Pares que nunca se unem: decisão explícita, ou '-s' final de nome indeclinável (decisão do
    usuário, 2026-11-10: Jehus != Jehu) — X+'s' só é declinação de X quando X termina em -a (1a decl.)."""
    if frozenset({a, b}) in NAO_AGRUPAR:
        return True
    curto, longo = sorted((a, b), key=len)
    return longo == curto + "s" and not curto.endswith("a")
PREP_LUGAR = {"in", "usque", "juxta", "inter"}  # "ad"/"de" ficam fora: "dixit ad Abraham", "de semine …"
PARENTESCO = re.compile(r"\b(?:fili(?:us|i|um|o|a|æ|am|orum|abus|is)|genuit|genuitque|pater|patris|patrem|"
                        r"frater|fratris|fratrem|fratri|soror|sororem|uxor|uxorem|uxoris|mater|matris)\b")
GENTILICO = re.compile(r"(?:æi|æus|æum|æos|æorum|itæ|itarum|itis|enses|ensium|æis)$")
INICIO_FALA = {"Dixit", "Dixitque", "Respondit", "Ait", "Et"}  # informativo; o corte é a pontuação


def tokens():
    """Gera (palavra, maiúscula_valida, ref, livro, inicio) para cada palavra da Bíblia."""
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
    anterior_termina = True
    capitulo_atual = None
    for v in dados:
        chave = (v["livro"], v["capitulo"])
        if chave != capitulo_atual:
            anterior_termina, capitulo_atual = True, chave
        texto = v["texto"]
        ref = f"{v['livro']} {v['capitulo']}:{v['versiculo']}"
        prev_end = 0
        for i, m in enumerate(PALAVRA.finditer(texto)):
            antes = texto[prev_end:m.start()] if i else ""
            inicio = (i == 0 and anterior_termina) or (i > 0 and bool(FIM_FRASE.search(texto[:m.start()])))
            yield m.group(0), not inicio, ref, v["livro"], texto, m.start(), antes
            prev_end = m.end()
        anterior_termina = bool(re.search(r"[.?!:]\s*$", texto))


def radical_comum(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def _analises(forma):
    """{(radical, paradigma)} possíveis para a forma (radical >= 3 letras)."""
    out = set()
    for par, terms in PARADIGMAS.items():
        for e in terms:
            if forma.endswith(e) and len(forma) - len(e) >= 3:
                out.add((forma[:len(forma) - len(e)], par))
    return out


def agrupar(formas):
    """Agrupa formas (dict forma -> freq): mesmo radical e mesmo paradigma, ou base (>= 4 letras)
    + terminação de caso sem vogal dobrada. União por componentes. Retorna lista de grupos."""
    lista = sorted(formas)
    pai = {f: f for f in lista}

    def raiz(f):
        while pai[f] != f:
            pai[f] = pai[pai[f]]
            f = pai[f]
        return f

    def unir(a, b):
        pai[raiz(a)] = raiz(b)

    conjunto = set(lista)
    por_analise = defaultdict(list)
    for f in lista:
        for an in _analises(f):
            por_analise[an].append(f)
    for (radical, par), fs in por_analise.items():
        if par in NOMINATIVO and radical + NOMINATIVO[par] in conjunto:
            if par == "4a" and sum(1 for f in fs if not f.endswith("us")) < 2:
                continue  # 4a: nominativo -us + ao menos 2 oblíquas (Jesus/Jesu/Jesum sim; Jehus/Jehu não)
            for f in fs[1:]:
                if not _separados(fs[0], f):
                    unir(fs[0], f)
    for base in lista:
        if len(base) < 4:
            continue
        if any(base + d in conjunto for d in ("us", "a", "um")):
            continue  # base indeclinável com homônimo declinado (Jacob/Jacobus): não funde
        for e in ACRESCIMOS:
            if base[-1] in "aeiouæ" and e[0] in "aeiouæ":
                continue  # sem vogal dobrada (Ægypti + i = Ægyptii é o povo, não a terra)
            if base + e in conjunto and not _separados(base, base + e):
                unir(base, base + e)
    grupos = defaultdict(list)
    for f in lista:
        grupos[raiz(f)].append(f)
    return sorted(grupos.values(), key=lambda g: -sum(formas[f] for f in g))


def _nomes_de_listas():
    """{(testamento, forma): (n, primeira_ref, livro)} dos itens de listas 'Filii X: …'."""
    from filius_deterministic import itens_de_listas
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
    out = {}
    for v in dados:
        for _pai, itens in itens_de_listas(v["texto"]):
            for item in itens:
                k = (_testamento(v["livro"]), item)
                n, ref, livro = out.get(k, (0, f"{v['livro']} {v['capitulo']}:{v['versiculo']}", v["livro"]))
                out[k] = (n + 1, ref, livro)
    return out


def _testamento(livro, _cache={}):
    if not _cache:
        dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
        ordem = []
        for v in dados:
            if not ordem or ordem[-1] != v["livro"]:
                ordem.append(v["livro"])
        corte = ordem.index(PRIMEIRO_LIVRO_NT)
        _cache.update({l: ("NT" if i >= corte else "AT") for i, l in enumerate(ordem)})
    return _cache[livro]


def gerar():
    """Classificação por ocorrência; agrupamento SÓ dentro do mesmo Testamento (AT/NT)."""
    maiusc = Counter()
    minusc = Counter()
    ex_minusc = {}
    so_inicio = Counter()
    primeira = {}
    livros = defaultdict(Counter)
    ctx = defaultdict(Counter)
    for palavra, valida, ref, livro, texto, pos, antes in tokens():
        if palavra[0].islower():
            minusc[palavra] += 1
            ex_minusc.setdefault(palavra, f"{ref}: «{texto[max(0, pos - 30):pos + len(palavra) + 20].strip()}»")
            continue
        if len(palavra) < 2:
            continue
        if not valida:
            so_inicio[palavra] += 1
            continue
        k = (_testamento(livro), palavra)
        maiusc[k] += 1
        primeira.setdefault(k, ref)
        livros[k][livro] += 1
        anterior = re.findall(r"[A-Za-zæœ]+", texto[max(0, pos - 15):pos])
        if anterior and anterior[-1].lower() in PREP_LUGAR:
            ctx[k]["locus"] += 1
        if PARENTESCO.search(texto[max(0, pos - 40):pos + len(palavra) + 40]):
            ctx[k]["persona"] += 1
        if GENTILICO.search(palavra):
            ctx[k]["gens"] += 1

    maiusc_total = Counter()
    for (_, f), n in maiusc.items():
        maiusc_total[f] += n
    excluidas = {}
    for (tt, f), n in maiusc.items():
        if minusc[f.lower()] and f not in excluidas:
            excluidas[f] = (maiusc_total[f], minusc[f.lower()], primeira[(tt, f)], ex_minusc[f.lower()])
    so_no_inicio = {f: n for f, n in so_inicio.items()
                    if f not in maiusc_total and not minusc[f.lower()] and n >= 1}

    # Molde de lista (decisão 2026-11-10): itens de "Filii X: …" são nomes mesmo logo após ":";
    # entram com origem "lista" (os que já estão pelo critério de ocorrência ganham também "lista").
    da_lista = _nomes_de_listas()
    for (tt, f), (n, ref, livro) in da_lista.items():
        if (tt, f) not in maiusc:
            maiusc[(tt, f)] = 0
            primeira[(tt, f)] = ref
            livros[(tt, f)][livro] += n
            ctx[(tt, f)]["persona"] += n  # o molde "Filii X:" diz que é pessoa

    nomes = []
    for testamento in ("AT", "NT"):
        candidatas = {f: max(n, 1) for (tt, f), n in maiusc.items() if tt == testamento}
        for g in agrupar(candidatas):
            e = _entrada(testamento, g, candidatas, primeira, ctx, livros, minusc)
            origens = set()
            for f in g:
                origens |= {"texto"} if maiusc[(testamento, f)] > 0 else set()
                origens |= {"lista"} if (testamento, f) in da_lista else set()
            e["origens"] = sorted(origens)
            nomes.append(e)
    nomes.sort(key=lambda n: (_ordem_ref(n["primeira_ocorrencia"]), n["nome"]))
    return nomes, excluidas, so_no_inicio


def _entrada(testamento, g, candidatas, primeira, ctx, livros, minusc):
    if True:
        formas = {f: candidatas[f] for f in g}
        canon = max(formas, key=lambda f: (formas[f], -len(f)))  # mais frequente no escopo (Testamento)
        refs = [primeira[(testamento, f)] for f in g]
        c = Counter()
        for f in g:
            c.update(ctx[(testamento, f)])
        lv = Counter()
        for f in g:
            lv.update(livros[(testamento, f)])
        tipos = _tipos_relevantes(c)
        homografos = {f: minusc[f.lower()] for f in g if minusc[f.lower()]}
        return {
            "nome": canon,
            "testamento": testamento,
            "formas": dict(sorted(formas.items(), key=lambda kv: -kv[1])),
            "frequencia": sum(formas.values()),
            "primeira_ocorrencia": min(refs, key=lambda r: _ordem_ref(r)),
            "livros": dict(lv.most_common(5)),
            "contexto": dict(c),
            "tipos_possiveis": [t for t, _ in c.most_common() if t in ("persona", "locus", "gens") and c[t] >= 1]
                               or ["indeterminado"],
            "minusculas": homografos,
            "ambiguidades": _ambiguidades(g, formas, tipos),
        }


_ORDEM_LIVROS = {}


def _ordem_ref(ref):
    if not _ORDEM_LIVROS:
        dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
        for v in dados:
            _ORDEM_LIVROS.setdefault(v["livro"], len(_ORDEM_LIVROS))
    livro, resto = ref.rsplit(" ", 1)
    cap, ver = resto.split(":")
    return (_ORDEM_LIVROS.get(livro, 999), int(cap), int(ver))


def _tipos_relevantes(c):
    """Contextos que contam: >= 2 ocorrências e >= 20% do contexto majoritário."""
    maior = max(c.values(), default=0)
    return [t for t in ("persona", "locus", "gens") if c[t] >= 2 and c[t] >= 0.2 * maior]


def _ambiguidades(grupo, formas, tipos):
    amb = []
    if len(tipos) > 1:
        amb.append("tipo: contextos de " + " e ".join(tipos))
    if len(grupo) >= 6:
        amb.append(f"agrupamento: {len(grupo)} formas — conferir se não há fusão de nomes diferentes")
    return amb


def escrever(nomes, excluidas, so_no_inicio):
    SAIDA_JSON.parent.mkdir(exist_ok=True)
    SAIDA_JSON.write_text(json.dumps({
        "descricao": "Léxico automático de nomes próprios (tools/gerar_lexico.py). Não usado pelos detectores ainda.",
        "fonte": "ingestao/versiculos_biblia.json (Vulgata Clementina, Tweedale; texto corrigido)",
        "criterio": "maiúscula fora do início de frase/fala; exclui formas que também aparecem em minúscula; "
                    "agrupa formas declinadas por radical >= 3 letras + terminações latinas",
        "total_nomes": len(nomes),
        "nomes": nomes,
        "homografos": {f: {"maiuscula": a, "minuscula": b, "primeira_maiuscula": p1, "exemplo_minuscula": ex}
                                    for f, (a, b, p1, ex) in sorted(excluidas.items())},
        "so_em_inicio_de_frase": dict(sorted(so_no_inicio.items())),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    import pessoas
    gen = [n for n in nomes if "Genesis" in n["livros"] or n["primeira_ocorrencia"].startswith("Genesis")]
    L = ["# Léxico automático de nomes próprios — casos para revisão", "",
         "Gerado por `tools/gerar_lexico.py` a partir de `ingestao/versiculos_biblia.json` (Bíblia inteira, texto "
         "corrigido). Arquivo completo: `lexico/nomes.json`. **Só relatório: nenhum detector usa o léxico ainda.**", "",
         "Critério (por ocorrência): maiúscula no meio da frase = nome; minúscula = palavra comum; maiúscula em "
         "início de frase/fala = ignorada. Entra quem tem ao menos uma maiúscula no meio da frase. Formas declinadas "
         "agrupadas por paradigma; forma canônica = a mais frequente; tipos possíveis (persona/locus/gens) sem fixar "
         "um — o tipo da ocorrência é decidido no detector.", "",
         f"- Nomes (grupos): **{len(nomes)}** na Bíblia; **{len(gen)}** aparecem em Gênesis.",
         f"- Homógrafos (forma com ocorrências maiúsculas no meio da frase E minúsculas): {len(excluidas)} — "
         "TODOS no léxico agora (antes eram excluídos).",
         f"- Formas maiúsculas que só aparecem em início de frase (não entram no léxico): {len(so_no_inicio)}.", ""]

    L += ["## 1. Homógrafos (nome e palavra comum) — agora no léxico", "",
          "Só as ocorrências maiúsculas no meio da frase contam como nome; as minúsculas são palavra comum. "
          "Ordenados pela proporção maiúscula/minúscula.", "",
          "Em geral é homógrafo real (abram = 'serva', levi = 'leve', cades = 'cairás', maria = 'mares'); às vezes "
          "artefato do PDF (hífen de quebra: 'reg- nabat').", "",
          "| Forma | Maiúscula (fora do início) | 1ª em maiúscula | Minúscula | Exemplo em minúscula |",
          "|---|---|---|---|---|"]
    ranking = sorted(excluidas.items(), key=lambda kv: (-(kv[1][0] / (kv[1][1] + 1)), -kv[1][0]))
    for f, (a, b, p1, ex) in [kv for kv in ranking if kv[1][0] >= 2][:50]:
        L.append(f"| {f} | {a} | {p1} | {b} | {ex.replace('|', '/')[:110]} |")
    L += ["", "## 2. Gênesis: nomes com tipo ambíguo (contextos de pessoa e de lugar/povo)", "",
          "Contextos: *persona* = perto de filius/genuit/pater/frater/uxor; *locus* = logo após preposição de lugar; "
          "*gens* = terminação gentílica. O léxico guarda os tipos possíveis (tipos_possiveis); o tipo de cada "
          "ocorrência é decidido no detector pelo contexto.", "",
          "| Nome | Formas | Freq. | 1ª ocorrência | Contextos |", "|---|---|---|---|---|"]
    for n in sorted(gen, key=lambda n: -n["frequencia"]):
        if any(a.startswith("tipo") for a in n["ambiguidades"]):
            formas = ", ".join(f"{f} ({q})" for f, q in list(n["formas"].items())[:5])
            L.append(f"| {n['nome']} | {formas} | {n['frequencia']} | {n['primeira_ocorrencia']} | "
                     f"{', '.join(f'{k} {v}' for k, v in n['contexto'].items())} |")
    L += ["", "## 3. Agrupamentos grandes a conferir (6+ formas; fusão em cadeia é mais provável)", "",
          "| Nome | Formas agrupadas | Alerta |", "|---|---|---|"]
    for n in sorted(nomes, key=lambda n: -len(n["formas"])):
        alertas = [a for a in n["ambiguidades"] if a.startswith("agrupamento")]
        if alertas:
            L.append(f"| {n['nome']} | {', '.join(f'{f} ({q})' for f, q in n['formas'].items())} | "
                     f"{'; '.join(alertas)} |")
    L += ["", "## 4. Gênesis: homônimos já registrados (tools/pessoas.py) no léxico", "",
          "| Nome | Ids registrados | Formas no léxico | Freq. na Bíblia |", "|---|---|---|---|"]
    por_nome = {f: n for n in nomes for f in n["formas"]}
    for nome, entradas in pessoas.HOMONIMOS.items():
        n = por_nome.get(nome)
        L.append(f"| {nome} | {', '.join(e['id'] for e in entradas)} | "
                 f"{', '.join(n['formas']) if n else '— (fora do léxico)'} | {n['frequencia'] if n else 0} |")
    L += ["", "## 5. Gênesis: formas maiúsculas que só aparecem em início de frase (fora do léxico)", "",
          "Não dá para saber pela maiúscula se são nomes; conferir as de Gênesis (formas verbais óbvias, como "
          "-que/-it/-unt, filtradas).", ""]
    gen_inicio = []
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
    texto_gen = " ".join(v["texto"] for v in dados if v["livro"] == "Genesis")
    verbal = re.compile(r"(?:que|it|unt|ant|ent|bat|tur|ns|isti|amus|imus|ate|ite|ete)$")
    for f, q in sorted(so_no_inicio.items(), key=lambda kv: -kv[1]):
        if verbal.search(f):
            continue  # forma verbal em início de frase (Responderuntque, Transivit…), não é nome
        if re.search(rf"\b{re.escape(f)}\b", texto_gen):
            gen_inicio.append(f"{f} ({q})")
    L.append(", ".join(gen_inicio[:120]) + (" …" if len(gen_inicio) > 120 else ""))
    L += ["", "## 6. Gênesis: lista completa (ordem de primeira ocorrência)", "",
          "| Nome | Formas | Freq. Bíblia | 1ª ocorrência | Alertas |", "|---|---|---|---|---|"]
    for n in gen:
        L.append(f"| {n['nome']} | {', '.join(f'{f} ({q})' for f, q in n['formas'].items())} | {n['frequencia']} | "
                 f"{n['primeira_ocorrencia']} | {'; '.join(n['ambiguidades']) or '—'} |")
    SAIDA_MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    return len(nomes), len(gen)


def main():
    nomes, excluidas, so_inicio = gerar()
    total, gen = escrever(nomes, excluidas, so_inicio)
    print(f"{total} nomes ({gen} em Gênesis); {len(excluidas)} homógrafos (todos no léxico); "
          f"{len(so_inicio)} só em início de frase -> {SAIDA_JSON.relative_to(ROOT)}, {SAIDA_MD.name}")


if __name__ == "__main__":
    main()
