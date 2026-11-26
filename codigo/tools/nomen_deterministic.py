#!/usr/bin/env python3
"""Nomeação de lugar e de filho (decisão do usuário, 2026-11-10).

NOMEN_LOCI (atributo do nó do LUGAR, canal atributos_entidade): o texto diz que um
lugar recebeu um nome. O referente é sempre demonstrativo/pronominal ("locus ille",
"urbis illius", "puteum illum", "ejus") e a D2 proíbe nó descritivo, por isso o fato
fica como atributo do nó com o NOME dado:
  "vocatus|vocatum est [nomen] <referente> N"     (11:9 Babel, 19:22 Segor, 21:31 Bersabee)
  "Appellavit[que] <referente>[,] N"              (16:14 Puteum viventis…, 22:14 Dominus videt)
  "<referente>, cujus nomen est N"                (24:62 Viventis et videntis)
Detalhes literais: referente_literal, verbo, agente (vazio: o texto não nomeia o agente
nesses versículos). Nomes por dicionário explícito. Fora (PENDENCIAS.md): 4:17 (cidade
"Henoch" x pessoas Henoch), equivalências "X, ipsa/quæ est Y" (nome alternativo).
"""

import re

try:
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from vulgata_ref import spans_versiculos


# Nome literal -> nó do lugar
LUGARES = {
    "Babel": "Babel", "Segor": "Segor", "Bersabee": "Bersabee",
    "Puteum viventis et videntis me": "PuteusViventisEtVidentisMe",
    "Dominus videt": "DominusVidet", "Viventis et videntis": "ViventisEtVidentis",
}
NOME_LUGAR = "|".join(sorted((re.escape(n) for n in LUGARES), key=len, reverse=True))
REFERENTE = r"(?:nomen\s+)?(?:locus\s+ille|loci\s+illius|urbis\s+illius|puteum\s+illum|ejus)"

MOLDES_LOCI = [
    re.compile(rf"(?P<verbo>vocat(?:us|um)\s+est)\s+(?P<ref>{REFERENTE})\s+(?P<n>{NOME_LUGAR})(?![a-zæœ])"),
    re.compile(rf"(?P<verbo>[Aa]ppellavit(?:que)?)\s+(?P<ref>{REFERENTE}),?\s+(?P<n>{NOME_LUGAR})(?![a-zæœ])"),
    re.compile(rf"(?P<ref>puteum),\s+cujus\s+(?P<verbo>nomen\s+est)\s+(?P<n>{NOME_LUGAR})(?![a-zæœ])"),
]


def extract_nomen_loci(text: str, metadata: dict | None = None) -> list[dict]:
    saida, vistos = [], set()
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        for regex in MOLDES_LOCI:
            for m in regex.finditer(verso):
                nome = " ".join(m.group("n").split())
                evidencia = text[ini + m.start():ini + m.end()].strip()
                if (nome, evidencia) in vistos:
                    continue
                vistos.add((nome, evidencia))
                saida.append({
                    "entidade": LUGARES[nome], "atributo": "nomen_loci", "valor": nome,
                    "evidence": evidencia, "modalidade": "narrada",
                    "detalhes": {"referente_literal": " ".join(m.group("ref").split()),
                                 "verbo": " ".join(m.group("verbo").split()), "agente": ""},
                })
    return saida


# ---------------------------------------------------------------------------
# NOMINAVIT (relação, 2026-11-10): X deu nome ao filho Y — agente EXPLÍCITO no
# mesmo versículo, narrado no passado. O destino é o nó da pessoa nomeada (Isaac),
# não um nó "filho" (D2 continua valendo para nós descritivos).
#   "Vocavit[que] X nomen filii sui, <oração>, Y"                       (21:3)
#   versículo em molde de genealogia "Vixit X … et genuit …, vocavitque nomen ejus Y"  (5:3)
# Fora (PENDENCIAS.md): sujeito elíptico (4:25 é a mulher que nomeia; 5:29; 5:2),
# relativas (4:26 "quem vocavit", 16:15 "qui vocavit"), major/minor sem nó (19:37-38),
# futuro/ordem ("vocabis", 16:11, 17:19).
# ---------------------------------------------------------------------------
try:
    from tools.genuit_deterministic import PADRAO_SUJEITO
except ImportError:
    from genuit_deterministic import PADRAO_SUJEITO

# Nomes de agente e filho: léxico automático (tools/lexico.py, 2026-11-10) no lugar dos dicionários
# próprios; homônimos (tools/pessoas.HOMONIMOS) não entram aqui (sem resolução de passagem neste molde).
try:
    from tools.lexico import no as lexico_no
    from tools.nomes_latinos import NOME as _NOME
    from tools.pessoas import HOMONIMOS as _HOMONIMOS
except ImportError:
    from lexico import no as lexico_no
    from nomes_latinos import NOME as _NOME
    from pessoas import HOMONIMOS as _HOMONIMOS
_AG = _NOME
_FI = _NOME


def _pessoa(bruto):
    nome = lexico_no(bruto)
    return None if not nome or nome in _HOMONIMOS else nome

MOLDE_FILII_SUI = re.compile(
    rf"(?P<verbo>[Vv]ocavit(?:que)?)\s+(?P<x>{_AG})\s+nomen\s+filii\s+sui,\s+[^.;:]*?,\s+(?P<y>{_FI})(?![a-zæœë])")
MOLDE_NOMEN_EJUS = re.compile(rf"\bgenuit\b[^.;]*?,?\s+(?P<verbo>vocavit(?:que)?)\s+nomen\s+ejus\s+(?P<y>{_FI})(?![a-zæœë])")


def extract_nominavit(text: str, metadata: dict | None = None) -> list[dict]:
    rels, vistos = [], set()
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        achados = [(m.group("x"), m) for m in MOLDE_FILII_SUI.finditer(verso)]
        sujeito = PADRAO_SUJEITO.match(verso)
        if sujeito:
            nome = sujeito.group("s1") or sujeito.group("s2")
            achados += [(nome, m) for m in MOLDE_NOMEN_EJUS.finditer(verso)]
        for bruto_x, m in achados:
            x, y = _pessoa(bruto_x), _pessoa(m.group("y"))
            if not x or not y:
                continue
            inicio = m.start() if m.re is MOLDE_FILII_SUI else verso.find(bruto_x)
            evidencia = text[ini + inicio:ini + m.end()].strip()
            if (x, y, evidencia) in vistos:
                continue
            vistos.add((x, y, evidencia))
            rels.append({"source": x, "relationship": "NOMINAVIT", "target": y, "evidence": evidencia,
                         "modalidade": "narrada",
                         "atributos": {"verbo": m.group("verbo"),
                                       "objeto_literal": "nomen filii sui" if m.re is MOLDE_FILII_SUI
                                       else "nomen ejus"}})
    return rels


def derive_relationships(relacoes):
    return list(relacoes)
