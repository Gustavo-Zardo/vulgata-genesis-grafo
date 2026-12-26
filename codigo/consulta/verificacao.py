"""Intenção «verificação de afirmação» (decisões do usuário sobre PROPOSTA_VERIFICACAO.md, 2026-11-24: D-V1 a D-V6).

Resposta INTEIRA POR CÓDIGO (modo "verificacao_codigo"), sem LLM: o veredito na 1ª linha, depois o que o texto diz
(citação latina literal, versículo a versículo), as falas à parte, o que está em Gn 1–50 / de onde viria a leitura mais
ampla (ou o que seria interpretação) e, sem cobertura, os trechos da busca. Fonte única: Gênesis 1–50 da Vulgata
Clementina e o grafo derivado dele; nenhuma outra fonte entra na resposta.

Este módulo tem duas partes:
1. detecção (seção 1 e 2 da proposta): molduras, pergunta polar sem moldura (D-V1), catálogo de predicados,
   quantificadores, numerais (exatos, D-V2) e negações — tudo por listas explícitas;
2. veredito (seção 3), em `verificar` (passo 2 do plano).
"""

import re
import unicodedata
from dataclasses import dataclass, field


def _sem_acento(s):
    """Minúsculas sem acento, caractere a caractere (os índices continuam valendo no texto original)."""
    out = []
    for c in s:
        d = unicodedata.normalize("NFKD", c)
        base = "".join(x for x in d if not unicodedata.combining(x)) or c
        out.append(base[0].lower() if base else c.lower())
    return "".join(out)


# --- 1a/1b/1c. Formas de pergunta -----------------------------------------------------------------------------------
_SAUDACAO = r"^\W*(?:(?:bom\s+dia|boa\s+tarde|boa\s+noite|ola|oi)\W+)?"
MOLDURAS_ABERTURA = (
    "e correto dizer que", "e certo dizer que", "e correto afirmar que",
    "e verdade que", "e verdadeiro que", "e fato que",
    "a biblia diz que", "a biblia afirma que", "a biblia fala que",
    "o texto diz que", "o genesis diz que", "a vulgata diz que",
    "esta escrito na biblia que", "esta escrito que", "esta no texto que",
    "posso dizer que", "pode-se dizer que", "da para dizer que",
    "procede que", "confere que", "consta que",
)
RX_ABERTURA = re.compile(_SAUDACAO + r"(?:" + "|".join(re.escape(m).replace(r"\ ", r"\s+") for m in MOLDURAS_ABERTURA)
                         + r")\s+")
MOLDURAS_FECHO = ("certo", "correto", "nao e", "ne", "verdade", "nao", "confere")
RX_FECHO = re.compile(r",\s*(?:" + "|".join(m.replace(" ", r"\s+") for m in MOLDURAS_FECHO) + r")\s*\??\s*$")
# pergunta polar (D-V1): não começa nem termina por interrogativo
INTERROGATIVOS = r"(?:quem|qual|quais|quanto|quantos|quanta|quantas|onde|quando|como|por\s*que|porque|o\s+que|que)"
# com preposição antes («Com que idade Sete gerou Enos?», «De quem…», «Para onde…»; P04, 2026-11-24)
RX_INTERROGATIVO_INICIO = re.compile(_SAUDACAO + r"(?:(?:com|de|do|da|a|ao|em|no|na|para|por|pelo|pela|desde|ate)\s+)?"
                                     + INTERROGATIVOS + r"\b")
RX_INTERROGATIVO_FIM = re.compile(r"\b" + INTERROGATIVOS + r"\s*\?\s*$")
# interrogativo no meio («Jacó teve quantos filhos?»); «que»/«o que» (relativas: «tudo o que existe») e «quem» (ênfase:
# «Foi Lia quem deu o nome a Gad?») ficam de fora
RX_INTERROGATIVO_MEIO = re.compile(r"\b(?:qual|quais|quanto|quantos|quanta|quantas|onde|quando|por\s*que)\b")

# --- 2a. Catálogo de predicados (ordem = prioridade) ----------------------------------------------------------------
PREDICADOS = (
    ("mencao", r"\b(?:aparece|eh\s+mencionad[oa]|esta\s+presente|existe)\b.*\bgenesis\b"),
    ("vida", r"\bviveu\s+(?P<n>[\w-]+)\s+anos\b"),
    ("sepultura", r"\bsepultad[oa]s?\b"),
    ("morte", r"\bmorreu\b"),
    ("filhos_num", r"\bteve\s+(?P<n>[\w-]+)\s+filh[oa]s\b"),
    ("unico", r"\b(?:unic[oa]|so)\s+filh[oa]\s+de\b"),
    ("irmandade", r"\b(?:eh|era|foi)\s+(?:o\s+|a\s+)?irma[o]?\s+de\b"),
    ("casamento", r"\b(?:eh|era|foi)\s+(?:a\s+|o\s+)?(?:esposa|mulher|marido|concubina)\s+de\b|\bcasou\s+com\b"),
    ("filiacao", r"\b(?:eh|era|foi)\s+(?:o\s+|a\s+)?(?:filh[oa]|pai|mae)\s+de\b|\bgerou\b"),
    ("nomeacao", r"\bdeu\s+(?:o\s+)?nome\b|\bnomeou\b|\bchamou\b"),
    ("lugar", r"\b(?:morou|habitou|foi\s+para|saiu\s+de)\b"),
    ("realeza", r"\bfoi\s+rei\b|\breinou\b"),
    ("criacao", r"\b(?:criou|fez|formou|plantou|edificou|produziu)\b"),
)
_PREDICADOS_RX = [(t, re.compile(rx)) for t, rx in PREDICADOS]

# --- 2c. Quantificadores, numerais e negações -----------------------------------------------------------------------
QUANTIFICADORES_PT = {
    "universal": r"\b(?:tudo|todos|todas|todo|toda|cada|o\s+mundo(?:\s+inteiro)?|o\s+universo|todas\s+as\s+coisas)\b",
    "sempre": r"\bsempre\b",
    "unico": r"\b(?:unic[oa]s?|somente|apenas|exclusivamente)\b",
    "nunca": r"\b(?:nunca|jamais|nenhum|nenhuma|ninguem)\b",
}
QUANTIFICADORES_LATIM = {
    "universal": r"\b(?:omn(?:is|e|ia|em|i|ium|ibus)|cunct(?:us|a|um|i|ae|æ|is|orum|arum|as|os)|"
                 r"univers(?:us|a|um|o|i|ae|æ|is|orum)|tot(?:us|a|um))\b|\bsinguli",
    "sempre": r"\bsemper\b|\bomni\s+tempore\b",
    "unico": r"\bunigenit\w*|\bsol(?:us|a|um)\b",
    "nunca": r"\b(?:numquam|nequaquam|nemo|null(?:us|a|um))\b|\bnec\s+ultra\b",
}
RX_NEGACAO_PT = re.compile(r"\bnao\b")
NUMERAIS_PT = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7,
               "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13, "catorze": 14, "quatorze": 14,
               "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19, "vinte": 20}
NUMERAIS_LATIM = {"unus": 1, "una": 1, "unum": 1, "duo": 2, "duae": 2, "duæ": 2, "tres": 3, "tria": 3, "quatuor": 4,
                  "quattuor": 4, "quinque": 5, "sex": 6, "septem": 7, "octo": 8, "novem": 9, "decem": 10,
                  "undecim": 11, "duodecim": 12, "tredecim": 13, "quatuordecim": 14, "quindecim": 15,
                  "sedecim": 16, "viginti": 20}


