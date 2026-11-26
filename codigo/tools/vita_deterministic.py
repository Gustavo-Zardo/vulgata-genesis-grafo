#!/usr/bin/env python3
"""Atributos de pessoa: duracao_vida e morte (decisões do usuário, 2026-11-09).

Substitui a relação VIXIT_ANNOS: números deixam de ser nós/destinos e viram
atributos do nó da pessoa, sempre com evidência literal e versículo.

  duracao_vida  vida INTEIRA explícita, mesmo versículo:
     (a) "[Et] facti[que] sunt [omnes] dies X <numeral> anni|annorum"   (Gen 5, 11:32)
     (b) "[Et] factum est omne tempus quod vixit X, anni <numeral>"     (Gen 5:5)
  morte         só nas fórmulas fixas
     "[Et] facti[que] sunt [omnes] dies X <numeral> anni|annorum, et mortuus est"
     "[Et] factum est omne tempus quod vixit X, anni <numeral>, et mortuus est"  (Adam 5:5;
      decisão do usuário, 2026-11-10)
     (o local, quando houver — "in Haran" —, vira MORTUUS_IN em eventos_deterministic).

Numeral por extenso via tools/numeros_latinos.py (dicionário explícito; palavra
desconhecida -> não casa). Sem somas nem inferências entre versículos.
Homônimos (Henoch, Lamech) resolvidos pela passagem (tools/pessoas.py); sem
metadata (livro/capítulo) não são emitidos.

Fica FORA: "dies X, postquam genuit Y, … anni" (5:4, parcial), "omnes dies ejus"
(9:29, pronome), "Vixit X N annis" (idade ao gerar — atributo do GENUIT — ou, em
23:1, Sara, forma ambígua) e "et mortuus est" separado da fórmula por outra frase.
"""

import re
from dataclasses import dataclass

try:
    from tools.genuit_deterministic import _ref_do_verso
    from tools.lexico import no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.nomes_latinos import NOME
    from tools.numeros_latinos import numeral_para_int
    from tools.pessoas import resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from genuit_deterministic import _ref_do_verso
    from lexico import no as lexico_no
    from modalidade_texto import modalidade
    from nomes_latinos import NOME
    from numeros_latinos import numeral_para_int
    from pessoas import resolver
    from vulgata_ref import spans_versiculos


@dataclass(frozen=True)
class AtributoPessoa:
    pessoa: str
    atributo: str          # "duracao_vida" | "morte"
    valor: object          # int (anos) | True
    evidence: str
    numeral: str = ""
    modalidade: str = "narrada"


NUMERAL = r"(?:[a-z]+ )*?[a-z]+"

PADRAO_DIES = re.compile(
    rf"\b[Ff]acti(?:que)? sunt (?:omnes )?dies (?P<x>{NOME}) (?P<num>{NUMERAL}) ann(?:i|orum)\b"
)
PADRAO_TEMPUS = re.compile(
    rf"\b[Ff]actum est omne tempus quod vixit (?P<x>{NOME}), anni (?P<num>{NUMERAL})(?=[,.;:])"
)
# Fórmula fixa da morte: o "et mortuus est" vem colado ao "anni/annorum,".
PADRAO_MORTE = re.compile(
    rf"\b[Ff]acti(?:que)? sunt (?:omnes )?dies (?P<x>{NOME}) (?P<num>{NUMERAL}) ann(?:i|orum), "
    rf"et mortuus est\b"
)

# Morte narrada com sujeito nominativo explícito (decisão do usuário, 2026-11-10: 35:19 "Mortua est
# ergo Rachel"); 48:7 ("Mihi enim … mortua est Rachel") fica com modalidade fala_humana.
PADRAO_MORTE_NOMINATIVO = re.compile(
    rf"\b[Mm]ortu(?:us|a)(?:que)?\s+est\s+(?:ergo\s+|autem\s+|igitur\s+|enim\s+)?(?P<x>{NOME})(?![a-zæœë])"
)

PADRAO_MORTE_TEMPUS = re.compile(
    rf"\b[Ff]actum est omne tempus quod vixit (?P<x>{NOME}), anni (?P<num>{NUMERAL}), et mortuus est\b"
)

ATRIBUTOS = ("duracao_vida", "morte")


def _pessoa(bruto, ref):
    nome = lexico_no(bruto)
    return resolver(nome, ref) if nome else None


def extract_atributos(text: str, metadata: dict | None = None) -> list[AtributoPessoa]:
    eventos = []
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref = _ref_do_verso(verso, metadata)
        for padrao in (PADRAO_DIES, PADRAO_TEMPUS):
            for m in padrao.finditer(verso):
                pessoa, anos = _pessoa(m.group("x"), ref), numeral_para_int(m.group("num"))
                if not pessoa or anos is None:
                    continue
                eventos.append(AtributoPessoa(
                    pessoa=pessoa, atributo="duracao_vida", valor=anos, numeral=m.group("num"),
                    evidence=text[ini + m.start():ini + m.end()].strip(),
                ))
        for m in (m for padrao in (PADRAO_MORTE, PADRAO_MORTE_TEMPUS) for m in padrao.finditer(verso)):
            pessoa = _pessoa(m.group("x"), ref)
            if not pessoa or numeral_para_int(m.group("num")) is None:
                continue
            eventos.append(AtributoPessoa(
                pessoa=pessoa, atributo="morte", valor=True,
                evidence=text[ini + m.start():ini + m.end()].strip(),
            ))
        for m in PADRAO_MORTE_NOMINATIVO.finditer(verso):
            nome = lexico_no(m.group("x"))  # o molde "mortuus est X" diz que X é pessoa
            pessoa = resolver(nome, ref) if nome else None
            if not pessoa:
                continue
            eventos.append(AtributoPessoa(
                pessoa=pessoa, atributo="morte", valor=True,
                evidence=text[ini + m.start():ini + m.end()].strip(),
                modalidade=modalidade(verso, m.start(), m.end()),
            ))
    return eventos


def derive_atributo(event: AtributoPessoa) -> dict:
    """Formato do canal de atributos de entidade do pipeline."""
    item = {
        "entidade": event.pessoa,
        "atributo": event.atributo,
        "valor": event.valor,
        "evidence": event.evidence,
        "modalidade": event.modalidade,
    }
    if event.numeral:
        item["numeral_latino"] = event.numeral
    return item


def derive_atributos(events: list[AtributoPessoa]) -> list[dict]:
    return [derive_atributo(e) for e in events]
