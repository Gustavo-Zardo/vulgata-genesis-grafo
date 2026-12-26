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
# (2026-12-04, teste real: «josé» caía na reserva) a pergunta só com o nome = perfil, SÓ DE PESSOA (fora de
# FORMAS_PERFIL de propósito: FORMAS_COISA deriva dela, e «homem», «terra», «luz»… sozinhas continuam como antes de
# 660656a — uma palavra genérica sozinha não vira perfil de coisa, que juntaria pessoas diferentes: 4:1 × 24:29)
FORMA_SO_NOME = r"(?:e\s+(?:o|a)\s+)?{N}"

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
    for forma in FORMAS_PERFIL + (FORMA_SO_NOME,):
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


# (decisão do usuário, 2026-12-19, C1) irmão com «frater/fratres/soror» no texto ligando as duas pontas PELO NOME: esse
# versículo é a citação principal da linha de irmão do perfil, sem FRATER_DE no grafo, com a nota fixa do «frater»
# (sentido amplo, parente); a filiação que dava a dedução vai ao rodapé. Só o padrão de 34:25 («X et Y fratres Z»,
# narração). Tabela explícita, conferida no versículo por teste. grupo = os chamados «fratres»; de = de quem são.
IRMAOS_PELO_TEXTO = [
    {"ref": "Genesis 34:25", "trecho": "Simeon et Levi fratres Dinæ", "grupo": ("Simeon", "Levi"), "de": ("Dina",)},
]


def _irmao_pelo_texto(eu, x):
    """A entrada de IRMAOS_PELO_TEXTO que liga a pessoa do perfil (conjunto de ids) ao irmão x, ou None."""
    for t in IRMAOS_PELO_TEXTO:
        if (eu & set(t["grupo"]) and x in t["de"]) or (eu & set(t["de"]) and x in t["grupo"]):
            return t
    return None


def _linha_irmao_pelo_texto(t, membros, gen, g, r, ev, classe, maes_g, N, ancoras_nome=None):
    """«Dina, filha de Jacob, da mesma mãe (Lia): o texto chama Simeão e Levi de “fratres” de Dina (Gn 34:25: «…»). Em
    Gênesis, “frater” também se usa para parentes próximos: …» — a filiação (34:7) só no rodapé."""
    from consulta.conclusoes import por_versiculo
    from consulta.verificacao import NOTA_FRATER
    nomes = [N(x) for x in membros]
    um = len(nomes) == 1
    lista = nomes[0] if um else ", ".join(nomes[:-1]) + " e " + nomes[-1]
    fem = gen == "f" or (isinstance(gen, tuple) and gen[1] == "f")
    filhos = ("filha" if fem else "filho") if um else ("filhas" if fem else "filhos")
    if classe == 0:
        mae = ", da mesma mãe (" + " e ".join(sorted(N(m) for m in maes_g)) + ")"
    elif classe == 2:
        mae = ", com outra mãe no grafo (" + " e ".join(sorted(N(m) for m in maes_g)) + ")"
    else:
        mae = ""
    grupo = " e ".join(N(x) for x in t["grupo"])
    de = " e ".join(N(x) for x in t["de"])
    principal = [(t["ref"], t["trecho"])]
    quem = ("o texto o chama" if um else "o texto os chama") if list(membros) == list(t["grupo"]) \
        else f"o texto chama {grupo}"
    filiacao = [p for p in por_versiculo([(r, ev)]) if p not in principal]
    c = Conclusao(f"{lista}, {filhos} de {N(g)}{mae}: {quem} de “fratres” de {de} "
                  f"{_txt_cits(principal)}. {NOTA_FRATER}",
                  citacoes=principal + filiacao)
    # a filiação que dá «filha/filho de» (34:7; com a âncora de nome dela, 34:1) vai ao rodapé como âncora da linha
    c.ancoras = [rr for rr, _ in filiacao] + [a for a in (ancoras_nome or []) if a not in {rr for rr, _ in filiacao}]
    return c


