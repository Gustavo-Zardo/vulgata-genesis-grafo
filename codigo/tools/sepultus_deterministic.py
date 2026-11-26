#!/usr/bin/env python3
"""SEPULTUS_IN — pessoa sepultada -> lugar (pedido do usuário, 2026-11-11). Relação própria, com modalidade.

Moldes fechados, pessoa e lugar explícitos no MESMO versículo e na mesma frase:
  A (passiva)  "[Mortu(us|a) est [ergo|autem] X,] et sepult(us|a) est in|ad|juxta L"
               sujeito = pessoa logo após "mortu(us|a) est" na mesma frase, senão o nome logo antes do verbo;
               (35:8 Debora «sepulta est ad radices Bethel»; 35:19 Rachel «sepulta est in via quæ ducit Ephratam»)
  B (ativa)    "sepelivit S X … in|juxta L"  (23:19 «sepelivit Abraham Saram uxorem suam in spelunca agri duplici»)
               X = sepultado; S = sepultor (atributo).
Lugar: lugar do léxico (tipo locus; nomes divinos nunca) com até 3 palavras minúsculas entre a preposição e o nome
("in via quæ ducit Ephratam", "ad radices Bethel"), ou lugar composto por tabela (spelunca duplex).
Atributos literais: verbo, preposicao, local_literal (da preposição ao nome) e identificacao (", hæc est N").
Fora (PENDENCIAS.md): pronomes («sepelierunt eum», «sepelivi eam», 48:7), advérbio de lugar («ibi sepultus est»,
25:10, 49:31), plural com sujeito de lista, ordens/falas de futuro («sepelies me», 47:29, 50:5).
"""

import re

try:
    from tools.lexico import eh_divino, no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.pessoas import nome_exibicao, resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import eh_divino, no as lexico_no
    from modalidade_texto import modalidade
    from nomes_latinos import FIM_NOME, NOME
    from pessoas import nome_exibicao, resolver
    from vulgata_ref import spans_versiculos

N = rf"(?:{NOME}){FIM_NOME}"
# Lugares compostos (descritor comum + adjetivo), literais do texto -> nó.
COMPOSTOS = {
    "spelunca agri duplici": "SpeluncaDuplex", "spelunca duplici": "SpeluncaDuplex",
    "speluncam duplicem": "SpeluncaDuplex",
}
LOCAL = "|".join(sorted((re.escape(c) for c in COMPOSTOS), key=len, reverse=True)) + f"|{N}"
MEIO = r"(?:[a-zæœ]+\s+){0,3}?"
PASSIVA = re.compile(rf"\bsepult(?:us|a)\s+est\s+(?P<prep>in|ad|juxta)\s+(?P<meio>{MEIO})(?P<l>{LOCAL})(?![a-zæœ])")
ATIVA = re.compile(rf"\bsepelivit\s+(?P<s>{N})\s+(?P<x>{N})(?:\s+[a-zæœ]+){{0,3}},?\s+(?P<prep>in|juxta)\s+"
                   rf"(?P<meio>{MEIO})(?P<l>{LOCAL})(?![a-zæœ])")
MORTE_ANTES = re.compile(rf"\b[Mm]ortu(?:us|a)(?:que)?\s+est\s+(?:ergo\s+|autem\s+|igitur\s+)?(?P<x>{N})")
IDENTIFICACAO = re.compile(rf"^,?\s*(?:hæc|hic|quæ)\s+est\s+(?P<n>{N})")


def _ref(verso, metadata):
    m = re.match(r"\s*(\d{1,3})\b", verso)
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}" if metadata and m else None


def _pessoa(bruto, ref):
    nome = lexico_no(bruto)   # o molde decide que é a pessoa sepultada (Debora tem tipo indeterminado no léxico)
    return resolver(nome, ref) if nome and not eh_divino(bruto) else None


def _lugar(bruto):
    chave = " ".join(bruto.split())
    if chave in COMPOSTOS:
        return COMPOSTOS[chave]
    if eh_divino(bruto):
        return None
    return lexico_no(bruto, "locus", predominante=True)


def _frase(verso, ini):
    """(início, fim) da frase (até '.' / ';' / ':') que contém a posição."""
    a = max([0] + [m.end() for m in re.finditer(r"[.;:]", verso[:ini])])
    b = re.search(r"[.;:]", verso[ini:])
    return a, ini + b.start() if b else len(verso)


def extract_sepultus(text, metadata=None):
    rels, vistos = [], set()
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref = _ref(verso, metadata)
        achados = []
        for m in PASSIVA.finditer(verso):
            a, b = _frase(verso, m.start())
            antes = verso[a:m.start()]
            mm = list(MORTE_ANTES.finditer(antes))
            if mm:
                bruto, ini_ev = mm[-1].group("x"), a + mm[-1].start()
            else:
                perto = re.search(rf"(?P<x>{N})\s*,?\s*(?:et\s+)?$", antes)
                if not perto:
                    continue
                bruto, ini_ev = perto.group("x"), a + perto.start()
            achados.append((bruto, None, m, ini_ev))
        for m in ATIVA.finditer(verso):
            achados.append((m.group("x"), m.group("s"), m, m.start()))
        for bruto, sepultor, m, ini_ev in achados:
            pessoa, lugar = _pessoa(bruto, ref), _lugar(m.group("l"))
            if not pessoa or not lugar or pessoa == lugar:
                continue
            fim_ev = m.end()
            evidencia = verso[ini_ev:fim_ev].strip()
            chave = (pessoa, lugar, evidencia)
            if chave in vistos:
                continue
            vistos.add(chave)
            attrs = {"verbo": "sepelivit" if sepultor else " ".join(re.search(r"sepult\w+\s+est", m.group(0))
                                                                  .group(0).split()),
                     "preposicao": m.group("prep"),
                     "local_literal": " ".join(verso[m.start("prep"):m.end("l")].split())}
            ident = IDENTIFICACAO.match(verso[m.end():])
            if ident:
                attrs["identificacao"] = " ".join(ident.group(0).strip(" ,").split())
            if sepultor:
                attrs["sepultor"] = _pessoa(sepultor, ref) or sepultor
            if pessoa != nome_exibicao(pessoa):
                attrs["origem_exibicao"] = nome_exibicao(pessoa)
            rels.append({"source": pessoa, "relationship": "SEPULTUS_IN", "target": lugar, "evidence": evidencia,
                         "modalidade": modalidade(verso, m.start(), m.end()), "atributos": attrs})
    return rels


def derive_relationships(relacoes):
    return list(relacoes)
