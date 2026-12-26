"""Perfil POR CÓDIGO de um nó que não é pessoa (pedido do usuário, 2026-12-03, a partir do teste real de «O que é a
árvore do conhecimento do bem e do mal?», que caiu no modelo: nome antigo, «o serpente», «Éden» atribuído a 2:9,
«criou» para «produxit», a proibição de 2:17 sem citação nem marca de fala divina, citações duplicadas).

Vale para os nós com glosa (consulta/glosas_pt.json: árvore da ciência do bem e do mal, dupla caverna, túnicas de
peles, elemento árido…) e os de tipo indeterminado. Seções, todas por código, sem LLM:
  - o que o grafo registra: narração (verbo latino da criação com a glosa: «Produxitque» = fez brotar), ordens e falas
    divinas registradas (1:9 «appareat arida»), nomes (1:10), sepulturas (49:31 em fala, marcada);
  - falas que mencionam o nó e que o grafo não registra como relação (tabela EXPLÍCITA, conferida no texto: 2:17, fala
    divina, a ordem de não comer), marcadas como fala, com o falante; a âncora do falante vai só para o rodapé;
  - o que o grafo não cobre: outras menções literais do nó (MENCOES_LATINAS) e os versículos dos trechos da busca com o
    núcleo do nome (NUCLEO), só o texto latino, sem paráfrase.
Só camada de consulta: o grafo não muda.
"""

import re

from consulta.conclusoes import (Conclusao, _ordem, _txt_cits, por_versiculo, ref_curta, verbo_criacao,
                                 verbo_ordem, VERBOS_ORDEM)
from consulta.perfil import FORMAS_PERFIL, _SAUDACAO, _FIM

# Falas que MENCIONAM o nó pelo nome e que o grafo não registra como relação (tabela explícita; cada trecho é literal do
# versículo, conferido em tests/test_perfil_coisa.py). (ref, trecho, falante (id), modalidade, o que a fala diz em poucas
# palavras, [(ref da âncora do falante, trecho)]). (2026-12-17, pedido do usuário) toda âncora de falante contém o nome
# do falante: saíram as introduções sem nome (2:16, 3:22, 23:8, 49:29).
FALAS_QUE_MENCIONAM = {
    "LignumScientiaeBoniEtMali": [
        ("Genesis 2:17", "de ligno autem scientiæ boni et mali ne comedas", "Deus", "fala_divina",
         "ordem de não comer dela",
         [("Genesis 2:15", "Tulit ergo Dominus Deus hominem")]),
    ],
    "LignumVitae": [
        ("Genesis 3:22", "ne forte mittat manum suam, et sumat etiam de ligno vitæ, et comedat, et vivat in æternum",
         "Deus", "fala_divina", "para que o homem não tome dela, coma e viva para sempre",
         [("Genesis 3:21", "Fecit quoque Dominus Deus")]),
    ],
    "SpeluncaDuplex": [
        ("Genesis 23:9", "ut det mihi speluncam duplicem", "Abraham", "fala_humana",
         "pede que a caverna lhe seja entregue, pelo justo preço, como sepultura",
         [("Genesis 23:7", "Surrexit Abraham")]),
        ("Genesis 49:29", "sepelite me cum patribus meis in spelunca duplici", "Jacob", "fala_humana",
         "pede para ser sepultado nela",
         [("Genesis 49:1", "Vocavit autem Jacob filios suos")]),
    ],
}

# Formas latinas do nó em Gênesis 1–50, além das formas das pontas do grafo (só para achar as menções que o grafo não
# cobre; tabela explícita por nó, conferida em tests/test_perfil_coisa.py)
MENCOES_LATINAS = {
    "LignumScientiaeBoniEtMali": r"\blign\w*\s+(?:autem\s+)?scienti(?:æ|ae)\s+boni\s+et\s+mali\b",
    "LignumVitae": r"\blign\w*\s+(?:etiam\s+)?vit(?:æ|ae)\b",
    "SpeluncaDuplex": r"\bspelunc\w*\s+(?:agri\s+)?dupl(?:ex\b|ic\w*)",
    "TunicaePelliceae": r"\btunic\w*\s+pellice\w*",
    "Arida": r"\barid(?:a|am|æ|ae)\b",
}
# Núcleo do nome nos trechos da busca (3:1-8 para a árvore: «ligno paradisi», «ligni quod est in medio paradisi»): só os
# versículos dos trechos com o núcleo entram em «O que o grafo não cobre»
NUCLEO = {"LignumScientiaeBoniEtMali": r"\blign", "LignumVitae": r"\blign", "SpeluncaDuplex": r"\bspelunc|\bantr",
          "TunicaePelliceae": r"\btunic", "Arida": r"\barid"}
