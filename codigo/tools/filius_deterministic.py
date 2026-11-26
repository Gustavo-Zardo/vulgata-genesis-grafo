#!/usr/bin/env python3
"""FILIUS_DE — listas "Filii X: A, et B…" (decisão do usuário, 2026-11-10).

A FILIUS_DE X para cada nome próprio da lista que segue "Filii X:" no MESMO
versículo e na MESMA frase (a lista termina em ".", ";" ou ":"):
  "[Porro|Et] Filii [autem|vero] X: A, et B, C et D."   (Gen 10:2-4, 10:6-7, 10:22-23)
Relação PRÓPRIA (filho -> pai), não fundida com GENUIT: a equivalência
X GENUIT A <-> A FILIUS_DE X fica para a consulta.

Nomes pelo léxico automático (tools/lexico.py, 2026-11-10; antes: dicionário explícito);
nome fora do léxico não casa (o item é ignorado). Homônimos pela regra de tools/pessoas.py (id da
primeira aparição, resolvido pela passagem; sem passagem -> sem tripla).
Variante aceita (decisão do usuário, 2026-11-10): lista explícita após oração
relativa — "filii X, qui <oração sem vírgula>, A, B et C" (9:18).
Homônimos repetidos no mesmo versículo (Saba em 10:7): id "Nome@GenC:V#ordem".
Fica FORA: "generationes filiorum Noë, Sem…" (10:1, genitivo), "Hi/Isti
sunt filii X …" (10:20, 10:31, sem lista), "Filia sum Bathuelis" (24:24, filha),
"Japheth filii ejus" (7:13, pronome).

Parto com os nomes logo após a oração relativa (decisão do usuário, 2026-11-14), moldes EXPLÍCITOS por versículo
(NASCIMENTOS_RELATIVA): 41:50-52 «Nati sunt autem Joseph filii duo …: quos peperit ei Aseneth … 51 Vocavitque nomen
primogeniti Manasses … 52 Nomen quoque secundi appellavit Ephraim» e 46:20 «Natique sunt Joseph filii …, quos genuit
ei Aseneth …: Manasses et Ephraim» -> cada filho FILIUS_DE Joseph (pai) e FILIUS_DE Aseneth (mãe), atributo
genitor. Sem NOMINAVIT: o sujeito de «Vocavitque»/«appellavit» (41:51-52) está oculto e não é a mãe; registrado só
como atributo nomeador_provavel "Joseph" (inferência pelo contexto «domus patris mei», como Gad/Lia em 30:11).
"""

import re
from dataclasses import dataclass

try:
    from tools.lexico import no as lexico_no
    from tools.nomes_latinos import FIM_NOME, MINUSCULAS, NOME, sem_diacriticos
    from tools.pessoas import nome_exibicao, resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:  # quando tools/ está no sys.path (testes)
    from lexico import no as lexico_no
    from nomes_latinos import FIM_NOME, MINUSCULAS, NOME, sem_diacriticos
    from pessoas import nome_exibicao, resolver
    from vulgata_ref import spans_versiculos


@dataclass(frozen=True)
class FiliusEvent:
    filho: str
    pai: str
    evidence: str
    qualificador: str = ""
    extras: tuple = ()   # pares (atributo, valor) dos moldes explícitos (NASCIMENTOS_RELATIVA)


_NOTA_NOMEADOR = ("sujeito oculto de «{verbo}»; provável Joseph pelo contexto («domus patris mei», 41:51), inferência "
                  "não registrada como NOMINAVIT (decisão do usuário, 2026-11-14)")