def numero_pt(palavra):
    """'doze' -> 12, '969' -> 969; None se não for numeral."""
    p = _sem_acento(palavra or "")
    if p.isdigit():
        return int(p)
    return NUMERAIS_PT.get(p)


@dataclass
class Afirmacao:
    pergunta: str
    texto: str                 # a afirmação, sem a moldura (grafia original)
    moldura: str               # "abertura" | "fecho" | "polar"
    tipo: str | None           # tipo do catálogo (2a) ou None (= não coberto)
    predicado: re.Match | None = None
    quantificadores: list = field(default_factory=list)   # classes de QUANTIFICADORES_PT
    numero: int | None = None
    negacao: bool = False

    @property
    def norm(self):
        return _norm_pred(self.texto)


def _norm_pred(texto):
    """Sem acento, mas com o verbo «é» distinto da conjunção «e» («é irmã de» × «e a mulher de», 2026-11-24)."""
    return _sem_acento(re.sub(r"(?<![\wÀ-ÿ])[éÉ](?![\wÀ-ÿ])", "eh", texto))


def detectar(pergunta):
    """Afirmacao se a pergunta for de verificação; None se não for (1d: «Quem disse que…», «O que a Bíblia diz sobre…»).
    Abertura e fecho valem com qualquer predicado (fora do catálogo = «não cobre»); a polar sem moldura só com
    predicado do catálogo (D-V1)."""
    original = (pergunta or "").strip()
    p = _sem_acento(original)
    m = RX_ABERTURA.match(p)
    if m:
        texto, moldura = original[m.end():], "abertura"
    else:
        f = RX_FECHO.search(p)
        if f:
            texto, moldura = original[:f.start()], "fecho"
            if RX_INTERROGATIVO_INICIO.match(p):
                return None
        else:
            if not p.endswith("?") or RX_INTERROGATIVO_INICIO.match(p) or RX_INTERROGATIVO_FIM.search(p) \
                    or RX_INTERROGATIVO_MEIO.search(p):
                return None
            # polar sem moldura só para afirmação SIMPLES (D-V1, conservador): sem aposto entre vírgulas (P10
            # «Aseneth, mulher de José, era filha de Putifar…?» segue no parentesco) e sem «e …» elíptico
            if "," in original or re.match(r"^\W*e\s", p):
                return None
            texto, moldura = original, "polar"
    texto = texto.strip().rstrip("?").strip()
    if not texto:
        return None
    a = Afirmacao(pergunta=original, texto=texto, moldura=moldura, tipo=None)
    n = a.norm
    for tipo, rx in _PREDICADOS_RX:
        pm = rx.search(n)
        if pm:
            a.tipo, a.predicado = tipo, pm
            break
    if moldura == "polar" and a.tipo is None:
        return None
    a.quantificadores = [q for q, rx in QUANTIFICADORES_PT.items() if re.search(rx, _sem_acento(texto))]
    if a.predicado is not None and "n" in a.predicado.groupdict():
        a.numero = numero_pt(a.predicado.group("n"))
    a.negacao = bool(RX_NEGACAO_PT.search(n))
    return a


def quantificador_latino(classe, trecho):
    """O trecho latino tem um equivalente da classe (R-Q1)?"""
    rx = QUANTIFICADORES_LATIM.get(classe)
    return bool(rx and re.search(rx, trecho or "", re.I))


def numeral_latino(trecho):
    """Valores dos numerais latinos por extenso no trecho (R-Q2)."""
    return [NUMERAIS_LATIM[w] for w in re.findall(r"[A-Za-zæœ]+", (trecho or "").lower()) if w in NUMERAIS_LATIM]


# =====================================================================================================================
# 2. Veredito (seção 3 da proposta): árvore determinística, sem LLM
# =====================================================================================================================
LITERAL, PROXIMO, NAO_AFIRMA, NAO_COBRE = "literal", "proximo", "nao_afirma", "nao_cobre"
_FORCA = {LITERAL: 0, PROXIMO: 1, NAO_AFIRMA: 2, NAO_COBRE: 3}
FRASE_VEREDITO = {
    LITERAL: "O texto afirma literalmente.",
    PROXIMO: "O texto afirma algo próximo ({motivos}).",
    NAO_AFIRMA: "O texto não afirma isso{motivo}.",   # motivo: «registra outra coisa», «no que o grafo cobre»…
    NAO_COBRE: "O grafo não cobre esse tipo de afirmação.",
}
RESSALVA = ("A ausência no grafo não prova que o texto não o diga: abaixo, os trechos onde os nomes da pergunta "
            "aparecem (busca).")
NOTA_TRECHOS = "Trechos da busca (mostram onde as palavras aparecem; não são um veredito)"
# 2ª frase do «mais amplo» (seção 3, parte 3; D-V7): leitura revisada pelo usuário por expressão; sem entrada, a neutra
LEITURA_NEUTRA = "Uma leitura mais ampla dependeria de fontes fora de Gênesis 1–50, que este grafo ainda não cobre."
LEITURAS_AMPLAS = {
    # texto fixado pelo usuário em 2026-11-24 (PROPOSTA_VERIFICACAO.md, 4c)
    "tudo o que existe": ("A expressão “tudo o que existe” não está em Gênesis 1–50; o texto diz “o céu e a terra” "
                          "(1:1) e “toda a sua obra” (2:3). A leitura de “céu e terra” como a totalidade da criação "
                          "vem de outros livros da Escritura e do ensino da Igreja, que este grafo ainda não cobre."),
}


@dataclass
class Resultado:
    veredito: str
    motivos: list = field(default_factory=list)      # «próximo»: mais amplo, mais estreito, …; «não afirma»: o motivo
    diz: list = field(default_factory=list)          # linhas da narração, com citação
    falas: list = field(default_factory=list)        # linhas em fala de personagem
    leitura_ampla: str = ""                          # parte 3 do «mais amplo»
    interpretacao: list = field(default_factory=list)  # parte 3 dos outros motivos
    trechos: bool = False                            # vereditos 1 (não cobre) e 5 (ausência)
    ressalva: bool = False
    nota: str = ""                                   # nota fixa (Gn 14, 2026-11-26: «frater» em sentido amplo)

    def frase(self):
        if self.veredito == PROXIMO:
            return FRASE_VEREDITO[PROXIMO].format(motivos="; ".join(dict.fromkeys(self.motivos)))
        if self.veredito == NAO_AFIRMA:
            return FRASE_VEREDITO[NAO_AFIRMA].format(motivo=f" — {self.motivos[0]}" if self.motivos else "")
        return FRASE_VEREDITO[self.veredito]


def _ocorrencias(f):
    """[(ref, evidência)] de todas as ocorrências da relação, alinhadas pelas pontas e completadas pelas listas."""
    pares = [(p.referencia, p.evidencia) for p in f.pontas_origem + f.pontas_destino if p.fonte == "evidencia_relacao"]
    vistas = {r for r, _ in pares}
    pares += [(r, e) for r, e in zip(f.referencias, f.evidencias) if r not in vistas]
    from consulta.modelo import _ordem_ref
    return sorted(dict.fromkeys(pares), key=lambda x: _ordem_ref(x[0]))


