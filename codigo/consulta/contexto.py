"""Montagem do contexto para o LLM — em PORTUGUÊS NATURAL, por seções (decisão do usuário, 2026-11-11):

  Pergunta / Conclusões (calculadas do grafo) / Pessoas e lugares / Fatos narrados / Fala divina /
  Falas de personagens (não são narração) / O que o texto NÃO diz / Versículos

A sintaxe interna do grafo ("X REL Y — modalidade") NÃO vai ao modelo. Cada fato vira uma frase com a citação latina
literal. Orçamento: corta primeiro trechos, depois versículos, depois fatos de menor prioridade (conclusões nunca).
"""

import re
from dataclasses import dataclass, field

from consulta.conclusoes import cit, lugar_com, nome, nome_com_glosa, por_versiculo, ref_curta

# Relações da criação: citam só as ocorrências que contam como fato (sem as só-LLM; 2026-11-14)
RELACOES_SO_FATO = {"CREATED", "PRODUCES", "COMMANDS_EXISTENCE_OF", "CAUSES_APPEARANCE_OF"}
from consulta.equivalencias import RELACOES_POR_INTENCAO

FRASES = {   # relação -> modelo da frase (origem/destino já legíveis)
    "GENUIT": "{o} gerou {d}", "PEPERIT": "{o} deu à luz {d}", "FILIUS_DE": "{o} é filho de {d}",
    "FILIA_DE": "{o} é filha de {d}", "PATER_DE": "{o} é pai de {d}", "FRATER_DE": "{o} é irmão de {d}",
    "SOROR_DE": "{o} é irmã de {d}", "NOMINAVIT": "{o} deu nome a {d}", "RENAMED": "{o} passa a chamar-se {d}",
    "NAMED": "{o} deu nome a {d}", "HAS_NAME": "{o} recebeu o nome «{d}»", "CREATED": "{o} criou {d}",
    "PRODUCES": "{o} produziu {d}", "COMMANDS_EXISTENCE_OF": "{o} ordenou que existisse {d}",
    "CAUSES_APPEARANCE_OF": "{o} fez aparecer {d}", "HABITAVIT_IN": "{o} habitou em {d}",
    "MIGRAVIT_AD": "{o} foi para {d}", "MIGRAVIT_DE": "{o} saiu de {d}", "MORTUUS_IN": "{o} morreu em {d}",
    "AEDIFICAVIT": "{o} edificou {d}", "SEPULTUS_IN": "{o} foi sepultado(a) em {d}", "UXOR_DE": "{o} é esposa de {d}", "CONCUBINA_DE": "{o} é concubina de {d}", "REX_DE": "{o} é rei de {d}", "PATER_GENTIS": "{o} é antepassado do povo {d} (não é filho)", "ANCILLA_DE": "{o} é serva de {d}",
}
SECOES = ("Conclusões", "Pessoas e lugares", "Fatos narrados", "Fala divina", "Falas de personagens",
          "O que o texto NÃO diz", "Versículos")
TITULOS = {
    "Conclusões": "CONCLUSÕES (calculadas a partir do grafo; a resposta deve se basear nelas):",
    "Pessoas e lugares": "PESSOAS E LUGARES (nomes iguais com indicação diferente são pessoas diferentes):",
    "Fatos narrados": "FATOS NARRADOS (o texto narra):",
    "Fala divina": "FALA DIVINA (Deus declara ou ordena; conta como fato):",
    "Falas de personagens": "FALAS DE PERSONAGENS (NÃO são narração; só podem ser citadas como fala):",
    "O que o texto NÃO diz": "O QUE O TEXTO NÃO DIZ:",
    "Versículos": "VERSÍCULOS (texto latino da Vulgata; cite só daqui):",
}


def rotulo_modalidade(fato, modalidades):
    """Rótulo legível (usado no avaliador e nos testes)."""
    if fato is False:
        return "fala de personagem" if "fala_humana" in modalidades else "não conta como fato"
    if "fala_divina" in modalidades:
        return "fala divina"
    if "ordem" in modalidades:
        return "ordem divina"
    return "narrado"