# Mesmo relato (2026-12-03, segundo acabamento): o núcleo genérico («lignum», «tunica») só conta DENTRO destes intervalos
# (tabela explícita por nó); fora deles, só a expressão do nó (MENCOES_LATINAS / formas das pontas). Sem entrada: só a
# expressão. Exclui, p. ex., «lignum pomiferum» de 1:11-12 para a árvore da ciência e a túnica de José (37:31-33).
RELATO = {
    "LignumScientiaeBoniEtMali": [("Genesis 2:9", "Genesis 3:24")],
    "LignumVitae": [("Genesis 2:9", "Genesis 3:24")],
    "SpeluncaDuplex": [("Genesis 23:1", "Genesis 23:20"), ("Genesis 25:7", "Genesis 25:10"),
                       ("Genesis 49:29", "Genesis 50:14")],
    "TunicaePelliceae": [("Genesis 3:21", "Genesis 3:21")],
    "Arida": [("Genesis 1:9", "Genesis 1:10")],
}
MAX_TRECHOS = 6

# artigo definido pela 1ª palavra da glosa (concordância em português; nunca pelo latim)
ARTIGO_PT = {"altar": "o", "animais": "os", "águas": "as", "elemento": "o", "grandes": "os", "conjunto": "o",
             "céu": "o", "dia": "o", "firmamento": "o", "erva": "a", "homem": "o", "árvore": "a", "luzeiros": "os",
             "luz": "a", "mares": "os", "mulher": "a", "noite": "a", "paraíso": "o", "répteis": "os", "estrelas": "as",
             "trevas": "as", "terra": "a", "túnicas": "as", "aves": "as", "dupla": "a", "toda": ""}
# palavras que dispensam artigo mas têm gênero («toda árvore»: 2:9 «omne lignum»)
GENERO_SEM_ARTIGO = {"toda": "a", "todas": "as", "todo": "o", "todos": "os"}
CONTRACOES = {("de", "o"): "do", ("de", "a"): "da", ("de", "os"): "dos", ("de", "as"): "das",
              ("em", "o"): "no", ("em", "a"): "na", ("em", "os"): "nos", ("em", "as"): "nas",
              ("a", "o"): "ao", ("a", "a"): "à", ("a", "os"): "aos", ("a", "as"): "às"}

NAO_COBRE_COISA = ("O grafo registra criação, ordens, nomes e sepulturas; não registra o que o texto conta depois "
                   "sobre {nome}. Outras menções no texto e trechos da busca (texto latino):")
FORMAS_COISA = tuple(f.replace("{N}", r"(?:[oa]s?\s+)?{N}") for f in FORMAS_PERFIL) + (
    r"o\s+que\s+(?:s[ãa]o|eram|foram)\s+(?:[oa]s?\s+)?{N}",
    r"qual\s+[ée]\s+(?:[oa]\s+)?{N}",
)
SECOES = ("Narração", "Ordens e falas divinas registradas no grafo", "Nome", "Sepultura",
          "Falas que o mencionam (não é narração)")


def coisa_do_perfil(pergunta, mencoes, tipos, glosas):
    """A menção quando a pergunta é de perfil de UM nó que não é pessoa nem povo, com glosa ou tipo indeterminado; None
    se não for."""
    if len(mencoes) != 1 or not mencoes[0].ids or "Deus" in mencoes[0].ids:
        return None
    m = mencoes[0]
    if not all(tipos.get(i) not in ("persona", "gens") and (i in (glosas or {}) or tipos.get(i) == "indeterminado")
               for i in m.ids):
        return None
    n = re.escape(m.forma)
    for forma in FORMAS_COISA:
        if re.match(_SAUDACAO + forma.replace("{N}", n) + _FIM, pergunta, re.I):
            return m
    return None


def glosa(i, glosas, N):
    g = (glosas or {}).get(i)
    return (g.get("glosa") if isinstance(g, dict) else g) or N(i)


def com_artigo(nome, prep=None):
    """«a árvore da ciência…», «do elemento árido», «na dupla caverna»; 1ª palavra fora da tabela: sem artigo."""
    art = ARTIGO_PT.get(nome.split()[0].lower(), "") if nome else ""
    if not art:
        return f"{prep} {nome}" if prep else nome
    return f"{CONTRACOES.get((prep, art), (prep + ' ' + art) if prep else art)} {nome}"


def _primeira_maiuscula(s):
    return s[:1].upper() + s[1:]


