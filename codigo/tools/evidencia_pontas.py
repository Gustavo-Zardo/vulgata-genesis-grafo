#!/usr/bin/env python3
"""Evidência por PONTA (origem e destino) de cada relação (decisão do usuário, 2026-11-10).

Para cada ponta, um trecho LITERAL da edição em que uma forma do nó aparece, com a referência do versículo:
  {"forma": "Hevam", "referencia": "Genesis 4:1", "evidencia": "…", "fonte": "evidencia_relacao" | …}

Ordem de busca (a primeira que achar):
  1. a evidência da própria relação ("evidencia_relacao");
  2. as evidências por ponta que o detector já guarda nos atributos ("atributo_detector": evidencia_nomeador,
     evidencia_mae, evidencia_filho, evidencia_nomeacao, com a referência correspondente);
  3. o(s) versículo(s) da relação ("versiculo");
  4. até 2 versículos ANTES, no mesmo capítulo ("versiculo_anterior": sujeito elíptico, ex. Deus em Gen 1:5);
  5. o versículo seguinte ("versiculo_seguinte": nomeação no versículo após o parto).
Formas do nó: nomes pelo léxico automático (todas as formas cujo id, via tools/lexico.py + homônimos, é o nó);
nós comuns/compostos por tabela EXPLÍCITA (FORMAS_EXPLICITAS), sem regra genérica de declinação.
Texto: ingestao/versiculos_biblia.json (edição Tweedale). Nada é inferido: a ponta sem forma literal fica vazia
e a checagem (tools/checar_pontas.py) acusa.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

try:
    from tools.lexico import ARQUIVO as LEXICO, no as lexico_no
    from tools.nomes_latinos import FIM_NOME, NOME, sem_diacriticos
    from tools.pessoas import resolver
    from tools.residencia_deterministic import COMPOSTOS
    from tools.vulgata_ref import parse_ref
except ImportError:
    from lexico import ARQUIVO as LEXICO, no as lexico_no
    from nomes_latinos import FIM_NOME, NOME, sem_diacriticos
    from pessoas import resolver
    from residencia_deterministic import COMPOSTOS
    from vulgata_ref import parse_ref

ROOT = Path(__file__).resolve().parent.parent
VERSICULOS = ROOT / "ingestao" / "versiculos_biblia.json"

# Nó (id sem '@') -> formas literais do texto que o designam. Só para nós que não são nomes do léxico
# (comuns, compostos) ou cuja forma no texto o léxico não liga ao id. Cada forma foi conferida no texto.
FORMAS_EXPLICITAS = {
    "Deus": ["Deus", "Dominus Deus", "Dominus", "Deo excelso"],   # «Deo excelso» só na fala de 14:19 (2026-11-19)
    "Lux": ["lux", "lucem"],
    "Diem": ["Diem"],
    "Tenebræ": ["tenebras", "tenebræ"],
    "Noctem": ["Noctem"],
    "Firmamentum": ["firmamentum"],
    "Cælum": ["cælum", "Cælum"],
    "Terra": ["terra", "terram", "Terram"],
    "Arida": ["arida", "aridam"],
    "CongregationesAquarum": ["congregationesque aquarum", "congregationes aquarum"],
    "Maria": ["Maria"],
    "Luminaria": ["luminaria"],
    "Stellae": ["stellas"],   # 1:16 «et stellas» (decisão do usuário, 2026-11-14)
    "Herba": ["herbam"],
    "Lignum": ["lignum"],
    "CeteGrandia": ["cete grandia"],
    "Aquæ": ["aquæ"],
    "AnimaVivens": ["animam viventem"],
    "BestiaeTerrae": ["bestias terræ"],
    "Homo": ["hominem"],
    "Paradisus": ["paradisum"],
    "Mulier": ["mulierem", "uxoris suæ"],
    "Heva": ["Heva", "Hevam"],
    "TunicaePelliceae": ["tunicas pelliceas"],
    "AnimantiaTerrae": ["animantibus terræ"],
    # objetos coordenados da criação (decisão 3, 2026-11-14): 1:21, 1:25, 2:19, 2:9
    "Volatile": ["volatile"],
    "Jumenta": ["jumenta"],
    "ReptileTerrae": ["reptile terræ", "reptilia"],   # 1:24 «reptilia» (ordem) = 1:25 «omne reptile terræ»
    "ReptileAnimaeViventis": ["reptile animæ viventis"],   # 1:20 (ordem «Producant aquæ»)
    "VolatiliaCaeli": ["volatilibus cæli"],
    "LignumVitae": ["lignum etiam vitæ"],
    "LignumScientiaeBoniEtMali": ["lignumque scientiæ boni et mali"],
    "Altare": ["altare"],
    "UrChaldaeorum": ["Ur Chaldæorum"],
    "SpeluncaDuplex": ["spelunca agri duplici", "spelunca duplici", "speluncam duplicem"],   # SEPULTUS_IN (23:19)
    # povos de PATER_GENTIS (genealogias, 2026-11-20): forma do texto que o léxico não liga ao nominativo plural
    "Gergesæi": ["Gergesæum"], "Hevæi": ["Hevæum"], "Aracæi": ["Aracæum"], "Sinæi": ["Sinæum"], "Aradii": ["Aradium"],
    "Samaræi": ["Samaræum"], "Amathæi": ["Amathæum"], "Moabitae": ["Moabitarum"], "Ammonitae": ["Ammonitarum"],
}


@lru_cache(maxsize=1)
def _edicao():
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
    return {(v["livro"], v["capitulo"], v["versiculo"]): v["texto"] for v in dados}


@lru_cache(maxsize=1)
def _formas_do_lexico():
    """id do nó -> formas do texto (léxico AT)."""
    dados = json.loads(LEXICO.read_text(encoding="utf-8"))
    por_id = {}
    for entrada in dados["nomes"]:
        if entrada.get("testamento", "AT") != "AT":
            continue
        for forma in entrada["formas"]:
            ident = lexico_no(forma)
            if ident:
                por_id.setdefault(ident, set()).add(forma)
    for forma, ident in COMPOSTOS.items():
        por_id.setdefault(ident.split("@")[0], set()).add(forma)
    return por_id


def formas_do_no(ident):
    base = str(ident).split("@")[0]
    formas = set(FORMAS_EXPLICITAS.get(base, []))
    formas |= _formas_do_lexico().get(base, set())
    formas |= _formas_do_lexico().get(ident, set())
    if not formas:
        formas.add(base)
    return formas


def _regex_forma(forma):
    """Regex literal tolerante só a trema/ligadura (as formas do léxico vêm sem trema)."""
    partes = []
    for ch in sem_diacriticos(forma):
        if ch == " ":
            partes.append(r"\s+")
        elif ch.lower() in "eiu":
            partes.append({"e": "[eëEË]", "i": "[iïIÏ]", "u": "[uüUÜ]"}[ch.lower()])
        else:
            partes.append(re.escape(ch))
    return r"(?<![\wæœÆŒ])" + "".join(partes) + r"(?:que)?(?![\wæœÆŒ])"  # aceita o enclítico "-que"


def achar_forma(ident, texto, ref=None):
    """(início, fim, forma literal) da primeira forma do nó no texto (preferindo a mais longa), ou None.
    Com `ref`, também vale um nome que o resolvedor de homônimos liga ao nó naquela passagem
    (ex.: "Israël" em 46:1 -> Jacob)."""
    melhor = None
    if ref:
        for m in re.finditer(rf"(?:{NOME}){FIM_NOME}", texto or ""):
            nome = lexico_no(m.group(0))
            if nome and nome != str(ident).split("@")[0] and resolver(nome, ref) == ident:
                melhor = (m.start(), m.end(), m.group(0))
                break
    for forma in sorted(formas_do_no(ident), key=len, reverse=True):
        m = re.search(_regex_forma(forma), texto or "", re.IGNORECASE if forma[:1].islower() else 0)
        if m and (melhor is None or m.start() < melhor[0]) and _mesmo_no(m.group(0), ident, ref):
            melhor = (m.start(), m.end(), m.group(0))
    return melhor


def _mesmo_no(forma, ident, ref):
    """A forma achada designa o nó naquela passagem? Palavra comum (fora do léxico) ou nome cujo
    homônimo resolvido é o próprio nó (ou id sem '@' gravado antes do registro do homônimo)."""
    if forma in FORMAS_EXPLICITAS.get(str(ident).split("@")[0], ()):
        return True   # forma da tabela explícita do próprio nó (povos de PATER_GENTIS, 2026-11-20: «Gergesæum»)
    nome = lexico_no(re.sub(r"que$", "", forma)) or lexico_no(forma)
    if not ref or not nome:
        return True
    resolvido = resolver(nome, ref)
    return resolvido is None or resolvido == ident or resolvido.split("@")[0] == ident


def _trecho(texto, ini, fim):
    """Oração em torno da forma (entre pontuações fortes), literal."""
    a = max([0] + [m.end() for m in re.finditer(r"[.;:]", texto[:ini])])
    b = re.search(r"[.;:]", texto[fim:])
    return texto[a:fim + b.start() if b else len(texto)].strip()


def _versiculos(ref):
    livro, cap, ini, fim = parse_ref(ref)
    return livro, cap, ini, fim


def ponta(ident, relacao, lado):
    """Evidência literal da ponta `lado` ('origem'|'destino') ou None."""
    refs = relacao.get("referencias_versiculo") or []
    for ev in relacao.get("evidencias") or [relacao.get("evidence", "")]:
        achado = achar_forma(ident, ev, refs[0] if refs else None)
        if achado:
            return {"forma": achado[2], "referencia": refs[0] if refs else None, "evidencia": ev,
                    "fonte": "evidencia_relacao"}
    attrs = relacao.get("atributos") or {}
    for chave_ev, chave_ref in (("evidencia_nomeador", "referencia_nomeador"),
                                ("evidencia_mae", "referencia_mae"), ("evidencia_filho", "referencia_filho"),
                                ("evidencia_nomeacao", "referencia_nomeacao"),
                                ("evidencia_cabecalho", "referencia_cabecalho"),   # reis de Edom, 36:31 (2026-11-17)
                                ("evidencia_ancora", "referencia_ancora")):   # sujeito elíptico/pronome (patriarcas)
        ev = attrs.get(chave_ev)
        achado = achar_forma(ident, ev, attrs.get(chave_ref)) if ev else None
        if achado and attrs.get(chave_ref):
            return {"forma": achado[2], "referencia": attrs[chave_ref], "evidencia": ev, "fonte": "atributo_detector"}
    if not refs:
        return None
    livro, cap, ini, fim = _versiculos(refs[0])
    edicao = _edicao()
    ordem = [(v, "versiculo") for v in range(ini, fim + 1)]
    ordem += [(ini - k, "versiculo_anterior") for k in (1, 2) if ini - k >= 1]
    ordem += [(fim + 1, "versiculo_seguinte")]
    for numero, fonte in ordem:
        texto = edicao.get((livro, cap, numero))
        achado = achar_forma(ident, texto, f"{livro} {cap}:{numero}") if texto else None
        if achado:
            return {"forma": achado[2], "referencia": f"{livro} {cap}:{numero}",
                    "evidencia": _trecho(texto, achado[0], achado[1]), "fonte": fonte}
    return None


def pontas_da_relacao(relacao):
    """{"origem": ponta|None, "destino": ponta|None} para uma relação normalizada (origem/destino/evidencias)."""
    return {"origem": ponta(relacao["origem"], relacao, "origem"),
            "destino": ponta(relacao["destino"], relacao, "destino")}


def ponta_valida(p):
    """Ponta com forma literal dentro da evidência e evidência literal no versículo citado da edição."""
    if not p or not p.get("referencia") or not p.get("evidencia"):
        return False
    if p["forma"] not in p["evidencia"]:
        return False
    try:
        livro, cap, ini, fim = _versiculos(p["referencia"])
    except ValueError:
        return False
    texto = " ".join(_edicao().get((livro, cap, v), "") for v in range(ini, fim + 1))
    norm = lambda s: " ".join(sem_diacriticos(s).split())  # noqa: E731 (espaços/trema do índice antigo)
    return norm(p["evidencia"]) in norm(texto) or _evidencia_de_varios_versiculos(p["evidencia"], livro, cap, ini)


def _evidencia_de_varios_versiculos(ev, livro, cap, ini):
    """Evidência que atravessa o marcador de versículo (ex.: '… 11 dixit …'): confere tirando os números."""
    norm = lambda s: " ".join(sem_diacriticos(s).split())  # noqa: E731
    texto = " ".join(f"{v} {_edicao().get((livro, cap, v), '')}" for v in range(max(1, ini - 1), ini + 3))
    return norm(ev) in norm(texto)
