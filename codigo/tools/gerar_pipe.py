#!/usr/bin/env python3
"""Gera a Pipe do Open WebUI (modelo "Vulgata (Gênesis 1–50)") A PARTIR DO REPOSITÓRIO — só arquivo, sem instalar
(PLANO_FASE_CONSULTA.md, seção 3; E3). Instalar exige liberação do usuário (E8).

Saídas:
  openwebui/vulgata_pipe.py         arquivo único para Admin -> Functions: embute o código-fonte dos módulos de
                                    consulta/ (carregados como pacote 'consulta' dentro da Pipe; o mesmo código testado)
  openwebui/dados/apelidos_pt.json  cópia de consulta/apelidos_pt.json
  openwebui/dados/formas_latinas.json  forma latina (sem trema) -> nome base, do léxico automático (AT)
A pasta openwebui/dados/ (e, depois de E4, ingestao/indice_chunks_gen_1_50.json) vai montada SOMENTE LEITURA no
contêiner do Open WebUI, no caminho da valve DADOS_DIR.

Uso: python tools/gerar_pipe.py [--check]
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

SAIDA = ROOT / "openwebui" / "vulgata_pipe.py"
DADOS = ROOT / "openwebui" / "dados"
MODULOS = ["caminhos", "modelo", "verificador", "prompt", "equivalencias", "nomes", "conclusoes", "contexto", "guarda", "llm",
           "recuperacao", "grafo", "leitura", "verificacao", "perfil", "perfil_coisa", "pos_modelo", "ocorrencias", "falas_texto",
           "homonimos", "responder"]

CABECALHO = '''"""
title: Vulgata (Gênesis 1–50)
author: book-rag (gerado por tools/gerar_pipe.py — NÃO editar à mão)
description: Responde sobre Gênesis 1–50 só com o texto da Vulgata Clementina (grafo Neo4j + trechos), citando o latim.
requirements: neo4j
version: {versao}
"""
# Gerado de consulta/ ({n} módulos + modelo da Pipe, sha256 {sha}). Fonte única: Biblia Sacra juxta Vulgatam Clementinam
# (Tweedale). Só leitura no Neo4j; LLM e embeddings via Ollama. Instalação exige liberação (PLANO_FASE_CONSULTA.md, E8).

import asyncio
import json
import os
import sys
import types
import unicodedata

from pydantic import BaseModel, Field

_FONTES = {fontes}


def _versao_fontes():
    """Hash das fontes embutidas: identifica a versão do pacote 'consulta' desta Pipe."""
    import hashlib
    return hashlib.sha256(json.dumps(_FONTES, sort_keys=True).encode("utf-8")).hexdigest()


def _carregar_pacote():
    """Carrega os módulos de consulta/ embutidos como pacote 'consulta' (uma vez por processo e por VERSÃO).
    O Open WebUI reaproveita o processo ao salvar uma Pipe nova: se o pacote em sys.modules veio de outra versão
    (outro hash das fontes), ele é descartado e recarregado (2026-11-14: 0.1.02b838 sobre a 0.1.b24268 dava
    "Consulta.__init__() got an unexpected keyword argument 'glosas'")."""
    versao = _versao_fontes()
    atual = sys.modules.get("consulta")
    if ("consulta.responder" in sys.modules and getattr(atual, "_DA_PIPE", False)
            and getattr(atual, "_VERSAO_FONTES", None) == versao):
        return sys.modules["consulta.responder"]
    for nome_mod in [m for m in sys.modules if m == "consulta" or m.startswith("consulta.")]:
        del sys.modules[nome_mod]   # versão anterior (ou outro pacote 'consulta'): descarta antes de recarregar
    pacote = types.ModuleType("consulta")
    pacote.__path__ = []
    pacote._DA_PIPE = True
    pacote._VERSAO_FONTES = versao
    sys.modules["consulta"] = pacote
    for nome in {ordem}:
        mod = types.ModuleType("consulta." + nome)
        mod.__file__ = __file__
        sys.modules["consulta." + nome] = mod
        exec(compile(_FONTES[nome], "consulta/" + nome + ".py", "exec"), mod.__dict__)
        setattr(pacote, nome, mod)
    return sys.modules["consulta.responder"]


_TREMA = str.maketrans("ëïüËÏÜ", "eiuEIU")


def _resolver_latim(formas):
    def resolver(forma):
        chave = " ".join(str(forma).replace("¨", "").split()).translate(_TREMA)
        return formas.get(chave)
    return resolver


def _texto_da_mensagem(m):
    c = m.get("content", "")
    if isinstance(c, list):   # conteúdo multimodal: só o texto
        c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
    return str(c)


def _resposta_de_tarefa(tarefa, corpo):
    """Resposta imediata às tarefas de fundo do Open WebUI (sem consulta ao grafo nem ao Ollama).
    Título = a primeira pergunta do chat (até 60 caracteres); tags/sugestões/buscas vazias."""
    if tarefa == "title_generation":
        perguntas = [_texto_da_mensagem(m) for m in (corpo or {{}}).get("messages", []) if m.get("role") == "user"]
        titulo = " ".join((perguntas[0] if perguntas else "").split()) or "Vulgata (Gênesis 1–50)"
        if len(titulo) > 60:
            titulo = titulo[:60].rsplit(" ", 1)[0] + "…"
        return json.dumps({{"title": titulo}}, ensure_ascii=False)
    vazios = {{"tags_generation": {{"tags": []}}, "follow_up_generation": {{"follow_ups": []}},
              "query_generation": {{"queries": []}}}}
    if tarefa in vazios:
        return json.dumps(vazios[tarefa])
    return ""


class _RecuperadorVazio:
    """Sem índice de embeddings (antes de E4): só o grafo."""

    def buscar(self, pergunta, ids, k=4):
        return []


class Pipe:
    class Valves(BaseModel):
        NEO4J_URI: str = Field(default="bolt://localhost:7687")
        NEO4J_USER: str = Field(default="neo4j")
        NEO4J_PASSWORD: str = Field(default="", description="digitar aqui (nunca no código)",
                                    json_schema_extra={{"input": {{"type": "password"}}}})
        NEO4J_DATABASE: str = Field(default="neo4j")
        OLLAMA_URL: str = Field(default="http://localhost:11434")
        MODELO: str = Field(default="qwen3:8b")
        EMBED: str = Field(default="embeddinggemma")
        NUM_CTX: int = Field(default=8192, description="obrigatório >= 8192 (abaixo disso o Ollama corta o prompt)")
        TEMPERATURA: float = Field(default=0.0)
        TOP_K: int = Field(default=4)
        DADOS_DIR: str = Field(default="/app/backend/data/vulgata")

    def __init__(self):
        self.valves = self.Valves()
        self._consulta = None

    def pipes(self):
        return [{{"id": "vulgata-gen", "name": "Vulgata (Gênesis 1–50)"}}]

    def _ler(self, nome):
        with open(os.path.join(self.valves.DADOS_DIR, nome), encoding="utf-8") as f:
            return json.load(f)

    def _montar_consulta(self, grafo=None, llm=None, recuperador=None, embed=None):
        responder = _carregar_pacote()
        cons = sys.modules["consulta"]
        if grafo is None:
            grafo = cons.grafo.GrafoNeo4j(self.valves.NEO4J_URI, self.valves.NEO4J_USER, self.valves.NEO4J_PASSWORD,
                                          self.valves.NEO4J_DATABASE)
        if llm is None:   # qwen3:8b sem raciocínio (think=False), temperatura das valves (padrão 0), num_ctx >= 8192
            llm = cons.llm.LLMOllama(self.valves.OLLAMA_URL, self.valves.MODELO, self.valves.NUM_CTX,
                                     temperatura=self.valves.TEMPERATURA, think=False)
        formas = self._ler("formas_latinas.json")["formas"]
        if recuperador is None:
            indice = os.path.join(self.valves.DADOS_DIR, "indice_chunks_gen_1_50.json")
            if os.path.exists(indice):
                emb = cons.recuperacao.RecuperadorEmbeddings(
                    embed or cons.llm.EmbedOllama(self.valves.OLLAMA_URL, self.valves.EMBED), indice)
                por_base = {{}}
                for forma, base in formas.items():
                    por_base.setdefault(base, []).append(forma)
                lex = cons.recuperacao.RecuperadorLexico(
                    emb.indice, lambda ident: por_base.get(str(ident).split("@")[0], [str(ident).split("@")[0]]))
                recuperador = cons.recuperacao.RecuperadorHibrido(emb, lex)   # nomes + embeddings
            else:
                recuperador = _RecuperadorVazio()
        # glosas em português dos nós que não são pessoa nem lugar (decisão 3); sem o arquivo: sem glosas
        glosas = {{}}
        if os.path.exists(os.path.join(self.valves.DADOS_DIR, "glosas_pt.json")):
            glosas = cons.nomes.glosas_de_dados(self._ler("glosas_pt.json"))
        return responder.Consulta(grafo, recuperador, llm, apelidos=self._ler("apelidos_pt.json")["apelidos"],
                                  glosas=glosas,
                                  k_trechos=self.valves.TOP_K,
                                  resolver_latim=_resolver_latim(formas), formas_latinas=formas)

    async def pipe(self, body, __user__=None, __task__=None, __task_body__=None):
        """Assíncrona (2026-11-14): o Open WebUI chama pipe síncrona DENTRO do loop de eventos; a consulta (Neo4j +
        Ollama, ~30 s) travava o servidor inteiro, o healthcheck falhava e o orquestrador reiniciava o contêiner.
        A consulta roda numa thread (asyncio.to_thread). Tarefas de fundo do Open WebUI (título, tags, sugestões…)
        respondem na hora, sem grafo e sem Ollama."""
        if __task__:
            return _resposta_de_tarefa(str(__task__), __task_body__ or body)
        return await asyncio.to_thread(self._responder, body)

    def _responder(self, body):
        mensagens = [m for m in body.get("messages", []) if m.get("role") == "user"]
        if not mensagens:
            return "Faça uma pergunta sobre Gênesis 1–50."
        pergunta = _texto_da_mensagem(mensagens[-1])
        # perguntas anteriores do mesmo chat: só para resolver pronomes («e a mulher dele?», D3, 2026-11-19)
        anteriores = [_texto_da_mensagem(m) for m in mensagens[:-1]]
        if self._consulta is None:
            if not self.valves.NEO4J_PASSWORD:
                return ("A senha do Neo4j não está configurada: Admin Panel -> Functions -> Vulgata -> Valves -> "
                        "NEO4J_PASSWORD.")
            if self.valves.NUM_CTX < 8192:
                return "NUM_CTX precisa ser >= 8192 (Valves): abaixo disso o Ollama corta o contexto."
            self._consulta = self._montar_consulta()
        return self._consulta.perguntar(pergunta, anteriores=anteriores).texto
'''


def fontes():
    return {m: (ROOT / "consulta" / f"{m}.py").read_text(encoding="utf-8") for m in MODULOS}


def gerar_texto():
    import hashlib
    f = fontes()
    sha = hashlib.sha256(("".join(f[m] for m in MODULOS) + CABECALHO).encode()).hexdigest()[:16]
    return CABECALHO.format(versao="0.1." + sha[:6], n=len(MODULOS), sha=sha,
                            fontes=json.dumps(f, ensure_ascii=False, indent=0), ordem=repr(MODULOS))


def formas_latinas():
    from lexico import _indice, no
    formas = {}
    for (testamento, chave), _ in sorted(_indice().items()):
        if testamento == "AT":
            base = no(chave)
            if base:
                formas[chave] = base
    return {"descricao": "forma latina (sem trema) -> nome base (tools/lexico.py, AT); gerado por tools/gerar_pipe.py",
            "formas": formas}


def _dado_consulta(nome):
    """consulta/<nome> no repositório; dados/consulta/<nome> no pacote público (consulta/caminhos.py)."""
    sys.path.insert(0, str(ROOT))
    from consulta.caminhos import dado
    return dado(f"consulta/{nome}", f"consulta/{nome}")


def saidas():
    return {SAIDA: gerar_texto(),
            DADOS / "apelidos_pt.json": _dado_consulta("apelidos_pt.json").read_text(encoding="utf-8"),
            DADOS / "glosas_pt.json": _dado_consulta("glosas_pt.json").read_text(encoding="utf-8"),
            DADOS / "formas_latinas.json": json.dumps(formas_latinas(), ensure_ascii=False, indent=0,
                                                      sort_keys=True) + "\n"}


def main(argv):
    s = saidas()
    if "--check" in argv:
        ruins = [str(p.relative_to(ROOT)) for p, t in s.items() if not p.exists() or p.read_text(encoding="utf-8") != t]
        print("Pipe do Open WebUI", "OK" if not ruins else f"DESATUALIZADA: {ruins}")
        return 1 if ruins else 0
    DADOS.mkdir(parents=True, exist_ok=True)
    for p, t in s.items():
        p.write_text(t, encoding="utf-8")
        print(f"{p.relative_to(ROOT)}: {len(t)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
