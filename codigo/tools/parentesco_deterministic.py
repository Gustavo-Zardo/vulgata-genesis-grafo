#!/usr/bin/env python3
"""Parentesco explícito (decisão do usuário, 2026-11-10): filha, irmão, irmã, pai.

Relações próprias (X é <parentesco> de Y), só com os DOIS nomes explícitos no
mesmo versículo e moldes fechados (aposição sem pronome):
  FILIA_DE   "X filia Y" / "X <verbo>, filia Y"             (11:29 Melcha filia Aran; 24:15 Rebecca … filia Bathuel)
  FRATER_DE  "X frater|fratris|fratri Y" (sem vírgula)       (24:15 Nachor fratris Abraham; 22:23 Nachor fratri Abrahæ)
             "Habebat [autem] Y fratrem nomine X"            (24:29 Laban, irmão de Rebecca)
  SOROR_DE   "Soror [vero] Y, X"                              (4:22 Noëma, irmã de Tubalcain)
  PATER_DE   "X ipse est pater Y" / "X, pater|patris Y [, et patris Z]"  (9:18, 9:22 Cham; 11:29 Aran)
Nomes pelo léxico automático (tools/lexico.py, 2026-11-10: formas oblíquas -> nominativo);
homônimos por tools/pessoas.py.
Fica FORA (PENDENCIAS.md): pronomes ("fratrem suum", "patrem suum", "Soror mea est"),
"Filia sum Bathuelis" (24:24, sujeito "Quæ"), ablativo "Heber, fratre Japheth" (10:21:
concorda com Sem, adjacência erraria), "Mambre Amorrhæi, fratris Escol" (14:13: Mambre
pessoa x lugar), povos ("pater Moabitarum", "patrem Syrorum") e "filii Melchæ" (filius).
"""

import re

try:
    from tools.lexico import no as lexico_no
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.pessoas import nome_exibicao, resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import no as lexico_no
    from nomes_latinos import FIM_NOME, NOME
    from pessoas import nome_exibicao, resolver
    from vulgata_ref import spans_versiculos


# Nomes: léxico automático (tools/lexico.py, 2026-11-10) no lugar do dicionário próprio; o molde
# (aposição de parentesco) diz que a ocorrência é pessoa.
N = rf"(?:{NOME}){FIM_NOME}"

MOLDES = [
    # (tipo, regex, grupo do X, grupo do Y)
    ("FILIA_DE", re.compile(rf"(?P<x>{N})(?:\s+[a-z]+,)?\s+filia\s+(?P<y>{N})"), "x", "y"),
    ("FRATER_DE", re.compile(rf"(?P<x>{N})\s+(?:frater|fratris|fratri)\s+(?P<y>{N})"), "x", "y"),
    ("FRATER_DE", re.compile(rf"[Hh]abebat\s+(?:autem\s+)?(?P<y>{N})\s+fratrem\s+nomine\s+(?P<x>{N})"), "x", "y"),
    ("SOROR_DE", re.compile(rf"[Ss]oror\s+(?:vero\s+)?(?P<y>{N}),\s+(?P<x>{N})"), "x", "y"),
    ("PATER_DE", re.compile(rf"(?P<x>{N})(?:\s+ipse\s+est|,)\s+(?:pater|patris)\s+(?P<y>{N})"), "x", "y"),
]
# Continuação de PATER_DE: "…, patris Melchæ, et patris Jeschæ"
CONTINUACAO_PATER = re.compile(rf"\s*,?\s+et\s+patris\s+(?P<y>{N})")


def _ref(verso, metadata):
    if not metadata:
        return None
    m = re.match(r"\s*(\d{1,3})\b", verso)
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}" if m else None


def _no(bruto, ref):
    nome = lexico_no(bruto)
    return resolver(nome, ref) if nome else None


def extract_parentesco(text: str, metadata: dict | None = None) -> list[dict]:
    rels, vistos = [], set()

    def emitir(tipo, x, y, ini_ev, fim_ev):
        if not x or not y or x == y:
            return
        evidencia = text[ini_ev:fim_ev].strip()
        chave = (x, tipo, y, evidencia)
        if chave in vistos:
            return
        vistos.add(chave)
        rel = {"source": x, "relationship": tipo, "target": y, "evidence": evidencia, "modalidade": "narrada"}
        attrs = {}
        if x != nome_exibicao(x):
            attrs["origem_exibicao"] = nome_exibicao(x)
        if y != nome_exibicao(y):
            attrs["destino_exibicao"] = nome_exibicao(y)
        if attrs:
            rel["atributos"] = attrs
        rels.append(rel)

    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref = _ref(verso, metadata)
        for tipo, regex, gx, gy in MOLDES:
            for m in regex.finditer(verso):
                x, y = _no(m.group(gx), ref), _no(m.group(gy), ref)
                emitir(tipo, x, y, ini + m.start(), ini + m.end())
                if tipo == "PATER_DE":
                    pos = m.end()
                    while (c := CONTINUACAO_PATER.match(verso, pos)):
                        emitir(tipo, x, _no(c.group("y"), ref), ini + m.start(), ini + c.end())
                        pos = c.end()
    return rels


def derive_relationships(relacoes):
    return list(relacoes)


def _por_tipo(tipo):
    return lambda text, metadata=None: [r for r in extract_parentesco(text, metadata) if r["relationship"] == tipo]


extract_filia = _por_tipo("FILIA_DE")
extract_frater = _por_tipo("FRATER_DE")
extract_soror = _por_tipo("SOROR_DE")
extract_pater = _por_tipo("PATER_DE")
