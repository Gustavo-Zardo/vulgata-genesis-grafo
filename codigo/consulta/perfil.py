"""Intenção «perfil» («o que Isaac fez?», «o que você sabe sobre Isaac?», «quem foi Isaac?»), respondida INTEIRA POR
CÓDIGO, sem LLM (decisões do usuário sobre PROPOSTA_USO_REAL.md, item 3 e D4, 2026-11-19).

Detecção por formas explícitas, com exatamente UMA pessoa mencionada (homônimos: uma parte por pessoa). Seções, nesta
ordem, as vazias omitidas: nome e renomeações; pais e irmãos; cônjuges e servidão; filhos; nomeações; lugares, realeza e
papel; idade, duração da vida, morte e sepultura; falas de personagens (não é narração); o que o grafo não cobre, com os
trechos da busca onde a pessoa aparece.

Cada seção reaproveita as MESMAS regras das conclusões pré-calculadas (conclusoes.calcular: âncoras, renomeações
Sarai/Sara, narração separada de fala, versículo da nomeação), chamadas com uma pergunta-modelo por seção; só as
conclusões positivas entram (o perfil mostra o que o grafo tem). Linhas em fala de personagem vão para a seção de falas.
"""

import re

from consulta.conclusoes import Conclusao, _cits, _txt_cits, calcular, nome
from consulta.nomes import Mencao

_SAUDACAO = r"^\W*(?:(?:bom\s+dia|boa\s+tarde|boa\s+noite|ol[áa]|oi)\W+)?"
_FIM = r"\W*$"
# {N} = a forma do nome como reconhecida na pergunta
FORMAS_PERFIL = (
    r"(?:quem|o\s+que)\s+(?:foi|[ée]|era)\s+{N}",
    r"o\s+que\s+{N}\s+fez\b.*",
    r"(?:e\s+)?o\s+que\s+(?:voc[êe]\s+|vc\s+)?(?:sabe|me\s+diz|diz|tem)\s+(?:sobre|de|a\s+respeito\s+de)\s+{N}",
    r"(?:me\s+)?(?:fale|fala|conte|conta)(?:-me)?\s+(?:(?:tudo|mais)\s+)?(?:sobre|de|a\s+respeito\s+de)\s+(?:o\s+|a\s+)?{N}",
    r"(?:(?:qual\s+[ée]\s+)?a\s+)?hist[óo]ria\s+de\s+{N}",
    r"resum(?:a|o|ir)\s+(?:a\s+hist[óo]ria\s+de\s+|a\s+vida\s+de\s+)?{N}",
    r"(?:tudo\s+)?sobre\s+{N}",
    r"(?:a\s+)?vida\s+de\s+{N}",
)

SECOES = ("Nome", "Pais e irmãos", "Cônjuges e servidão", "Filhos", "Povos descendentes", "Nomeações",
          "Lugares, realeza e papel",
          "Idade, vida, morte e sepultura", "Em falas de personagens (não é narração)")
# pergunta-modelo de cada seção ({F} = forma do nome); as respostas positivas de conclusoes.calcular entram
MODELOS = (
    ("Nome", "Qual o novo nome de {F}?"),
    ("Pais e irmãos", "Quem são o pai e a mãe de {F}?"),
    ("Cônjuges e servidão", "Quem era a mulher de {F}?"),
    ("Cônjuges e servidão", "De quem {F} era serva?"),
    ("Filhos", "Quem são os filhos de {F}?"),
    ("Povos descendentes", "Que povos descendem de {F}?"),   # PATER_GENTIS (2026-11-20)
    ("Nomeações", "Quem deu o nome a {F}?"),
    ("Lugares, realeza e papel", "Onde {F} morou, habitou, foi para ou saiu de?"),
    ("Lugares, realeza e papel", "{F} foi rei?"),
    ("Idade, vida, morte e sepultura", "Com que idade {F} gerou?"),
    ("Idade, vida, morte e sepultura", "Quantos anos {F} viveu?"),
    ("Idade, vida, morte e sepultura", "Onde {F} morreu e foi sepultado?"),
)
NAO_COBRE = ("O grafo registra família, nomes, lugares, morte e sepultura; não registra as ações narradas (bênçãos, "
             "alianças, viagens, sonhos, conflitos…). Para elas, os trechos onde {nome} aparece (busca):")
