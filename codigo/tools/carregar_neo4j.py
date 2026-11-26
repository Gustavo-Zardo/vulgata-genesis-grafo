#!/usr/bin/env python3
"""Carga do checkpoint oficial no Neo4j — MODO DE TESTE (PLANO_FASE_CONSULTA.md, E1; 2026-11-10).

Gera um arquivo .cypher DETERMINÍSTICO (mesmo checkpoint -> mesmo arquivo), sem conectar a banco nenhum:
  - (:Entidade:<Persona|Locus|Gens|Indeterminado> {id, nome_exibicao, tipo, ...atributos de fato})
  - (:Versiculo {ref, livro, capitulo, numero, texto})      Gênesis 1–50 (ingestao/versiculos_biblia.json)
  - (:Chunk {id, ref, sha256})-<-[:NO_CHUNK]-(:Versiculo)  chunks oficiais (ingestao/chunks_gen_1_50.json)
  - relações SUPPORTED do checkpoint (tipo = nome da relação) com modalidades, fato, versículos, evidências e
    evidência por ponta (listas paralelas por ocorrência)
  - (:Entidade)-[:CITADA_EM {formas}]->(:Versiculo) a partir das pontas
  - (:Carga {checkpoint, sha256, ...contagens})
Fica FORA (decisão do usuário, 2026-11-10): CANDIDATA, UNSUPPORTED e nós que só o LLM criou.

Uso: python tools/carregar_neo4j.py --checkpoint baseline/checkpoint_GEN_1_50_v7.json [--saida neo4j_carga_v7.cypher]
     --gravar   executa o .cypher no Neo4j (E6; liberada pelo usuário em 2026-11-11). Senha: NEO4J_PASSWORD de
                infra/neo4j/.env (nunca impressa). Recusa banco com outros dados. Valida depois (só leitura).
     --validar  só a validação (leitura) contra a carga.
"""

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import extrair_grafo_estruturado_v2 as pipeline  # noqa: E402
from tools.pessoas import HOMONIMOS  # noqa: E402

def _dado(no_repositorio, no_pacote):
    """Mesma regra de consulta/caminhos.dado (pacote público: codigo/ + dados/; VULGATA_DADOS)."""
    import os
    env = os.environ.get("VULGATA_DADOS")
    if env:
        return Path(env) / no_pacote
    padrao, pacote = ROOT / no_repositorio, ROOT.parent / "dados" / no_pacote
    return pacote if not padrao.exists() and pacote.exists() else padrao


# no pacote público, só os versículos de Gn 1–50 (mesmo formato; PROPOSTA_PUBLICACAO.md D-P3)
VERSICULOS = _dado("ingestao/versiculos_biblia.json", "texto/versiculos_gen_1_50.json")
CHUNKS = _dado("ingestao/chunks_gen_1_50.json", "texto/chunks_gen_1_50.json")
LOTE = 200
ROTULOS_TIPO = {"persona": "Persona", "locus": "Locus", "gens": "Gens", "indeterminado": "Indeterminado"}


# ---------------------------------------------------------------- literais Cypher
CHAVE = re.compile(r"^[a-z_][a-z0-9_]*$")


def literal(valor):
    """Valor Python -> literal Cypher (str, int, float, bool, list, dict de chaves simples). None não é aceito."""
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, int):
        return str(valor)
    if isinstance(valor, float):
        return repr(valor)
    if isinstance(valor, str):
        return "'" + valor.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n") + "'"
    if isinstance(valor, (list, tuple)):
        return "[" + ", ".join(literal(v) for v in valor) + "]"
    if isinstance(valor, dict):
        partes = []
        for k, v in valor.items():
            if not CHAVE.match(k):
                raise ValueError(f"chave inválida para Cypher: {k!r}")
            partes.append(f"{k}: {literal(v)}")
        return "{" + ", ".join(partes) + "}"
    raise TypeError(f"tipo não suportado em literal Cypher: {type(valor).__name__}")


