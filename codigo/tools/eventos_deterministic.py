#!/usr/bin/env python3
"""Eventos de vida, recorte conservador (2026-11-09, item 4 da sessão).

Cada tipo exige SUJEITO NOMINATIVO EXPLÍCITO e destino explícito no MESMO
versículo, com pessoas, locais e objetos em dicionários explícitos (fora do
dicionário não casa). Sujeito elíptico, genitivo ("dies X … et mortuus est"),
pronome, relativa, plural, imperfeito e locais coordenados ficam fora
(PENDENCIAS.md).

  MORTUUS_IN   "Mortuus(que) est X … in L"            (Aran -> Ur Chaldæorum, 11:28)
               e, por decisão do usuário (2026-11-09), "dies X" como sujeito na fórmula fixa
               "facti sunt [omnes] dies X <numeral> anni|annorum, et mortuus est in L"
                                                      (Thare -> Haran, 11:32)
  HABITAVIT_IN "X habitavit in L"                     (Abram -> terra Chanaan, 13:12)
  AEDIFICAVIT  "Ædificavit [autem] X <objeto>"         (Noe -> altare, 8:20)
"""

import re

try:
    from tools.lexico import eh_divino, no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.nomes_latinos import NOME
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import eh_divino, no as lexico_no
    from modalidade_texto import modalidade
    from nomes_latinos import NOME
    from vulgata_ref import spans_versiculos


# Pessoas e lugares: léxico automático (tools/lexico.py, 2026-11-10) — sujeito com "persona" possível,
# destino com "locus" possível; ficam explícitos só os lugares compostos e o objeto (substantivo comum).
LOCAIS_COMPOSTOS = {"Ur Chaldæorum": "UrChaldaeorum", "terra Chanaan": "TerraChanaan"}
OBJETOS = {"altare": "Altare"}

LOCAL = "|".join(re.escape(l) for l in LOCAIS_COMPOSTOS) + f"|{NOME}"
OBJETO = "|".join(re.escape(o) for o in OBJETOS)

PADROES = {
    "MORTUUS_IN": (
        re.compile(
            rf"\b[Mm]ortu(?:us|a)(?:que)? est (?P<x>{NOME})\b[^.;:]*?\bin (?P<d>{LOCAL})\b"),
        re.compile(
            rf"\b[Ff]acti(?:que)? sunt (?:omnes )?dies (?P<x>{NOME}) (?:[a-z]+ )*?[a-z]+ ann(?:i|orum), "
            rf"et mortuus est in (?P<d>{LOCAL})\b"),
    ),
    "HABITAVIT_IN": (re.compile(
        rf"\b(?P<x>{NOME}) habitavit in (?P<d>{LOCAL})\b"),),
    "AEDIFICAVIT": (re.compile(
        rf"\b(?:Æ|æ)dificavit(?:que)? (?:autem |vero |quoque )?(?P<x>{NOME}) (?P<d>{OBJETO})\b"),),
}
def _lugar(bruto):
    if eh_divino(bruto):
        return None  # Deus/Dominus nunca é lugar (2026-11-10; Êx 19:3 «ascendit ad Deum»)
    return LOCAIS_COMPOSTOS.get(" ".join(bruto.split())) or lexico_no(bruto, "locus", predominante=True)


DESTINOS = {"MORTUUS_IN": _lugar, "HABITAVIT_IN": _lugar, "AEDIFICAVIT": OBJETOS.get}


def extrair(tipo, text):
    padroes, destinos, rels = PADROES[tipo], DESTINOS[tipo], []
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        for m in (m for padrao in padroes for m in padrao.finditer(verso)):
            pessoa = lexico_no(m.group("x"), "persona", predominante="estrito")
            destino = destinos(" ".join(m.group("d").split()))
            if not pessoa or not destino:
                continue
            rel = {
                "source": pessoa, "relationship": tipo, "target": destino,
                "evidence": text[ini + m.start():ini + m.end()].strip(),
                "modalidade": modalidade(verso, m.start(), m.end()),  # fala_humana (2026-11-10)
            }
            if tipo == "AEDIFICAVIT":
                # Destinatário em dativo logo após o objeto ("altare Domino"), literal.
                dativo = re.match(r"\s+(Domino|Deo)\b", verso[m.end():])
                if dativo:
                    rel["atributos"] = {"destinatario_literal": dativo.group(1)}
            rels.append(rel)
    return rels


def extract_mortuus(text):
    return extrair("MORTUUS_IN", text)


def extract_habitavit(text):
    return extrair("HABITAVIT_IN", text)


def extract_aedificavit(text):
    return extrair("AEDIFICAVIT", text)


def derive_relationships(relacoes):
    """Os extratores já devolvem dicts de relação (interface comum)."""
    return list(relacoes)