# (molde, pai, mãe, [(grupo do filho, nó, nomeação: (referência, grupo da evidência, verbo) | None)])
NASCIMENTOS_RELATIVA = (
    (re.compile(
        r"Nati\s+sunt\s+autem\s+Joseph\s+filii\s+duo\s+antequam\s+veniret\s+fames:\s+quos\s+peperit\s+ei\s+Aseneth\s+"
        r"filia\s+Putiphare\s+sacerdotis\s+Heliopoleos\.\s+51\s+(?P<n1>Vocavitque\s+nomen\s+primogeniti\s+"
        r"(?P<f1>Manasses))\b[^.]*\.\s+52\s+(?P<n2>Nomen\s+quoque\s+secundi\s+appellavit\s+(?P<f2>Ephraim))\b"),
     "Joseph", "Aseneth", (("f1", "Manasses", ("Genesis 41:51", "n1", "Vocavitque")),
                           ("f2", "Ephraim", ("Genesis 41:52", "n2", "appellavit")))),
    (re.compile(
        r"Natique\s+sunt\s+Joseph\s+filii\s+in\s+terra\s+(?:Æ|Ae)gypti,\s+quos\s+genuit\s+ei\s+Aseneth\s+filia\s+"
        r"Putiphare\s+sacerdotis\s+Heliopoleos:\s+(?P<f1>Manasses)\s+et\s+(?P<f2>Ephraim)\b"),
     "Joseph", "Aseneth", (("f1", "Manasses", None), ("f2", "Ephraim", None))),
)


def extract_nascimentos_relativa(text: str) -> list[FiliusEvent]:
    eventos = []
    for molde, pai, mae, filhos in NASCIMENTOS_RELATIVA:
        for m in molde.finditer(text):
            for grupo, filho, nomeacao in filhos:
                evidencia = text[m.start():m.end(grupo)].strip()
                extras = ()
                if nomeacao:
                    ref, g_nom, verbo = nomeacao
                    extras = (("referencia_nomeacao", ref), ("evidencia_nomeacao", m.group(g_nom)),
                              ("nomeador_provavel", "Joseph"), ("nota_nomeador", _NOTA_NOMEADOR.format(verbo=verbo)))
                for genitor, papel in ((pai, "pai"), (mae, "mãe")):
                    eventos.append(FiliusEvent(filho=filho, pai=genitor, evidence=evidencia,
                                               extras=(("genitor", papel),) + extras))
    return eventos


# Forma no texto (espaços normalizados) -> nó canônico (ids sem trema; ligaduras ficam).
# Nomes: léxico automático (tools/lexico.py, 2026-11-10) no lugar do dicionário próprio.

CABECALHO = re.compile(
    rf"(?:^|(?<=[\s.;:]))(?:Porro\s+|Et\s+)?[Ff]ilii\s+(?:autem\s+|vero\s+)?(?P<pai>{NOME}){FIM_NOME}"
    rf"(?P<aposto>\s+[a-zæœ]+\s+{NOME}{FIM_NOME})?\s*:\s*"  # aposto: "Filii Balæ ancillæ Rachelis:" (2026-11-10)
)
# Qualificador antes do 1o nome (decisão do usuário, 2026-11-10): "Filii Liæ: primogenitus Ruben, …".
QUALIFICADOR = re.compile(r"(?P<q>primogenit(?:us|um|a))\s+")
# Variante (9:18): "filii X, qui <oração sem vírgula/ponto>, A, B et C".
CABECALHO_RELATIVA = re.compile(
    rf"(?:^|(?<=[\s.;:]))[Ff]ilii\s+(?P<pai>{NOME}){FIM_NOME},\s+qui\s+[^,.;:]+,\s*"
)
SEPARADOR = re.compile(r"\s*,\s*(?:et\s+)?|\s+et\s+")
ITEM = re.compile(rf"(?P<n>{NOME}){FIM_NOME}")


def _canonico(bruto):
    return lexico_no(bruto)


def _canonico_item(bruto):
    """Item em posição de lista é nome pelo molde (2026-11-10), mesmo fora do léxico: id do léxico
    ou a própria forma sem trema."""
    return lexico_no(bruto) or sem_diacriticos(" ".join(bruto.split()))


def _ref_do_verso(verso, metadata):
    if not metadata:
        return None
    m = re.match(r"\s*(\d{1,3})\b", verso)
    if not m:
        return None
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}"


def _ordem(verso, bruto, pos):
    """Ordem (1, 2, …) desta menção entre as do mesmo nome no versículo."""
    return len(re.findall(rf"(?<![{MINUSCULAS}]){re.escape(bruto)}{FIM_NOME}", verso[:pos])) + 1


