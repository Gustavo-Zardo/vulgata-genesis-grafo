"""Ocorrências de um OBJETO/TERMO no texto latino, POR CÓDIGO (pedido do usuário, 2026-12-04; teste real da Pipe
0.1.3ef3cf: «fale sobre a túnica de josé» -> o modelo respondeu «O texto não menciona a túnica de José», e Gn 37:3,
37:23 e 37:31-33 falam dela).

- TERMOS: tabela EXPLÍCITA de objetos que o grafo não tem como nó (ou não ligados à pessoa): forma portuguesa e latina
  na pergunta, regex do texto latino (formas + variantes), nome exibido. Nada de regra genérica de declinação.
- resposta_ocorrencias: os versículos com o termo, na ordem do texto; com uma pessoa na pergunta, só os do relato dela
  (a forma latina da pessoa no mesmo versículo ou até JANELA versículos antes/depois, no mesmo capítulo); citação
  principal = a oração com o termo; o versículo inteiro vai ao rodapé.
- REGRA NOVA (c): «o texto não menciona X» só com ZERO ocorrências do termo na busca por código
  (negacao_de_mencao, usada pela guarda; a resposta por código só escreve a negativa com zero).
"""

import re

from consulta.conclusoes import ref_curta

# termo -> (regex da pergunta (português ou latim), regex do texto latino, nome exibido)
TERMOS = {
    "tunica": (r"t[úu]nicas?|tunic\w*", r"\btunic\w*", "túnica"),
    "arca": (r"arcas?|arc(?:a|am|æ|ae)", r"\barc(?:a|am|æ|ae)\b", "arca"),
    "altare": (r"altar(?:es)?|altar\w*", r"\baltar\w*", "altar"),
    "puteus": (r"po[çc]os?|pute\w*", r"\bpute\w*", "poço"),
    "scala": (r"escadas?|scal(?:a|am)", r"\bscal(?:a|am|æ|ae)\b", "escada"),
    "scyphus": (r"ta[çc]as?|copos?|scyph\w*", r"\bscyph\w*", "taça"),
    "cisterna": (r"cisternas?|cistern\w*", r"\bcistern\w*", "cisterna"),
    "turris": (r"torres?|turr\w*", r"\bturr\w*", "torre"),
    "diluvium": (r"dil[úu]vio|diluvi\w*", r"\bdiluvi\w*", "dilúvio"),
    "aries": (r"carneiros?|aries|ariet\w*", r"\baries\b|\bariet\w*", "carneiro"),
    "annulus": (r"an[ée]is|anel|annul\w*|anul\w*", r"\ban?nul\w*", "anel"),
}
JANELA = 10   # versículos antes/depois, no mesmo capítulo, para ligar a ocorrência à pessoa

# (2026-12-04, pedido do usuário) fala × narração em cada trecho. FALA: depois de um verbo de fala com «:» no mesmo
# versículo, ou com marca de 1ª/2ª pessoa (a mesma lista de tools/modalidade_texto.MARCADORES, copiada porque a Pipe
# não leva tools/). FALANTES: tabela EXPLÍCITA, com a âncora literal que diz quem fala; fora dela, «falante não
# identificado pelo código».
_INTRO_FALA = re.compile(r"\b(?:dicens|dicentes|dicerent|dixit|dixerunt|ait|aiunt|inquit|respondit|responderunt|"
                         r"dicito)\b[^:]*:", re.I)
_MARCADORES = re.compile(
    r"\b(?:ego|mihi|me|meus|mea|meum|mei|meo|meam|meos|meas|meis|nos|nobis|noster|nostra|nostrum|"
    r"nostri|nostro|nostram|tu|tibi|te|tuus|tua|tuum|tui|tuo|tuam|tuos|tuas|tuis|vos|vobis|vester|"
    r"vestra|vestrum|vestri|vestro|mecum|tecum|nobiscum|vobiscum|estis)\b", re.I)
