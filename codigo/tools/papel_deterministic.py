#!/usr/bin/env python3
"""Atributo de entidade `papel` — o papel que o texto dá a uma pessoa por aposição (decisão do usuário, 2026-11-11).

Criado para distinguir Putiphar de Putiphare (pendência da P10): o texto os descreve com papéis diferentes, literais —
  Putiphar  «eunuchus Pharaonis, princeps exercitus» (39:1); «Putiphari eunucho Pharaonis, magistro militum» (37:36)
  Putiphare «sacerdotis Heliopoleos» (41:45, 41:50, 46:20)
Tabela EXPLÍCITA (nome -> molde da aposição -> valor canônico do papel), nada genérico. O atributo cria o nó da pessoa
mesmo sem relação (Putiphar não tem relação SUPPORTED: "comprou José", 39:1, fica pendente).
Valor = papel canônico no nominativo; detalhes.papel_literal = o trecho do versículo.
"""

import re

try:
    from tools.lexico import no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.pessoas import resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import no as lexico_no
    from modalidade_texto import modalidade
    from pessoas import resolver
    from vulgata_ref import spans_versiculos

# (nome canônico, molde: grupo n = forma do nome, grupo p = aposição literal, valor canônico do papel)
PAPEIS = [
    ("Putiphar", re.compile(r"(?P<n>Putiphar(?:i)?)\s+(?P<p>eunuch(?:us|o)\s+Pharaonis(?:,\s+(?:princeps\s+exercitus|"
                            r"magistro\s+militum))?)"), "eunuchus Pharaonis"),
    ("Putiphare", re.compile(r"(?P<n>Putiphare)\s+(?P<p>sacerdotis\s+Heliopoleos)"), "sacerdos Heliopoleos"),
    # Genealogias restantes (decisão do usuário, 2026-11-20, REVISAO_GENEALOGIAS.md dúvida 2): ofícios de 4:20-22 por
    # relativa/pronome colado ao nome; não é povo nem pessoa (fora do PATER_GENTIS).
    ("Jabel", re.compile(r"(?P<n>Jabel),\s+(?P<p>qui\s+fuit\s+pater\s+habitantium\s+in\s+tentoriis,\s+atque\s+"
                         r"pastorum)"), "pater habitantium in tentoriis atque pastorum"),
    ("Jubal", re.compile(r"(?P<n>Jubal):\s+(?P<p>ipse\s+fuit\s+pater\s+canentium\s+cithara\s+et\s+organo)"),
     "pater canentium cithara et organo"),
    ("Tubalcain", re.compile(r"(?P<n>Tubalcain),\s+(?P<p>qui\s+fuit\s+malleator\s+et\s+faber\s+in\s+cuncta\s+opera"
                             r"\s+(?:æ|ae)ris\s+et\s+ferri)"), "malleator et faber in cuncta opera æris et ferri"),
    # Gn 14 (decisão do usuário, 2026-11-26, REVISAO_GN14.md dúvida 2, opção B): «Thadal rex gentium» (14:1) e «Thadal
    # regem Gentium» (14:9): «gentium» = «das nações», não é lugar nem povo determinado -> só o título literal, sem REX_DE.
    ("Thadal", re.compile(r"(?P<n>Thadal)\s+(?P<p>(?:rex|regem)\s+[Gg]entium)"), "rex gentium"),
    # Gn 14, passo 3 (2026-11-26): 14:18 «Melchisedech rex Salem, proferens panem et vinum, erat enim sacerdos Dei
    # altissimi» — o papel não está colado ao nome; o molde fica no mesmo versículo, do nome até «Dei altissimi».
    ("Melchisedech", re.compile(r"(?P<n>Melchisedech)\s+rex\s+Salem,\s+proferens\s+panem\s+et\s+vinum,\s+erat\s+"
                                r"enim\s+(?P<p>sacerdos\s+Dei\s+altissimi)"), "sacerdos Dei altissimi"),
]


def _ref(verso, metadata):
    m = re.match(r"\s*(\d{1,3})\b", verso)
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}" if metadata and m else None


def extract_papel(text, metadata=None):
    saida, vistos = [], set()
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref = _ref(verso, metadata)
        for canonico, rx, valor in PAPEIS:
            for m in rx.finditer(verso):
                if lexico_no(m.group("n")) != canonico:
                    continue
                entidade = resolver(canonico, ref) if ref else canonico
                if not entidade or (entidade, m.group(0)) in vistos:
                    continue
                vistos.add((entidade, m.group(0)))
                saida.append({"entidade": entidade, "atributo": "papel", "valor": valor, "evidence": m.group(0),
                              "modalidade": modalidade(verso, m.start(), m.end()),
                              "detalhes": {"papel_literal": " ".join(m.group("p").split())}})
    return saida
