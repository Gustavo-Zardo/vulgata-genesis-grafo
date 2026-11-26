"""Equivalências SÓ na consulta (PLANO_FASE_CONSULTA.md 2.3): o grafo guarda as relações próprias de cada molde.

- genitor -> filho: X GENUIT Y ~ Y FILIUS_DE X ~ Y FILIA_DE X ~ X PEPERIT Y (mãe) ~ X PATER_DE Y;
- renomeação: X RENAMED Y com as duas pontas 'persona' -> mesma pessoa (Jacob ~ Israel, Abram ~ Abraham,
  Sarai ~ Sara). Israel@Gen32:32 (o povo) é outro id e nunca entra por esse caminho.
"""

import re
from dataclasses import dataclass

# relação -> (lado do genitor, lado do filho)
PARENTAIS = {"GENUIT": ("origem", "destino"), "PEPERIT": ("origem", "destino"), "PATER_DE": ("origem", "destino"),
             "FILIUS_DE": ("destino", "origem"), "FILIA_DE": ("destino", "origem")}

# Intenção de NOMEAÇÃO por lista EXPLÍCITA de variantes das palavras-chave (decisão do usuário, 2026-11-16: «Quem deu
# o noma a Efraim?» não era reconhecida). Só as palavras da intenção; nomes próprios NUNCA por aproximação.
VARIANTES_NOME = ("nome", "noma", "nomes", "nomeou", "nomeado", "nomeada", "chamou", "chamado", "chamada",
                  "chamados", "chamadas", "deu o nome", "deu o noma", "pôs o nome", "pos o nome", "pôs o noma")
RX_NOME = re.compile(r"\b(?:" + "|".join(re.escape(v) for v in sorted(VARIANTES_NOME, key=len, reverse=True))
                     + r")\b", re.I)

# Realeza (REX_DE, 2026-11-17): palavras explícitas da intenção.
RX_REI = re.compile(r"\b(?:rei|reis|reinou|reinaram|reinado|reino|reinar|regnavit)\b", re.I)

INTENCOES = {
    "parentesco": ("filh", "pai", "mãe", "mae", "gerou", "nasceu", "nasc", "deu à luz", "deu a luz", "irm",
                   "descend", "neto", "genealog", "família", "familia", "povo", "naç", "nac"),
    "nome": ("renome", "apelid"),   # + RX_NOME (variantes explícitas)
    "lugar": ("onde", "morou", "habitou", "foi para", "saiu de", "lugar", "terra de"),
    "vida": ("morreu", "morte", "viveu", "anos", "idade", "quantos"),
    "criacao": ("criou", "criação", "criacao", "fez", "produziu", "formou"),
    "conjuge": ("mulher de", "esposa", "marido", "casou", "casad", "casamento", "concubina"),
    "servidao": ("serva", "escrava", "ancila", "criada"),   # ANCILLA_DE (patriarcas, 2026-11-17)
}
RELACOES_POR_INTENCAO = {
    "parentesco": set(PARENTAIS) | {"FRATER_DE", "SOROR_DE", "PATER_GENTIS"},   # povos descendentes (2026-11-20)
    "nome": {"RENAMED", "NAMED", "HAS_NAME", "NOMINAVIT"},
    "lugar": {"HABITAVIT_IN", "MIGRAVIT_AD", "MIGRAVIT_DE", "MORTUUS_IN", "SEPULTUS_IN"},
    "vida": {"MORTUUS_IN", "SEPULTUS_IN", "GENUIT"},
    "conjuge": {"UXOR_DE", "CONCUBINA_DE"},
    "realeza": {"REX_DE"},   # Abimelech e reis de Edom (2026-11-17)
    "servidao": {"ANCILLA_DE"},   # CONCUBINA_DE: Gn 36:12 (2026-11-17)
    "criacao": {"CREATED", "PRODUCES", "COMMANDS_EXISTENCE_OF", "CAUSES_APPEARANCE_OF", "AEDIFICAVIT"},
}


@dataclass
class VinculoParental:
    genitor: str
    filho: str
    relacao: str
    fato: object


def vinculo_parental(f):
    lados = PARENTAIS.get(f.relacao)
    if not lados:
        return None
    return VinculoParental(getattr(f, lados[0]), getattr(f, lados[1]), f.relacao, f.fato)


