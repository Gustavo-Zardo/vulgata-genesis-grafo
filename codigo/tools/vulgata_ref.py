"""Referências de versículo como unidade estável (migração MIG-1).

O chunk do índice é só transporte: testes, cobertura e relações devem se
ancorar em referências de versículo ("Gen 2:9", "Genesis 17:4-5"), para que
regerar o índice (outra divisão em chunks, Bíblia inteira) não quebre nada.

Tudo é derivado do texto do próprio índice (princípio de fonte única): os
marcadores numéricos de versículo são lidos na sequência que os metadados do
chunk preveem.
"""

import json
import re
from functools import lru_cache
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
ARQUIVO_INDICE_PADRAO = ROOT / "indice_chunks.json"

# Abreviações aceitas -> nome do livro como aparece em metadata["book"].
# Explícito por dicionário; estender ao ingerir outros livros.
LIVROS = {
    "gen": "Genesis",
    "gn": "Genesis",
    "genesis": "Genesis",
    # Êxodo (2026-11-10): camada determinística em Êxodo 1–40 (tools/deterministico_exodo.py)
    "ex": "Exodus",
    "exod": "Exodus",
    "exodus": "Exodus",
}

_REF = re.compile(
    r"^\s*(?P<livro>[A-Za-zÀ-ÿ]+)\.?\s+"
    r"(?P<cap>\d{1,3})\s*:\s*"
    r"(?P<ini>\d{1,3})(?:\s*-\s*(?P<fim>\d{1,3}))?\s*$"
)

MARCADOR_VERSICULO = re.compile(r"(?<![\w¨])(\d{1,3})(?![\w])")


def parse_ref(ref):
    """'Gen 2:9' -> ('Genesis', 2, 9, 9); 'Genesis 17:4-5' -> ('Genesis', 17, 4, 5)."""
    match = _REF.match(ref)
    if not match:
        raise ValueError(f"Referência inválida: {ref!r}")
    livro = LIVROS.get(match.group("livro").casefold())
    if livro is None:
        raise ValueError(f"Livro desconhecido em {ref!r}")
    ini = int(match.group("ini"))
    fim = int(match.group("fim") or ini)
    if fim < ini:
        raise ValueError(f"Intervalo invertido em {ref!r}")
    return livro, int(match.group("cap")), ini, fim


def formatar_ref(livro, capitulo, inicio, fim=None):
    fim = inicio if fim is None else fim
    trecho = f"{inicio}" if inicio == fim else f"{inicio}-{fim}"
    return f"{livro} {capitulo}:{trecho}"


@lru_cache(maxsize=4)
def _carregar(caminho):
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def carregar_indice(caminho=None):
    return _carregar(str(caminho or ARQUIVO_INDICE_PADRAO))


def marcadores_versiculo(texto_chunk, verse_start, verse_end):
    """Posições dos marcadores numéricos de versículo no chunk, aceitando só a
    sequência esperada pelos metadados (verse_start, verse_start+1, ...)."""
    marcadores = []
    esperado = verse_start
    for match in MARCADOR_VERSICULO.finditer(texto_chunk):
        if esperado is not None and esperado <= verse_end and int(match.group(1)) == esperado:
            marcadores.append((match.start(), esperado))
            esperado += 1
    return marcadores


def versiculos_da_evidencia(evidencia, texto_chunk, verse_start, verse_end):
    """V1: (inicio, fim) do versículo da evidência literal, derivado só do texto.
    Retorna None se a evidência não for literal ou faltar metadado."""
    if not evidencia or verse_start is None or verse_end is None:
        return None
    posicao = texto_chunk.find(evidencia)
    if posicao < 0:
        return None
    fim_evidencia = posicao + len(evidencia)
    marcadores = marcadores_versiculo(texto_chunk, verse_start, verse_end)
    inicio = verse_start
    fim = None
    for pos, versiculo in marcadores:
        if pos <= posicao:
            inicio = versiculo
        elif pos < fim_evidencia:
            fim = versiculo
    return inicio, (fim if fim is not None else inicio)


def spans_versiculos(texto):
    """[(inicio, fim)] de cada versículo de um texto pela sequência dos marcadores
    numéricos (cada número aceito é o anterior + 1). Sem marcador: o texto todo."""
    marcadores, esperado = [], None
    for match in MARCADOR_VERSICULO.finditer(texto):
        numero = int(match.group(1))
        if esperado is None or numero == esperado:
            marcadores.append(match.start())
            esperado = numero + 1
    if not marcadores:
        return [(0, len(texto))]
    limites = marcadores + [len(texto)]
    return list(zip(limites[:-1], limites[1:]))


def chunks_do_versiculo(ref, indice=None):
    """[(posição, item)] dos chunks que contêm algum versículo da referência."""
    livro, cap, ini, fim = parse_ref(ref)
    achados = []
    for posicao, item in enumerate(indice or carregar_indice()):
        meta = item.get("metadata") or {}
        if meta.get("book") != livro or meta.get("chapter") != cap:
            continue
        if meta.get("verse_start") is None or meta.get("verse_end") is None:
            continue
        if meta["verse_start"] <= fim and ini <= meta["verse_end"]:
            achados.append((posicao, item))
    return achados


def chunk_do_versiculo(ref, indice=None):
    """(posição, item) do chunk que contém o versículo inicial da referência."""
    livro, cap, ini, _ = parse_ref(ref)
    for posicao, item in chunks_do_versiculo(formatar_ref(livro, cap, ini), indice):
        return posicao, item
    raise KeyError(f"Versículo não encontrado no índice: {ref!r}")


def texto_versiculo(ref, indice=None):
    """Texto literal do(s) versículo(s), com o marcador numérico de cada um,
    exatamente como está no chunk (pode atravessar chunks)."""
    livro, cap, ini, fim = parse_ref(ref)
    partes = []
    for _, item in chunks_do_versiculo(ref, indice):
        meta = item["metadata"]
        texto = item["text"]
        marcadores = marcadores_versiculo(texto, meta["verse_start"], meta["verse_end"])
        for i, (pos, versiculo) in enumerate(marcadores):
            if ini <= versiculo <= fim:
                final = marcadores[i + 1][0] if i + 1 < len(marcadores) else len(texto)
                partes.append((versiculo, texto[pos:final].strip()))
    partes.sort()
    if [v for v, _ in partes] != list(range(ini, fim + 1)):
        raise KeyError(f"Versículos incompletos no índice para {ref!r}")
    return " ".join(t for _, t in partes)


def versiculos_do_indice(indice=None):
    """Lista ordenada de referências 'Livro C:V' presentes no índice."""
    refs = []
    for item in indice or carregar_indice():
        meta = item["metadata"]
        for _, v in marcadores_versiculo(item["text"], meta["verse_start"], meta["verse_end"]):
            refs.append(formatar_ref(meta["book"], meta["chapter"], v))
    return refs


def relacoes_no_versiculo(ref, relacoes, texto_chunk, metadata):
    """Filtra relações (dicts com 'evidence') cuja evidência cai no(s)
    versículo(s) da referência."""
    _, _, ini, fim = parse_ref(ref)
    filtradas = []
    for rel in relacoes:
        faixa = versiculos_da_evidencia(
            rel.get("evidence", ""), texto_chunk,
            metadata.get("verse_start"), metadata.get("verse_end"),
        )
        if faixa and faixa[0] <= fim and ini <= faixa[1]:
            filtradas.append(rel)
    return filtradas
