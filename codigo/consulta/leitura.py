"""Comando de leitura («abra Gênesis 21:3»; decisões do usuário sobre PROPOSTA_USO_REAL.md, item 4 e D5, 2026-11-19):
resposta POR CÓDIGO, sem grafo de relações e sem LLM — os versículos literais da edição (nós Versiculo da carga), um
por parágrafo.

Detecção por expressão explícita, ANTES de qualquer outra coisa: a mensagem inteira é o comando — verbo opcional
(abra, abrir, abre, leia, ler, mostre, mostra, mostrar, cite, citar, texto de) + livro (Gênesis, Genesis, Gênese, Gên,
Gen, Gn) + capítulo[:versículo[-versículo | -capítulo:versículo]]. Sem o livro escrito («21:1-3») não é leitura.

Limites (D5): até 30 versículos por leitura (dentro de um capítulo ou entre capítulos); capítulo inteiro permitido;
fora de Gênesis 1–50, outro livro ou versículo inexistente -> mensagem por código.
"""

import re

LIMITE = 30
CAPITULOS = 50
LIVRO = r"(?:g[êe]nes[ei]s|g[êe]nese|g[êe]n|gn)\.?"
VERBO = r"(?:abr[aei]r?|abre|leia|ler|l[êe]|mostr[ea]r?|mostra|cit[ea]r?|exib[aei]r?)"
_INICIO = (r"^\s*(?:por\s+favor,?\s*)?(?:" + VERBO + r"\s+)?(?:(?:o|a)\s+)?(?:texto\s+(?:de|do|da)\s+|"
           r"vers[íi]culos?\s+(?:de\s+)?|cap[íi]tulo\s+(?:de\s+)?)?")
_FIM = r"\s*(?:,?\s*por\s+favor)?\s*[.!?]*\s*$"
RX = re.compile(_INICIO + LIVRO + r"\s*(?P<c1>\d{1,3})(?:\s*[:.,]\s*(?P<v1>\d{1,3})"
                r"(?:\s*[-–]\s*(?:(?P<c2>\d{1,3})\s*[:.,]\s*)?(?P<v2>\d{1,3}))?)?" + _FIM, re.I)
# outro livro com verbo de leitura («abra Êxodo 3:2»): só Gênesis está disponível
RX_OUTRO = re.compile(r"^\s*" + VERBO + r"\s+(?:o\s+|a\s+)?(?!cap[íi]tulo|vers[íi]culo)(?P<livro>[A-Za-zÀ-ÿ]+\.?)\s*\d{1,3}(?:\s*[:.,]\s*\d{1,3})?"
                      r"(?:\s*[-–]\s*\d{1,3}(?:\s*[:.,]\s*\d{1,3})?)?" + _FIM, re.I)
EDICAO = "Vulgata Clementina"


def _ref(c, v):
    return f"Genesis {c}:{v}"


def _ultimo(c, versiculos_de):
    """Último versículo do capítulo c na edição (os nós Versiculo de Gn 1–50)."""
    textos = versiculos_de([_ref(c, v) for v in range(1, 201)])
    return max((int(r.rsplit(":", 1)[1]) for r in textos), default=0), textos


def eh_leitura(pergunta):
    return bool(RX.match(pergunta or "") or RX_OUTRO.match(pergunta or ""))


def ler(pergunta, versiculos_de):
    """None se a mensagem não é comando de leitura; senão (texto, {ref: texto latino}) — o texto já formatado."""
    m = RX.match(pergunta or "")
    if not m:
        o = RX_OUTRO.match(pergunta or "")
        if o:
            return (f"Só o livro de Gênesis (capítulos 1–{CAPITULOS}) está disponível nesta consulta, não "
                    f"‘{o.group('livro')}’. Exemplo: abra Gênesis 21:3.", {})
        return None
    c1 = int(m.group("c1"))
    v1 = int(m.group("v1")) if m.group("v1") else None
    c2 = int(m.group("c2")) if m.group("c2") else c1
    v2 = int(m.group("v2")) if m.group("v2") else v1
    for c in {c1, c2}:
        if not 1 <= c <= CAPITULOS:
            return f"Gênesis {c} não existe nesta edição (Gênesis tem {CAPITULOS} capítulos).", {}
    ult1, textos1 = _ultimo(c1, versiculos_de)
    if v1 is None:   # capítulo inteiro (D5: permitido)
        refs, rotulo = [_ref(c1, v) for v in range(1, ult1 + 1)], f"Gênesis {c1}"
        textos = textos1
    else:
        ult2, textos2 = (ult1, textos1) if c2 == c1 else _ultimo(c2, versiculos_de)
        for c, v, ult in ((c1, v1, ult1), (c2, v2, ult2)):
            if not 1 <= v <= ult:
                return f"Gênesis {c}:{v} não existe nesta edição (o capítulo {c} termina em {c}:{ult}).", {}
        if (c2, v2) < (c1, v1):
            return (f"Intervalo invertido: Gênesis {c1}:{v1}-{c2}:{v2}. Escreva do primeiro para o último versículo "
                    f"(ex.: Gênesis {c2}:{v2}-{c1}:{v1}).", {})
        if c2 == c1:
            refs = [_ref(c1, v) for v in range(v1, v2 + 1)]
            rotulo = f"Gênesis {c1}:{v1}" + (f"-{v2}" if v2 != v1 else "")
        else:
            refs = [_ref(c1, v) for v in range(v1, ult1 + 1)] + [_ref(c, v) for c in range(c1 + 1, c2)
                                                                   for v in range(1, _ultimo(c, versiculos_de)[0] + 1)]
            refs += [_ref(c2, v) for v in range(1, v2 + 1)]
            rotulo = f"Gênesis {c1}:{v1}-{c2}:{v2}"
        if len(refs) > LIMITE:
            return (f"O limite é {LIMITE} versículos por leitura ({rotulo} tem {len(refs)}). Peça um intervalo menor ou "
                    f"o capítulo inteiro (ex.: abra Gênesis {c1}).", {})
        textos = {**textos1, **textos2}
        if len(refs) > len(textos):
            textos = {**textos, **versiculos_de(refs)}
    linhas = [f"**{rotulo}** ({EDICAO})", ""]
    for r in refs:
        cv = r.split(" ", 1)[1]
        linhas += [f"{cv} {textos[r]}", ""]
    return "\n".join(linhas).rstrip() + "\n", {r: textos[r] for r in refs}