def intencoes(pergunta):
    p = pergunta.lower()
    achadas = {nome for nome, chaves in INTENCOES.items() if any(c in p for c in chaves)}
    if RX_NOME.search(p):
        achadas.add("nome")
    if RX_REI.search(p):
        achadas.add("realeza")
    return achadas


def expandir_renomeacoes(grafo, ids):
    """ids + as outras designações da mesma pessoa por RENAMED (persona -> persona), até fechar."""
    atuais, grupos = set(ids), {}
    while True:
        novos = set()
        for f in grafo.relacoes(atuais):
            if f.relacao == "RENAMED" and f.tipo_origem == "persona" and f.tipo_destino == "persona":
                for a, b in ((f.origem, f.destino), (f.destino, f.origem)):
                    if a in atuais and b not in atuais:
                        novos.add(b)
                        grupos.setdefault(a, set()).add(b)
        if not novos:
            return atuais, grupos
        atuais |= novos


def filhos_de(fatos, ids):
    """Filhos de qualquer id pelas equivalências: {filho: [VinculoParental]}."""
    out = {}
    for f in fatos:
        v = vinculo_parental(f)
        if v and v.genitor in ids:
            out.setdefault(v.filho, []).append(v)
    return out


def genitores_de(fatos, ids):
    out = {}
    for f in fatos:
        v = vinculo_parental(f)
        if v and v.filho in ids:
            out.setdefault(v.genitor, []).append(v)
    return out


import re as _re

_FILHOS_DE = _re.compile(r"\bfilh[oa]s\s+de\b", _re.I)
_FILHO_DE = _re.compile(r"\bfilh[oa]\s+de\b", _re.I)
_MAE_PAI_DE = _re.compile(r"\b(?:m[ãa]e|pai)\s+de\b", _re.I)


# Intenção «filhos» por formas EXPLÍCITAS (decisões sobre PROPOSTA_USO_REAL.md, item 1, 2026-11-19): artigo ou
# palavra antes de «filho(s)/filha(s) de X» («qual o nome do filho de Abraão?», «quem é o filho de X», «quais os filhos
# de X»), o plural «filhos de X», «X teve filhos?», «X é pai/mãe de quem?», «de quem X é pai?». Com um nome ANTES de
# «filho» («Isaac é (o) filho de Abraão?») continua sendo verificação.
RX_ARTIGO_FILHO = re.compile(r"\b(?:o|um|os|uns|a|as|do|dos|da|das|ao|aos|seus?|suas?)\s+filh[oa]s?\s+"
                             r"d(?:e|o|a|os|as)\b", re.I)
RX_FILHOS_PLURAL = re.compile(r"\bfilh[oa]s\s+d(?:e|o|a|os|as)\b", re.I)
RX_GENITOR_DE_QUEM = re.compile(r"\b(?:pai|m[ãa]e)\s+de\s+quem\b|\bde\s+quem\b[^?]*\b(?:é|e|foi|era)\s+(?:o\s+|a\s+)?"
                                r"(?:pai|m[ãa]e)\b|\bteve\s+filh[oa]s?\b|\bfilh[oa]s?\s+(?:teve|tinha|gerou)\b", re.I)


def genitores_da_pergunta(pergunta, mencoes):
    """ids do genitor quando a pergunta pede os FILHOS de alguém (lista acima); [] se não pede."""
    pessoas = sorted(((pergunta.find(m.forma), m) for m in mencoes if m.ids and m.ids != ["Deus"]),
                     key=lambda x: x[0])
    m = RX_ARTIGO_FILHO.search(pergunta or "") or RX_FILHOS_PLURAL.search(pergunta or "")
    if m:
        antes = [x for p, x in pessoas if 0 <= p < m.start()]
        depois = [x for p, x in pessoas if p >= m.end()]
        if not antes and depois:
            return list(depois[0].ids)
    if RX_GENITOR_DE_QUEM.search(pergunta or "") and pessoas:
        return list(pessoas[0][1].ids)
    return []