def secao_do_fato(f):
    if f.fato is False:
        return "Falas de personagens"
    if "fala_divina" in f.modalidades or "ordem" in f.modalidades:
        return "Fala divina"
    return "Fatos narrados"


def _misto(f):
    """Relação que conta como fato mas tem também ocorrências em fala de personagem (v14: Rachel SEPULTUS_IN Ephrata
    35:19 + 48:7 fala de Jacó; Sara/Abraham 49:31): a parte de fala não pode aparecer como narração."""
    return bool(f.fato and f.referencias_fato and set(f.referencias) - set(f.referencias_fato))


def ocorrencias_de_fala(f):
    fato = set(f.referencias_fato)
    return [(r, e) for r, e in zip(f.referencias, f.evidencias) if r not in fato]


# preposição do lugar nas frases de lugar: o artigo vem da tabela conclusoes.ARTIGO_LUGAR (2026-11-24: «foi para o Egito»)
PREP_LUGAR = {"HABITAVIT_IN": "em", "MIGRAVIT_AD": "para", "MIGRAVIT_DE": "de", "MORTUUS_IN": "em", "SEPULTUS_IN": "em"}


def texto_do_fato(f, pt=None, glosas=None):
    modelo = FRASES.get(f.relacao, "{o} — {d}")
    if f.relacao == "CREATED":   # (2026-12-03) o verbo do texto: 2:9 «Produxitque» = fez brotar, não «criou»
        from consulta.conclusoes import verbo_criacao
        verbos = [v[2] for e in f.evidencias for v in [verbo_criacao(e, f.atributos.get("verbos") or ())] if v]
        if verbos and "criou" not in verbos:   # com «creavit» em alguma ocorrência, «criou» continua
            modelo = "{o} " + " e ".join(dict.fromkeys(verbos)) + " {d}"
    d = nome_com_glosa(f.destino, pt, glosas)
    prep = PREP_LUGAR.get(f.relacao)
    if prep:
        modelo, d = modelo.replace(f"{prep} {{d}}", "{d}"), lugar_com(prep, f.destino, pt, d)
    return modelo.format(o=nome_com_glosa(f.origem, pt, glosas), d=d)


def _formas_pontas(f):
    return {p.forma for p in f.pontas_origem + f.pontas_destino if p.forma}


def _tem(formas, ev):
    return any(re.search(rf"(?<![\wÀ-ÿ]){re.escape(x)}(?![\wÀ-ÿ])", ev or "") for x in formas)


def principal_com_ponta(f, pares):
    """(2026-12-04, regra geral do usuário) se NENHUM trecho citado traz a forma de alguma ponta (30:23 «Quæ concepit,
    et peperit»), a evidência de ponta com nome noutro versículo vira a citação principal (30:24 «vocavit nomen ejus
    Joseph»: prefere a de várias palavras, depois o destino) e o trecho sem nomes é rebaixado (rodapé).
    Devolve (pares, rebaixados)."""
    formas = _formas_pontas(f)
    if not pares or not formas or any(_tem(formas, e) for _, e in pares):
        return pares, []
    cand = [(len(p.evidencia.split()) < 2, i, p) for i, p in
            enumerate(list(f.pontas_destino) + list(f.pontas_origem))
            if p.evidencia and p.referencia and _tem({p.forma}, p.evidencia)]
    if not cand:
        return pares, []
    p = min(cand, key=lambda x: x[:2])[2]
    return [(p.referencia, p.evidencia)], list(pares)


def rodape_rebaixado(fatos):
    """{ref principal: [refs rebaixadas]} dos fatos com principal promovida (para o rodapé das respostas do modelo)."""
    out = {}
    for f in fatos:
        so_fato = (f.relacao in RELACOES_SO_FATO or _misto(f)) and f.fato
        pares = por_versiculo(f.ocorrencias_fato() if so_fato else list(zip(f.referencias, f.evidencias)))
        novos, reb = principal_com_ponta(f, pares)
        for r, _ in novos:
            out.setdefault(r, []).extend(x for x, _ in reb if x != r)
    return out


