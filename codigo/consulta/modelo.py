"""Estruturas da camada de consulta (independentes de Neo4j e de Ollama)."""

import json
import re
from dataclasses import dataclass, field


@dataclass
class Ponta:
    forma: str
    referencia: str
    evidencia: str
    fonte: str


@dataclass
class Fato:
    """Uma relação SUPPORTED do grafo, como chega da carga (Neo4j ou memória)."""
    origem: str
    relacao: str
    destino: str
    fato: bool | None
    modalidades: list
    referencias: list
    evidencias: list
    pontas_origem: list = field(default_factory=list)
    pontas_destino: list = field(default_factory=list)
    atributos: dict = field(default_factory=dict)
    tipo_origem: str = ""
    tipo_destino: str = ""
    # (2026-11-14) só as ocorrências que contam como fato (sem as só-LLM e sem as falas de personagem)
    referencias_fato: list = field(default_factory=list)
    evidencias_fato: list = field(default_factory=list)

    @property
    def chave(self):
        return (self.origem, self.relacao, self.destino)

    def ocorrencias_fato(self):
        """[(ref, evidência)] de cada ocorrência que conta como fato, ALINHADAS e na ordem do texto.
        As listas referencias/evidencias se unem sem repetir, então desalinham quando duas ocorrências têm a mesma
        evidência (Homo: «creavit Deus hominem» em 1:27 e 5:1); as pontas guardam o par por ocorrência."""
        refs = set(self.referencias_fato or self.referencias)
        pares = [(p.referencia, p.evidencia) for p in self.pontas_destino + self.pontas_origem
                 if p.fonte == "evidencia_relacao" and p.referencia in refs]
        pares = list(dict.fromkeys(pares))
        if not pares:   # sem pontas: as listas de fato (ou as gerais), como antes
            pares = list(zip(self.referencias_fato, self.evidencias_fato)) or list(zip(self.referencias, self.evidencias))
        return sorted(pares, key=lambda par: _ordem_ref(par[0]))


def _ordem_ref(ref):
    n = [int(x) for x in re.findall(r"\d+", ref or "")]
    return tuple(n[:2]) if len(n) >= 2 else (0, 0)


@dataclass
class Atributo:
    nome: str
    valor: object
    evidencias: list
    referencias: list
    fato: bool = True
    modalidades: list = field(default_factory=list)
    # (2026-11-20) detalhes escalares que a carga leva ao Neo4j (papel_literal; nome_dado: agente, sentido_literal…)
    detalhes: dict = field(default_factory=dict)


@dataclass
class Entidade:
    id: str
    nome_exibicao: str
    tipo: str
    descricao: str = ""
    atributos: list = field(default_factory=list)   # [Atributo]


ATRIBUTOS_ENTIDADE = ("duracao_vida", "morte", "nomen_loci", "papel", "nome_dado", "outro_nome", "gentilico")   # Gn 14


def _lista(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def fato_de_props(origem, relacao, destino, props):
    """Relação da carga (propriedades planas do Neo4j) -> Fato."""
    def pontas(lado):
        formas = _lista(props.get(f"ponta_{lado}_forma"))
        refs = _lista(props.get(f"ponta_{lado}_referencia"))
        evs = _lista(props.get(f"ponta_{lado}_evidencia"))
        fontes = _lista(props.get(f"ponta_{lado}_fonte"))
        return [Ponta(*x) for x in zip(formas, refs, evs, fontes)]
    atributos = {k[len("attr_"):]: v for k, v in props.items() if k.startswith("attr_")}
    return Fato(origem=origem, relacao=relacao, destino=destino, fato=props.get("fato"),
                modalidades=_lista(props.get("modalidades")), referencias=_lista(props.get("referencias_versiculo")),
                evidencias=_lista(props.get("evidencias")), pontas_origem=pontas("origem"),
                pontas_destino=pontas("destino"), atributos=atributos,
                tipo_origem=props.get("tipo_origem", ""), tipo_destino=props.get("tipo_destino", ""),
                referencias_fato=_lista(props.get("referencias_fato")),
                evidencias_fato=_lista(props.get("evidencias_fato")))


def entidade_de_props(ident, props):
    """Nó da carga (propriedades planas) -> Entidade, com atributos de fato e os de fala (não fato)."""
    attrs = []
    for nome in ATRIBUTOS_ENTIDADE:
        if nome in props:
            detalhes = {k[len(nome) + 1:]: v for k, v in props.items() if k.startswith(f"{nome}_")
                        and k not in (f"{nome}_evidencias", f"{nome}_referencias")}
            attrs.append(Atributo(nome, props[nome], _lista(props.get(f"{nome}_evidencias")),
                                  _lista(props.get(f"{nome}_referencias")), True, ["narrada"], detalhes))
    nao_fato = props.get("atributos_nao_fato")
    if isinstance(nao_fato, str):
        nao_fato = json.loads(nao_fato)
    for nome, a in sorted((nao_fato or {}).items()):
        attrs.append(Atributo(nome, a.get("valor"), a.get("evidencias", []), a.get("referencias_versiculo", []),
                              False, a.get("modalidades", [])))
    return Entidade(id=ident, nome_exibicao=props.get("nome_exibicao") or ident.split("@")[0],
                    tipo=props.get("tipo", "indeterminado"), descricao=props.get("descricao_homonimo", ""),
                    atributos=attrs)