_FALA = re.compile(r"^(?:Segundo a fala|Numa fala)|mencionada numa fala")


def pessoa_do_perfil(pergunta, mencoes, tipos):
    """A menção (Mencao) da pessoa quando a pergunta é de perfil; None se não for. Exige UMA menção de pessoa (além de
    Deus, que não conta) e a pergunta inteira numa das FORMAS_PERFIL."""
    pessoas = [m for m in mencoes if m.ids and m.ids != ["Deus"]]
    if len(pessoas) != 1 or len(mencoes) != 1:
        return None
    m = pessoas[0]
    if not any(tipos.get(i) == "persona" for i in m.ids):
        return None
    n = re.escape(m.forma)
    for forma in FORMAS_PERFIL:
        if re.match(_SAUDACAO + forma.replace("{N}", n) + _FIM, pergunta, re.I):
            return m
    return None


def _primeira_aparicao(ident):
    m = re.search(r"@Gen(\d+):(\d+)", ident)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def grupos_de_pessoa(ids, expandir):
    """Uma pessoa por grupo de ids ligados pela RENAMED (Abram/Abraham juntos; homônimos Henoch separados), na ordem
    da primeira aparição no texto (o id «Nome@GenC:V»)."""
    grupos, vistos = [], set()
    for i in sorted(ids, key=lambda x: (_primeira_aparicao(x), x)):
        if i in vistos:
            continue
        g, _ = expandir({i})
        g = sorted(g & set(ids)) or [i]
        vistos |= set(g)
        grupos.append(g)
    return grupos


def ordem_renomeacao(ids, fatos):
    """Ids da mesma pessoa na ordem da renomeação (Abram antes de Abraham; Jacob antes de Israel)."""
    ordem = list(ids)
    for f in fatos:
        if f.relacao == "RENAMED" and f.origem in ordem and f.destino in ordem \
                and ordem.index(f.origem) > ordem.index(f.destino):
            ordem.remove(f.origem)
            ordem.insert(ordem.index(f.destino), f.origem)
    return ordem


def _irmaos(ids, fatos, N):
    from consulta.conclusoes import irmandades
    return irmandades(ids, fatos, N)


# «frater» em sentido amplo (decisão do usuário, 2026-11-26, dúvida 7 de REVISAO_GN14.md): frase literal no perfil de
# Ló, sem FRATER_DE no grafo. (id da pessoa, outra pessoa, citações literais conferidas por teste)
FRATER_AMPLO_PERFIL = {
    "Lot": ("Abram", [("Genesis 14:14", "Lot fratrem suum"), ("Genesis 14:16", "Lot fratrem suum cum substantia illius"),
                      ("Genesis 14:12", "filium fratris Abram")]),
}


def _frater_amplo(ids, N):
    out = []
    for i in sorted(ids):
        if i in FRATER_AMPLO_PERFIL:
            outro, pares = FRATER_AMPLO_PERFIL[i]
            out.append(Conclusao(f"O texto chama {N(i)} de “irmão” de {N(outro)} em 14:14 e 14:16, e de filho do irmão "
                                 f"em 14:12 {_txt_cits(pares)}.", citacoes=pares))
    return out