FALANTES = {   # ref -> («de/do/dos» + falante exibido, ref da âncora, âncora literal)
    "Genesis 37:32": ("dos irmãos de José, pelos mensageiros", "Genesis 37:30",   # (2026-12-17) âncora com «fratres»
                      "pergens ad fratres suos"),
    "Genesis 37:33": ("de Jacob («pater»)", "Genesis 37:33", "Quam cum agnovisset pater, ait"),
    "Genesis 44:2": ("de José, ordem ao dispensador", "Genesis 44:1",
                     "Præcepit autem Joseph dispensatori domus suæ, dicens"),
    "Genesis 44:5": ("do dispensador, com as palavras que José lhe mandou dizer", "Genesis 44:4",
                     "tunc Joseph accersito dispensatore domus, Surge, inquit"),
    "Genesis 44:16": ("de Judá", "Genesis 44:16", "Cui Judas: Quid respondebimus, inquit"),
    "Genesis 44:17": ("de José", "Genesis 44:17", "Respondit Joseph"),
}
MAX_ITENS = 15


def termos_da_pergunta(pergunta):
    """[chave de TERMOS] mencionadas na pergunta (palavra inteira)."""
    return [k for k, (rx, _, _) in TERMOS.items()
            if re.search(r"(?<![\wÀ-ÿ])(?:" + rx + r")(?![\wÀ-ÿ])", pergunta or "", re.I)]


def _chave(ref):
    m = re.search(r"(\d+):(\d+)$", ref)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def buscar(termo, versiculos):
    """[(ref, texto)] dos versículos com o termo, na ordem do texto. versiculos: {ref: texto latino}."""
    rx = re.compile(TERMOS[termo][1], re.I)
    return sorted(((r, t) for r, t in versiculos.items() if rx.search(t)), key=lambda x: _chave(x[0]))


def _rx_formas(formas):
    formas = sorted({f for f in formas if f}, key=len, reverse=True)
    if not formas:
        return None
    return re.compile(r"(?<![\wÀ-ÿæœ])(?:" + "|".join(map(re.escape, formas)) + r")(?![\wÀ-ÿæœ])")


def no_relato(ocorrencias, formas, versiculos, janela=JANELA):
    """As ocorrências ligadas à pessoa: forma dela no mesmo versículo ou até `janela` versículos antes/depois, no
    mesmo capítulo (37:23 «nudaverunt eum tunica» -> «Joseph» em 37:17; 37:31 -> 37:33)."""
    rx = _rx_formas(formas)
    if not rx:
        return []
    com_nome = {_chave(r) for r, t in versiculos.items() if rx.search(t)}
    return [(r, t) for r, t in ocorrencias
            if any((_chave(r)[0], v) in com_nome for v in range(_chave(r)[1] - janela, _chave(r)[1] + janela + 1))]


def _limites(texto, ini, fim):
    a = max(texto.rfind(c, 0, ini) for c in ".;:?!") + 1
    fs = [texto.find(c, fim) for c in ".;:?!"]
    return a, min([x for x in fs if x >= 0] or [len(texto)])


def trecho_com_nome(texto, regex, formas=(), max_chars=300):
    """(2026-12-04) a oração com o termo; com o nome da pessoa no MESMO versículo, o trecho contínuo de orações que
    vai do nome ao termo (37:3 «Israël autem diligebat Joseph … fecitque ei tunicam polymitam»; 37:33 «Tunica filii
    mei est: … devoravit Joseph»), até max_chars."""
    m = re.search(regex, texto, re.I)
    if not m:
        return texto
    a, b = _limites(texto, m.start(), m.end())
    rx = _rx_formas(formas)
    if rx:
        cands = []
        for n in rx.finditer(texto):
            a2, b2 = _limites(texto, n.start(), n.end())
            lo, hi = min(a, a2), max(b, b2)
            if hi - lo <= max_chars:
                cands.append((hi - lo, lo, hi))
        if cands:
            _, a, b = min(cands)
    return texto[a:b].strip(" ,")


def modalidade_do_trecho(ref, texto, trecho):
    """(rótulo, âncora | None): «narração» ou «fala de X (não é narração)»."""
    i = texto.find(trecho)
    falante = FALANTES.get(ref)
    fala = falante is not None or (i >= 0 and _INTRO_FALA.search(texto[:i + 1] if i > 0 else "")) \
        or _MARCADORES.search(trecho)
    if not fala:
        return "narração", None
    if falante:
        return f"fala {falante[0]}, não é narração", (falante[1], falante[2])
    return "fala de personagem (falante não identificado pelo código), não é narração", None