def frase_do_fato(f, pt=None, glosas=None):
    texto = texto_do_fato(f, pt, glosas)
    if f.relacao == "RENAMED":
        texto = "Deus declara que " + texto
    if f.relacao == "GENUIT" and f.atributos.get("idade_ao_gerar"):
        texto += f" aos {f.atributos['idade_ao_gerar']} anos"
    so_fato = (f.relacao in RELACOES_SO_FATO or _misto(f)) and f.fato
    pares = f.ocorrencias_fato() if so_fato else list(zip(f.referencias, f.evidencias))
    pares = por_versiculo(pares)   # nunca intervalo: o verificador confere versículo a versículo (2026-11-14)
    refs_originais = {r for r, _ in pares}
    pares, rebaixados = principal_com_ponta(f, pares)
    citas = " ".join(cit(r, e) for r, e in pares)
    citadas = {r for r, _ in pares}
    extra = []
    for p in f.pontas_origem + f.pontas_destino:
        if so_fato and p.referencia not in refs_originais:
            continue
        if p.referencia in citadas:   # (2026-12-04) nunca repetir o versículo da citação principal (41:45)
            continue
        if p.fonte != "evidencia_relacao" and p.evidencia not in f.evidencias:
            extra.append(f"{p.forma}: {ref_curta(p.referencia)} «{p.evidencia}»")
    sufixo = ""
    if rebaixados:
        sufixo += "; trecho do verbo, sem os nomes (vai ao rodapé) — " + "; ".join(
            f"{ref_curta(r)} «{e}»" for r, e in rebaixados)
    if extra:
        sufixo += f"; menções em outros versículos — {'; '.join(dict.fromkeys(extra))}"
    if f.fato is False:
        texto = f"Numa fala de personagem (não é narração): {texto}"
    return f"{texto} {citas}{sufixo}."


# atributos de pessoa cuja citação passa por conclusoes.nome_na_citacao (a classe toda, 2026-12-04: 41:45 nome_dado)
ATRIBUTOS_DE_PESSOA = ("duracao_vida", "morte", "nome_dado", "papel", "gentilico")


def frase_do_atributo(e, a, pt=None, versiculos_fn=None, formas=()):
    pares = por_versiculo(list(zip(a.referencias, a.evidencias)))   # nunca intervalo (v14: morte de Abraham 25:7-8)
    anc = None
    if a.nome in ATRIBUTOS_DE_PESSOA and versiculos_fn:   # (2026-12-04) nome na citação ou âncora marcada
        from consulta.conclusoes import nome_na_citacao
        pares, anc = nome_na_citacao(pares, set(formas) | {e.id.split("@")[0]}, versiculos_fn, ident=e.id)
    citas = " ".join(cit(r, ev) for r, ev in pares)
    if anc:
        from consulta.conclusoes import txt_ancora
        citas += txt_ancora(anc, nome(e.id, pt))
    if a.nome == "duracao_vida":
        base = f"{nome(e.id, pt)} viveu {a.valor} anos"
    elif a.nome == "morte":
        base = f"{nome(e.id, pt)} morreu"
    elif a.nome == "nomen_loci":
        base = f"o lugar {nome(e.id, pt)} recebeu o nome «{a.valor}»"
    elif a.nome == "papel":
        base = f"{nome(e.id, pt)} é descrito como “{a.valor}” (papel no texto)"
    elif a.nome == "nome_dado":
        base = (f"{nome(e.id, pt)} recebeu do faraó um nome em língua egípcia, que o texto traduz pelo sentido "
                f"“{a.valor}” (o nome egípcio original não aparece na Vulgata)")
    else:
        base = f"{nome(e.id, pt)}: {a.nome} = {a.valor}"
    if not a.fato:
        return f"Numa fala de personagem (não é narração): {base} {citas}."
    return f"{base[:1].upper() + base[1:]} {citas}."