def _fato_e_fala(f):
    """(ocorrências de fato, ocorrências em fala), por versículo."""
    from consulta.conclusoes import por_versiculo
    oc = _ocorrencias(f)
    if not f.fato:
        return [], por_versiculo(oc)
    fato = set(f.referencias_fato or f.referencias)
    return por_versiculo([p for p in oc if p[0] in fato]), por_versiculo([p for p in oc if p[0] not in fato])


class _Ctx:
    """O que a verificação precisa da consulta (preenchido pelo Responder)."""

    def __init__(self, grafo, nome, glosas, mencoes, falante, conclusoes_de, versiculos_genesis):
        self.grafo, self.N, self.glosas, self.mencoes = grafo, nome, glosas or {}, mencoes
        self.falante, self.conclusoes_de, self.versiculos_genesis = falante, conclusoes_de, versiculos_genesis


def _cits(pares, k=3):
    from consulta.conclusoes import _txt_cits
    return _txt_cits(pares[:k])


def _pessoa(ctx, mencao):
    from consulta.equivalencias import expandir_renomeacoes
    return set(expandir_renomeacoes(ctx.grafo, set(mencao.ids))[0]) if mencao and mencao.ids else set()


def _papeis(a, ctx):
    """(antes, depois): menções antes e depois do predicado, na ordem do texto da afirmação."""
    n, ini = a.norm, a.predicado.start() if a.predicado else 0
    pos = []
    for m in ctx.mencoes:
        i = n.find(_sem_acento(m.forma))
        if i >= 0:
            pos.append((i, m))
    pos.sort(key=lambda x: x[0])
    return [m for i, m in pos if i < ini], [m for i, m in pos if i >= ini]


def _linha_fala(ctx, f, frase, pares):
    fal = f.atributos.get("falante")
    quem = f"Segundo a fala de {ctx.falante(fal)}" if fal else "Numa fala de personagem"
    extra = ""
    if f.atributos.get("tipo_fala"):
        extra += f"; {f.atributos['tipo_fala']}"
    linha = f"{quem} (não é narração){extra}: {frase} {_cits(pares)}."
    if f.atributos.get("evidencia_contestacao"):
        contra = [(f.atributos["referencia_contestacao"], f.atributos["evidencia_contestacao"])]
        linha += f" A narração desmente: {_cits(contra)}."
    return linha


def _juntar(rs):
    """Veredito global = o mais fraco (literal > próximo > não afirma > não cobre); linhas unidas."""
    pior = max(rs, key=lambda r: _FORCA[r.veredito])
    out = Resultado(pior.veredito)
    for r in rs:
        if r.veredito == pior.veredito:
            out.motivos += r.motivos
        out.diz += [l for l in r.diz if l not in out.diz]
        out.falas += [l for l in r.falas if l not in out.falas]
        out.interpretacao += [l for l in r.interpretacao if l not in out.interpretacao]
        out.leitura_ampla = out.leitura_ampla or r.leitura_ampla
        out.trechos |= r.trechos
        out.ressalva |= r.ressalva
    return out


def _ausencia(diz=(), falas=()):
    return Resultado(NAO_AFIRMA, ["no que o grafo cobre"], list(diz), list(falas), trechos=True, ressalva=True)


def _nao_cobre():
    return Resultado(NAO_COBRE, trechos=True)


# --- criação ----------------------------------------------------------------------------------------------------------
_ARTIGOS = r"^(?:o|a|os|as|um|uma|uns|umas)\s+"
RX_UNIVERSAL_GENERICO = re.compile(r"\btudo\b|\btodas\s+as\s+coisas\b|\bo\s+mundo\b|\bo\s+universo\b")
VERBO_PT = {"creavit": "criou", "fecit": "fez", "formavit": "formou", "formatis": "formou", "plantaverat": "plantou",
            "ædificavit": "edificou", "aedificavit": "edificou", "produxit": "fez brotar"}


def _objetos_por_glosa(texto, glosas):
    """«o céu e a terra» -> [('Cælum', 'o céu'), ('Terra', 'a terra')] pelas glosas da consulta (glosas_pt.json), com
    a forma da afirmação (artigo incluído); None se algum não casar."""
    inv = {}
    for ident, g in glosas.items():
        if "|" not in ident:
            inv.setdefault(_sem_acento(g), []).append(ident)
    out = []
    for parte in re.split(r",|\s+e\s+", texto):
        exibida = parte.strip(" .?!")
        p = re.sub(_ARTIGOS, "", _sem_acento(exibida))
        if not p:
            continue
        ids = inv.get(p) or inv.get(p + "s") or (inv.get(p[:-1]) if p.endswith("s") else None)
        if not ids:
            return None
        out.append((ids[0], exibida))
    return out or None


def _verbo(f):
    for v in f.atributos.get("verbos") or []:
        base = re.sub(r"que$", "", v.split()[-1].lower())
        if base in VERBO_PT:
            return VERBO_PT[base]
    return "criou"


def _criacao(a, ctx):
    antes, _ = _papeis(a, ctx)
    if not any("Deus" in m.ids for m in antes):
        return _nao_cobre()   # agente humano ou sem agente: fora do catálogo (D4)
    objeto = a.texto[a.predicado.end():].strip()
    if "universal" in a.quantificadores and RX_UNIVERSAL_GENERICO.search(_sem_acento(objeto)):
        return _criacao_universal(a, ctx, objeto)
    objetos = _objetos_por_glosa(objeto, ctx.glosas)
    if not objetos:
        return _nao_cobre()
    fatos = ctx.grafo.relacoes({"Deus"})
    rs, linhas_fato, linhas_fala = [], {}, {}
    for o, g in objetos:
        cri = [f for f in fatos if f.relacao == "CREATED" and f.origem == "Deus" and f.destino == o]
        ordem = [f for f in fatos if f.relacao in ("COMMANDS_EXISTENCE_OF", "CAUSES_APPEARANCE_OF")
                 and f.origem == "Deus" and f.destino == o and f.fato]
        r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
        for f in cri:
            fato, fala = _fato_e_fala(f)
            if fato:
                r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
                linhas_fato.setdefault((_verbo(f), tuple(_refs(fato))), []).append((g, fato))
            if fala:
                linhas_fala.setdefault((f.atributos.get("falante"), tuple(_refs(fala))), []).append((g, fala, f))
        if r.veredito != LITERAL and ordem:
            r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, ["outro fato vizinho: ordem, não criação narrada"], \
                False, False
            for f in ordem:
                verbos = ", ".join(f"«{v}»" for v in f.atributos.get("verbos") or []) or "uma ordem"
                r.diz.append(f"Deus ordena que exista {g} ({verbos}) {_cits(_fato_e_fala(f)[0])}.")
            r.interpretacao.append(f"O texto registra uma ordem de Deus para {g}, não um “criou” com {g} por objeto.")
        if r.veredito == NAO_AFIRMA and any(o == f.destino for v in linhas_fala.values() for _, _, f in v):
            r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, ["só em fala"], False, False
        rs.append(r)
    r = _juntar(rs)
    # objetos com as mesmas citações numa linha («o céu e a terra», 1:1 e 2:4), a evidência mais longa por versículo
    diz = []
    for (verbo, _), itens in linhas_fato.items():
        diz.append(f"Deus {verbo} {_lista_txt([g for g, _ in itens])} {_cits(_mais_longa([p for _, ps in itens for p in ps]))}.")
    falas = []
    for (fal, _), itens in linhas_fala.items():
        falas.append(_linha_fala(ctx, itens[0][2], f"Deus criou {_lista_txt([g for g, _, _ in itens])}",
                                 _mais_longa([p for _, ps, _ in itens for p in ps])))
    r.diz = diz + r.diz
    r.falas = falas + r.falas
    return r