def ler_literal(texto, pos=0):
    """Leitor do subconjunto de literais Cypher gerado por literal() (para os testes validarem o arquivo
    sem banco). Devolve (valor, posição seguinte)."""
    def espacos(i):
        while i < len(texto) and texto[i] in " \t\n":
            i += 1
        return i
    i = espacos(pos)
    ch = texto[i]
    if ch == "'":
        out, i = [], i + 1
        while texto[i] != "'":
            if texto[i] == "\\":
                nxt = texto[i + 1]
                out.append({"n": "\n", "'": "'", "\\": "\\"}[nxt])
                i += 2
            else:
                out.append(texto[i])
                i += 1
        return "".join(out), i + 1
    if ch == "[":
        itens, i = [], espacos(i + 1)
        if texto[i] == "]":
            return itens, i + 1
        while True:
            v, i = ler_literal(texto, i)
            itens.append(v)
            i = espacos(i)
            if texto[i] == "]":
                return itens, i + 1
            if texto[i] != ",":
                raise ValueError(f"esperava ',' em {i}")
            i += 1
    if ch == "{":
        mapa, i = {}, espacos(i + 1)
        if texto[i] == "}":
            return mapa, i + 1
        while True:
            m = re.compile(r"([a-z_][a-z0-9_]*):").match(texto, espacos(i))
            if not m:
                raise ValueError(f"chave inválida em {i}")
            v, i = ler_literal(texto, m.end())
            mapa[m.group(1)] = v
            i = espacos(i)
            if texto[i] == "}":
                return mapa, i + 1
            if texto[i] != ",":
                raise ValueError(f"esperava ',' em {i}")
            i += 1
    m = re.compile(r"true|false|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?").match(texto, i)
    if not m:
        raise ValueError(f"literal inválido em {i}: {texto[i:i + 20]!r}")
    s = m.group(0)
    v = True if s == "true" else False if s == "false" else (float(s) if any(c in s for c in ".eE") else int(s))
    return v, m.end()


def _limpar(props):
    """Propriedades aceitas pelo Neo4j: escalares ou listas homogêneas de escalares, sem None."""
    saida = {}
    for k, v in props.items():
        if v is None or v == [] or v == "":
            continue
        if isinstance(v, (dict,)) or (isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v)):
            v = json.dumps(v, ensure_ascii=False, sort_keys=True)
        if isinstance(v, list):
            v = [x for x in v if x is not None]
            if len({type(x) for x in v}) > 1:
                v = [str(x) for x in v]
        saida[k] = v
    return dict(sorted(saida.items()))


def _chave_prop(nome):
    return re.sub(r"[^a-z0-9_]", "_", nome.lower())


# ---------------------------------------------------------------- montagem
def tipo_predominante(no):
    c = {k: v for k, v in (no.get("tipos_ocorrencias") or {}).items() if k != "indeterminado"}
    if not c:
        return "indeterminado"
    ordem = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ordem) > 1 and ordem[0][1] == ordem[1][1]:
        return "indeterminado"
    return ordem[0][0]


def _descricao_homonimo(ident):
    base = ident.split("@")[0]
    for reg in HOMONIMOS.get(base, []):
        if reg["id"] == ident:
            return reg.get("cadeia", "")
    return ""