def _irmaos_da_lista(ids, fatos, N, versiculos_fn=None):
    """Irmãos por DEDUÇÃO: os outros filhos do MESMO pai registrados no grafo (2026-11-24, teste real da Pipe
    0.1.47ba3c; ampliado em 2026-11-26 a pedido do usuário: «Quem foi Usal?» só via Aduram e Decla, da mesma lista de
    10:27, e não os 12 filhos de Jectã de 10:26-29). Pelo id (homônimos não se misturam), em qualquer versículo,
    agrupados pelo versículo da filiação de cada irmão, cada grupo com a sua citação; «na mesma lista» só no versículo da
    própria pessoa. O texto não usa «frater» ali: dedução de duas filiações, marcada. Quem já tem FRATER_DE/SOROR_DE
    explícito com a pessoa fica de fora; genitor que é mãe não conta («mesmo pai»). Mães registradas e diferentes:
    «por parte de pai», com a outra mãe, sem afirmar mãe comum."""
    from consulta.conclusoes import _genuit_feminino, _ordem, feminino, genero_pelo_grafo, grupos_renomeacao
    from consulta.equivalencias import vinculo_parental
    renomes = grupos_renomeacao(fatos)

    def pessoa(i):
        return frozenset(set(renomes.get(i, (i,))) | {i})

    eu = frozenset().union(*(pessoa(i) for i in ids)) if ids else frozenset()
    de_mae = [f for f in fatos if f.relacao == "PEPERIT" or _genuit_feminino(f)
              or (f.relacao == "FILIUS_DE" and f.atributos.get("genitor") == "mãe")]
    maes = {vinculo_parental(f).genitor for f in de_mae}
    mae_de = {}
    for f in de_mae:
        v = vinculo_parental(f)
        if v and f.fato:
            mae_de.setdefault(pessoa(v.filho), set()).add(pessoa(v.genitor))
    explicitos = {i for f in fatos if f.relacao in ("FRATER_DE", "SOROR_DE")
                  for i in (f.origem, f.destino) if (f.origem in eu or f.destino in eu)} - eu
    explicitos = frozenset().union(*(pessoa(i) for i in explicitos)) if explicitos else frozenset()
    paternos = []   # (pessoa do genitor, genitor, filho, ref, evidência) das ocorrências de fato
    for f in fatos:
        v = vinculo_parental(f)
        if not v or not f.fato or f.relacao == "PEPERIT" or _genuit_feminino(f) or v.genitor in maes \
                or feminino(v.genitor, fatos) or (f.relacao == "FILIUS_DE" and f.atributos.get("genitor") == "mãe"):
            continue
        for r, e in (f.ocorrencias_fato() or []):
            paternos.append((pessoa(v.genitor), v.genitor, v.filho, r, e))
    minha_mae = set().union(*(mae_de.get(pessoa(i), set()) for i in eu)) if eu else set()
    palavra = palavras_do_texto(fatos)
    out, vistos = [], set()
    for gp, g in dict.fromkeys((gp, g) for gp, g, filho, _, _ in paternos if filho in eu):
        if gp in vistos:
            continue
        vistos.add(gp)
        meus = sorted(((r, filho) for gp2, _, filho, r, _ in paternos if gp2 == gp and filho in eu),
                      key=lambda t: _ordem(t[0]))
        meus_refs, eu_aqui = {r for r, _ in meus}, meus[0][1]   # o id da pessoa na própria filiação (Abrão em 11:26)
        # cada irmão: o versículo mais antigo da filiação a este pai (a evidência da lista vai até o nome)
        irmao_ref = {}
        for gp2, _, f2, r2, e2 in paternos:
            k = pessoa(f2)
            if gp2 != gp or f2 in eu or k & eu or f2 in explicitos:
                continue
            if k not in irmao_ref or _ordem(r2) < _ordem(irmao_ref[k][1]):
                irmao_ref[k] = (f2, r2)
        # (2026-11-26) ordem: da mesma mãe (registrada para os dois e igual) primeiro, com a mãe; depois mãe não registrada;
        # por fim mães diferentes («por parte de pai»)
        grupos = {}   # (classe, versículo, mães) -> [irmão]; classe 0 = mesma mãe, 1 = sem mãe registrada, 2 = diferente
        for k, (f2, r2) in irmao_ref.items():
            outra = mae_de.get(k, set())
            if minha_mae and outra and outra & minha_mae:
                classe, maes_g = 0, frozenset().union(*(outra & minha_mae))
            elif minha_mae and outra:
                classe, maes_g = 2, frozenset().union(*outra)
            else:
                classe, maes_g = 1, frozenset()
            grupos.setdefault((classe, r2, maes_g), []).append(f2)
        for (classe, r, maes_g), membros in sorted(grupos.items(), key=lambda kv: (kv[0][0], _ordem(kv[0][1]),
                                                                                   sorted(kv[0][2]))):
            diferente = maes_g if classe == 2 else frozenset()
            evs = [e for gp2, _, f2, r2, e in paternos if gp2 == gp and r2 == r]
            ev = max(evs, key=len)
            def posicao(f2):   # ordem do texto: a evidência mais curta (prefixo da lista), depois o lugar do nome nela
                curta = min((len(e) for gp2, _, x, r2, e in paternos if gp2 == gp and r2 == r and x == f2), default=0)
                base = f2.split("@")[0]
                return curta, (ev.find(base[:4]) if base[:4] in ev else len(ev))
            membros.sort(key=posicao)
            # (2026-11-29, pedido do usuário) separa pelo gênero que o GRAFO registra (conclusoes.genero_pelo_grafo):
            # só homens ou só mulheres juntos; desconhecido em linha própria, neutra («irmã ou irmão»); nunca pela
            # terminação latina; subgrupos na ordem do texto (o 1º membro de cada um)
            subs = {}
            for x in membros:
                gen = genero_pelo_grafo(x, fatos)
                if gen is None and x in palavra:   # (2026-11-29) a palavra do texto («filii Jectan», 10:29)
                    gen = palavra[x]
                subs.setdefault(gen, []).append(x)
            for gen, sub in sorted(subs.items(), key=lambda kv: membros.index(kv[1][0])):
                # (2026-12-19, C1) irmãos que o texto chama «fratres» pelo nome: linha própria, citando o versículo
                pelo_texto = {}
                for x in sub:
                    if (t := _irmao_pelo_texto(eu, x)):
                        pelo_texto.setdefault(t["ref"], (t, []))[1].append(x)
                resto = [x for x in sub if not _irmao_pelo_texto(eu, x)]
                if resto:
                    out.append(_linha_deducao(resto, gen, g, eu_aqui, r, ev, r in meus_refs, classe, maes_g, fatos,
                                              N, versiculos_fn))
                for t, xs in pelo_texto.values():
                    anc = [f.atributos["referencia_ancora"] for f in fatos if f.origem in xs and f.destino == g
                           and f.relacao in ("FILIA_DE", "FILIUS_DE") and f.fato and r in f.referencias
                           and f.atributos.get("referencia_ancora")]
                    out.append(_linha_irmao_pelo_texto(t, xs, gen, g, r, ev, classe, maes_g, N, ancoras_nome=anc))
    return _ressalva_neutra(out)