def _irmaos_da_lista(ids, fatos, N):
    """(2026-11-24, teste real da Pipe 0.1.47ba3c) Irmãos pela MESMA lista de filhos do MESMO pai, no mesmo versículo
    (11:26 «Thare … genuit Abram, et Nachor, et Aran»): o texto não usa «frater» ali, então é DEDUÇÃO de duas filiações
    registradas, marcada como tal. Quem já tem FRATER_DE/SOROR_DE explícito com a pessoa (Nachor, 22:23) fica de fora;
    genitor que é mãe não conta (pedido: «mesmo pai»)."""
    from consulta.conclusoes import _genuit_feminino, feminino, grupos_renomeacao
    from consulta.equivalencias import vinculo_parental
    renomes = grupos_renomeacao(fatos)

    def pessoa(i):
        return frozenset(set(renomes.get(i, (i,))) | {i})

    eu = frozenset().union(*(pessoa(i) for i in ids)) if ids else frozenset()
    maes = {vinculo_parental(f).genitor for f in fatos if f.relacao == "PEPERIT" or _genuit_feminino(f)
            or (f.relacao == "FILIUS_DE" and f.atributos.get("genitor") == "mãe")}
    explicitos = {i for f in fatos if f.relacao in ("FRATER_DE", "SOROR_DE")
                  for i in (f.origem, f.destino) if (f.origem in eu or f.destino in eu)} - eu
    explicitos = frozenset().union(*(pessoa(i) for i in explicitos)) if explicitos else frozenset()
    paternos = []   # (genitor, filho, ref, evidência) das ocorrências de fato
    for f in fatos:
        v = vinculo_parental(f)
        if not v or not f.fato or f.relacao == "PEPERIT" or _genuit_feminino(f) or v.genitor in maes \
                or feminino(v.genitor, fatos) or (f.relacao == "FILIUS_DE" and f.atributos.get("genitor") == "mãe"):
            continue
        for r, e in (f.ocorrencias_fato() or []):
            paternos.append((pessoa(v.genitor), v.genitor, v.filho, r, e))
    out, vistos = [], set()
    for gp, g, filho, r, _ in paternos:
        if filho not in eu:
            continue
        irmaos = {}
        for gp2, _, f2, r2, e2 in sorted(paternos, key=lambda t: len(t[4])):   # a evidência da lista vai até o nome
            if gp2 == gp and r2 == r and f2 not in eu and pessoa(f2) not in vistos and f2 not in explicitos:
                irmaos.setdefault(pessoa(f2), (f2, e2))
        novos = [(k, v) for k, v in irmaos.items() if k not in vistos]
        if not novos:
            continue
        vistos.update(k for k, _ in novos)
        ev = max((e for gp2, _, _, r2, e in paternos if gp2 == gp and r2 == r), key=len)
        nomes = [N(f2) for _, (f2, _) in novos]
        lista = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
        rel = "irmã" if len(nomes) == 1 and feminino(novos[0][1][0], fatos) else ("irmão" if len(nomes) == 1 else "irmãos")
        pares = [(r, ev)]
        out.append(Conclusao(f"{lista}, {'filhos' if len(nomes) > 1 else 'filho'} de {N(g)} na mesma lista "
                             f"{_txt_cits(pares)}: {rel} de {N(filho)} por dedução (o texto não diz “irmão” aqui).",
                             citacoes=pares))
    return out


def _deu_nome(ids, fatos, N):
    from consulta.conclusoes import _pares_nomeacao, _principal
    out = []
    for f in fatos:
        if f.relacao in ("NOMINAVIT", "NAMED") and f.origem in ids and f.fato:
            pares = _pares_nomeacao(f) if f.relacao == "NOMINAVIT" else _principal(f, _cits(f))
            out.append(Conclusao(f"{N(f.origem)} deu o nome a {N(f.destino)} {_txt_cits(pares)}.", citacoes=pares,
                                 relacoes=[f.chave]))
    return out


# sentido em português dos gentílicos (só consulta; Gn 14:13, 2026-11-26)
GENTILICOS_PT = {"Hebræo": "hebreu", "Amorrhæi": "amorreu"}


def _papel(ids, entidades, N):
    out = []
    for e in entidades:
        if e.id in ids:
            for a in e.atributos:
                if a.nome == "papel" and a.fato:
                    pares = list(zip(a.referencias, a.evidencias))[:1]
                    out.append(Conclusao(f"{N(e.id)} é descrito como “{a.valor}” (papel no texto) {_txt_cits(pares)}.",
                                         citacoes=pares))
                if a.nome == "gentilico" and a.fato:   # Gn 14:13 Abram «Hebræo», Mambre «Amorrhæi» (2026-11-26)
                    pares = list(zip(a.referencias, a.evidencias))[:1]
                    pt = GENTILICOS_PT.get(a.valor)
                    out.append(Conclusao(f"{N(e.id)} é chamado “{a.valor}”{f' ({pt})' if pt else ''} no texto "
                                         f"(gentílico) {_txt_cits(pares)}.", citacoes=pares))
    return out


# artigo das glosas usadas nas falas (só consulta): «Deus criou o céu e a terra» (14:19)
ARTIGO_GLOSA = {"Cælum": "o", "Terra": "a"}