def _linha_relacao(f, i, N, glosas, fatos=()):
    """(seção, Conclusao) de uma relação em que o nó i é ponta; None para as de sepultura (vêm de conclusoes.calcular)."""
    nome_i = glosa(i, glosas, N)
    pares = por_versiculo(list(zip(f.referencias, f.evidencias)))
    if f.relacao == "SEPULTUS_IN":
        return None
    if f.relacao == "CREATED" and f.destino == i:
        pares_fato = por_versiculo(f.ocorrencias_fato()) or pares
        out = []
        for r, e in pares_fato:
            v = verbo_criacao(e, f.atributos.get("verbos") or ())
            verbo = v[2] if v else "criou"
            lat = f" (verbo «{v[0]}»)" if v else ""
            out.append(Conclusao(f"{N(f.origem)} {verbo} {com_artigo(nome_i)}{lat} {_txt_cits([(r, e)])}.",
                                 citacoes=[(r, e)], relacoes=[f.chave]))
        return [("Narração" if f.fato else "Falas que o mencionam (não é narração)", c) for c in out]
    if f.relacao in ("COMMANDS_EXISTENCE_OF", "CAUSES_APPEARANCE_OF") and f.destino == i:
        verbo = "mandou que aparecesse" if f.relacao == "CAUSES_APPEARANCE_OF" else "mandou que existisse"
        forma = verbo_ordem(pares[0][1], f.atributos.get("verbos") or ()) if pares else None
        lat = f" (ordem «{forma[0]}», {forma[2]})" if forma and len(forma) > 2 else ""
        if not lat and pares and re.search(r"\bappareat\b", pares[0][1]):   # 1:9: fora de VERBOS_ORDEM
            lat = " (ordem «appareat», apareça)"
        return [("Ordens e falas divinas registradas no grafo",
                 Conclusao(f"Por ordem falada (fala divina), {N(f.origem)} {verbo} {com_artigo(nome_i)}{lat} "
                           f"{_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave]))]
    if f.relacao == "NAMED" and f.destino == i and any(g.relacao == "HAS_NAME" and g.origem == i
                                                       and set(g.referencias) & set(f.referencias) for g in fatos):
        return []   # dito na linha do HAS_NAME, com o agente
    if f.relacao == "NAMED" and f.destino == i:
        return [("Nome", Conclusao(f"{N(f.origem)} deu nome {com_artigo(nome_i, 'a')} {_txt_cits(pares)}.",
                                   citacoes=pares, relacoes=[f.chave]))]
    if f.relacao == "HAS_NAME" and f.origem == i:
        agentes = [g for g in fatos if g.relacao == "NAMED" and g.destino == i and set(g.referencias) & set(f.referencias)]
        valor = glosa(f.destino, glosas, N)
        if agentes:
            return [("Nome", Conclusao(f"{N(agentes[0].origem)} chamou {com_artigo(nome_i)} de “{valor}” "
                                       f"{_txt_cits(pares)}.", citacoes=pares,
                                       relacoes=[f.chave] + [g.chave for g in agentes]))]
        return [("Nome", Conclusao(f"Nome que o texto dá {com_artigo(nome_i, 'a')}: “{valor}” "
                                   f"{_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave]))]
    from consulta.contexto import texto_do_fato
    secao = "Narração" if f.fato else "Falas que o mencionam (não é narração)"
    return [(secao, Conclusao(f"{_primeira_maiuscula(texto_do_fato(f, {x: N(x) for x in (f.origem, f.destino)}, glosas))}"
                              f" {_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave]))]


def _linha_fala(item, N):
    ref, trecho, falante, modalidade, sentido, ancoras = item
    if modalidade == "fala_divina":
        quem = f"Segundo a fala de {N(falante)} (fala divina, não é narração)"
    else:
        quem = f"Segundo a fala de {N(falante)} (fala de personagem, não é narração)"
    pares = [(ref, trecho)]
    return Conclusao(f"{quem}: {sentido} {_txt_cits(pares)}.", citacoes=pares + list(ancoras),
                     ancoras=[r for r, _ in ancoras])


def secoes_da_coisa(i, fatos, N, glosas, sepulturas=()):
    """{seção: [Conclusao]} do nó i. sepulturas: conclusões de conclusoes.calcular para «Quem foi sepultado …?»."""
    sec = {s: [] for s in SECOES}
    vistas = set()
    for f in sorted(fatos, key=lambda f: _ordem(f.referencias[0]) if f.referencias else (999, 999)):
        if i not in (f.origem, f.destino):
            continue
        for s, c in _linha_relacao(f, i, N, glosas, fatos) or []:
            if c.frase not in vistas:
                vistas.add(c.frase)
                sec[s].append(c)
    for c in sepulturas:
        if not c.negativa and c.frase not in vistas:
            vistas.add(c.frase)
            sec["Sepultura"].append(c)
    citadas = {r for cs in sec.values() for c in cs for r, _ in c.citacoes}
    for item in FALAS_QUE_MENCIONAM.get(i, []):
        if item[0] not in citadas:
            sec["Falas que o mencionam (não é narração)"].append(_linha_fala(item, N))
    return sec


def formas_do_no(i, fatos):
    """Formas literais do nó nas pontas das relações do grafo (2:9 «lignumque scientiæ boni et mali»)."""
    out = []
    for f in fatos:
        for p in (f.pontas_origem if f.origem == i else []) + (f.pontas_destino if f.destino == i else []):
            if p.forma and p.forma not in out:
                out.append(p.forma)
    return out


def mencoes_no_texto(i, fatos, versiculos):
    """[ref] dos versículos (versiculos: {ref: texto}) com uma forma do nó: MENCOES_LATINAS ou as formas das pontas."""
    rxs = [re.compile(MENCOES_LATINAS[i], re.I)] if i in MENCOES_LATINAS else []
    rxs += [re.compile(r"(?<!\w)" + re.escape(f) + r"(?!\w)", re.I) for f in formas_do_no(i, fatos)]
    return sorted((r for r, t in versiculos.items() if any(rx.search(t) for rx in rxs)), key=_ordem)


def no_relato(i, ref):
    """O versículo está num dos intervalos do relato do nó (RELATO)?"""
    return any(_ordem(a) <= _ordem(ref) <= _ordem(b) for a, b in RELATO.get(i, []))


def pronome(nome):
    """Pronome oblíquo que concorda com o nome exibido (gênero gramatical do português, pela 1ª palavra:
    ARTIGO_PT): árvore -> «a», túnicas -> «as», grandes peixes -> «os», elemento -> «o»."""
    if not nome:
        return "o"
    primeira = nome.split()[0].lower()
    return GENERO_SEM_ARTIGO.get(primeira) or ARTIGO_PT.get(primeira) or "o"


def titulo_secao(secao, nome):
    """Título da seção concordando com o nome exibido: «Falas que a mencionam (não é narração)»."""
    if secao == "Falas que o mencionam (não é narração)":
        return f"Falas que {pronome(nome)} mencionam (não é narração)"
    return secao


def nao_cobre(i, fatos, sec, versiculos_gn, versos_busca):
    """[(ref, texto)] para «O que o grafo não cobre»: menções literais do nó ainda não citadas e, depois, os versículos
    dos trechos da busca com o núcleo do nome (NUCLEO; sem núcleo, os versículos com uma forma do nó), até MAX_TRECHOS."""
    citadas = {r for cs in sec.values() for c in cs for r, _ in c.citacoes}   # corpo e rodapé (âncoras)
    out = [(r, versiculos_gn[r]) for r in mencoes_no_texto(i, fatos, versiculos_gn) if r not in citadas]
    nucleo = re.compile(NUCLEO[i], re.I) if i in NUCLEO else None
    formas = set(mencoes_no_texto(i, fatos, dict(versos_busca)))
    for r, t in versos_busca:
        if r in citadas or any(r == x for x, _ in out):
            continue
        if r in formas or (nucleo and no_relato(i, r) and nucleo.search(t)):
            out.append((r, t))
    return sorted(out, key=lambda x: _ordem(x[0]))[:MAX_TRECHOS]


def texto_da_coisa(titulo, nome, sec, trechos):
    linhas = [f"**{titulo}** — o que o grafo registra (por código, com o texto latino):", ""]
    vazio = True
    for s in SECOES:
        if sec.get(s):
            vazio = False
            linhas += [f"**{titulo_secao(s, nome)}**", ""] + [f"- {c.frase}" for c in sec[s]] + [""]
    if vazio:
        linhas += ["O grafo não tem relações nem atributos deste registro.", ""]
    linhas += ["**O que o grafo não cobre**", "", NAO_COBRE_COISA.format(nome=com_artigo(nome)), ""]
    linhas += [f"- {ref_curta(r)}: «{t}»" for r, t in trechos] or ["- (nenhuma outra menção nem trecho da busca)"]
    return "\n".join(linhas).rstrip() + "\n"


def titulo_da_coisa(i, nome, fatos):
    """«Árvore da ciência do bem e do mal (latim, Gn 2:9: «lignumque scientiæ boni et mali»)»: a forma literal da 1ª
    ocorrência no texto (nunca o id do nó)."""
    for f in sorted(fatos, key=lambda f: _ordem(f.referencias[0]) if f.referencias else (999, 999)):
        pontas = (f.pontas_origem if f.origem == i else []) + (f.pontas_destino if f.destino == i else [])
        p = next((p for p in sorted(pontas, key=lambda p: _ordem(p.referencia)) if p.forma), None)
        if p:
            return f"{_primeira_maiuscula(nome)} (latim, {ref_curta(p.referencia)}: «{p.forma}»)"
    return _primeira_maiuscula(nome)


__all__ = ["coisa_do_perfil", "secoes_da_coisa", "texto_da_coisa", "titulo_da_coisa", "nao_cobre", "com_artigo",
           "FALAS_QUE_MENCIONAM", "MENCOES_LATINAS", "VERBOS_ORDEM"]
