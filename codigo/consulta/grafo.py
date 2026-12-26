"""Interface de grafo e duas implementações (PLANO_FASE_CONSULTA.md, 2.3).

- GrafoMemoria: lê o checkpoint oficial (JSON) com a mesma montagem do .cypher (tools/carregar_neo4j),
  então o que a consulta vê em memória é exatamente o que o Neo4j terá depois da carga.
- GrafoNeo4j: as mesmas operações em Cypher SÓ DE LEITURA (session.execute_read). Não é usada sem liberação.
"""

import hashlib
import json
import sys
from pathlib import Path

from consulta.modelo import entidade_de_props, fato_de_props

ROOT = Path(__file__).resolve().parent.parent
from consulta.caminhos import dado  # noqa: E402

# (v20, 2026-12-17) a consulta lê o v20 (a Pipe nova depende dele no Neo4j): a cópia de baseline/ (feita pelo usuário);
# até a cópia, o gerado em pipeline_gen_1_24_recalculo_v20/ (mesmo arquivo, sha256 conferido por teste)
CHECKPOINT_OFICIAL = dado("baseline/checkpoint_GEN_1_50_v20.json", "grafo/checkpoint_GEN_1_50_v20.json")
if not CHECKPOINT_OFICIAL.exists() and (ROOT / "pipeline_gen_1_24_recalculo_v20" / "checkpoint_GEN_1_50_v20.json").exists():
    CHECKPOINT_OFICIAL = ROOT / "pipeline_gen_1_24_recalculo_v20" / "checkpoint_GEN_1_50_v20.json"


class Grafo:
    """Operações de leitura usadas pela consulta."""

    def ids(self):
        """Todos os ids de Entidade."""
        raise NotImplementedError

    def entidades(self, ids):
        """[Entidade] dos ids pedidos (os inexistentes são ignorados)."""
        raise NotImplementedError

    def relacoes(self, ids):
        """[Fato] com origem OU destino em ids (só relações SUPPORTED; CITADA_EM/NO_CHUNK fora)."""
        raise NotImplementedError

    def versiculos(self, refs):
        """{ref: texto latino} dos versículos pedidos ('Genesis 30:8')."""
        raise NotImplementedError

    def falas_de(self, ids):
        """[Fato] cujo atributo `falante` é um dos ids (fala de personagem: 14:19 Melquisedeque, 49:31 Jacó)."""
        raise NotImplementedError


class GrafoMemoria(Grafo):
    def __init__(self, checkpoint=CHECKPOINT_OFICIAL):
        sys.path.insert(0, str(ROOT))
        sys.path.insert(0, str(ROOT / "tools"))
        from tools.carregar_neo4j import montar_carga
        dados = Path(checkpoint).read_bytes()
        ck = json.loads(dados)
        nome = ck.get("oficial", {}).get("nome") or Path(checkpoint).stem
        self.carga = montar_carga(ck, nome, hashlib.sha256(dados).hexdigest())
        self._ent = {e["id"]: e["props"] for e in self.carga["entidades"]}
        self._rel = [fato_de_props(r["origem"], r["tipo"], r["destino"], r["props"]) for r in self.carga["relacoes"]]
        self._ver = {v["ref"]: v["props"]["texto"] for v in self.carga["versiculos"]}

    def ids(self):
        return set(self._ent)

    def entidades(self, ids):
        return [entidade_de_props(i, self._ent[i]) for i in sorted(set(ids)) if i in self._ent]

    def relacoes(self, ids):
        ids = set(ids)
        return [f for f in self._rel if f.origem in ids or f.destino in ids]

    def versiculos(self, refs):
        return {r: self._ver[r] for r in refs if r in self._ver}

    def falas_de(self, ids):
        ids = set(ids)
        return [f for f in self._rel if f.atributos.get("falante") in ids]


class GrafoNeo4j(Grafo):
    """Implementação Neo4j (driver oficial). Só leitura; credenciais vêm de fora (valves/ambiente)."""

    Q_IDS = "MATCH (e:Entidade) RETURN e.id AS id"
    Q_ENTIDADES = "MATCH (e:Entidade) WHERE e.id IN $ids RETURN e.id AS id, properties(e) AS props"
    Q_RELACOES = ("MATCH (a:Entidade)-[r]->(b:Entidade) WHERE (a.id IN $ids OR b.id IN $ids) "
                  "AND NOT type(r) IN ['CITADA_EM'] "
                  "RETURN a.id AS origem, type(r) AS tipo, b.id AS destino, properties(r) AS props")
    Q_VERSICULOS = "MATCH (v:Versiculo) WHERE v.ref IN $refs RETURN v.ref AS ref, v.texto AS texto"
    Q_FALAS = ("MATCH (a:Entidade)-[r]->(b:Entidade) WHERE r.attr_falante IN $ids "
               "RETURN a.id AS origem, type(r) AS tipo, b.id AS destino, properties(r) AS props")

    def __init__(self, uri=None, usuario=None, senha=None, database="neo4j", driver=None):
        if driver is None:
            from neo4j import GraphDatabase  # import tardio: só com Neo4j liberado
            driver = GraphDatabase.driver(uri, auth=(usuario, senha))
        self.driver = driver
        self.database = database

    def _ler(self, query, **params):
        # sessão em modo LEITURA (além de execute_read): a consulta nunca escreve no grafo
        with self.driver.session(database=self.database, default_access_mode="READ") as s:
            return s.execute_read(lambda tx: [dict(r) for r in tx.run(query, **params)])

    def ids(self):
        return {r["id"] for r in self._ler(self.Q_IDS)}

    def entidades(self, ids):
        rows = self._ler(self.Q_ENTIDADES, ids=sorted(set(ids)))
        return [entidade_de_props(r["id"], r["props"]) for r in sorted(rows, key=lambda r: r["id"])]

    def relacoes(self, ids):
        rows = self._ler(self.Q_RELACOES, ids=sorted(set(ids)))
        rows.sort(key=lambda r: (r["tipo"], r["origem"], r["destino"]))
        return [fato_de_props(r["origem"], r["tipo"], r["destino"], r["props"]) for r in rows]

    def versiculos(self, refs):
        return {r["ref"]: r["texto"] for r in self._ler(self.Q_VERSICULOS, refs=sorted(set(refs)))}

    def falas_de(self, ids):
        rows = self._ler(self.Q_FALAS, ids=sorted(set(ids)))
        rows.sort(key=lambda r: (r["tipo"], r["origem"], r["destino"]))
        return [fato_de_props(r["origem"], r["tipo"], r["destino"], r["props"]) for r in rows]