# (2026-11-29) a palavra do texto para o filho: «filii»/«filius» -> filhos; «filiæ»/«filia» -> filhas (o plural genérico
# do latim, traduzido; não é inferência de gênero)
_RX_PALAVRA_FILHO = re.compile(r"\bfili(i|us|æ|ae|a)\b", re.IGNORECASE)


def palavras_do_texto(fatos):
    """filho -> (gênero da palavra, ref, trecho) pelo fecho da lista que o grafo guarda na filiação (evidencia_fecho:
    10:29 «omnes isti, filii Jectan»). A cabeça da lista no versículo da âncora (10:26 «Jectan genuit Elmodad…», do
    detector GENUIT, sem o atributo) recebe o mesmo fecho: filiação do MESMO genitor, ocorrência no versículo da âncora e
    evidência que começa pela âncora sem o relativo («Qui Jectan genuit» -> «Jectan genuit»)."""
    from consulta.equivalencias import vinculo_parental
    out, listas = {}, []
    for f in fatos:
        v = vinculo_parental(f)
        ef, rf = f.atributos.get("evidencia_fecho"), f.atributos.get("referencia_fecho")
        if not v or not f.fato or not ef or not rf or "nota_fecho" in f.atributos:   # 25:4: «filii Ceturæ» = netos
            continue
        m = _RX_PALAVRA_FILHO.search(ef)
        if not m:
            continue
        gen = ("t", "f" if m.group(1).lower() in ("æ", "ae", "a") else "m", rf, ef)
        out[v.filho] = gen
        ra, ea = f.atributos.get("referencia_ancora"), f.atributos.get("evidencia_ancora")
        if ra and ea:
            listas.append((v.genitor, ra, re.sub(r"^(Qui|Quæ|Quae)\s+", "", ea), gen))
    for f in fatos:
        v = vinculo_parental(f)
        if not v or not f.fato or v.filho in out:
            continue
        for g, ra, ea, gen in listas:
            if v.genitor == g and any(r == ra and e.startswith(ea) for r, e in (f.ocorrencias_fato() or [])):
                out[v.filho] = gen
    return out


