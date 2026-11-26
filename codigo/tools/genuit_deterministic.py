#!/usr/bin/env python3
"""GENUIT (gerou) — recorte conservador (2026-11-09, decisão do usuário).

X GENUIT Y só quando X e Y são nomes próprios explícitos NO MESMO VERSÍCULO:
  (a) "X [autem|vero|quoque] genuit Y"            (ex.: "Porro Chus genuit Nemrod")
  (b) sujeito do versículo em molde de genealogia + "et genuit Y" / "postquam genuit Y"
      ("Vixit(que) [autem|quoque|vero] X ...", "[Porro|Et] X [quoque…] vixit ...",
       "Et vixit X ...")
Repetições ("postquam genuit Y") viram a mesma tripla com outra evidência.

Fica FORA (sem decidir):
  - listas coordenadas ("genuit Abram, et Nachor, et Aran", "Sidonem … Hethæum");
  - verbo antes dos dois nomes ("Genuitque Ada Jabel"), sujeito em genitivo
    ("dies Adam, postquam genuit Seth"), relativa ("quem genuit"), pronome
    ("octo istos genuit"), objeto sem nome ("filium", "filios et filias");
  - pares com homônimos não desambiguados (Henoch e Lamech da linhagem de Caim,
    Gen 4:18) — PENDENCIAS.md.
Nomes pelo léxico automático (tools/lexico.py, 2026-11-10; antes: dicionário explícito):
forma declinada -> nominativo sem trema ("Mathusalam" -> Mathusala, "Mavia ¨el" -> Maviael);
nome fora do léxico não casa.
"""

import re
from dataclasses import dataclass

try:
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.lexico import no as lexico_no
    from tools.numeros_latinos import numeral_para_int
    from tools.pessoas import nome_exibicao, resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:  # quando tools/ está no sys.path (testes)
    from nomes_latinos import FIM_NOME, NOME
    from lexico import no as lexico_no
    from numeros_latinos import numeral_para_int
    from pessoas import nome_exibicao, resolver
    from vulgata_ref import spans_versiculos


@dataclass(frozen=True)
class GenuitEvent:
    pai: str
    filho: str
    evidence: str
    # idade_ao_gerar (decisão do usuário, 2026-11-09): só da fórmula
    # "Vixit X N annis, et genuit Y" no MESMO versículo; sem somas/inferências.
    idade: int | None = None
    idade_numeral: str = ""
    idade_evidencia: str = ""
    # Lista coordenada com idade (Thare 11:26): a idade NÃO vai para a aresta;
    # fica no registro do evento coordenado (decisão do usuário, 2026-11-10).
    evento_coordenado: str = ""


@dataclass(frozen=True)
class EventoCoordenado:
    id: str
    sujeito: str
    objetos: tuple
    idade_ao_gerar: int
    idade_ao_gerar_numeral: str
    evidence: str
    referencia: str


# Forma no texto (espaços normalizados) -> nó canônico.
# Nomes: léxico automático (tools/lexico.py, decisão do usuário 2026-11-10) no lugar do
# dicionário próprio. O molde "X genuit Y" já diz que a ocorrência é pessoa (sem filtro de tipo).

# Homônimos (Henoch, Lamech, Nachor): ids por primeira aparição, resolvidos pela
# passagem genealógica (tools/pessoas.py).