def _refs(pares):
    return [r for r, _ in pares]


def _mais_longa(pares):
    """Por versículo, a evidência mais longa, na ordem do texto."""
    melhor = {}
    for r, e in pares:
        if len(e) > len(melhor.get(r, "")):
            melhor[r] = e
    return sorted(melhor.items(), key=lambda x: _ref_ord(x[0]))


def _criacao_universal(a, ctx, objeto):
    from consulta.conclusoes import por_versiculo
    fatos = [f for f in ctx.grafo.relacoes({"Deus"}) if f.relacao == "CREATED" and f.origem == "Deus"
             and f.destino in ("Cælum", "Terra")]
    fato, fala = [], []
    for f in fatos:
        fa, fl = _fato_e_fala(f)
        fato += fa
        fala += fl
    # por versículo, a evidência mais longa (Terra cobre «cælum et terram»)
    melhor = {}
    for r, e in fato:
        if len(e) > len(melhor.get(r, "")):
            melhor[r] = e
    r = Resultado(PROXIMO, ["mais amplo"])
    if melhor:
        pares = por_versiculo(sorted(melhor.items(), key=lambda x: _ref_ord(x[0])))
        r.diz.append(f"Deus criou o céu e a terra {_cits(pares)}.")
    for ref, ev, glosa in TRECHOS_TOTALIDADE:
        r.diz.append(f"{glosa} {_cits([(ref, ev)])}.")
    if TRECHOS_TOTALIDADE:
        r.diz.append("Nesses versículos o “todo” do texto (cuncta, omnis, universo, omni) recai sobre a obra de Deus "
                     "(o que ele fizera), não sobre “tudo o que existe”.")
    falas = {}
    for f in fatos:
        for ref, ev in _fato_e_fala(f)[1]:
            if len(ev) > len(falas.get((ref, f.atributos.get("falante")), "")):
                falas[(ref, f.atributos.get("falante"))] = ev
    for (ref, fal), ev in sorted(falas.items()):
        r.falas.append(f"Segundo a fala de {ctx.falante(fal)} (não é narração): Deus criou o céu e a terra "
                       f"{_cits([(ref, ev)])}.")
    chave = next((k for k in LEITURAS_AMPLAS if k in _sem_acento(objeto)), None)
    expr = re.sub(r"[?.!]+$", "", objeto.strip())
    r.leitura_ampla = LEITURAS_AMPLAS[chave] if chave else (
        f"A expressão “{expr}” não está em Gênesis 1–50; o texto diz “o céu e a terra” (1:1) e “toda a sua obra” "
        f"(2:3). {LEITURA_NEUTRA}")
    return r


def _ref_ord(ref):
    from consulta.modelo import _ordem_ref
    return _ordem_ref(ref)


# Versículos de totalidade (D-V4, opção C): tabela de trechos da CONSULTA (grafo intocado); evidência literal conferida
# por teste. Só na verificação de afirmações de criação com quantificador universal: o «todo» do texto recai sobre a
# obra de Deus, não sobre «tudo o que existe». (ref, evidência literal, glosa em português)
TRECHOS_TOTALIDADE = [
    ("Genesis 1:31", "Viditque Deus cuncta quæ fecerat", "Deus viu tudo o que fizera"),
    ("Genesis 2:1", "Igitur perfecti sunt cæli et terra, et omnis ornatus eorum",
     "Foram concluídos os céus e a terra, e todo o seu ornato (passiva, sem agente nomeado)"),
    ("Genesis 2:2", "Complevitque Deus die septimo opus suum quod fecerat: et requievit die septimo ab universo opere "
                    "quod patrarat",
     "Deus concluiu no sétimo dia a obra que fizera e descansou de toda a obra que realizara"),
    ("Genesis 2:3", "cessaverat ab omni opere suo quod creavit Deus ut faceret",
     "Deus cessara de toda a sua obra que criou"),
]


# --- filiação, filhos, único --------------------------------------------------------------------------------------------
def _filhos(ctx, pessoa):
    """{filho: [relações de fato]} dos genitores da pessoa (equivalências da consulta), na ordem do texto: a 1ª
    ocorrência de fato de QUALQUER vínculo do filho (Ismael pelo parto de 16:15, Rúben por 29:32)."""
    from consulta.equivalencias import vinculo_parental
    out = {}
    for f in ctx.grafo.relacoes(pessoa):
        v = vinculo_parental(f)
        if v and v.genitor in pessoa and f.fato:
            out.setdefault(v.filho, []).append(f)
    primeira = {}
    for f in ctx.grafo.relacoes(set(out)):
        v = vinculo_parental(f)
        if v and v.filho in out and f.fato:
            for r, e in _fato_e_fala(f)[0]:   # desempate no mesmo versículo: a evidência da lista vai até o nome
                primeira[v.filho] = min(primeira.get(v.filho, (999, 0, 0)), _ref_ord(r) + (len(e),))
    return dict(sorted(out.items(), key=lambda kv: primeira.get(kv[0], (999, 0, 0))))


def _lista_nomes(ctx, ids):
    nomes = [ctx.N(i) for i in ids]
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _versiculos_do_filho(ctx, filho):
    """Versículo(s) de cada item da lista (pedido do usuário, 2026-11-26): o 1º versículo de fato de QUALQUER vínculo
    parental do filho (parto, lista) e o da nomeação no versículo seguinte (Ismael 16:15; Isaac 21:2 e 21:3)."""
    from consulta.equivalencias import vinculo_parental
    refs = set()
    for f in ctx.grafo.relacoes({filho}):
        v = vinculo_parental(f)
        if v and v.filho == filho and f.fato:
            refs |= {r for r, _ in _fato_e_fala(f)[0]}
    if not refs:
        return []
    primeira = min(refs, key=_ref_ord)
    out = [primeira]
    cap, ver = _ref_ord(primeira)[:2]
    for f in ctx.grafo.relacoes({filho}):
        if f.relacao == "NOMINAVIT" and f.destino == filho and f.fato:
            for r, _ in _fato_e_fala(f)[0]:
                if _ref_ord(r)[:2] == (cap, ver + 1) and r not in out:
                    out.append(r)
    return out


def _lista_com_versiculos(ctx, ids):
    """«Ismael (Gn 16:15); Isaac (Gn 21:2 e Gn 21:3); Zamran, …, Jesboc e Sue (Gn 25:2)»: irmãos seguidos com o mesmo
    versículo num item só."""
    from consulta.conclusoes import ref_curta
    grupos = []
    for i in ids:
        refs = tuple(_versiculos_do_filho(ctx, i))
        if grupos and grupos[-1][1] == refs:
            grupos[-1][0].append(i)
        else:
            grupos.append(([i], refs))
    itens = []
    for nomes, refs in grupos:
        txt = _lista_nomes(ctx, nomes)
        if refs:
            txt += f" ({' e '.join(ref_curta(r) for r in refs)})"   # «Gn» em cada uma: o rodapé de fontes as lê
        itens.append(txt)
    return "; ".join(itens)