def montar_carga(ck, nome_checkpoint, sha):
    nodes, sup, *_ = pipeline.consolidar(ck)
    sup = sorted((r for r in sup if pipeline.tem_detector(r)), key=lambda r: (r["relacao"], r["origem"], r["destino"]))
    por_id = {n["id"]: n for n in nodes}
    ids = {r["origem"] for r in sup} | {r["destino"] for r in sup}
    ids |= {n["id"] for n in nodes if n.get("atributos") or n.get("atributos_nao_fato")}

    entidades = []
    for ident in sorted(ids):
        no = por_id.get(ident, {"id": ident})
        tipo = tipo_predominante(no)
        props = {"nome_exibicao": no.get("nome_exibicao") or ident.split("@")[0], "tipo": tipo,
                 "tipos_ocorrencias": no.get("tipos_ocorrencias") or {},
                 "descricao_homonimo": _descricao_homonimo(ident),
                 "atributos_nao_fato": no.get("atributos_nao_fato") or {}}
        for k, v in pipeline.propriedades_no_neo4j(no).items():
            if k != "aliases":
                props[_chave_prop(k)] = v
        entidades.append({"id": ident, "rotulo": ROTULOS_TIPO[tipo], "props": _limpar(props)})

    relacoes = []
    citacoes = {}
    for r in sup:
        pontas = r.get("pontas_ocorrencias") or {"origem": [], "destino": []}
        props = {"modalidades": r.get("modalidades", []), "fato": r.get("fato"),
                 "referencias_versiculo": r.get("referencias_versiculo", []), "evidencias": r.get("evidencias", []),
                 "referencias_fato": r.get("referencias_fato", []), "evidencias_fato": r.get("evidencias_fato", []),
                 "ocorrencias_nao_fato": r.get("ocorrencias_nao_fato", []),
                 "origens": sorted(o for o in r.get("origens_candidata", []) if o != "llm"),
                 "metodo_validacao": r.get("metodo_validacao", ""),
                 "tipo_origem": r.get("tipo_origem", ""), "tipo_destino": r.get("tipo_destino", ""),
                 "checkpoint": nome_checkpoint}
        for lado in ("origem", "destino"):
            lista = pontas.get(lado) or []
            for campo in ("forma", "referencia", "evidencia", "fonte"):
                props[f"ponta_{lado}_{campo}"] = [p[campo] for p in lista]
            for p in lista:
                citacoes.setdefault((r[lado], p["referencia"]), set()).add(p["forma"])
        for k, v in sorted((r.get("atributos") or {}).items()):
            props[f"attr_{_chave_prop(k)}"] = v
        relacoes.append({"tipo": pipeline.tipo_relacao_seguro(r["relacao"]), "origem": r["origem"],
                         "destino": r["destino"], "props": _limpar(props)})

    livros_caps = sorted({(int(re.search(r" (\d+):", d["metadata"]["reference"]).group(1)))
                          for d in ck["chunks"].values()})
    versos = [v for v in json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
              if v["livro"] == "Genesis" and v["capitulo"] in set(livros_caps)]
    versiculos = [{"ref": f"{v['livro']} {v['capitulo']}:{v['versiculo']}",
                   "props": _limpar({"livro": v["livro"], "capitulo": v["capitulo"], "numero": v["versiculo"],
                                     "texto": v["texto"]})} for v in versos]
    chunks, no_chunk = [], []
    for c in json.loads(CHUNKS.read_text(encoding="utf-8"))["chunks"]:
        m = c["metadata"]
        chunks.append({"id": c["id"], "props": _limpar({"ref": m["reference"], "livro": m["book"],
                                                         "capitulo": m["chapter"], "verso_ini": m["verse_start"],
                                                         "verso_fim": m["verse_end"], "sha256": c["sha256"]})})
        for n in range(m["verse_start"], m["verse_end"] + 1):
            no_chunk.append({"ref": f"{m['book']} {m['chapter']}:{n}", "chunk": c["id"]})
    refs_validas = {v["ref"] for v in versiculos}
    cit = [{"entidade": e, "ref": ref, "formas": sorted(f)} for (e, ref), f in sorted(citacoes.items())
           if ref in refs_validas]
    carga = {"checkpoint": nome_checkpoint, "sha256": sha, "entidades": entidades, "relacoes": relacoes,
             "versiculos": versiculos, "chunks": chunks, "no_chunk": no_chunk, "citacoes": cit}
    carga["contagens"] = contagens(carga)
    return carga


def contagens(carga):
    return {"entidades": len(carga["entidades"]),
            "entidades_por_rotulo": dict(sorted(Counter(e["rotulo"] for e in carga["entidades"]).items())),
            "relacoes": len(carga["relacoes"]),
            "relacoes_por_tipo": dict(sorted(Counter(r["tipo"] for r in carga["relacoes"]).items())),
            "versiculos": len(carga["versiculos"]), "chunks": len(carga["chunks"]),
            "no_chunk": len(carga["no_chunk"]), "citacoes": len(carga["citacoes"])}


# ---------------------------------------------------------------- Cypher
def _lotes(itens):
    for i in range(0, len(itens), LOTE):
        yield itens[i:i + LOTE]