# sexo_genitor (2026-11-09): GENUIT é neutro ("gerou"). O sexo do genitor só é
# preenchido quando a Vulgata o indica por predicação direta sobre o nome:
# "uxor/uxores" -> feminino; "filius/filii" (o genitor como filho) ou particípio
# masculino com o nome como sujeito ("mortuus est", "ortus est") -> masculino.
# Pronomes, relativas e homônimos não contam (vazio). Evidência literal + versículo.
SEXO_GENITOR = {
    "Sella": ("feminino", "Genesis 4:19",
              "Qui accepit duas uxores, nomen uni Ada, et nomen alteri Sella"),
    "Seth": ("masculino", "Genesis 5:8",
             "Et facti sunt omnes dies Seth nongentorum duodecim annorum, et mortuus est"),
    "Enos": ("masculino", "Genesis 5:11",
             "Factique sunt omnes dies Enos nongenti quinque anni, et mortuus est"),
    "Cainan": ("masculino", "Genesis 5:14",
               "Et facti sunt omnes dies Cainan nongenti decem anni, et mortuus est"),
    "Malaleel": ("masculino", "Genesis 5:17",
                 "Et facti sunt omnes dies Malaleel octingenti nonaginta quinque anni, et mortuus est"),
    "Jared": ("masculino", "Genesis 5:20",
              "Et facti sunt omnes dies Jared nongenti sexaginta duo anni, et mortuus est"),
    "Mathusala": ("masculino", "Genesis 5:27",
                  "Et facti sunt omnes dies Mathusala nongenti sexaginta novem anni, et mortuus est"),
    "Lamech@Gen5:25": ("masculino", "Genesis 5:31",
               "Et facti sunt omnes dies Lamech septingenti septuaginta septem anni, et mortuus est"),
    "Chus": ("masculino", "Genesis 10:6", "Filii autem Cham: Chus"),
    "Arphaxad": ("masculino", "Genesis 10:22", "Filii Sem: Ælam, et Assur, et Arphaxad"),
    "Sem": ("masculino", "Genesis 9:18",
            "Erant ergo filii No ¨e, qui egressi sunt de arca, Sem, Cham et Japheth"),
    "Heber@Gen10:21": ("masculino", "Genesis 10:24", "de quo ortus est Heber"),
    "Phaleg": ("masculino", "Genesis 10:25", "Natique sunt Heber filii duo: nomen uni Phaleg"),
    "Aran": ("masculino", "Genesis 11:28", "Mortuusque est Aran ante Thare patrem suum"),
    # Genitores das listas (2026-11-09): mesmo princípio — substantivo de parentesco
    # masculino aplicado diretamente ao nome ("filii", "frater", "pater").
    "Mesraim": ("masculino", "Genesis 10:6", "Filii autem Cham: Chus, et Mesraim, et Phuth, et Chanaan"),
    "Chanaan": ("masculino", "Genesis 10:6", "Filii autem Cham: Chus, et Mesraim, et Phuth, et Chanaan"),
    "Jectan": ("masculino", "Genesis 10:25", "et nomen fratris ejus Jectan"),
    "Thare": ("masculino", "Genesis 11:28", "Mortuusque est Aran ante Thare patrem suum"),
    # Uxores de Esaú (decisão do usuário, 2026-11-10): "filiam" predicado do nome, na lista de uxores (36:2-3).
    "Oolibama": ("feminino", "Genesis 36:2", "Oolibama filiam Anæ"),
    "Basemath": ("feminino", "Genesis 36:3", "Basemath quoque filiam Ismaël"),
}

PARTICULA = r"(?:autem\s+|vero\s+|quoque\s+)?"

PADRAO_DIRETO = re.compile(
    rf"(?P<pai>{NOME})\s+{PARTICULA}genuit\s+(?=[A-Z])"
)
PADRAO_SUJEITO = re.compile(
    rf"^\s*\d{{1,3}}\s+(?:Et\s+|Porro\s+)?"
    rf"(?:[Vv]ixit(?:que)?\s+{PARTICULA}(?P<s1>{NOME})"
    rf"|(?P<s2>{NOME})\s+{PARTICULA}vixit)\b"
)
# "Vixit(que) [part.] X <numeral> annis, et genuit" / "[Porro] X [part.] vixit <numeral> annis, et genuit".
# O "et genuit" tem de vir colado ao numeral: "postquam genuit" (anos depois de gerar) não casa.
PADRAO_IDADE = re.compile(
    rf"^\s*\d{{1,3}}\s+(?P<f>(?:Et\s+|Porro\s+)?"
    rf"(?:[Vv]ixit(?:que)?\s+{PARTICULA}(?:{NOME})|(?:{NOME})\s+{PARTICULA}vixit)"
    rf"\s+(?P<num>[a-z]+(?:\s+[a-z]+)*?)\s+annis,\s+et\s+genuit)\s+(?=[A-Z])"
)
PADRAO_GENUIT_NO_VERSICULO = re.compile(r"\b(?:et\s+|postquam\s+)genuit\s+(?=[A-Z])")
# Decisão do usuário: "dies X" como sujeito na fórmula fixa "facti sunt dies X, postquam genuit Y".
PADRAO_DIES_POSTQUAM = re.compile(
    rf"\b[Ff]acti(?:que)? sunt dies (?P<x>{NOME}), postquam genuit\s+(?=[A-Z])"
)
# Itens de lista coordenada a partir da posição atual: "A", ", B", ", et C", " et D".
# Um item seguido de "genuit" é sujeito da próxima oração (cadeia), não item.
PRIMEIRO_ITEM = re.compile(rf"(?P<n>{NOME}){FIM_NOME}(?!\s+genuit)")
PROXIMO_ITEM = re.compile(rf"(?:\s*,\s*(?:et\s+)?|\s+et\s+)(?P<n>{NOME}){FIM_NOME}(?!\s+genuit)")