def _filhos_num(a, ctx):
    antes, _ = _papeis(a, ctx)
    if not antes or a.numero is None:
        return _nao_cobre()
    x = antes[0]
    pessoa = _pessoa(ctx, x)
    filhos = _filhos(ctx, pessoa)
    # numeral literal (R-Q2): «filii … <numeral>» na evidência, na âncora ou no fecho de uma relação de fato
    literal = []
    for fs in filhos.values():
        for f in fs:
            pares = _fato_e_fala(f)[0] + [(f.atributos.get(f"referencia_{k}"), f.atributos.get(f"evidencia_{k}"))
                                          for k in ("ancora", "fecho")]
            for ref, ev in pares:
                if ref and ev and re.search(r"\bfilii\b", ev, re.I) and numeral_latino(ev):
                    literal.append((ref, ev, numeral_latino(ev)[0]))
    literal = list(dict.fromkeys(literal))
    nome_x = ctx.N(sorted(pessoa)[0]) if not x.ids else ctx.N(x.ids[0])
    lista = f"O grafo registra {len(filhos)} filhos de {nome_x}, com nome: {_lista_com_versiculos(ctx, list(filhos))}." \
        if filhos else ""
    iguais = [(r, e) for r, e, n in literal if n == a.numero]
    if iguais:
        return Resultado(LITERAL, diz=[f"A narração dá o número: {_cits(iguais[:1])}.", lista])
    if filhos and len(filhos) == a.numero:
        return Resultado(PROXIMO, ["só contagem, por dedução"], diz=[lista],
                         interpretacao=[f"O número {a.numero} é contagem do grafo; nenhum versículo o escreve."])
    if filhos or literal:
        diz = [lista] if lista else []
        diz += [f"A narração dá o número: {_cits([(r, e)])}." for r, e, _ in literal[:1]]
        return Resultado(NAO_AFIRMA, ["registra outra coisa"], diz=diz)
    return _ausencia()


def _unico(a, ctx):
    antes, depois = _papeis(a, ctx)
    if not antes or not depois:
        return _nao_cobre()
    x, y = _pessoa(ctx, antes[0]), _pessoa(ctx, depois[0])
    filhos = _filhos(ctx, y)
    outros = [i for i in filhos if i not in x]
    falas = []
    for ref, texto in ctx.versiculos_genesis().items():   # «unigenitum» numa fala (22:2), com o nome do filho
        nomes = [i.split("@")[0] for i in x]
        if not quantificador_latino("unico", texto) or not any(re.search(rf"\b{re.escape(n)}\b", texto) for n in nomes):
            continue
        m = re.search(r"[^.;:]*unigenit[^.;:]*", texto)
        if m and re.search(r"\b(?:tuum|tuo|tibi|tu|te|meum|mihi|ego)\b", m.group(0)):
            trecho = m.group(0).strip()
            fim = max((t.end() for n in nomes for t in re.finditer(rf"\b{re.escape(n)}\b", trecho)), default=0)
            trecho = trecho[:fim] if fim else trecho
            falas.append(f"Numa fala de personagem (não é narração), {ctx.N(next(iter(antes[0].ids)))} é chamado "
                         f"“unigênito” {_cits([(ref, trecho)])}.")
    if outros:
        cits = [p for i in outros for f in filhos[i] for p in _fato_e_fala(f)[0][:1]]
        diz = [f"O grafo registra outros filhos de {ctx.N(depois[0].ids[0])}: {_lista_nomes(ctx, outros)} "
               f"{_cits(_mais_longa(cits), 2)}."]
        return Resultado(NAO_AFIRMA, ["registra outra coisa"], diz=diz, falas=falas)
    if any(i in x for i in filhos):
        return Resultado(PROXIMO, ["só contagem, por dedução"], falas=falas,
                         interpretacao=["Que seja o único é contagem do grafo; nenhum versículo narrado o escreve."])
    return _ausencia(falas=falas)


def _par(a, ctx):
    antes, depois = _papeis(a, ctx)
    if not antes or not depois:
        return None
    return antes[0], depois[0], _pessoa(ctx, antes[0]), _pessoa(ctx, depois[0])


def _relacao_entre(a, ctx, rels, frase_fn, ambos_sentidos=True, extra_diz=None):
    """Veredito genérico de uma relação entre duas pessoas (irmandade, casamento, filiação)."""
    par = _par(a, ctx)
    if not par:
        return _nao_cobre()
    mx, my, x, y = par
    fs = [f for f in ctx.grafo.relacoes(x | y) if f.relacao in rels and (
        (f.origem in x and f.destino in y) or (ambos_sentidos and f.origem in y and f.destino in x))]
    fs = list({f.chave: f for f in fs}.values())
    r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
    falas = []
    for f in fs:
        fato, fala = _fato_e_fala(f)
        if fato:
            r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
            r.diz.append(f"{frase_fn(f)} {_cits(fato)}.")
        falas += [(_ref_ord(ref_ev[0]), _linha_fala(ctx, f, frase_fn(f), [ref_ev])) for ref_ev in fala]
    r.falas = [l for _, l in sorted(falas)]   # na ordem do texto
    if r.veredito != LITERAL and r.falas:
        r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, ["só em fala"], False, False
        r.interpretacao.append(f"A afirmação está só na fala de {_falantes(ctx, fs) or 'personagem'}; a narração "
                               "não a faz.")
    if extra_diz:
        r.diz += extra_diz(x, y)
    return r


def _falantes(ctx, fs):
    """Falantes das relações, um por pessoa (Abram/Abraham = «Abrão / Abraão»), na ordem do texto."""
    from consulta.equivalencias import expandir_renomeacoes
    vistos, nomes = set(), []
    for f in sorted(fs, key=lambda f: min((_ref_ord(r) for r in f.referencias), default=(999, 0))):
        fal = f.atributos.get("falante")
        if not fal:
            continue
        grupo = frozenset(expandir_renomeacoes(ctx.grafo, {fal})[0])
        if grupo in vistos:
            continue
        vistos.add(grupo)
        ordem = [x for x in (fal, *sorted(grupo - {fal}))]
        nomes.append(" / ".join(dict.fromkeys(ctx.falante(x) for x in ordem)))
    return _lista_txt(nomes)


def _lista_txt(xs):
    xs = list(xs)
    return "" if not xs else xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1]


# «frater» em sentido amplo (decisão do usuário, 2026-11-26, complemento da dúvida 7 de REVISAO_GN14.md): o texto chama
# «frater» quem é sobrinho (Ló × Abrão, 14:12 «filium fratris Abram»; Jacó × Labão, 29:13 «filium sororis suæ»). Sem
# FRATER_DE no grafo; a verificação dá «algo próximo», com os trechos literais (conferidos por teste) e a nota fixa, só
# com versículos de Gênesis. (pessoas A, pessoas B, narração com «frater», falas com «frater» (ref, trecho, falante),
# narração do parentesco exato, frase do parentesco exato)
FRATER_AMPLO = [
    (("Lot",), ("Abram", "Abraham"),
     [("Genesis 14:14", "captum videlicet Lot fratrem suum"), ("Genesis 14:16", "Lot fratrem suum")],
     [("Genesis 13:8", "fratres enim sumus", "Abram")],
     [("Genesis 14:12", "Lot, et substantiam ejus, filium fratris Abram")], "{a} como filho do irmão de {b}"),
    (("Jacob",), ("Laban",),
     [],
     [("Genesis 29:12", "indicavit ei quod frater esset patris sui", "Jacob"),
      ("Genesis 29:15", "Num quia frater meus es", "Laban")],
     [("Genesis 29:13", "venisse Jacob filium sororis suæ")], "{a} como filho da irmã de {b}"),
]
# nomes exibidos da segunda leva (2026-11-27): Lot, Jacob
NOTA_FRATER = ("Em Gênesis, “frater” também se usa para parentes próximos: Abrão e Lot (13:8; 14:14), Jacob e Labão "
               "(29:12; 29:15).")