@dataclass
class Contexto:
    texto: str
    fatos: list = field(default_factory=list)          # [Fato] listados
    versiculos: dict = field(default_factory=dict)     # {ref: texto latino} disponíveis para citação
    trechos: list = field(default_factory=list)
    refs: list = field(default_factory=list)
    conclusoes: list = field(default_factory=list)     # [Conclusao]
    secoes: dict = field(default_factory=dict)         # {seção: [linhas]}
    refs_so_fala: set = field(default_factory=set)     # refs sustentadas só por falas de personagem
    nomes_falantes: dict = field(default_factory=dict)  # {falante (atributo): nome exibido} (2026-11-19)
    trechos_busca: list = field(default_factory=list)   # todos os trechos da busca, antes do corte por tamanho (reserva)
    rebaixados: dict = field(default_factory=dict)      # {ref principal promovida: [refs só para o rodapé]} (2026-12-04)


def _prioridade(f, intencoes, ids_mencionados):
    alvo = set().union(*(RELACOES_POR_INTENCAO[i] for i in intencoes)) if intencoes else set()
    return (0 if f.relacao in alvo else 1, 0 if (f.origem in ids_mencionados or f.destino in ids_mencionados) else 1,
            f.relacao, f.origem, f.destino)


def _expandir(ref):
    """'Genesis 29:32-35' -> ['Genesis 29:32', …, 'Genesis 29:35']."""
    livro_cap, _, versos = ref.rpartition(":")
    if "-" in versos:
        a, b = versos.split("-")
        return [f"{livro_cap}:{n}" for n in range(int(a), int(b) + 1)]
    return [ref]


def _verso_fn(versiculos_de):
    """versiculos_de([refs]) -> {ref: texto}, aceitando conjunto (nome_na_citacao)."""
    return lambda refs: versiculos_de(sorted(refs)) or {}