def gerar_cypher(carga):
    L = [f"// Carga Neo4j de {carga['checkpoint']} (sha256 {carga['sha256']}) — gerado por tools/carregar_neo4j.py",
         "// MODO DE TESTE: nada foi executado. Executar só com liberação (PLANO_FASE_CONSULTA.md, E6).",
         f"// Contagens: {json.dumps(carga['contagens'], ensure_ascii=False, sort_keys=True)}", "",
         "CREATE CONSTRAINT entidade_id IF NOT EXISTS FOR (e:Entidade) REQUIRE e.id IS UNIQUE;",
         "CREATE CONSTRAINT versiculo_ref IF NOT EXISTS FOR (v:Versiculo) REQUIRE v.ref IS UNIQUE;",
         "CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE;", ""]
    L.append("// Versículos")
    for lote in _lotes([{"ref": v["ref"], "props": v["props"]} for v in carga["versiculos"]]):
        L.append(f"UNWIND {literal(lote)} AS row MERGE (v:Versiculo {{ref: row.ref}}) SET v += row.props;")
    L.append("// Chunks")
    for lote in _lotes([{"id": c["id"], "props": c["props"]} for c in carga["chunks"]]):
        L.append(f"UNWIND {literal(lote)} AS row MERGE (c:Chunk {{id: row.id}}) SET c += row.props;")
    for lote in _lotes(carga["no_chunk"]):
        L.append(f"UNWIND {literal(lote)} AS row MATCH (v:Versiculo {{ref: row.ref}}), (c:Chunk {{id: row.chunk}}) "
                 f"MERGE (v)-[:NO_CHUNK]->(c);")
    L.append("// Entidades")
    for rotulo in sorted({e["rotulo"] for e in carga["entidades"]}):
        grupo = [{"id": e["id"], "props": e["props"]} for e in carga["entidades"] if e["rotulo"] == rotulo]
        for lote in _lotes(grupo):
            L.append(f"UNWIND {literal(lote)} AS row MERGE (e:Entidade {{id: row.id}}) SET e += row.props, e:{rotulo};")
    L.append("// Relações SUPPORTED (só detectores)")
    for tipo in sorted({r["tipo"] for r in carga["relacoes"]}):
        grupo = [{"origem": r["origem"], "destino": r["destino"], "props": r["props"]}
                 for r in carga["relacoes"] if r["tipo"] == tipo]
        for lote in _lotes(grupo):
            L.append(f"UNWIND {literal(lote)} AS row MATCH (a:Entidade {{id: row.origem}}), (b:Entidade {{id: row.destino}}) "
                     f"MERGE (a)-[r:{tipo}]->(b) SET r += row.props;")
    L.append("// Citações (pontas -> versículos)")
    for lote in _lotes(carga["citacoes"]):
        L.append(f"UNWIND {literal(lote)} AS row MATCH (e:Entidade {{id: row.entidade}}), (v:Versiculo {{ref: row.ref}}) "
                 f"MERGE (e)-[c:CITADA_EM]->(v) SET c.formas = row.formas;")
    resumo = {**{k: v for k, v in carga["contagens"].items() if isinstance(v, int)}}
    L.append(f"MERGE (k:Carga {{checkpoint: {literal(carga['checkpoint'])}}}) SET k.sha256 = {literal(carga['sha256'])}, "
             f"k += {literal(resumo)};")
    return "\n".join(L) + "\n"


ENV_PADRAO = ROOT / "infra" / "neo4j" / ".env"


def ler_senha(env=ENV_PADRAO):
    """NEO4J_PASSWORD do arquivo .env (fora do git). Nunca é impressa nem gravada."""
    caminho = Path(env)
    if not caminho.exists():
        raise SystemExit(f"arquivo de senha não encontrado: {caminho} (ver infra/neo4j/README.md)")
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha.startswith("NEO4J_PASSWORD="):
            senha = linha.split("=", 1)[1].strip().strip('"').strip("'")
            if not senha:
                break
            return senha
    raise SystemExit(f"NEO4J_PASSWORD ausente ou vazia em {caminho}")


