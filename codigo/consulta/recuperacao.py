"""Recuperação de trechos (chunks oficiais de Gênesis 1–50).

- RecuperadorEmbeddings: cosseno sobre ingestao/indice_chunks_gen_1_50.json (embeddinggemma); a função de embedding
  da pergunta vem de fora (consulta/llm.EmbedOllama em produção; falsa nos testes). O índice ainda NÃO existe
  (depende de liberação do Ollama, E4).
- RecuperadorLexico: offline e determinístico — pontua cada chunk pelas formas latinas dos nós mencionados
  (tools/evidencia_pontas.formas_do_no). Usado nos testes, no avaliador offline e como reserva sem índice.
"""

import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from consulta.caminhos import dado  # noqa: E402

CHUNKS_OFICIAIS = dado("ingestao/chunks_gen_1_50.json", "texto/chunks_gen_1_50.json")
INDICE_EMBEDDINGS = dado("ingestao/indice_chunks_gen_1_50.json", "texto/indice_chunks_gen_1_50.json")
PREFIXO_PERGUNTA = "task: search result | query: "


@dataclass
class Trecho:
    ref: str
    texto: str
    pontuacao: float


def carregar_chunks(caminho=CHUNKS_OFICIAIS):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))["chunks"]


_TREMA = str.maketrans("ëïüËÏÜ", "eiuEIU")


# (2026-12-25, pedido do usuário) palavras comuns que terminam em «que» mas NÃO são nome + enclítico: «usque» não é
# «Us» + «-que» (antes, «Quem foi Uz?» listava 12 versículos com «usque»). Lista explícita, conferida no texto.
PALAVRAS_COM_QUE = frozenset({"usque"})


def regex_forma(forma):
    """Regex literal da forma, tolerante só a trema e ao enclítico "-que" (mesma regra de tools/evidencia_pontas).

    Palavra inteira (2026-12-25): a 1ª letra guarda a caixa da forma (nome com maiúscula não casa palavra minúscula:
    «Us» × «usque», «Her» × «heri»); o enclítico não vale quando forma + «que» é uma palavra comum (PALAVRAS_COM_QUE)."""
    partes = []
    for k, ch in enumerate(str(forma).replace("¨", "").translate(_TREMA)):
        if ch == " ":
            partes.append(r"\s+")
        elif ch.lower() in "eiu":
            variantes = {"e": "eë", "i": "iï", "u": "uü"}[ch.lower()]
            if k == 0:   # 1ª letra: só a caixa da forma
                variantes = variantes.upper() if ch.isupper() else variantes
            else:
                variantes = variantes + variantes.upper()
            partes.append("[" + variantes + "]")
        else:
            partes.append(re.escape(ch))
    base = str(forma).replace("¨", "").translate(_TREMA).lower()
    enclitico = "" if base + "que" in PALAVRAS_COM_QUE else "(?:que)?"
    return r"(?<![\wæœÆŒ])" + "".join(partes) + enclitico + r"(?![\wæœÆŒ])"


def formas_do_repositorio(ident):
    from tools.evidencia_pontas import formas_do_no
    return formas_do_no(ident)


class RecuperadorLexico:
    """Busca pelos NOMES da pergunta (nós do grafo e nomes do texto sem nó) nos chunks. formas_fn: id -> formas
    latinas (padrão: tools/evidencia_pontas; a Pipe injeta o formas_latinas.json invertido)."""

    def __init__(self, chunks=None, formas_fn=None):
        self.chunks = chunks if chunks is not None else carregar_chunks()
        self.formas_fn = formas_fn or formas_do_repositorio

    def buscar(self, pergunta, ids, k=4):
        """Pontua cada chunk pelas formas dos nomes da pergunta, cada uma pesada pela raridade (idf): um nome
        raro (Putiphar) pesa mais que um onipresente (Joseph)."""
        grupos = []
        for i in sorted(ids):
            rxs = [re.compile(regex_forma(f), 0 if f[:1].isupper() else re.IGNORECASE) for f in self.formas_fn(i)]
            contagens = [sum(len(rx.findall(c["text"])) for rx in rxs) for c in self.chunks]
            df = sum(1 for x in contagens if x)
            if df:
                grupos.append((math.log(1 + len(self.chunks) / df), contagens))
        pontuados = []
        for n, c in enumerate(self.chunks):
            p = sum(idf * cont[n] for idf, cont in grupos)
            if p:
                pontuados.append((-p, n, Trecho(c["metadata"]["reference"], c["text"], round(p, 3))))
        return [t for _, _, t in sorted(pontuados)[:k]]


class RecuperadorHibrido:
    """Busca híbrida (decisão do usuário, 2026-11-11): nomes da pergunta (léxica) + embeddings; junta os trechos dos
    dois (primeiro os dos nomes, depois os dos embeddings), sem repetir, até k_nomes + k."""

    def __init__(self, embeddings, lexico, k_nomes=3):
        self.embeddings, self.lexico, self.k_nomes = embeddings, lexico, k_nomes

    def buscar(self, pergunta, ids, k=4):
        vistos, out = set(), []
        for t in self.lexico.buscar(pergunta, ids, self.k_nomes) + self.embeddings.buscar(pergunta, ids, k):
            if t.ref not in vistos:
                vistos.add(t.ref)
                out.append(t)
        return out


class RecuperadorEmbeddings:
    def __init__(self, embed, indice=INDICE_EMBEDDINGS):
        self.embed = embed
        dados = json.loads(Path(indice).read_text(encoding="utf-8"))
        # formato novo (ingestao/gerar_embeddings_gen_1_50.py): dict com prefixos; antigo: lista de chunks
        if isinstance(dados, dict):
            self.indice = dados["chunks"]
            self.prefixo = dados.get("prefixo_pergunta", PREFIXO_PERGUNTA)
        else:
            self.indice, self.prefixo = dados, PREFIXO_PERGUNTA

    def buscar(self, pergunta, ids, k=4):
        q = self.embed(self.prefixo + pergunta)
        nq = math.sqrt(sum(x * x for x in q)) or 1.0
        pontuados = []
        for c in self.indice:
            e = c["embedding"]
            cos = sum(a * b for a, b in zip(q, e)) / (nq * (math.sqrt(sum(x * x for x in e)) or 1.0))
            pontuados.append((-cos, c["metadata"]["reference"], Trecho(c["metadata"]["reference"], c["text"], cos)))
        return [t for _, _, t in sorted(pontuados)[:k]]
