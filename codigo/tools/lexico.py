#!/usr/bin/env python3
"""Acesso ao léxico automático de nomes próprios (lexico/nomes.json) pelos detectores (2026-11-10).

Decisão do usuário: os detectores usam o léxico no lugar dos dicionários próprios de
nomes. Este módulo:
  - reconhece uma forma do texto (com trema, ligadura ou o artefato "No ¨e") como nome;
  - devolve o id do nó: forma MAIS FREQUENTE do grupo no escopo (Testamento), sem trema
    (decisão do usuário, 2026-11-10; antes: regra de nominativo -us > -a > base);
  - agrupamento por Testamento (AT/NT): os detectores consultam o do livro (padrão: AT);
  - filtra pelo tipo POSSÍVEL pedido pelo detector (persona/locus/gens): o léxico guarda os
    tipos possíveis do nome, o detector decide o da ocorrência pelo contexto do molde;
  - CANONICOS_EXPLICITOS: exceções em que o id histórico do grafo difere da regra
    (mantém Gênesis 1–24 idêntico ao resultado anterior; ver tests/test_retrato_deterministico.py).
"""

import json
import re
from functools import lru_cache
from pathlib import Path

try:
    from tools.nomes_latinos import sem_diacriticos
except ImportError:
    from nomes_latinos import sem_diacriticos

ROOT = Path(__file__).resolve().parent.parent


def _dado(no_repositorio, no_pacote):
    """Mesma regra de consulta/caminhos.dado (pacote público: codigo/ + dados/; VULGATA_DADOS)."""
    import os
    env = os.environ.get("VULGATA_DADOS")
    if env:
        return Path(env) / no_pacote
    padrao, pacote = ROOT / no_repositorio, ROOT.parent / "dados" / no_pacote
    return pacote if not padrao.exists() and pacote.exists() else padrao


ARQUIVO = _dado("lexico/nomes.json", "lexico/nomes.json")

# Forma (sem trema, espaços normalizados) -> id histórico, quando a regra do nominativo daria outro.
CANONICOS_EXPLICITOS = {
    "Sodomis": "Sodoma",   # só formas de plural no léxico (Sodomorum, Sodomis); id histórico Sodoma
    "Geraris": "Gerara",   # forma única (ablativo plural); id histórico Gerara
    "Abrahæ": "Abraham",   # dativo/genitivo de Abraham (sem "Abraha" atestado, a 1a decl. não agrupa)
    "Jeschæ": "Jescha",    # genitivo único (11:29); id histórico Jescha
    "Liæ": "Lia",          # genitivo de Lia (radical "Li" curto demais para agrupar com segurança)
    "Liam": "Lia",         # acusativo de Lia (PEPERIT, 2026-11-10)
    "Putiphari": "Putiphar",  # dativo de Putiphar (37:36); Putiphare continua distinto (papel, 2026-11-11)
    # Revisão dos apelidos (usuário, 2026-11-14): formas que o léxico não agrupou (3a decl. / plural)
    "Pharaonem": "Pharao", "Pharaoni": "Pharao",
    "Sodomorum": "Sodoma",
    # Manasses com nó no v12 (2026-11-14): flexões de Gênesis 48:1-20, 50:22 (o filho de José), senão a consulta trata
    # «Manassen» × «Manasses» como nomes parecidos de pessoas diferentes
    "Manassen": "Manasses", "Manasse": "Manasses",
    # Gn 36 (decisão do usuário, 2026-11-17, dúvida 1): «Anæ» (36:2, 36:14, 36:18) é o genitivo de Ana; o léxico o
    # deixava como entrada própria
    "Anæ": "Ana",
    # Povo dos filisteus (dúvida 12): «Palæstinorum» (genitivo plural, o léxico o dava como indeterminado) -> nó Palaestini
    "Palæstinorum": "Palaestini",
    # Gn 14 (decisões do usuário, 2026-11-26, REVISAO_GN14.md dúvidas 5 e 6): o mesmo rei Amraphel é «rex Senaar» (14:1)
    # e «regem Sennaar» (14:9) -> um nó Sennaar (a forma mais frequente); «Ponti» (só genitivo no AT) -> Pontus;
    # «Elamitarum» (só genitivo) -> Elamitae, nominativo plural como Moabitae/Ammonitae. Evidência continua literal.
    "Senaar": "Sennaar",
    "Ponti": "Pontus",
    "Elamitarum": "Elamitae",
}
# Grupo do léxico (forma mais frequente) -> id histórico do grafo (Gen 1–24 idêntico, 2026-11-10).
GRUPOS_HISTORICOS = {
    "Ægypti": "Ægyptus",   # forma mais frequente é o genitivo; o nó do grafo sempre foi Ægyptus
    "Sidonem": "Sidon",
    # Mulheres cujo grupo tem como forma mais frequente um caso oblíquo (PEPERIT, 2026-11-10): id = nominativo.
    "Hevam": "Heva",       # nó histórico Heva (T07-B, Gen 3:20)
    "Romam": "Roma",       # 22:24 "nomine Roma"
    "Ceturam": "Cetura",   # 25:1 só "Ceturam"; nominativo de 1a decl. (como Jeschæ -> Jescha)
    "Zelphæ": "Zelpha",    # 30:9 "Zelpham", 30:10 "Zelpha", genitivos 30:9/35:26/37:2
    "Ephratam": "Ephrata", # lugar (35:16, 35:19, 48:7); nominativo "Ephrata" atestado (SEPULTUS_IN, 2026-11-11)
    # Revisão dos apelidos (2026-11-14): grupo cuja forma mais frequente é oblíqua; id = nó histórico do grafo
    "Sodomam": "Sodoma",   # Sodomam/Sodoma/Sodomæ
    "Geraræ": "Gerara",    # Geraræ/Gerara/Geraram
    # Gn 14 (2026-11-26, REVISAO_GN14.md): cidades de 14:2 cuja forma mais frequente é o genitivo; id = nominativo atestado
    "Gomorrhæ": "Gomorrha",  # Gomorrhæ/Gomorrham/Gomorrha
    "Adamæ": "Adama",        # Adamæ/Adama/Adamam (não confundir com Adam)
}
# Formas que o léxico não captura (só aparecem logo após ":" — início de fala/lista): forma -> (id, tipos).
FORMAS_EXTRAS = {}  # "Us" (10:23) agora vem do léxico com origem "lista" (2026-11-10)