def comandos(texto_cypher):
    """Comandos do .cypher (uma linha cada, terminada em ';'), sem comentários."""
    return [l[:-1] for l in texto_cypher.splitlines() if l.strip() and not l.startswith("//")]


Q_TOTAL = "MATCH (n) RETURN count(n) AS n"
Q_CARGA = "MATCH (k:Carga) RETURN k.checkpoint AS checkpoint, k.sha256 AS sha256"
Q_RELACOES_POR_TIPO = ("MATCH (:Entidade)-[r]->(:Entidade) WHERE NOT type(r) IN ['CITADA_EM'] "
                       "RETURN type(r) AS tipo, count(r) AS n")
Q_ROTULOS = ("MATCH (e:Entidade) UNWIND [l IN labels(e) WHERE l <> 'Entidade'] AS rotulo "
             "RETURN rotulo, count(*) AS n")
Q_CONTAGENS = {
    "entidades": "MATCH (e:Entidade) RETURN count(e) AS n",
    "versiculos": "MATCH (v:Versiculo) RETURN count(v) AS n",
    "chunks": "MATCH (c:Chunk) RETURN count(c) AS n",
    "no_chunk": "MATCH (:Versiculo)-[r:NO_CHUNK]->(:Chunk) RETURN count(r) AS n",
    "citacoes": "MATCH (:Entidade)-[r:CITADA_EM]->(:Versiculo) RETURN count(r) AS n",
}
Q_SEM_PONTA = ("MATCH (:Entidade)-[r]->(:Entidade) WHERE NOT type(r) IN ['CITADA_EM'] AND "
               "(r.ponta_origem_forma IS NULL OR r.ponta_destino_forma IS NULL) RETURN count(r) AS n")


def _ler(driver, query, database):
    with driver.session(database=database) as s:
        return s.execute_read(lambda tx: [dict(r) for r in tx.run(query)])


def validar(driver, carga, database="neo4j"):
    """Só leitura: compara o banco com as contagens da carga. Devolve (ok, linhas de relatório)."""
    esperado = carga["contagens"]
    linhas, ok = [], True

    def comparar(nome, achado, esperado_v):
        nonlocal ok
        bate = achado == esperado_v
        ok &= bate
        linhas.append((nome, esperado_v, achado, bate))
    for nome, q in Q_CONTAGENS.items():
        comparar(nome, _ler(driver, q, database)[0]["n"], esperado[nome])
    por_tipo = {r["tipo"]: r["n"] for r in _ler(driver, Q_RELACOES_POR_TIPO, database)}
    comparar("relacoes", sum(por_tipo.values()), esperado["relacoes"])
    for tipo, n in esperado["relacoes_por_tipo"].items():
        comparar(f"relacoes:{tipo}", por_tipo.get(tipo, 0), n)
    rotulos = {r["rotulo"]: r["n"] for r in _ler(driver, Q_ROTULOS, database)}
    for rotulo, n in esperado["entidades_por_rotulo"].items():
        comparar(f"rotulo:{rotulo}", rotulos.get(rotulo, 0), n)
    comparar("relacoes sem ponta", _ler(driver, Q_SEM_PONTA, database)[0]["n"], 0)
    return ok, linhas


ROTULOS_DO_PROJETO = {"Entidade", "Persona", "Locus", "Gens", "Indeterminado", "Versiculo", "Chunk", "Carga"}
Q_ROTULOS_BANCO = "MATCH (n) UNWIND labels(n) AS l RETURN DISTINCT l AS rotulo"
Q_APAGAR_LOTE = "MATCH (n) WITH n LIMIT 5000 DETACH DELETE n RETURN count(*) AS n"


def apagar_carga_anterior(driver, database="neo4j", log=print):
    """--substituir: apaga TODO o banco, mas só se todos os nós tiverem apenas rótulos do projeto (nunca dados de
    outra origem). Em lotes de 5000."""
    rotulos = {r["rotulo"] for r in _ler(driver, Q_ROTULOS_BANCO, database)}
    estranhos = rotulos - ROTULOS_DO_PROJETO
    if estranhos:
        raise SystemExit(f"banco tem rótulos que não são do projeto ({sorted(estranhos)}): recusado")
    apagados = 0
    while True:
        with driver.session(database=database) as s:
            n = s.execute_write(lambda tx: tx.run(Q_APAGAR_LOTE).single()["n"])
        apagados += n
        if not n:
            break
    log(f"  carga anterior apagada: {apagados} nós")
    return apagados