def _ressalva_neutra(out):
    """(2026-11-29) a ressalva «o texto não informa se é filho ou filha» uma vez: linha neutra sozinha leva a ressalva no
    fim; várias seguidas, uma linha só para o grupo depois delas."""
    res, run = [], []

    def fechar():
        if len(run) == 1:
            c, nomes = run[0]
            c.frase = c.frase[:-1] + (f"; o texto não informa se {'é filho ou filha' if len(nomes) == 1 else 'são filhos ou filhas'}.")
        elif run:
            todos = [n for _, ns in run for n in ns]
            lista = ", ".join(todos[:-1]) + " e " + todos[-1]
            res.append(Conclusao(f"Nas linhas acima, o texto não informa se {lista} são filhos ou filhas."))
        run.clear()
    for c in out:
        neutros = getattr(c, "_neutros", None)
        if neutros:
            res.append(c)
            run.append((c, neutros))
            continue
        fechar()
        res.append(c)
    fechar()
    return res


# (2026-12-04, pedido do usuário) APOIOS: versículos que vão SÓ AO RODAPÉ, cada um ligado a UMA LINHA do corpo do
# perfil. Sem a linha no corpo, o apoio não entra. linha = (relação, origem, destino) da Conclusao (a linha que tem essa
# relação), ou ("DEDUCAO_IRMAO", pessoa do perfil, irmão) para a linha de irmãos por dedução. se_citar: o apoio só entra
# se a linha citar esse versículo no texto (âncora de sujeito implícito de um versículo citado).
APOIOS = [
    {"linha": ("UXOR_DE", "Rebecca", "Isaac"), "ref": "Genesis 24:67",
     "trecho": "Qui introduxit eam in tabernaculum Saræ matris suæ, et accepit eam uxorem",
     "papel": "o casamento narrado; sujeito («Qui» = Isaac, 24:66) e objeto («eam» = Rebeca, 24:64) implícitos, "
              "sem nome: vai ao rodapé (decisão de 2026-11-27)"},
    {"linha": ("ANCILLA_DE", "Zelpha", "Lia"), "ref": "Genesis 29:23",
     "trecho": "Et vespere Liam filiam suam introduxit ad eum",
     "papel": "âncora de nome: 29:24 «dans ancillam filiæ, Zelpham nomine» diz «filiæ» sem o nome; 29:23 nomeia a filha, "
              "Lia"},
    {"linha": ("NOMINAVIT", "Rachel", "Joseph"), "ref": "Genesis 30:23", "se_citar": "Genesis 30:24",
     "trecho": "Quæ concepit, et peperit filium",
     "papel": "âncora de sujeito implícito: 30:24 «Et vocavit nomen ejus Joseph» não tem sujeito; 30:23 «Quæ "
              "concepit, et peperit» liga a nomeação ao parto, e 30:22 «Recordatus quoque Dominus Rachelis» dá o nome"},
    {"linha": ("PEPERIT", "Lia", "Dina"), "ref": "Genesis 30:20", "se_citar": "Genesis 30:21",
     "trecho": "appellavit nomen ejus Zabulon",
     "papel": "antecedente de «Post quem» (30:21 «Post quem peperit filiam, nomine Dinam»): «quem» = Zabulon, nomeado "
              "em 30:20 (pedido do usuário, 2026-12-10)"},
    {"linha": ("DEDUCAO_IRMAO", "Joseph", "Benjamin"), "ref": "Genesis 43:29",
     "trecho": "vidit Benjamin fratrem suum uterinum",
     "papel": "apoio da linha de irmão por dedução (José vê o irmão da mesma mãe); a relação continua por dedução, sem "
              "FRATER_DE"},
]
# (compatibilidade) apoios das linhas de dedução: (pessoa do perfil, irmão) -> [(ref, trecho)]
APOIOS_NO_RODAPE = {(a["linha"][1], a["linha"][2]): [(a["ref"], a["trecho"])]
                    for a in APOIOS if a["linha"][0] == "DEDUCAO_IRMAO"}