def _falas_proprias(ids, falas, N, glosas=None, versiculos=None, fatos=()):
    """(teste real do v19, 2026-11-26) Falas DA PRÓPRIA pessoa registradas no grafo (atributo `falante`), em que ela não
    é ponta — 14:19 Melquisedeque «Benedictus Abram Deo excelso, qui creavit cælum et terram». Uma linha por versículo,
    com a oração literal do versículo que contém a evidência (versiculos: ref -> texto) e o que a fala afirma."""
    from consulta.conclusoes import oracao_do_trecho
    from consulta.verificacao import _fato_e_fala
    por_ref = {}
    for f in falas:
        if f.origem in ids or f.destino in ids:   # a pessoa é ponta: a relação já está no perfil
            continue
        for r, e in _fato_e_fala(f)[1]:   # só as ocorrências EM FALA (14:19; a narração de 1:1 não entra aqui)
            por_ref.setdefault(r, []).append((f, e))
    out = []
    for r in sorted(por_ref, key=lambda r: tuple(int(n) for n in re.findall(r"\d+", r)[:2])):
        itens = por_ref[r]
        texto_v = (versiculos or {}).get(r, "")
        # a oração literal (14:19 «Benedictus Abram Deo excelso, qui creavit cælum et terram»); oração longa demais
        # (48:7, o versículo inteiro) -> a evidência mais longa
        oracoes = [oracao_do_trecho(texto_v, e) or e for _, e in itens] if texto_v else []
        trecho = max(oracoes, key=len) if oracoes and len(max(oracoes, key=len)) <= 120 \
            else max((e for _, e in itens), key=len)
        frases = _frases_da_fala([f for f, _ in itens], N, glosas, list(fatos) + list(falas))
        falante = N(itens[0][0].atributos["falante"])
        pares = [(r, trecho)]
        out.append(Conclusao(f"Segundo a fala de {falante} (não é narração): {_juntar_frases(frases)} "
                             f"{_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave for f, _ in itens]))
    return out


def _frases_da_fala(fs, N, glosas, fatos=()):
    """Frases do que a fala afirma, juntando o mesmo predicado: «Deus criou o céu e a terra»; «Abraão, Sara, Isaac,
    Rebeca e Lia foram sepultados na caverna dupla» (49:31)."""
    from consulta.conclusoes import lugar_com
    grupos = {}
    ordem = lambda f: (f.relacao != "SEPULTUS_IN", min((len(e), e) for e in f.evidencias) if f.evidencias else (0, ""))
    for f in sorted(fs, key=ordem):   # sepultamentos primeiro (49:31)
        grupos.setdefault((f.relacao, f.origem if f.relacao == "CREATED" else f.destino), []).append(f)
    out = []
    for (rel, _), g in grupos.items():
        if rel == "SEPULTUS_IN" and len(g) > 1:
            nomes = list(dict.fromkeys(N(f.origem) for f in g))
            lugar = lugar_com("em", g[0].destino, None, nome_glosa(g[0].destino, N, glosas))
            out.append(f"{', '.join(nomes[:-1])} e {nomes[-1]} foram sepultados {lugar}")
        else:
            out += [_frase_fala(f, N, glosas, fatos) for f in g]
    return list(dict.fromkeys(out))


def _frase_fala(f, N, glosas, fatos=()):
    from consulta.contexto import texto_do_fato
    if f.relacao == "CREATED":
        art = ARTIGO_GLOSA.get(f.destino)
        return f"{N(f.origem)} criou {(art + ' ') if art else ''}{nome_glosa(f.destino, N, glosas)}"
    if f.relacao == "SEPULTUS_IN":
        from consulta.conclusoes import feminino, lugar_com
        sep = "sepultada" if feminino(f.origem, list(fatos)) else "sepultado"
        return f"{N(f.origem)} foi {sep} {lugar_com('em', f.destino, None, nome_glosa(f.destino, N, glosas))}"
    return texto_do_fato(f, {i: N(i) for i in (f.origem, f.destino)}, glosas)


def nome_glosa(i, N, glosas):
    g = (glosas or {}).get(i)
    return (g.get("glosa") if isinstance(g, dict) else g) or N(i)


def _juntar_frases(frases):
    """«Deus criou o céu» + «Deus criou a terra» -> «Deus criou o céu e a terra» (mesmo início)."""
    if len(frases) > 1:
        partes = [f.split(" criou ", 1) for f in frases]
        if all(len(p) == 2 for p in partes) and len({p[0] for p in partes}) == 1:
            objs = [p[1] for p in partes]
            return f"{partes[0][0]} criou " + (", ".join(objs[:-1]) + " e " + objs[-1])
    return "; ".join(frases)


def secoes_do_perfil(mencao, ids, fatos, entidades, nomes_pt=None, nomes_pt_lexico=None, buscar_verso=None,
                     glosas=None, fatos_dos_pais=(), falas=(), versiculos=None):
    """{seção: [Conclusao]} de UMA pessoa (ids = a pessoa e as suas renomeações)."""
    pt = nomes_pt or {}

    def N(i):
        return nome(i, pt)

    m = Mencao(mencao.forma, list(ids), mencao.origem, mencao.revisado, [])
    sec = {s: [] for s in SECOES}
    vistas, rels_vistas = set(), set()

    def por(secao, c):
        if c.negativa or c.tipo in ("inferencia", "aviso", "distincao") or c.frase in vistas:
            return
        # o mesmo fato já mostrado (todas as relações da conclusão já apareceram): «Abrão é filho de Tera» depois de
        # «O pai de Abrão é Tera»; a nomeação já dita na linha do filho
        # (só pais e nomeações, que só reformulam; a idade ao gerar acrescenta informação à mesma GENUIT)
        if secao in ("Pais e irmãos", "Nomeações") and c.relacoes and set(map(tuple, c.relacoes)) <= rels_vistas:
            return
        # (2026-11-24) a renomeação já dita em «Nome» não se repete em «Nomeações» (17:5: RENAMED Abram -> Abraham e
        # NAMED/HAS_NAME do mesmo versículo); uma nomeação de outro versículo continua
        if secao == "Nomeações" and {r for r, _ in c.citacoes} & {r for n in sec["Nome"] for r, _ in n.citacoes}:
            return
        vistas.add(c.frase)
        rels_vistas.update(map(tuple, c.relacoes))
        sec["Em falas de personagens (não é narração)" if _FALA.search(c.frase) else secao].append(c)

    for secao, modelo in MODELOS:
        q = modelo.format(F=mencao.forma)
        for c in calcular(q, [m], fatos, entidades, set(ids), nomes_pt, nomes_pt_lexico, buscar_verso, glosas):
            por(secao, c)
        if secao == "Pais e irmãos" and modelo.startswith("Quem são o pai"):
            for c in _irmaos(set(ids), fatos, N):
                por(secao, c)
            for c in _irmaos_da_lista(set(ids), fatos + [f for f in fatos_dos_pais if f not in fatos], N):
                por(secao, c)
            for c in _frater_amplo(set(ids), N):
                por(secao, c)
        if secao == "Nomeações":
            for c in _deu_nome(set(ids), fatos, N):
                por(secao, c)
        if modelo.startswith("{F} foi rei"):
            for c in _papel(set(ids), entidades, N):
                por(secao, c)
    for c in _falas_proprias(set(ids), falas, N, glosas, versiculos, fatos):   # «Em falas de personagens» (_FALA)
        por("Em falas de personagens (não é narração)", c)
    return sec


def texto_do_perfil(partes, versos_trechos):
    """partes: [(título, nome curto, {seção: [Conclusao]})]; versos_trechos: [(ref, texto)] da busca."""
    from consulta.conclusoes import ref_curta
    linhas = []
    if len(partes) > 1:
        linhas += [f"O texto tem {len(partes)} pessoas com este nome; uma parte para cada uma, na ordem em que aparecem.",
                   ""]
    for titulo, _, sec in partes:
        linhas += [f"**{titulo}** — o que o grafo registra (por código, com o texto latino):", ""]
        vazio = True
        for s in SECOES:
            if sec.get(s):
                vazio = False
                linhas += [f"**{s}**", ""] + [f"- {c.frase}" for c in sec[s]] + [""]
        if vazio:
            linhas += ["O grafo não tem relações nem atributos desta pessoa.", ""]
    nome_ = " / ".join(n for _, n, _ in partes)
    linhas += ["**O que o grafo não cobre**", "", NAO_COBRE.format(nome=nome_), ""]
    if versos_trechos:
        linhas += [f"- {ref_curta(r)}: «{t}»" for r, t in versos_trechos]
    else:
        linhas += ["- (a busca não encontrou trechos)"]
    return "\n".join(linhas).rstrip() + "\n"