_versiculos = spans_versiculos  # compatibilidade


def _canonico(bruto):
    return lexico_no(bruto)


def _itens(verso, pos):
    """[(nome_bruto, fim)] da lista coordenada que começa em pos (mesma frase)."""
    m = PRIMEIRO_ITEM.match(verso, pos)
    if not m:
        return []
    itens = [(m.group("n"), m.end())]
    while True:
        m = PROXIMO_ITEM.match(verso, itens[-1][1])
        if not m:
            return itens
        itens.append((m.group("n"), m.end()))


def _ref_do_verso(verso, metadata):
    if not metadata:
        return None
    m = re.match(r"\s*(\d{1,3})\b", verso)
    if not m:
        return None
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}"


def extract_genuit(text: str, metadata: dict | None = None) -> list[GenuitEvent]:
    """metadata (book/chapter) permite resolver homônimos pela passagem; sem ela,
    pares com homônimos (Henoch, Lamech, Nachor) não são emitidos."""
    return _extrair(text, metadata)[0]


def extract_eventos_coordenados(text: str, metadata: dict | None = None) -> list[EventoCoordenado]:
    """Notas de eventos coordenados ("Vixitque Thare septuaginta annis, et genuit
    Abram, et Nachor, et Aran"): a idade dita uma vez para a geração coordenada."""
    return _extrair(text, metadata)[1]