def _frater_amplo(x, y, ctx):
    """Resultado «algo próximo» para os pares de FRATER_AMPLO (x, y: ids da pergunta, com renomeações), ou None."""
    for pa, pb, narr, falas, exato, frase_exata in FRATER_AMPLO:
        for xa, xb in ((x, y), (y, x)):
            if xa & set(pa) and xb & set(pb):
                a, b = ctx.N(pa[0]), ctx.N(pb[0])   # a forma do versículo (Abram em 14:12-16)
                r = Resultado(PROXIMO, ["“frater” em sentido amplo"], nota=NOTA_FRATER)
                if narr:
                    r.diz.append(f"A narração chama {a} de “irmão” de {b} {_cits([(ref, t) for ref, t in narr])}.")
                r.diz.append(f"{'Mas a' if narr else 'A'} narração dá {frase_exata.format(a=a, b=b)} "
                             f"{_cits([(ref, t) for ref, t in exato])}.")
                r.falas = [f"Segundo a fala de {ctx.falante(fal)} (não é narração), {a} e {b} são “irmãos” "
                           f"{_cits([(ref, t)])}." for ref, t, fal in falas]
                return r
    return None


def _irmandade(a, ctx):
    def frase(f):
        rel = "irmã" if f.relacao == "SOROR_DE" else "irmão"
        return f"{ctx.N(f.origem)} é {rel} de {ctx.N(f.destino)}"

    def casados(x, y):   # a narração os dá como casados (20:2 «de Sara uxore suo»; 26:8)
        out = []
        for f in ctx.grafo.relacoes(x | y):
            if f.relacao == "UXOR_DE" and ((f.origem in x and f.destino in y) or (f.origem in y and f.destino in x)):
                fato = _fato_e_fala(f)[0]
                if fato:
                    out.append(f"A narração dá {ctx.N(f.origem)} como esposa de {ctx.N(f.destino)} {_cits(fato[:2])}.")
        return out
    r = _relacao_entre(a, ctx, ("FRATER_DE", "SOROR_DE"), frase, extra_diz=casados)
    par = _par(a, ctx)
    if par and r.veredito != LITERAL:
        amplo = _frater_amplo(par[2], par[3], ctx)
        if amplo:
            return amplo
    return r


def _casamento(a, ctx):
    def frase(f):
        rel = "esposa" if f.relacao == "UXOR_DE" else "concubina"
        return f"{ctx.N(f.origem)} foi {rel} de {ctx.N(f.destino)}"
    return _relacao_entre(a, ctx, ("UXOR_DE", "CONCUBINA_DE"), frase)


def _filiacao(a, ctx):
    from consulta.equivalencias import vinculo_parental
    n = a.norm
    par = _par(a, ctx)
    if not par:
        return _nao_cobre()
    mx, my, x, y = par
    # «X é filho de Y» / «Y é pai de X» / «Y gerou X»: filho e genitor pela forma
    if re.search(r"\b(?:pai|mae)\s+de\b|\bgerou\b", n):
        genitor, filho = x, y
    else:
        filho, genitor = x, y
    vinc = [f for f in ctx.grafo.relacoes(filho | genitor)
            if (v := vinculo_parental(f)) and v.filho in filho and v.genitor in genitor]
    r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
    for f in {f.chave: f for f in vinc}.values():
        v = vinculo_parental(f)
        fato, fala = _fato_e_fala(f)
        frase = f"{ctx.N(v.filho)} é filho(a) de {ctx.N(v.genitor)}"
        if fato:
            r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
            r.diz.append(f"{frase} {_cits(fato[:2])}.")
        for p in fala:
            r.falas.append(_linha_fala(ctx, f, frase, [p]))
    if r.veredito != LITERAL and r.falas:
        r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, ["só em fala"], False, False
    if r.veredito == NAO_AFIRMA:
        outros = {vinculo_parental(f).genitor for f in ctx.grafo.relacoes(filho)
                  if (v := vinculo_parental(f)) and v.filho in filho and f.fato}
        if outros:
            r = Resultado(NAO_AFIRMA, ["registra outra coisa"],
                          diz=[f"O grafo registra como genitor(es): {_lista_nomes(ctx, sorted(outros))}."])
    return r


# --- nomeação -----------------------------------------------------------------------------------------------------------
def _nomeacao(a, ctx):
    par = _par(a, ctx)
    if not par:
        return _nao_cobre()
    mx, my, x, y = par
    r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
    portadores = {f.origem for f in ctx.grafo.relacoes(y) if f.relacao == "HAS_NAME" and f.destino in y}
    outros = set()
    for f in ctx.grafo.relacoes(x | y | portadores):
        alvo = f.destino in y or (f.relacao == "NAMED" and f.destino in portadores)
        if f.relacao in ("NOMINAVIT", "NAMED", "RENAMED") and alvo:
            fato, fala = _fato_e_fala(f)
            if f.origem in x and fato:
                r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
                if f.destino in portadores:   # 3:20 Adam NAMED Mulier, Mulier HAS_NAME Heva
                    alvo_txt = ctx.glosas.get(f.destino) or ctx.N(f.destino)
                    art = "à" if alvo_txt.endswith("a") or alvo_txt in ("mulher",) else "ao"
                    r.diz.append(f"{ctx.N(f.origem)} deu {art} {alvo_txt} o nome “{sorted(y)[0]}” {_cits(fato[:2])}.")
                else:
                    r.diz.append(f"{ctx.N(f.origem)} deu o nome a {ctx.N(f.destino)} {_cits(fato[:2])}.")
            elif fato:
                outros.add((f.origem, tuple(fato[:1])))
    if r.veredito == LITERAL:
        return r
    infs = [c for c in ctx.conclusoes_de(f"Quem deu o nome a {my.forma}?") if c.tipo == "inferencia"]
    nome_x = ctx.N(mx.ids[0])
    inf = [c for c in infs if nome_x in c.frase]
    if inf:
        return Resultado(PROXIMO, ["só inferência"], diz=[c.frase for c in inf],
                         interpretacao=[f"Que {nome_x} tenha dado o nome é inferência do contexto; o texto não o "
                                        "escreve."])
    if outros:
        return Resultado(NAO_AFIRMA, ["registra outra coisa"],
                         diz=[f"{ctx.N(o)} deu o nome a {ctx.N(my.ids[0])} {_cits(list(p))}." for o, p in sorted(outros)])
    return r


# --- morte, sepultura, lugar, vida, realeza ----------------------------------------------------------------------------
def _casa_lugar(f, lugar):
    """A relação aponta para o lugar da afirmação? Nó (ids) ou forma latina sem nó (Belém = «hæc est Bethlehem»)."""
    if f.destino in set(lugar.ids):
        return True
    txt = " ".join(str(f.atributos.get(k, "")) for k in ("identificacao", "local_literal"))
    txt += " " + " ".join(f.evidencias)
    return any(re.search(rf"\b{re.escape(fl)}\b", txt) for fl in lugar.formas_lexico)


def _em(lugar, ctx):
    from consulta.conclusoes import lugar_com
    return lugar_com("em", lugar, None, ctx.N(lugar))