def _refs_da_frase(frase):
    """Versículos citados no texto de uma linha (Genesis C:V)."""
    from consulta.verificador import _refs_em
    return [r for g in _refs_em(frase) for r in g]


def _linha_deducao(membros, gen, g, eu_aqui, r, ev, mesma_lista, classe, maes_g, fatos, N, versiculos_fn=None):
    from consulta.conclusoes import genero_pelo_grafo, por_versiculo
    nomes = [N(f2) for f2 in membros]
    um = len(nomes) == 1
    lista = nomes[0] if um else ", ".join(nomes[:-1]) + " e " + nomes[-1]
    # (2026-12-10) referência em intervalo citada versículo a versículo (36:20-21, 41:50-52): o par cru saía como
    # «(Gn 41:50-52: [citação não conferida])», porque o verificador confere versículo a versículo
    pares = por_versiculo([(r, ev)])
    if isinstance(gen, tuple):   # a palavra do texto: cita o trecho dela
        _, gen, rf, ef = gen
        texto = (versiculos_fn({r}) or {}).get(r, "") if versiculos_fn and rf == r else ""
        i, j = texto.find(ev), texto.find(ef)
        if texto and 0 <= i <= j:   # fecho no mesmo versículo: uma citação só, o trecho contínuo do versículo (10:29)
            pares = [(r, texto[i:j + len(ef)])]
        elif (rf, ef) not in pares:
            pares.append((rf, ef))
    lugar = " na mesma lista" if mesma_lista else ""
    nota = "(o texto não diz “irmã” aqui)" if gen == "f" else "(o texto não diz “irmão” aqui)"   # 2026-12-04
    if gen is None:
        papel = "pai" if genero_pelo_grafo(g, fatos) == "m" else "genitor"
        quem = f"{lista}, de quem {N(g)} é {papel}" + ("," if mesma_lista else "")
        rel = "irmã ou irmão" if um else "irmãs ou irmãos"
    else:
        fem = gen == "f"
        rel = ("irmã" if fem else "irmão") if um else ("irmãs" if fem else "irmãos")
        filhos = ("filha" if fem else "filho") if um else ("filhas" if fem else "filhos")
        quem = f"{lista}, {filhos} de {N(g)}"
    fim = "."
    if classe == 2:
        outra = " e ".join(sorted(N(sorted(m)[0]) for m in {frozenset([x]) for x in maes_g}))
        c = Conclusao(f"{quem}{lugar} {_txt_cits(pares)}, com outra mãe no grafo ({outra}): {rel} de {N(eu_aqui)} "
                      f"por parte de pai, por dedução {nota}{fim}", citacoes=pares)
    elif classe == 0:
        mae = " e ".join(sorted(N(m) for m in maes_g))
        c = Conclusao(f"{quem}{lugar} {_txt_cits(pares)}, da mesma mãe ({mae}): {rel} de {N(eu_aqui)} por dedução "
                      f"{nota}{fim}", citacoes=pares)
    else:
        c = Conclusao(f"{quem}{lugar} {_txt_cits(pares)}: {rel} de {N(eu_aqui)} por dedução {nota}{fim}", citacoes=pares)
    for x in membros:   # apoio só no rodapé (citacoes sem texto no corpo)
        c.citacoes = list(c.citacoes) + [a for a in APOIOS_NO_RODAPE.get((eu_aqui, x), []) if a not in c.citacoes]
    # (v20, 2026-12-17) âncora de NOME da filiação citada quando o trecho não traz o nome (34:7 «violata filia Jacob» -> 34:1 «Dina filia Liæ»), só no
    # rodapé: a filiação de Dina saiu da tabela da consulta, que punha 34:1 no rodapé sempre que 34:7 era citado
    refs = {rr for rr, _ in pares}
    anc = [(f.atributos["referencia_ancora"], f.atributos.get("evidencia_ancora", "")) for f in fatos
           if f.origem in membros and f.destino == g and f.relacao in ("FILIA_DE", "FILIUS_DE") and f.fato
           and f.atributos.get("referencia_ancora") and set(f.referencias) & refs and set(f.referencias) <= refs
           and f.atributos["referencia_ancora"] not in refs
           and not any(f.origem.split("@")[0] in e for rr, e in pares if rr in f.referencias)]   # só sem o nome
    if anc:
        c.citacoes = list(c.citacoes) + [a for a in anc if a not in c.citacoes]
        c.ancoras = list(dict.fromkeys(list(getattr(c, "ancoras", None) or []) + [r2 for r2, _ in anc]))
    if gen is None:
        c._neutros = nomes
    return c