def oracao_com(texto, regex):
    """A oração (entre [.;:?!]) com a 1ª ocorrência do termo — a citação principal."""
    m = re.search(regex, texto, re.I)
    if not m:
        return texto
    a = max(texto.rfind(c, 0, m.start()) for c in ".;:?!") + 1
    fs = [texto.find(c, m.end()) for c in ".;:?!"]
    b = min([x for x in fs if x >= 0] or [len(texto)])
    return texto[a:b].strip(" ,")


def resposta_ocorrencias(termo, versiculos, pessoa=None, formas=(), nome_pessoa=None):
    """(corpo, [refs do rodapé]) — POR CÓDIGO. A negativa «não menciona» só com zero ocorrências no texto latino."""
    _, rx, exibido = TERMOS[termo]
    todas = buscar(termo, versiculos)
    if not todas:
        return (f"O texto latino de Gênesis 1–50 não traz a palavra «{exibido}» (busca por código no texto da Vulgata "
                f"Clementina: zero ocorrências de «{rx}»).\n", [])
    linhas = [f"**{exibido[:1].upper() + exibido[1:]}" + (f" — {nome_pessoa}" if nome_pessoa else "")
              + "** (busca por código no texto latino da Vulgata)", "",
              "São trechos literais (narração ou fala de personagem), não relações do grafo.", ""]
    itens = todas
    if pessoa:
        itens = no_relato(todas, formas, versiculos)
        if itens:
            linhas += [f"Trechos em que o texto fala da {exibido} junto de {nome_pessoa}, na ordem do texto (o nome "
                       f"está no versículo ou nos versículos vizinhos do mesmo relato):", ""]
        else:
            linhas += [f"O texto traz «{exibido}», mas nenhuma ocorrência fica no relato de {nome_pessoa} (busca por "
                       f"código; o nome não aparece até {JANELA} versículos antes ou depois). Onde a palavra "
                       f"aparece:", ""]
            itens = todas
    else:
        linhas += [f"Trechos em que o texto fala da {exibido}, na ordem do texto:", ""]
    extra = len(itens) - MAX_ITENS
    itens = itens[:MAX_ITENS]
    refs = []
    for r, t in itens:
        trecho = trecho_com_nome(t, rx, formas)
        rotulo, ancora = modalidade_do_trecho(r, t, trecho)
        # a âncora do falante (outro versículo, 44:1/44:4) vai só ao rodapé
        linhas.append(f"- {ref_curta(r)} ({rotulo}): «{trecho}»")
        refs += [r] + ([ancora[0]] if ancora and ancora[0] != r else [])
    if extra > 0:
        linhas += [f"- … e mais {extra} versículo(s) com a palavra."]
    return "\n".join(linhas) + "\n", list(dict.fromkeys(refs))


_NEGA_MENCAO = re.compile(r"\bn[ãa]o\s+(?:\w+\s+){0,2}?(?:menciona|cita|fala|registra|traz|aparece|h[áa]\s+men[çc][ãa]o)"
                          r"|\bnenhuma\s+men[çc][ãa]o|\bsem\s+men[çc][ãa]o", re.I)


def negacao_de_mencao(resposta, versiculos):
    """[motivo] — frase da resposta que nega a menção de um termo de TERMOS que tem ocorrências no texto latino
    (regra nova (c), 2026-12-04: a negativa só com zero ocorrências)."""
    motivos = []
    for frase in re.split(r"(?<=[.!?])\s+|\n", resposta or ""):
        livre = re.sub(r"«[^»]*»", "", frase)
        if not _NEGA_MENCAO.search(livre):
            continue
        for k in termos_da_pergunta(livre):
            achadas = buscar(k, versiculos)
            if achadas:
                motivos.append(f"diz que o texto não menciona «{TERMOS[k][2]}», mas o texto latino a traz em "
                               + ", ".join(ref_curta(r) for r, _ in achadas[:6])
                               + "; a negativa só vale com zero ocorrências")
    return motivos