def papeis_parentesco(pergunta, mencoes):
    """{id: 'genitor'|'filho'} pelo padrão da pergunta: "filhos de X" -> X genitor; "mãe/pai de X" -> X filho;
    "X era filha de Y" -> X (o sujeito) filho. Vazio se a pergunta não define papéis."""
    genitores = genitores_da_pergunta(pergunta, mencoes)
    if genitores:   # intenção «filhos» (2026-11-19): o nome é o genitor, também no singular «o filho de X»
        return {i: "genitor" for i in genitores}
    pos = {i: pergunta.find(m.forma) for m in mencoes for i in m.ids}
    papeis = {}
    for rx, papel in ((_FILHOS_DE, "genitor"), (_MAE_PAI_DE, "filho")):
        for m in rx.finditer(pergunta):
            depois = [i for i, p in pos.items() if p >= m.end()]
            for i in depois if papel == "filho" else sorted(depois, key=lambda i: pos[i])[:1]:
                papeis.setdefault(i, papel)
    if not papeis and _FILHO_DE.search(pergunta):
        sujeito = [i for i, p in sorted(pos.items(), key=lambda kv: kv[1]) if i != "Deus"][:1]
        for i in sujeito:
            papeis[i] = "filho"
    return papeis


# Agentes citados por TÍTULO (sem nó no grafo; "faraó" minúsculo não é menção de nome) — lista explícita, 2026-11-14
TITULOS_AGENTE = {"Pharao": _re.compile(r"\bfara[óo]s?\b|\bPharao\w*", _re.I)}
RELACOES_NOMEACAO = ("NOMINAVIT", "NAMED")


def _base(ident):
    return str(ident).split("@")[0]


def agentes_da_pergunta(pergunta, mencoes, nomeado):
    """Nomes-base de quem a pergunta cita além do nomeado (pessoas mencionadas, nomes do texto sem nó, títulos):
    em "Que nome o faraó deu a José?" -> {"Pharao"}. Vazio = a pergunta não especifica o agente (2026-11-14)."""
    # a menção do próprio nomeado não cita agente (2026-11-20: «Canaã» = Chanaan + TerraChanaan; a terra não é agente)
    outras = [m for m in mencoes if nomeado not in m.ids]
    out = {_base(i) for m in outras for i in m.ids} | {_base(lx) for m in outras for lx in getattr(m, "formas_lexico", [])}
    out |= {t for t, rx in TITULOS_AGENTE.items() if rx.search(pergunta or "")}
    out.discard(_base(nomeado))
    return out


def relevantes(fatos, pergunta, mencoes, intents, conclusoes=()):
    """Só os fatos que envolvem as entidades da pergunta no papel pedido (decisão do usuário, 2026-11-11):
    - fato que liga duas entidades mencionadas: sempre;
    - fato do tipo pedido pela pergunta (intenção) com uma entidade mencionada — no papel certo, para parentesco;
    - fatos que sustentam as conclusões pré-calculadas: sempre;
    - nomeação (NOMINAVIT/NAMED) quando a pergunta cita o agente: só a desse agente (2026-11-14: "Que nome o faraó deu a
      José?" não traz «Rachel deu nome a Joseph», 30:24).
    Sem intenção reconhecida: todos (comportamento anterior)."""
    if not intents:
        return list(fatos)
    mencionados = {i for m in mencoes for i in m.ids if i != "Deus"} or {i for m in mencoes for i in m.ids}
    tipos = set().union(*(RELACOES_POR_INTENCAO.get(i, set()) for i in intents))
    papeis = papeis_parentesco(pergunta, mencoes)
    das_conclusoes = {r for c in conclusoes for r in c.relacoes}
    out = []
    for f in fatos:
        if f.chave in das_conclusoes or (f.origem in mencionados and f.destino in mencionados):
            out.append(f)
            continue
        if f.relacao not in tipos:
            continue
        if f.relacao in RELACOES_NOMEACAO and f.destino in mencionados:
            agentes = agentes_da_pergunta(pergunta, mencoes, f.destino)
            if agentes and _base(f.origem) not in agentes:
                continue
        ponta = f.origem if f.origem in mencionados else f.destino if f.destino in mencionados else None
        if ponta is None:
            continue
        v = vinculo_parental(f)
        if v and papeis:
            papel = papeis.get(ponta)
            if papel is None or (papel == "genitor" and v.genitor != ponta) or (papel == "filho" and v.filho != ponta):
                continue
        out.append(f)
    return out