# (2026-12-25, pedido do usuário) NAMED com HAS_NAME: «Adão deu à mulher o nome de Eva (Gn 3:20 …)». O nó interno
# (Mulier) nunca aparece como nome exibido: a descrição do nomeado e o nome dado (HAS_NAME do grafo, Gn 3:20; conferido
# por teste) vêm desta tabela explícita — os fatos do perfil de Adão não trazem as relações da mulher
DESCRICAO_DO_NOMEADO = {"Mulier": ("à mulher", "Heva")}


def _deu_nome(ids, fatos, N):
    from consulta.conclusoes import _pares_nomeacao, _principal
    out = []
    for f in fatos:
        if f.relacao in ("NOMINAVIT", "NAMED") and f.origem in ids and f.fato:
            pares = _pares_nomeacao(f) if f.relacao == "NOMINAVIT" else _principal(f, _cits(f))
            if f.relacao == "NAMED" and f.destino in DESCRICAO_DO_NOMEADO:
                descr, nome = DESCRICAO_DO_NOMEADO[f.destino]
                frase = f"{N(f.origem)} deu {descr} o nome de {N(nome)} {_txt_cits(pares)}."
                chaves = [f.chave, (f.destino, "HAS_NAME", nome)]
            else:
                frase, chaves = f"{N(f.origem)} deu o nome a {N(f.destino)} {_txt_cits(pares)}.", [f.chave]
            out.append(Conclusao(frase, citacoes=pares, relacoes=chaves))
    return out


# sentido em português dos gentílicos (só consulta; Gn 14:13, 2026-11-26)
GENTILICOS_PT = {"Hebræo": "hebreu", "Amorrhæi": "amorreu"}


