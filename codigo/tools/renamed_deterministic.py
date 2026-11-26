#!/usr/bin/env python3
"""RENAMED — renomeação por fala divina performativa (decisão do usuário, 2026-11-10).

X RENAMED Y quando a fala divina declara que X não se chamará mais X, mas Y (mesmo versículo):
  "Nec ultra vocabitur nomen tuum X, sed appellaberis Y"   (17:5  Abram -> Abraham)
  "X appellabitur nomen tuum, sed Y"                        (32:28 Jacob -> Israel)
  "Non vocaberis ultra X, sed Y erit nomen tuum"            (35:10 Jacob -> Israel)
  "[Sarai …] non vocabis X, sed Y"                          (17:15 Sarai -> Sara; decisão do usuário,
                                                             2026-11-10, revoga a D7 para RENAMED)
Modalidade fala_divina (performativa, como 17:5 no NAMED/HAS_NAME, que continua valendo).
Destino = o NOME novo (nó do nome; "Israel" como pessoa resolve para Jacob nos demais detectores).
Nomes pelo léxico (tools/lexico.py); atributos literais nome_anterior / nome_novo.
"""

import re

try:
    from tools.lexico import no as lexico_no
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import no as lexico_no
    from nomes_latinos import FIM_NOME, NOME
    from vulgata_ref import spans_versiculos

N = rf"(?:{NOME}){FIM_NOME}"
MOLDES = [
    re.compile(rf"(?:vocabitur|appellabitur)\s+nomen\s+tuum\s+(?P<x>{N}),\s+sed\s+(?:appellaberis\s+)?(?P<y>{N})"),
    re.compile(rf"(?P<x>{N})\s+appellabitur\s+nomen\s+tuum,\s+sed\s+(?P<y>{N})"),
    re.compile(rf"vocaberis\s+(?:ultra\s+)?(?P<x>{N}),\s+sed\s+(?P<y>{N})\s+erit\s+nomen\s+tuum"),
    re.compile(rf"non\s+vocabis\s+(?P<x>{N}),\s+sed\s+(?P<y>{N})"),
]


def extract_renamed(text: str, metadata: dict | None = None) -> list[dict]:
    rels, vistos = [], set()
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        for regex in MOLDES:
            for m in regex.finditer(verso):
                x, y = lexico_no(m.group("x")), lexico_no(m.group("y"))
                if not x or not y or x == y:
                    continue
                evidencia = text[ini + m.start():ini + m.end()].strip()
                if (x, y, evidencia) in vistos:
                    continue
                vistos.add((x, y, evidencia))
                rels.append({"source": x, "relationship": "RENAMED", "target": y, "evidence": evidencia,
                             "modalidade": "fala_divina",
                             "atributos": {"nome_anterior": m.group("x"), "nome_novo": m.group("y")}})
    return rels


def derive_relationships(relacoes):
    return list(relacoes)
