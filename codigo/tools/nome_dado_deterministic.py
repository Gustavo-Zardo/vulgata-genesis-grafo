#!/usr/bin/env python3
"""Atributo de entidade `nome_dado` — nome dado a uma pessoa por agente humano, em outra língua, quando o texto da
Vulgata traduz o SENTIDO e não traz o nome original (decisão do usuário, 2026-11-11). NÃO é RENAMED nem nó novo.

Único caso, molde específico e ancorado:
  41:45 «Vertitque nomen ejus, et vocavit eum, lingua ægyptiaca, Salvatorem mundi»
  âncora no versículo anterior, 41:44: «Dixit quoque rex ad Joseph: Ego sum Pharao»
  -> ejus/eum = Joseph (o "ad X" da âncora); agente = Pharao (homônimo por título, Pharao@Gen37:36).
Sem a âncora no versículo imediatamente anterior, o pronome não é resolvido e nada é gerado.
Valor = sentido traduzido pelo texto, no nominativo (tabela explícita: «Salvatorem mundi» -> "Salvator mundi");
detalhes: agente, lingua, sentido_literal, nota (o nome egípcio original não aparece na Vulgata), âncora.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

try:
    from tools.lexico import no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.pessoas import resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import no as lexico_no
    from modalidade_texto import modalidade
    from nomes_latinos import FIM_NOME, NOME
    from pessoas import resolver
    from vulgata_ref import spans_versiculos

ROOT = Path(__file__).resolve().parent.parent
VERSICULOS = ROOT / "ingestao" / "versiculos_biblia.json"
N = rf"(?:{NOME}){FIM_NOME}"
MOLDE = re.compile(r"[Vv]ertitque\s+nomen\s+ejus,\s+et\s+vocavit\s+eum,\s+lingua\s+(?P<lingua>[a-zæœ]+),\s+"
                   r"(?P<sentido>Salvatorem\s+mundi)")
ANCORA = re.compile(rf"[Dd]ixit(?:que)?(?:\s+quoque)?\s+rex\s+ad\s+(?P<x>{N})\s*:\s*Ego\s+sum\s+(?P<titulo>Pharao)")
SENTIDOS = {"Salvatorem mundi": "Salvator mundi"}   # forma do texto -> nominativo
NOTA = ("o nome egípcio original não aparece na Vulgata; o texto traduz o sentido do nome dado pelo faraó "
        "(«lingua ægyptiaca»)")


@lru_cache(maxsize=1)
def _edicao():
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
    return {(v["livro"], v["capitulo"], v["versiculo"]): v["texto"] for v in dados}


def extract_nome_dado(text, metadata=None):
    saida = []
    if not metadata:
        return saida
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        num = re.match(r"\s*(\d{1,3})\b", verso)
        if not num:
            continue
        numero = int(num.group(1))
        for m in MOLDE.finditer(verso):
            anterior = _edicao().get((metadata["book"], metadata["chapter"], numero - 1), "")
            a = ANCORA.search(anterior)
            if not a:
                continue   # pronome sem âncora: não resolve
            ref_ancora = f"{metadata['book']} {metadata['chapter']}:{numero - 1}"
            pessoa = lexico_no(a.group("x"), "persona")
            pessoa = resolver(pessoa, ref_ancora) if pessoa else None
            agente = resolver(a.group("titulo"), ref_ancora)
            if not pessoa or not agente:
                continue
            literal = " ".join(m.group("sentido").split())
            saida.append({"entidade": pessoa, "atributo": "nome_dado", "valor": SENTIDOS[literal],
                          "evidence": m.group(0), "modalidade": modalidade(verso, m.start(), m.end()),
                          "detalhes": {"agente": agente, "lingua": m.group("lingua"), "sentido_literal": literal,
                                       "nota": NOTA, "ancora_referencia": ref_ancora,
                                       "ancora_evidencia": " ".join(a.group(0).split())}})
    return saida