# Fim de lista (decisão do usuário, 2026-11-10): o item seguido de quoque/autem/soror/frater NÃO é
# da lista (46:17 "…et Beria, Sara quoque soror illorum"); ";" ou palavra que não é nome encerra.
FIM_LISTA = re.compile(r"\s+(?:quoque|autem|soror|frater)\b")


def _itens(verso, pos):
    """[(nome_bruto, fim)] da lista a partir de pos, até o fim da lista/frase."""
    itens = []
    q = QUALIFICADOR.match(verso, pos)
    if q:
        pos = q.end()
    m = ITEM.match(verso, pos)
    while m:
        if FIM_LISTA.match(verso, m.end()):
            break
        itens.append((m.group("n"), m.end()))
        sep = SEPARADOR.match(verso, m.end())
        if not sep:
            break
        m = ITEM.match(verso, sep.end())
    if (len(itens) == 1 and not SEPARADOR.match(verso, itens[0][1])
            and not re.match(r"\s*(?:[.;:]|\d|$)", verso[itens[0][1]:])):
        return []  # item único seguido direto de palavra: é fala ("filii X: Cave …"), não lista
    return itens


def itens_de_listas(texto):
    """[(pai_bruto, [itens_brutos])] de todos os moldes de lista do texto (usado pelo léxico)."""
    out = []
    for cab in list(CABECALHO.finditer(texto)) + list(CABECALHO_RELATIVA.finditer(texto)):
        out.append((cab.group("pai"), [n for n, _ in _itens(texto, cab.end())]))
    return out


def extract_filius(text: str, metadata: dict | None = None) -> list[FiliusEvent]:
    """metadata (book/chapter) resolve homônimos pela passagem; sem ela, itens
    homônimos não são emitidos."""
    eventos, vistos = [], set()
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref = _ref_do_verso(verso, metadata)
        cabecalhos = list(CABECALHO.finditer(verso)) + list(CABECALHO_RELATIVA.finditer(verso))
        for cab in cabecalhos:
            pai = _canonico(cab.group("pai"))
            pai = resolver(pai, ref, _ordem(verso, cab.group("pai"), cab.start("pai"))) if pai else None
            if not pai:
                continue
            qual = QUALIFICADOR.match(verso, cab.end())
            primeiro = True
            for bruto, fim_item in _itens(verso, cab.end()):
                qualificador = qual.group("q") if (qual and primeiro) else ""
                primeiro = False
                filho = _canonico_item(bruto)
                ordem = _ordem(verso, bruto, fim_item - len(bruto))
                filho = resolver(filho, ref, ordem) if filho else None
                if not filho or filho == pai:
                    continue  # fora do dicionário, pendente (Saba) ou homônimo sem passagem
                evidencia = text[ini + cab.start():ini + fim_item].strip()
                chave = (filho, pai, evidencia)
                if chave not in vistos:
                    vistos.add(chave)
                    eventos.append(FiliusEvent(filho=filho, pai=pai, evidence=evidencia, qualificador=qualificador))
    return eventos + extract_nascimentos_relativa(text)


def atributos_exibicao(origem, destino):
    attrs = {}
    if origem != nome_exibicao(origem):
        attrs["origem_exibicao"] = nome_exibicao(origem)
    if destino != nome_exibicao(destino):
        attrs["destino_exibicao"] = nome_exibicao(destino)
    return attrs


def derive_relationship(event: FiliusEvent) -> dict:
    rel = {
        "source": event.filho,
        "relationship": "FILIUS_DE",
        "target": event.pai,
        "evidence": event.evidence,
        "modalidade": "narrada",
    }
    attrs = atributos_exibicao(event.filho, event.pai)
    if event.qualificador:
        attrs["qualificador"] = event.qualificador  # literal ("primogenitus")
    attrs.update(dict(event.extras))
    if attrs:
        rel["atributos"] = attrs
    return rel


def derive_relationships(events: list[FiliusEvent]) -> list[dict]:
    return [derive_relationship(e) for e in events]
