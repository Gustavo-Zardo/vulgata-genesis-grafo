#!/usr/bin/env python3
"""Residência e deslocamento (decisão do usuário, 2026-11-10: ampliar HABITAVIT_IN).

  HABITAVIT_IN  X habitavit|moratus est|peregrinatus est  in|juxta  L
  MIGRAVIT_AD   X (descendit|ascendit|pertransivit|perrexit|venit|ingressus est/esset…) in|ad|usque ad  L  (destino)
                "ingressus est/esset X L" também com acusativo sem preposição (Segor, Ægyptum)
  MIGRAVIT_DE   X (ascendit|descendit|egressus est|egrederetur…) de  L           (origem)

Sujeito: pessoa do dicionário logo DEPOIS do verbo ("descenditque Abram"), senão a
mais próxima ANTES do verbo na mesma frase (até "." ou ";"), mas NA MESMA ORAÇÃO
(decisão do usuário, 2026-11-10): pessoa dentro de outra oração (cum/cumque/postquam/
ut/quando ou relativo, até a vírgula) não conta — "Cumque dimisisset eum Isaac, profectus
venit…" (28:5) não dispara; verbo em oração com cum/postquam/ut sem sujeito explícito
nela não dispara ("erat Abram cum egrederetur de Haran", 12:4). Verbo precedido de
relativo ("qui habitabat") não conta. Pessoa e lugar pelo léxico automático (tools/lexico.py,
2026-11-10): a pessoa precisa ter "persona" como tipo predominante (empate não serve) e o
lugar "locus" (empate serve); lugares compostos (descritor + nome) por tabela. Lugar depois da
preposição com no máximo 2 palavras minúsculas no meio ("terram usque ad locum
Sichem" não; "ad locum Sichem" sim). Verbos no singular; plural, sujeito elíptico,
local descritivo e "inter A et B" (entre dois lugares) ficam fora (PENDENCIAS.md).
Atributos literais: verbo, preposicao.
"""

import re

try:
    from tools.lexico import eh_divino, no as lexico_no
    from tools.modalidade_texto import MARCADORES
    from tools.nomes_latinos import FIM_NOME, MINUSCULAS, NOME
    from tools.pessoas import resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import eh_divino, no as lexico_no
    from modalidade_texto import MARCADORES
    from nomes_latinos import FIM_NOME, MINUSCULAS, NOME
    from pessoas import resolver
    from vulgata_ref import spans_versiculos


# Nomes de pessoa e de lugar: léxico automático (tools/lexico.py, 2026-11-10) no lugar dos dicionários
# próprios — sujeito precisa ter "persona" entre os tipos possíveis; lugar, "locus". Fica explícita só a
# tabela de LUGARES COMPOSTOS (descritor + nome), que não são nomes do léxico.
COMPOSTOS = {
    "terra Chanaan": "TerraChanaan", "terram Chanaan": "TerraChanaan",
    "convallem Mambre": "ConvallisMambre", "convalle Mambre": "ConvallisMambre",
    "locum Sichem": "Sichem@Gen12:6", "Ur Chaldæorum": "UrChaldaeorum",  # Sichem: homônimo (cidade x pessoa)
    "Puteum juramenti": "PuteusJuramenti",  # 46:1 "venit ad Puteum juramenti" (Poço do Juramento; 2026-11-10)
    # Seir como LUGAR (decisão do usuário, 2026-11-17, dúvida 6): o léxico dá "persona" como predominante (36:20-21,
    # «filii Seir»), então o monte/terra só entra por descritor explícito. 36:8 «Habitavitque Esau in monte Seir».
    "monte Seir": "Seir@Gen14:6", "montibus Seir": "Seir@Gen14:6",
    "terram Seir": "Seir@Gen14:6", "terra Seir": "Seir@Gen14:6",
}

VERBOS = {
    "HABITAVIT_IN": r"habitavit|moratus\s+est|peregrinatus\s+est",
    "MIGRAVIT_AD": r"descendit|ascendit|pertransivit|perrexit|venit|ingressus\s+(?:est|esset)",
    "MIGRAVIT_DE": r"ascendit|descendit|egressus\s+(?:est|esset)|egrederetur",
}
PREPOSICOES = {"HABITAVIT_IN": r"in|juxta", "MIGRAVIT_AD": r"in|ad|usque\s+ad", "MIGRAVIT_DE": r"de"}
# "ingressus est/esset X Segor": acusativo de lugar sem preposição (só para MIGRAVIT_AD)
SEM_PREPOSICAO = re.compile(r"ingressus\s+(?:est|esset)")

LOCAL = "|".join(sorted((re.escape(l) for l in COMPOSTOS), key=len, reverse=True)) + f"|{NOME}"
PESSOA = NOME


def _pessoa(bruto):
    return lexico_no(bruto, "persona", predominante="estrito")


def _lugar(bruto):
    if eh_divino(bruto):
        return None  # Deus/Dominus nunca é lugar (2026-11-10; Êx 19:3 «ascendit ad Deum»)
    return COMPOSTOS.get(" ".join(bruto.split())) or lexico_no(bruto, "locus", predominante=True)
RELATIVO = re.compile(r"\b(?:qui|quæ|quod|quem|quam)\s*$")
PARTICULA = r"(?:\s+(?:ergo|itaque|autem|vero|igitur|inde))?"


def _frases(verso, base):
    """[(inicio_absoluto, texto)] separadas por '.' e ';'."""
    pos = 0
    for parte in re.split(r"(?<=[.;])", verso):
        if parte.strip():
            yield base + pos, parte
        pos += len(parte)


