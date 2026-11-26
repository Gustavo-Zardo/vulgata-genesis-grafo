"""Verificador de citações (PLANO_FASE_CONSULTA.md 2.5): toda citação «…» da resposta tem de ser literal no versículo
citado (ou, sem referência, em algum versículo do contexto). Citação inexistente é REMOVIDA (substituída por
"[citação não conferida]"). Referência a versículo fora do contexto vira aviso.

Comparação literal tolerante só a: maiúsculas/minúsculas, espaços, trema, ligaduras (æ/ae, œ/oe) e reticências
("…" ou "...") que separam fragmentos, que têm de aparecer em ordem no versículo.
"""

import re
import unicodedata
from dataclasses import dataclass, field

REF = re.compile(r"\b(?:Gn|Gen|Genesis|Gênesis|Gén)\.?\s*(\d{1,2}):(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?")
CITACAO = re.compile(r"«([^«»]+)»")
SUBSTITUTO = "[citação não conferida]"


def _norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("æ", "ae").replace("œ", "oe")
    s = re.sub(r"[^\w\s]", " ", s)
    return " ".join(s.split())


def literal_em(citacao, texto):
    """Fragmentos (separados por reticências) aparecem em ordem no texto?"""
    alvo, pos = _norm(texto), 0
    for frag in re.split(r"…|\.\.\.", citacao):
        f = _norm(frag)
        if not f:
            continue
        i = alvo.find(f, pos)
        if i < 0:
            return False
        pos = i + len(f)
    return True


@dataclass
class Verificacao:
    texto: str
    conferidas: list = field(default_factory=list)      # [(ref|None, citação)]
    removidas: list = field(default_factory=list)       # [(ref|None, citação)]
    refs_fora_do_contexto: list = field(default_factory=list)
    refs_citadas: list = field(default_factory=list)


# marca de homônimo no nome («Nachor (de Gn 11:22)», conclusoes.sem_sufixo_de_homonimo): não é citação (2026-11-26:
# gerava «versículos citados fora do contexto» em «Quem é a mãe de Seir?» e entrava na conta do rodapé)
MARCA_HOMONIMO = re.compile(r"\(de Gn \d{1,2}:\d{1,3}\)")


def _refs_em(trecho):
    out = []
    for m in REF.finditer(MARCA_HOMONIMO.sub("", trecho)):
        cap, a, b = int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(2))
        out.append([f"Genesis {cap}:{n}" for n in range(a, b + 1)])
    return out


def verificar(resposta, versiculos):
    """versiculos: {ref 'Genesis C:V': texto latino} disponíveis no contexto."""
    v = Verificacao(texto=resposta)
    todas_refs = [r for grupo in _refs_em(resposta) for r in grupo]
    v.refs_citadas = list(dict.fromkeys(todas_refs))
    v.refs_fora_do_contexto = [r for r in v.refs_citadas if r not in versiculos]
    partes, ultimo = [], 0
    for m in CITACAO.finditer(resposta):
        antes = resposta[max(0, m.start() - 60):m.start()]
        ultimas = list(REF.finditer(antes))
        refs = None
        if ultimas and not re.search(r"[.!?]\s|\)", antes[ultimas[-1].end():]):
            refs = _refs_em(ultimas[-1].group(0))[0]   # a referência vale só para a citação da mesma frase
        if refs:
            alvo = " ".join(versiculos.get(r, "") for r in refs)
            ok = bool(alvo.strip()) and literal_em(m.group(1), alvo)
        else:
            ok = any(literal_em(m.group(1), t) for t in versiculos.values())
        rotulo = refs[0] if refs else None
        if ok:
            v.conferidas.append((rotulo, m.group(1)))
        else:
            v.removidas.append((rotulo, m.group(1)))
            partes.append(resposta[ultimo:m.start()] + SUBSTITUTO)
            ultimo = m.end()
    partes.append(resposta[ultimo:])
    v.texto = "".join(partes)
    return v