def gravar(driver, carga, texto_cypher, database="neo4j", log=print, substituir=False):
    """Executa o .cypher (MERGE idempotente), um comando por transação. Recusa banco com outros dados, salvo
    substituir=True (troca uma carga ANTERIOR do projeto, ex. v7 -> v8; exige liberação de gravação)."""
    total = _ler(driver, Q_TOTAL, database)[0]["n"]
    cargas = _ler(driver, Q_CARGA, database)
    mesma = any(c["checkpoint"] == carga["checkpoint"] and c["sha256"] == carga["sha256"] for c in cargas)
    if total and not mesma:
        if not substituir:
            raise SystemExit(f"banco não está vazio ({total} nós) e não contém a carga de {carga['checkpoint']} com o "
                             "mesmo sha256: recusado (não misturo dados). Para trocar uma carga anterior do projeto, "
                             "use --substituir (com liberação explícita).")
        apagar_carga_anterior(driver, database, log)
    cmds = comandos(texto_cypher)
    for n, cmd in enumerate(cmds, 1):
        with driver.session(database=database) as s:
            s.execute_write(lambda tx, c=cmd: tx.run(c).consume())
        if n % 10 == 0 or n == len(cmds):
            log(f"  {n}/{len(cmds)} comandos")
    return len(cmds)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default="baseline/checkpoint_GEN_1_50_v19.json")
    ap.add_argument("--saida", default="")
    ap.add_argument("--gravar", action="store_true",
                    help="grava no Neo4j (E6, liberada pelo usuário em 2026-11-11); senha de --env")
    ap.add_argument("--validar", action="store_true", help="só leitura: compara o banco com a carga")
    ap.add_argument("--substituir", action="store_true",
                    help="com --gravar: apaga uma carga ANTERIOR do projeto (só rótulos do projeto) antes de gravar")
    ap.add_argument("--env", default=str(ENV_PADRAO))
    ap.add_argument("--uri", default=os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687"))
    ap.add_argument("--usuario", default=os.getenv("NEO4J_USER", "neo4j"))
    ap.add_argument("--database", default="neo4j")
    args = ap.parse_args()
    caminho = ROOT / args.checkpoint
    dados = caminho.read_bytes()
    ck = json.loads(dados)
    nome = ck.get("oficial", {}).get("nome") or caminho.stem
    carga = montar_carga(ck, nome, hashlib.sha256(dados).hexdigest())
    saida = ROOT / (args.saida or f"neo4j_carga_{nome.split('_')[-1]}.cypher")
    texto = gerar_cypher(carga)
    saida.write_text(texto, encoding="utf-8")
    (saida.with_suffix(".resumo.json")).write_text(
        json.dumps(carga["contagens"], ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    nome_saida = saida.relative_to(ROOT) if saida.is_relative_to(ROOT) else saida
    print(f"{nome_saida}: {len(texto.splitlines())} linhas, sha256 "
          f"{hashlib.sha256(texto.encode()).hexdigest()[:16]}")
    print(json.dumps(carga["contagens"], ensure_ascii=False, sort_keys=True))
    if not (args.gravar or args.validar):
        return 0
    senha = ler_senha(args.env)   # nunca impressa
    from neo4j import GraphDatabase
    with GraphDatabase.driver(args.uri, auth=(args.usuario, senha)) as driver:
        driver.verify_connectivity()
        if args.gravar:
            n = gravar(driver, carga, texto, args.database, substituir=args.substituir)
            print(f"gravado: {n} comandos em {args.uri}")
        ok, linhas = validar(driver, carga, args.database)
    for nome, esp, achado, bate in linhas:
        print(f"{'OK ' if bate else 'ERRO'} {nome}: esperado {esp}, no banco {achado}")
    print("VALIDACAO:", "OK" if ok else "FALHOU")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