def chave(forma):
    return sem_diacriticos(" ".join(str(forma).split()))


@lru_cache(maxsize=1)
def _indice():
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    idx = {}
    for entrada in dados["nomes"]:
        for forma in entrada["formas"]:
            idx.setdefault((entrada.get("testamento", "AT"), chave(forma)), entrada)
    return idx


def entrada(forma, testamento="AT"):
    return _indice().get((testamento, chave(forma)))


def nominativo(ent):
    formas = sorted(ent["formas"], key=lambda f: (-ent["formas"][f], f))
    for terminacao in ("us", "a"):
        cands = [f for f in formas if f.endswith(terminacao) and len(f) > len(terminacao) + 1]
        if cands:
            return min(cands, key=len)
    base = [f for f in formas if all(g.startswith(f) for g in formas)]
    if base:
        if len(formas) == 1 and base[0].endswith("æ") and len(base[0]) > 3:
            return base[0][:-1] + "a"  # genitivo de 1ª declinação sem nominativo atestado: Jeschæ -> Jescha
        return base[0]
    return formas[0]


def tipo_predominante(ent):
    """Tipo com mais contextos no léxico (empate -> None)."""
    c = ent.get("contexto") or {}
    if not c:
        return None
    ordem = sorted(c.items(), key=lambda kv: -kv[1])
    if len(ordem) > 1 and ordem[0][1] == ordem[1][1]:
        return None
    return ordem[0][0]


def no(forma, tipo=None, predominante=False, testamento="AT"):
    """Id do nó para a forma do texto, ou None se não é nome do léxico (ou se o tipo pedido
    não está entre os possíveis). predominante=True: exige que o tipo pedido seja o
    predominante do nome (usado pelos detectores que ESCOLHEM sujeito/lugar entre vários
    nomes da frase; nos moldes fixos o próprio molde decide o tipo da ocorrência)."""
    k = chave(forma)
    if k in CANONICOS_EXPLICITOS:
        return CANONICOS_EXPLICITOS[k]
    if k in FORMAS_EXTRAS:
        ident, tipos = FORMAS_EXTRAS[k]
        return ident if not tipo or tipo in tipos else None
    ent = entrada(forma, testamento)
    if ent is None:
        return None
    if tipo and tipo not in ent.get("tipos_possiveis", []) and "indeterminado" not in ent.get("tipos_possiveis", []):
        return None
    if tipo and predominante:
        dom = tipo_predominante(ent)
        if dom != tipo and not (dom is None and predominante != "estrito"):
            return None  # "estrito": empate não serve (sujeito); True: empate serve (lugar)
    return GRUPOS_HISTORICOS.get(ent["nome"], chave(ent["nome"]))


# Nomes divinos (decisão do usuário, 2026-11-10): Deus/Dominus NUNCA são lugar, mesmo que o léxico dê "locus" como
# tipo predominante a uma forma ("ad Deum" conta como contexto de lugar). Lista explícita de formas do texto.
FORMAS_DIVINAS = {"Deus", "Dei", "Deo", "Deum", "Dominus", "Domini", "Domino", "Dominum", "Domine"}


def eh_divino(forma):
    return chave(forma) in FORMAS_DIVINAS


def eh_nome(forma, tipo=None):
    return no(forma, tipo) is not None