def _papel(ids, entidades, N, formas_de=None, versiculos_fn=None):
    from consulta.conclusoes import nome_na_citacao, txt_ancora

    def com_nome(e, pares):   # (2026-12-04) citação principal com o nome da pessoa, ou âncora marcada
        formas = {e.id.split("@")[0]} | (set(formas_de(e.id)) if formas_de else set())
        pares, anc = nome_na_citacao(pares, formas, versiculos_fn, ident=e.id)
        return pares, txt_ancora(anc, N(e.id).split(", ")[0]), [anc] if anc else []

    out = []
    for e in entidades:
        if e.id in ids:
            for a in e.atributos:
                if a.nome == "papel" and a.fato:
                    pares, sufixo, extra = com_nome(e, list(zip(a.referencias, a.evidencias))[:1])
                    # (2026-12-25, pedido do usuário: volta a descrição da 1.0.1, também quando o nome exibido já traz o
                    # epíteto; revoga, a pedido, o «Putifar: papel no texto» de 2026-11-27) «Putifar é descrito como
                    # “eunuchus Pharaonis” (papel no texto)»; o epíteto do nome exibido não se repete antes do verbo
                    nome_ = N(e.id).split(", ")[0]
                    out.append(Conclusao(f"{nome_} é descrito como “{a.valor}” (papel no texto) {_txt_cits(pares)}"
                                         f"{sufixo}.", citacoes=pares + extra))
                if a.nome == "gentilico" and a.fato:   # Gn 14:13 Abram «Hebræo», Mambre «Amorrhæi» (2026-11-26)
                    pares, sufixo, extra = com_nome(e, list(zip(a.referencias, a.evidencias))[:1])
                    pt = GENTILICOS_PT.get(a.valor)
                    out.append(Conclusao(f"{N(e.id)} é chamado “{a.valor}”{f' ({pt})' if pt else ''} no texto "
                                         f"(gentílico) {_txt_cits(pares)}{sufixo}.", citacoes=pares + extra))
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
    Rebeca e Lia foram sepultados na dupla caverna» (49:31)."""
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
                     glosas=None, fatos_dos_pais=(), falas=(), versiculos=None, formas_de=None,
                     versiculos_fn=None, mortes_como_agente=()):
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
            # (2026-12-04) a nomeação que cita versículo ainda não citado no perfil acrescenta informação (Gad: o parto
            # 30:10 e o «vocavit» de sujeito oculto 30:11 estavam só no rodapé da linha da mãe, que cita 35:26)
            citados = {r for cs in sec.values() for x in cs for r in _refs_da_frase(x.frase)}
            if not (secao == "Nomeações" and c.tipo == "nomeacao" and set(_refs_da_frase(c.frase)) - citados):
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
        for c in calcular(q, [m], fatos, entidades, set(ids), nomes_pt, nomes_pt_lexico, buscar_verso, glosas,
                          formas_de=formas_de, versiculos_fn=versiculos_fn):
            por(secao, c)
        if secao == "Pais e irmãos" and modelo.startswith("Quem são o pai"):
            for c in _irmaos(set(ids), fatos, N):
                por(secao, c)
            for c in _irmaos_da_lista(set(ids), fatos + [f for f in fatos_dos_pais if f not in fatos], N,
                                      versiculos_fn):
                por(secao, c)
            for c in _frater_amplo(set(ids), N):
                por(secao, c)
        if secao == "Nomeações":
            for c in _deu_nome(set(ids), fatos, N):
                por(secao, c)
        if modelo.startswith("{F} foi rei"):
            for c in _papel(set(ids), entidades, N, formas_de, versiculos_fn):
                por(secao, c)
    # (2026-12-19, pedido do usuário) morte em que a pessoa é AGENTE, do atributo `morte` da vítima no grafo (Abel 4:8
    # agentes Cain; Hemor e Siquém 34:26, agentes Simeon e Levi): a mesma frase do perfil da vítima, uma vez por evento
    from consulta.conclusoes import conclusao_morte_por_acao
    for vitima, atributo in mortes_como_agente:
        por("Idade, vida, morte e sepultura", conclusao_morte_por_acao(vitima, atributo, N))
    for c in _falas_proprias(set(ids), falas, N, glosas, versiculos, fatos):   # «Em falas de personagens» (_FALA)
        por("Em falas de personagens (não é narração)", c)
    return sec


# contagem por tipo no cabeçalho do perfil com vários registros (pedido do usuário, 2026-11-27: Salem, Seir e Edom
# misturam lugar e pessoa e diziam «2 pessoas»)
_TIPO_PT = {"persona": ("pessoa", "pessoas", "f"), "locus": ("lugar", "lugares", "m"), "gens": ("povo", "povos", "m")}
_NUM = {1: ("um", "uma"), 2: ("dois", "duas")}


def _contagem(n, tipo):
    sing, plur, gen = _TIPO_PT.get(tipo, ("registro de tipo indeterminado", "registros de tipo indeterminado", "m"))
    num = _NUM[n][gen == "f"] if n in _NUM else str(n)
    return f"{num} {sing if n == 1 else plur}"


def cabecalho_de_varios(tipos):
    """«O texto tem 2 pessoas com este nome…» se todas são pessoas; com tipos misturados, «O texto tem 2 registros com
    este nome: um lugar e uma pessoa; …» (na ordem das partes)."""
    n = len(tipos)
    if all(t == "persona" for t in tipos):
        return f"O texto tem {n} pessoas com este nome; uma parte para cada uma, na ordem em que aparecem."
    ordem = list(dict.fromkeys(tipos))
    partes = [_contagem(tipos.count(t), t) for t in ordem]
    lista = partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " e " + partes[-1]
    return f"O texto tem {n} registros com este nome: {lista}; uma parte para cada um, na ordem em que aparecem."


def texto_do_perfil(partes, versos_trechos, tipos=None, falante_de_nome=None, trechos_ja_citados=False):
    """partes: [(título, nome curto, {seção: [Conclusao]})]; versos_trechos: [(ref, texto)] da busca; tipos: tipo do nó
    de cada parte (persona, locus, gens…), na mesma ordem (None = pessoas). trechos_ja_citados: sem trecho novo, mas há
    versículos com o nome e todos já estão citados acima (2026-12-25, pedido do usuário)."""
    from consulta.conclusoes import ref_curta
    linhas = []
    tipos = list(tipos) if tipos and len(tipos) == len(partes) else ["persona"] * len(partes)
    if len(partes) > 1:
        linhas += [cabecalho_de_varios(tipos), ""]
    for (titulo, _, sec), tipo in zip(partes, tipos):
        linhas += [f"**{titulo}** — o que o grafo registra (por código, com o texto latino):", ""]
        vazio = True
        for s in SECOES:
            if sec.get(s):
                vazio = False
                linhas += [f"**{s}**", ""] + [f"- {c.frase}" for c in sec[s]] + [""]
        if vazio:
            deste = {"locus": "deste lugar", "gens": "deste povo"}.get(tipo, "desta pessoa")   # 2026-11-27 (monte Seir)
            linhas += [f"O grafo não tem relações nem atributos {deste}.", ""]
    nome_ = " / ".join(n for _, n, _ in partes)
    linhas += ["**O que o grafo não cobre**", "", NAO_COBRE.format(nome=nome_), ""]
    if versos_trechos:   # (2026-12-04) cada trecho marcado: narração ou fala, com o falante (consulta/falas_texto.py)
        from consulta import falas_texto
        linhas += [falas_texto.linha(ref_curta(r), falas_texto.partes(r, t, falante_de_nome)) for r, t in versos_trechos]
    elif trechos_ja_citados:   # (2026-12-25) havia trechos, mas todos já citados no corpo: não é «não encontrou»
        linhas += [f"- (os trechos onde {nome_} aparece já estão citados acima)"]
    else:
        linhas += ["- (a busca não encontrou trechos)"]
    return "\n".join(linhas).rstrip() + "\n"