def montar(pergunta, mencoes, entidades, fatos, trechos, versiculos_de, intencoes=(), max_fatos=40,
           max_chars=12000, conclusoes=(), nomes_pt=None, glosas=None, nomes_pt_lexico=None):
    ids_mencionados = {i for m in mencoes for i in m.ids}
    fatos = sorted(fatos, key=lambda f: _prioridade(f, intencoes, ids_mencionados))[:max_fatos]
    sec = {s: [] for s in SECOES}
    sec["Conclusões"] = [c.frase for c in conclusoes if not c.negativa]
    sec["O que o texto NÃO diz"] = [c.frase for c in conclusoes if c.negativa]
    for e in entidades:
        tipo = {"persona": "pessoa", "locus": "lugar", "gens": "povo"}.get(e.tipo) or \
            (f"“{glosas[e.id]}”" if glosas and e.id in glosas else "indeterminado")
        desc = f" — {e.descricao}" if e.descricao else ""
        rotulo = nome(e.id, nomes_pt)
        if e.tipo != "locus" and rotulo != nome(e.id):   # pessoa em português: o latim das citações entre parênteses
            rotulo = f"{rotulo} ({nome(e.id)})"
        sec["Pessoas e lugares"].append(f"{rotulo}: {tipo}{desc}")
    refs, refs_fato, refs_fala = [], set(), set()
    linhas_fato = []   # (seção, frase) na ordem de prioridade
    for f in fatos:
        linhas_fato.append((secao_do_fato(f), frase_do_fato(f, nomes_pt, glosas)))
        refs.extend(r for r, _ in (f.ocorrencias_fato() if f.relacao in RELACOES_SO_FATO and f.fato else
                                   zip(f.referencias, f.referencias)))
        refs.extend(p.referencia for p in f.pontas_origem + f.pontas_destino)
        if _misto(f):   # a parte em fala vai para «Falas de personagens» e conta como fala para a guarda
            fala = por_versiculo(ocorrencias_de_fala(f))
            texto = texto_do_fato(f, nomes_pt, glosas)
            # falante da parte em fala (atributo do molde: Jacob em 49:31/48:7, Melchisedech em 14:19 — 2026-11-19)
            falante = f.atributos.get("falante")
            # nome do falante: o do nó (Jacó) ou, sem nó, o apelido do léxico (Melchisedech -> «Melquisedeque»)
            pt = (nomes_pt or {}).get(falante) or (nomes_pt_lexico or {}).get(falante) if falante else None
            quem = f", fala de {pt or nome(falante)}" if falante else ""
            linhas_fato.append(("Falas de personagens", f"Numa fala de personagem (não é narração){quem}: {texto} "
                                + " ".join(cit(r, e) for r, e in fala) + "."))
            refs_fato.update(f.referencias_fato)
            refs_fala.update(r for r, _ in fala)
        else:
            (refs_fala if f.fato is False else refs_fato).update(f.referencias)
    for e in entidades:
        for a in e.atributos:
            linhas_fato.append(("Fatos narrados" if a.fato else "Falas de personagens",
                                frase_do_atributo(e, a, nomes_pt, _verso_fn(versiculos_de),
                                                  {p.forma for f in fatos for p, lado in
                                                   [(q, f.origem) for q in f.pontas_origem] +
                                                   [(q, f.destino) for q in f.pontas_destino]
                                                   if lado == e.id and p.forma})))
            refs.extend(a.referencias)
            (refs_fato if a.fato else refs_fala).update(a.referencias)
    for c in conclusoes:
        refs.extend(r for r, _ in c.citacoes)
    refs_unicas = list(dict.fromkeys(r for r in refs if r))
    versos = {}
    for r in refs_unicas:
        versos.update(versiculos_de(_expandir(r)))

    def compor(trechos_usados, versos_usados, n_fatos):
        s = {k: list(v) for k, v in sec.items()}
        for secao, frase in linhas_fato[:n_fatos]:
            s[secao].append(frase)
        s["Versículos"] = [f"{ref_curta(r)}: {t}" for r, t in versos_usados.items()] + \
            [f"{ref_curta(t.ref)} (trecho): {t.texto}" for t in trechos_usados]
        partes = [f"PERGUNTA: {pergunta}", ""]
        for nome_secao in SECOES:
            if s[nome_secao]:
                partes += [TITULOS[nome_secao], *(f"- {l}" for l in s[nome_secao]), ""]
        return "\n".join(partes), s

    trechos_usados, versos_usados, n_fatos = list(trechos), dict(versos), len(linhas_fato)
    texto, s = compor(trechos_usados, versos_usados, n_fatos)
    while len(texto) > max_chars and (trechos_usados or versos_usados or n_fatos > 5):
        if trechos_usados:
            trechos_usados.pop()
        elif versos_usados:
            versos_usados.pop(next(reversed(versos_usados)))
        else:
            n_fatos -= 1
        texto, s = compor(trechos_usados, versos_usados, n_fatos)
    disponiveis = dict(versos_usados)
    for t in trechos_usados:   # versículos dos trechos também podem ser citados
        disponiveis.update(versiculos_de(_expandir(t.ref)))
    falantes = {f.atributos["falante"] for f in fatos if f.atributos.get("falante")}
    nomes_falantes = {x: (nomes_pt or {}).get(x) or (nomes_pt_lexico or {}).get(x) or nome(x) for x in falantes}
    return Contexto(texto=texto, fatos=fatos, versiculos=disponiveis, trechos=trechos_usados, refs=refs_unicas,
                    conclusoes=list(conclusoes), secoes=s, refs_so_fala=refs_fala - refs_fato,
                    nomes_falantes=nomes_falantes, trechos_busca=list(trechos),
                    rebaixados=rodape_rebaixado(fatos))