def _extrair(text, metadata):
    eventos, vistos, coordenados = [], set(), []

    def registrar(pai_bruto, filho_bruto, inicio, fim_filho, ref, idade=None, numeral="", ev_idade="",
                  coord=""):
        pai, filho = _canonico(pai_bruto), _canonico(filho_bruto)
        if not pai or not filho or pai == filho:
            return None
        pai, filho = resolver(pai, ref), resolver(filho, ref)
        if not pai or not filho:
            return None  # homônimo sem passagem resolvida: pendência
        evidencia = text[inicio:fim_filho].strip()
        chave = (pai, filho, evidencia)
        if chave not in vistos:
            vistos.add(chave)
            eventos.append(GenuitEvent(pai=pai, filho=filho, evidence=evidencia,
                                       idade=idade, idade_numeral=numeral,
                                       idade_evidencia=ev_idade if idade is not None else "",
                                       evento_coordenado=coord))
        return pai, filho

    def registrar_lista(pai_bruto, inicio_pai, verso, pos_objeto, ini, ref, idade=None, numeral="", ev_idade=""):
        itens = _itens(verso, pos_objeto)
        if len(itens) > 1 and idade is not None:
            # Evento coordenado: idade fora das arestas individuais, registrada como nota.
            if not ref:
                idade = None  # sem referência não há id de evento: arestas sem idade
            else:
                coord = f"GENUIT|{ref}|{_canonico(pai_bruto) or pai_bruto}"
                pares = [registrar(pai_bruto, nome, ini + inicio_pai, ini + fim, ref, coord=coord)
                         for nome, fim in itens]
                pares = [p for p in pares if p]
                if pares:
                    fim_lista = itens[-1][1]
                    coordenados.append(EventoCoordenado(
                        id=coord, sujeito=pares[0][0], objetos=tuple(f for _, f in pares),
                        idade_ao_gerar=idade, idade_ao_gerar_numeral=numeral,
                        evidence=(ev_idade + " " + verso[pos_objeto:fim_lista].strip()),
                        referencia=ref))
                return
        for nome, fim in itens:
            registrar(pai_bruto, nome, ini + inicio_pai, ini + fim, ref, idade, numeral,
                      ev_idade and ev_idade + " " + verso[pos_objeto:fim].strip())

    for ini, fim in _versiculos(text):
        verso = text[ini:fim]
        ref = _ref_do_verso(verso, metadata)
        consumidos = set()
        for m in PADRAO_DIRETO.finditer(verso):
            consumidos.add(m.end())
            registrar_lista(m.group("pai"), m.start("pai"), verso, m.end(), ini, ref)
        for m in PADRAO_DIES_POSTQUAM.finditer(verso):
            consumidos.add(m.end())
            registrar_lista(m.group("x"), m.start("x"), verso, m.end(), ini, ref)
        sujeito = PADRAO_SUJEITO.match(verso)
        if sujeito:
            nome = sujeito.group("s1") or sujeito.group("s2")
            pos_nome = sujeito.start("s1") if sujeito.group("s1") else sujeito.start("s2")
            m_idade = PADRAO_IDADE.match(verso)
            for m in PADRAO_GENUIT_NO_VERSICULO.finditer(verso, sujeito.end()):
                if m.end() in consumidos:
                    continue
                idade, numeral, ev_idade = None, "", ""
                if m_idade and m_idade.end() == m.end():
                    numeral = " ".join(m_idade.group("num").split())
                    idade = numeral_para_int(numeral)
                    ev_idade = m_idade.group("f") if idade is not None else ""
                    numeral = numeral if idade is not None else ""
                registrar_lista(nome, pos_nome, verso, m.end(), ini, ref, idade, numeral, ev_idade)
    return eventos, coordenados


def atributos_genitor(genitor):
    sexo, referencia, evidencia = SEXO_GENITOR.get(genitor, ("", "", ""))
    return {
        "sexo_genitor": sexo,
        "sexo_genitor_referencia": referencia,
        "sexo_genitor_evidencia": evidencia,
    }


def atributos_exibicao(origem, destino):
    """Nome de exibição dos nós com id de homônimo (ex.: Henoch@Gen5:18 -> Henoch)."""
    attrs = {}
    if origem != nome_exibicao(origem):
        attrs["origem_exibicao"] = nome_exibicao(origem)
    if destino != nome_exibicao(destino):
        attrs["destino_exibicao"] = nome_exibicao(destino)
    return attrs


def atributos_idade(event: GenuitEvent):
    if event.evento_coordenado:
        return {"evento_coordenado": event.evento_coordenado}
    if event.idade is None:
        return {}
    # Evidência literal da fórmula inteira ("Vixit quoque Seth centum quinque annis, et genuit Enos").
    return {"idade_ao_gerar": event.idade, "idade_ao_gerar_numeral": event.idade_numeral,
            "idade_ao_gerar_evidencia": event.idade_evidencia}


def derive_relationship(event: GenuitEvent) -> dict:
    return {
        "source": event.pai,
        "relationship": "GENUIT",
        "target": event.filho,
        "evidence": event.evidence,
        "modalidade": "narrada",
        "atributos": {**atributos_genitor(event.pai), **atributos_exibicao(event.pai, event.filho),
                      **atributos_idade(event)},
    }


def derive_evento_coordenado(evento: EventoCoordenado) -> dict:
    return {
        "id": evento.id,
        "tipo": "GENUIT",
        "sujeito": evento.sujeito,
        "objetos": list(evento.objetos),
        "nota": {"idade_ao_gerar": evento.idade_ao_gerar,
                 "idade_ao_gerar_numeral": evento.idade_ao_gerar_numeral},
        "observacao": "idade dita uma vez para a geração coordenada; não é atribuída a cada aresta",
        "evidence": evento.evidence,
        "referencia_versiculo": evento.referencia,
    }


def derive_relationships(events: list[GenuitEvent]) -> list[dict]:
    return [derive_relationship(event) for event in events]