def _sepultado(x, ctx):
    from consulta.conclusoes import feminino
    return "sepultada" if feminino(x, ctx.grafo.relacoes({x})) else "sepultado"


def _lugar_da_afirmacao(a, ctx):
    _, depois = _papeis(a, ctx)
    return next((m for m in depois if m.ids or m.formas_lexico), None)


def _morte(a, ctx):
    antes, _ = _papeis(a, ctx)
    lugar = _lugar_da_afirmacao(a, ctx)
    if not antes or not lugar:
        return _nao_cobre()
    x = _pessoa(ctx, antes[0])
    fatos = ctx.grafo.relacoes(x)
    r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
    mortes = [f for f in fatos if f.relacao == "MORTUUS_IN" and f.origem in x]
    for f in mortes:
        fato, fala = _fato_e_fala(f)
        if _casa_lugar(f, lugar) and fato:
            r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
            r.diz.append(f"{ctx.N(f.origem)} morreu {_em(f.destino, ctx)} {_cits(fato)}.")
    if r.veredito == LITERAL:
        return r
    motivos, interp = [], []
    for f in mortes:
        fato, fala = _fato_e_fala(f)
        if fala:
            r.falas.append(_linha_fala(ctx, f, f"{ctx.N(f.origem)} morreu {_em(f.destino, ctx)}", fala))
            if _casa_lugar(f, lugar):
                motivos.append("só em fala")
    for e in ctx.grafo.entidades(x):   # a morte narrada, sem lugar (35:19 «Mortua est ergo Rachel»)
        for at in e.atributos:
            if at.nome == "morte" and at.fato:
                pares = [(at.referencias[0], at.evidencias[0])] if at.referencias and at.evidencias else []
                r.diz.append(f"A narração registra a morte de {ctx.N(e.id)}, sem dizer onde {_cits(pares)}.")
    for f in fatos:
        if f.relacao == "SEPULTUS_IN" and f.origem in x and _casa_lugar(f, lugar):
            fato, fala = _fato_e_fala(f)
            lit = f.atributos.get("local_literal", "")
            ident = f.atributos.get("identificacao", "")
            if fato:
                r.diz.append(f"{ctx.N(f.origem)} foi {_sepultado(f.origem, ctx)} «{lit}»"
                             + (f", «{ident}»" if ident else "") + f" {_cits(fato)}.")
                motivos.append("outro fato vizinho: sepultura, não lugar da morte")
                if re.search(r"\b(?:via|viam|juxta|ad)\b", lit):
                    motivos.append("mais estreito")
                    interp.append(f"O texto qualifica o lugar («{lit}»); “em {lugar.forma}” perde essa qualificação.")
                interp.append(f"O texto liga {lugar.forma} à sepultura de {ctx.N(f.origem)}, não ao lugar da morte.")
            for p in fala:
                r.falas.append(_linha_fala(ctx, f, f"{ctx.N(f.origem)} foi {_sepultado(f.origem, ctx)} "
                                                   f"{_em(f.destino, ctx)}", [p]))
    if motivos:
        r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, motivos, False, False
        r.interpretacao += interp + [f"“Morreu em {lugar.forma}” não está no texto."]
        return r
    outros = [f for f in mortes if _fato_e_fala(f)[0]]
    if outros:
        return Resultado(NAO_AFIRMA, ["registra outra coisa"],
                         diz=[f"{ctx.N(f.origem)} morreu {_em(f.destino, ctx)} {_cits(_fato_e_fala(f)[0])}."
                              for f in outros])
    return r


def _sepultura(a, ctx):
    antes, _ = _papeis(a, ctx)
    lugar = _lugar_da_afirmacao(a, ctx)
    if not antes or not lugar:
        return _nao_cobre()
    x = _pessoa(ctx, antes[0])
    r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
    outros = []
    for f in ctx.grafo.relacoes(x):
        if f.relacao != "SEPULTUS_IN" or f.origem not in x:
            continue
        fato, fala = _fato_e_fala(f)
        frase = f"{ctx.N(f.origem)} foi {_sepultado(f.origem, ctx)} {_em(f.destino, ctx)}"
        if _casa_lugar(f, lugar):
            if fato:
                r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
                r.diz.append(f"{frase} {_cits(fato)}.")
            for p in fala:
                r.falas.append(_linha_fala(ctx, f, frase, [p]))
        elif fato:
            outros.append(f"{frase} {_cits(fato)}.")
    if r.veredito != LITERAL and r.falas:
        r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, ["só em fala"], False, False
    elif r.veredito == NAO_AFIRMA and outros:
        return Resultado(NAO_AFIRMA, ["registra outra coisa"], diz=outros)
    return r


def _lugar(a, ctx):
    from consulta.conclusoes import lugar_com
    antes, _ = _papeis(a, ctx)
    lugar = _lugar_da_afirmacao(a, ctx)
    if not antes or not lugar:
        return _nao_cobre()
    x = _pessoa(ctx, antes[0])
    n = a.norm
    rel = "MIGRAVIT_DE" if re.search(r"\bsaiu\s+de\b", n) else "MIGRAVIT_AD" if re.search(r"\bfoi\s+para\b", n) \
        else "HABITAVIT_IN"
    verbo = {"HABITAVIT_IN": ("habitou", "em"), "MIGRAVIT_AD": ("foi", "para"), "MIGRAVIT_DE": ("saiu", "de")}
    fatos = [f for f in ctx.grafo.relacoes(x) if f.origem in x and f.relacao in verbo]

    def linha(f, pares):
        v, p = verbo[f.relacao]
        return f"{ctx.N(f.origem)} {v} {lugar_com(p, f.destino, None, ctx.N(f.destino))} {_cits(pares)}."
    if "nunca" in a.quantificadores or a.negacao:
        # «nunca saiu de L» / «nunca foi para L»: o contrário narrado desmente (R-Q3); sem ele, ausência
        if rel == "MIGRAVIT_DE":
            contra = [f for f in fatos if (f.relacao == "MIGRAVIT_DE" and _casa_lugar(f, lugar)) or
                      (f.relacao == "MIGRAVIT_AD" and not _casa_lugar(f, lugar))]
        else:
            contra = [f for f in fatos if f.relacao == rel and _casa_lugar(f, lugar)]
        contra = [f for f in contra if _fato_e_fala(f)[0]]
        if contra:
            diz = [linha(f, _fato_e_fala(f)[0]) for f in contra]
            diz += [linha(f, _fato_e_fala(f)[0]) for f in fatos if f.relacao == "MIGRAVIT_DE" and f not in contra
                    and _fato_e_fala(f)[0]]
            return Resultado(NAO_AFIRMA, ["registra o contrário"], diz=diz)
        return _ausencia()
    r = Resultado(NAO_AFIRMA, ["no que o grafo cobre"], trechos=True, ressalva=True)
    for f in fatos:
        if f.relacao == rel and _casa_lugar(f, lugar):
            fato, fala = _fato_e_fala(f)
            if fato:
                r.veredito, r.motivos, r.trechos, r.ressalva = LITERAL, [], False, False
                r.diz.append(linha(f, fato))
            for p in fala:
                r.falas.append(_linha_fala(ctx, f, linha(f, []).rstrip(" ."), [p]))
    if r.veredito != LITERAL and r.falas:
        r.veredito, r.motivos, r.trechos, r.ressalva = PROXIMO, ["só em fala"], False, False
    return r