# Decisão do usuário (2026-11-10): o sujeito tem de estar na MESMA oração do verbo.
# Oração subordinada = do subordinador até a próxima vírgula/dois-pontos (ou até o verbo).
SUBORDINADOR = re.compile(r"\b(?:[Cc]um(?:que)?|[Pp]ostquam|[Uu]t|[Qq]uando)\b")
RELATIVO_INICIO = re.compile(r"\b(?:qui|quæ|quod|quem|quam|cujus)\b")
LIMITE = re.compile(r"[,:]")


def _spans_subordinadas(frase, ate):
    """[(ini, fim)] das orações subordinadas (conjunção ou relativo) que começam antes de `ate`."""
    spans = []
    for m in list(SUBORDINADOR.finditer(frase, 0, ate)) + list(RELATIVO_INICIO.finditer(frase, 0, ate)):
        fim = LIMITE.search(frase, m.end())
        spans.append((m.start(), fim.start() if fim else len(frase)))
    return spans


def _sujeito(frase, ini_verbo, fim_verbo):
    depois = re.match(rf"(?:que)?{PARTICULA}\s+(?P<p>{PESSOA}){FIM_NOME}", frase[fim_verbo:])
    if depois and _pessoa(depois.group("p")):
        return depois.group("p")  # sujeito explícito logo após o verbo: mesma oração
    if RELATIVO.search(frase[:ini_verbo]):
        return None
    # Verbo dentro de oração com cum/cumque/postquam/ut/quando SEM sujeito explícito nela: não dispara.
    inicio_oracao = max((m.end() for m in LIMITE.finditer(frase, 0, ini_verbo)), default=0)
    sub = list(SUBORDINADOR.finditer(frase, inicio_oracao, ini_verbo))
    if sub:
        dentro = [m for m in re.finditer(rf"(?<![{MINUSCULAS}])(?P<p>{PESSOA}){FIM_NOME}",
                                         frase[sub[-1].end():ini_verbo]) if _pessoa(m.group("p"))]
        return dentro[-1].group("p") if dentro else None
    # Pessoa mais próxima antes do verbo, fora de orações subordinadas (ex.: "Cumque dimisisset eum Isaac, …").
    spans = [s for s in _spans_subordinadas(frase, ini_verbo) if s[1] <= ini_verbo]
    antes = [m for m in re.finditer(rf"(?<![{MINUSCULAS}])(?P<p>{PESSOA}){FIM_NOME}", frase[:ini_verbo])
             if not any(a <= m.start() < b for a, b in spans) and _pessoa(m.group("p"))]
    return antes[-1].group("p") if antes else None


def _ref(verso, metadata):
    if not metadata:
        return None
    m = re.match(r"\s*(\d{1,3})\b", verso)
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}" if m else None


def extrair(tipo, text, metadata=None):
    rels, vistos = [], set()
    verbo_re = re.compile(rf"\b(?:[{VERBOS[tipo][0].upper()}]?)(?:{VERBOS[tipo]})(?:que)?\b", re.I)
    for ini, fim in spans_versiculos(text):
        ref = _ref(text[ini:fim], metadata)
        for base, frase in _frases(text[ini:fim], ini):
            for v in verbo_re.finditer(frase):
                pessoa = _sujeito(frase, v.start(), v.end())
                if not pessoa:
                    continue
                resto = frase[v.end():]
                # pula "que", partícula e o sujeito posposto, se houver
                m_suj = re.match(rf"(?:que)?{PARTICULA}\s+(?P<s>{PESSOA}){FIM_NOME}", resto)
                if m_suj and not _pessoa(m_suj.group("s")):
                    m_suj = None
                desloc = m_suj.end() if m_suj else 0
                alvo = re.match(
                    rf"\s+(?P<prep>{PREPOSICOES[tipo]})\s+(?:[{MINUSCULAS}]+\s+){{0,2}}?(?P<l>{LOCAL})(?![{MINUSCULAS}])",
                    resto[desloc:])
                if not alvo and tipo == "MIGRAVIT_AD" and SEM_PREPOSICAO.fullmatch(" ".join(v.group(0).split()).lower()):
                    alvo = re.match(rf"\s+(?P<prep>)(?P<l>{LOCAL})(?![{MINUSCULAS}])", resto[desloc:])
                if not alvo:
                    continue
                lugar = _lugar(alvo.group("l"))
                origem = _pessoa(pessoa)
                origem = resolver(origem, ref) if origem else None  # homônimos (ex.: Israel -> Jacob)
                if not lugar or not origem:
                    continue
                fim_ev = v.end() + desloc + alvo.end()
                ini_ev = min(v.start(), frase.rfind(pessoa, 0, v.start()) if frase.rfind(pessoa, 0, v.start()) >= 0
                             and not m_suj else v.start())
                evidencia = frase[ini_ev:fim_ev].strip()
                chave = (origem, tipo, lugar, evidencia)
                if chave in vistos:
                    continue
                vistos.add(chave)
                rels.append({
                    "source": origem, "relationship": tipo, "target": lugar,
                    "evidence": evidencia,
                    "modalidade": "fala_humana" if MARCADORES.search(frase) else "narrada",  # 2026-11-10
                    "atributos": {"verbo": " ".join(v.group(0).split()),
                                  "preposicao": " ".join(alvo.group("prep").split())},
                })
    return rels


def extract_habitavit(text, metadata=None):
    return extrair("HABITAVIT_IN", text, metadata)


def extract_migravit_ad(text, metadata=None):
    return extrair("MIGRAVIT_AD", text, metadata)


def extract_migravit_de(text, metadata=None):
    return extrair("MIGRAVIT_DE", text, metadata)


def derive_relationships(relacoes):
    return list(relacoes)