def _vida(a, ctx):
    antes, _ = _papeis(a, ctx)
    if not antes or a.numero is None:
        return _nao_cobre()
    x = _pessoa(ctx, antes[0])
    for e in ctx.grafo.entidades(x):
        for at in e.atributos:
            if at.nome == "duracao_vida" and at.fato:
                pares = [(at.referencias[0], at.evidencias[0])] if at.referencias and at.evidencias else []
                linha = f"{ctx.N(e.id)} viveu {at.valor} anos {_cits(pares)}."
                if int(at.valor) == a.numero:
                    return Resultado(LITERAL, diz=[linha])
                return Resultado(NAO_AFIRMA, ["registra outra coisa"], diz=[linha])
    return _ausencia()


def _realeza(a, ctx):
    antes, _ = _papeis(a, ctx)
    lugar = _lugar_da_afirmacao(a, ctx)
    if not antes:
        return _nao_cobre()
    x = _pessoa(ctx, antes[0])
    reis = [f for f in ctx.grafo.relacoes(x) if f.relacao == "REX_DE" and f.origem in x]
    ok = [f for f in reis if not lugar or _casa_lugar(f, lugar)]
    if ok and _fato_e_fala(ok[0])[0]:
        return Resultado(LITERAL, diz=[f"{ctx.N(f.origem)} foi rei de {ctx.N(f.destino)} {_cits(_fato_e_fala(f)[0])}."
                                       for f in ok])
    if reis:
        return Resultado(NAO_AFIRMA, ["registra outra coisa"],
                         diz=[f"{ctx.N(f.origem)} foi rei de {ctx.N(f.destino)} {_cits(_fato_e_fala(f)[0])}."
                              for f in reis])
    return _ausencia()


# --- menção ------------------------------------------------------------------------------------------------------------
# Nomes que a consulta não reconhece (sem nó nem apelido) e que a verificação de menção procura, com a grafia latina
# da edição (2026-11-24, «Moisés aparece em Gênesis?»). Tabela só desta verificação: não muda o reconhecimento de
# nomes («Quem foi Moisés?» continua «Não encontrei ‘Moisés’ em Gênesis 1–50»).
NOMES_PROCURADOS = {"moises": ("Moisés", ["Moyses", "Moysen", "Moysi", "Moyse"])}

# 1ª ocorrência na Vulgata (edição Clementina) PELO LÉXICO (lexico/nomes.json, campo primeira_ocorrencia; a menor entre
# as formas procuradas, na ordem dos livros da edição), para o nome que não está em Gn 1–50 (pedido do usuário,
# 2026-11-26; revoga, só aqui, o «nada de outros livros nas respostas» de 2026-11-24). Só a referência e a forma, marcadas
# como fora de Gênesis, sem texto do outro livro. Copiada do léxico porque a Pipe não leva o léxico; o teste a recalcula.
PRIMEIRA_OCORRENCIA_VULGATA = {"moises": ("Exodus 2:10", "Moyses")}
LIVROS_PT = {"Exodus": "Êxodo", "Leviticus": "Levítico", "Numeri": "Números", "Deuteronomium": "Deuteronômio"}


def _ref_pt(ref):
    livro, cv = ref.rsplit(" ", 1)
    return f"{LIVROS_PT.get(livro, livro)} {cv}"


@dataclass
class _NomeProcurado:
    forma: str
    ids: list
    formas_lexico: list


def _mencao(a, ctx):
    antes, _ = _papeis(a, ctx)
    if not antes:
        palavra = re.match(r"\W*([A-ZÀ-Ý][\wÀ-ÿ]*)", a.texto)
        chave = _sem_acento(palavra.group(1)) if palavra else ""
        if chave not in NOMES_PROCURADOS:
            nome = palavra.group(1) if palavra else a.texto
            return Resultado(NAO_AFIRMA, ["nome não reconhecido em Gênesis 1–50"],
                             diz=[f"Nenhum nome de Gênesis 1–50 conhecido pela consulta corresponde a “{nome}”."],
                             trechos=True, ressalva=True)
        forma, latinas = NOMES_PROCURADOS[chave]
        antes = [_NomeProcurado(forma, [], latinas)]
    m = antes[0]
    formas = set(m.formas_lexico) | {i.split("@")[0] for i in m.ids}
    for ref, texto in ctx.versiculos_genesis().items():
        for fl in sorted(formas):
            hit = re.search(rf"\b{re.escape(fl)}\w*", texto)
            if hit:
                return Resultado(LITERAL, diz=[f"O nome {m.forma} aparece em Gênesis 1–50; a 1ª ocorrência: "
                                               f"{_cits([(ref, _oracao(texto, hit.start()))])}."])
    procurado = ", ".join(f"“{f}”" for f in sorted(formas)) or "nenhuma forma latina"
    diz = [f"Nenhum versículo de Gênesis 1–50 traz o nome {m.forma} (formas latinas procuradas: {procurado})."]
    fora = PRIMEIRA_OCORRENCIA_VULGATA.get(_sem_acento(m.forma))
    if fora:
        diz.append(f"Fora de Gênesis (fora desta base): pelo léxico da edição, a 1ª ocorrência do nome na Vulgata é "
                   f"{_ref_pt(fora[0])} (“{fora[1]}”).")
    return Resultado(NAO_AFIRMA, ["o nome não aparece em Gênesis 1–50"], diz=diz)


def _oracao(texto, i):
    a = max([0] + [x.end() for x in re.finditer(r"[.;:]", texto[:i])])
    b = re.search(r"[.;:]", texto[i:])
    return texto[a:i + b.start() if b else len(texto)].strip()


TRATADORES = {"criacao": _criacao, "filhos_num": _filhos_num, "unico": _unico, "irmandade": _irmandade,
              "casamento": _casamento, "filiacao": _filiacao, "nomeacao": _nomeacao, "morte": _morte,
              "sepultura": _sepultura, "lugar": _lugar, "vida": _vida, "realeza": _realeza, "mencao": _mencao}


def verificar(a, ctx):
    """Resultado do veredito da afirmação (árvore da seção 3)."""
    if a.tipo is None or a.tipo not in TRATADORES:
        return _nao_cobre()
    return TRATADORES[a.tipo](a, ctx)


def texto_da_resposta(a, r, trechos):
    """Corpo da resposta por código: veredito, o que o texto diz, falas, parte 3, trechos."""
    linhas = [f"**Veredito:** {r.frase()}", ""]
    if r.diz:
        linhas += ["**O que o texto diz**", ""] + [f"- {l}" for l in r.diz if l] + [""]
    if r.falas:
        linhas += ["**Em falas de personagens (não é narração)**", ""] + [f"- {l}" for l in r.falas] + [""]
    if r.leitura_ampla:
        linhas += ["**O que está em Gênesis 1–50 e de onde viria a leitura mais ampla**", "", r.leitura_ampla, ""]
    elif r.interpretacao and r.veredito in (PROXIMO, NAO_AFIRMA):
        linhas += ["**O que seria interpretação**", ""] + list(dict.fromkeys(r.interpretacao)) + [""]
    if r.nota:
        linhas += ["**Nota**", "", r.nota, ""]
    if r.ressalva:
        linhas += [RESSALVA, ""]
    if r.trechos:
        from consulta.conclusoes import ref_curta
        linhas += [f"**{NOTA_TRECHOS}**", ""]
        linhas += [f"- {ref_curta(ref)}: «{t}»" for ref, t in trechos] or ["- (a busca não encontrou trechos)"]
        linhas.append("")
    return "\n".join(linhas).rstrip() + "\n"
