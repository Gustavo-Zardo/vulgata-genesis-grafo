#!/usr/bin/env python3
"""Ingestão completa, parte OFFLINE (2026-11-09): versículos da Bíblia inteira.

Lê books/vulgate.pdf (Vulgata Clementina, editio electronica, Tweedale) e grava
ingestao/versiculos_biblia.json com {livro, capitulo, versiculo, texto, paginas}.
NÃO gera embeddings e NÃO toca em indice_chunks.json.

Diferenças em relação a ingestao_original/extrair_versiculos_v3.py:
  - livros detectados pelo outline (sumário) do próprio PDF, sem LIVRO fixo;
    título do livro (1 ou 2 linhas) e "Prologus" sem numeração são omitidos;
  - livros de capítulo único (sem a linha "1") começam em 1:1;
  - cabeçalho corrente de página (nome curto do livro) removido por livro;
  - detecção de capítulo enxerga as linhas da página seguinte;
  - cabeçalho corrente comparado sem caixa ("ad Romanos") e número impresso da
    página removido (páginas >= 1000 vazavam para o texto);
  - correções autorizadas: trema ("No ¨e" -> "Noë") e letra separada ("V os" ->
    "Vos"); o texto original do PDF fica em "texto_pdf".
  - palavra hifenizada em quebra de linha/página (decisão do usuário, 2026-11-10): "man- di" -> "mandi"
    (dentro do versículo) e "jura-" + fragmento minúsculo no início do versículo seguinte -> palavra
    inteira no versículo anterior (quebra atravessando marcador de versículo).
A limpeza de cada página e a divisão em versículos são as MESMAS do extrator
original (exceto aceitar versículo iniciado por "("), para que Gen 1:1–24:44 saia
idêntico ao índice atual (salvo o trema).

Uso: python ingestao/extrair_biblia.py [--pdf books/vulgate.pdf] [--saida ...]
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_PADRAO = ROOT / "books" / "vulgate.pdf"
SAIDA_PADRAO = ROOT / "ingestao" / "versiculos_biblia.json"
SHA256_OFICIAL = "3661734c42dbb603ff23639021fec1257cb0dbbab4d3146979955ad66fdc5616"

LINHAS_SUBTITULO = {"Prima", "Secunda", "Tertia", "Quarta"}

TREMA = re.compile(r"(\S) ?¨([aeiouAEIOU])")
# Letra inicial separada (artefato do PDF): só "V" ("V os" -> "Vos", 822 casos na
# Bíblia). "A facie", "O mors", "E quibus" são latim real e NÃO são tocados.
LETRA_SEPARADA = re.compile(r"(?<![\w¨])V ([a-zæœ]+)")
VOGAL_TREMA = {"a": "ä", "e": "ë", "i": "ï", "o": "ö", "u": "ü",
               "A": "Ä", "E": "Ë", "I": "Ï", "O": "Ö", "U": "Ü"}


# --- limpeza e divisão: as de ingestao_original/extrair_versiculos_v3.py ---

def limpar_ligaduras(texto):
    for antigo, novo in {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"}.items():
        texto = texto.replace(antigo, novo)
    return texto


def limpar_texto_pagina(texto):
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    texto = limpar_ligaduras(texto)
    texto = re.sub(r"([A-Za-zÀ-ÖØ-öø-ÿÆæŒœ]+)-\n([A-Za-zÀ-ÖØ-öø-ÿÆæŒœ]+)", r"\1\2", texto)
    linhas = []
    for linha in texto.split("\n"):
        linha = linha.strip()
        if not linha:
            continue
        linha = re.sub(r"\s+([,.;:!?])", r"\1", linha)
        linha = re.sub(r"[ \t]+", " ", linha)
        linhas.append(linha)
    return linhas


def numero_isolado(linha):
    return int(linha) if re.fullmatch(r"\d{1,3}", linha) else None


def dividir_versiculos(texto):
    # Única mudança em relação ao original: o versículo pode começar com "("
    # (40 versículos da Bíblia, ex. Gen 41:46 "46 (triginta autem annorum…").
    padrao = re.compile(r"(?<![\w:])(\d{1,3})\s+(?=[A-Za-zÀ-ÖØ-öø-ÿÆæŒœ(])")
    matches = list(padrao.finditer(texto))
    if not matches:
        return [{"tipo": "continuacao", "numero": None, "texto": texto.strip()}]
    partes = []
    anterior = texto[:matches[0].start()].strip()
    if anterior:
        partes.append({"tipo": "continuacao", "numero": None, "texto": anterior})
    for i, match in enumerate(matches):
        fim = matches[i + 1].start() if i + 1 < len(matches) else len(texto)
        conteudo = texto[match.end():fim].strip()
        if conteudo:
            partes.append({"tipo": "versiculo", "numero": int(match.group(1)), "texto": conteudo})
    return partes


# --- novidades ---

def corrigir_trema(texto):
    return TREMA.sub(lambda m: m.group(1) + VOGAL_TREMA[m.group(2)], texto)


def corrigir_letra_separada(texto):
    return LETRA_SEPARADA.sub(lambda m: "V" + m.group(1), texto)


HIFEN = re.compile(r"([A-Za-zÆŒæœëïüÀ-ÿ]+)- ([a-zæœëïü]+)")


def juntar_hifen(texto):
    """'man- di' -> 'mandi' (palavra partida em quebra de linha/página; 2026-11-10)."""
    return HIFEN.sub(lambda m: m.group(1) + m.group(2), texto)


def corrigir_texto(texto):
    """Correções de artefatos autorizadas pelo usuário: trema e letra separada (2026-11-09),
    hífen de quebra de linha/página (2026-11-10). Idempotente: aplicar de novo não muda nada."""
    return juntar_hifen(corrigir_letra_separada(corrigir_trema(texto)))


FIM_HIFEN = re.compile(r"([A-Za-zÆŒæœëïüÀ-ÿ]+)-\s*$")
INICIO_FRAGMENTO = re.compile(r"^\s*([a-zæœëïü]+)\s*")


def juntar_hifen_entre_versiculos(registros):
    """Versículo que termina em 'jura-' e o seguinte (mesmo livro) começa com fragmento minúsculo:
    o fragmento volta ao anterior ('juramenti'). Altera os registros no lugar; devolve os pares."""
    pares = []
    for a, b in zip(registros, registros[1:]):
        if a["livro"] != b["livro"]:
            continue
        m, n = FIM_HIFEN.search(a["texto"]), INICIO_FRAGMENTO.match(b["texto"])
        if m and n:
            a["texto"] = a["texto"][:m.start()] + m.group(1) + n.group(1)
            b["texto"] = b["texto"][n.end():]
            pares.append((a, b))
    return pares


def livros_do_outline(reader):
    """[(titulo, pagina_inicial_0based)] dos livros (nível 0, exceto Præfationes).
    O destino do outline aponta a página anterior ao início do texto do livro."""
    itens = []

    def percorrer(nos, nivel=0):
        for no in nos:
            if isinstance(no, list):
                percorrer(no, nivel + 1)
            elif nivel == 0 and no.title != "Præfationes":
                itens.append((no.title, reader.get_destination_page_number(no) + 1))

    percorrer(reader.outline)
    return itens


def linhas_do_livro(paginas, titulo):
    """Linhas limpas de todas as páginas do livro, sem cabeçalho corrente, com a
    página de origem. Retorna também o título removido e o prólogo omitido."""
    linhas = []
    for indice, (numero_pagina, texto) in enumerate(paginas):
        ls = limpar_texto_pagina(texto)
        if indice > 0 and ls and ls[0].casefold() == titulo.casefold():
            ls = ls[1:]  # cabeçalho corrente (nome curto; nas epístolas vem "ad Romanos")
        if ls and ls[-1] == str(numero_pagina - 10):
            ls = ls[:-1]  # número impresso da página (>= 1000 vazava para o texto)
        linhas.extend((numero_pagina, linha) for linha in ls)
    titulo_impresso = []
    if linhas:
        titulo_impresso.append(linhas.pop(0)[1])
        if linhas and linhas[0][1] in LINHAS_SUBTITULO:
            titulo_impresso.append(linhas.pop(0)[1])
    prologo = []
    if linhas and linhas[0][1] == "Prologus":
        while linhas and numero_isolado(linhas[0][1]) != 1:
            prologo.append(linhas.pop(0)[1])
    return linhas, " ".join(titulo_impresso), prologo


def extrair_versiculos_livro(livro, linhas):
    registros = []
    estado = {"capitulo": 0, "versiculo": None, "texto": [], "paginas": set()}

    def salvar():
        if estado["capitulo"] < 1 or estado["versiculo"] is None or not estado["texto"]:
            return
        texto = re.sub(r"\s+", " ", " ".join(estado["texto"])).strip()
        if texto:
            registros.append({
                "livro": livro, "capitulo": estado["capitulo"],
                "versiculo": estado["versiculo"], "texto": texto,
                "paginas": sorted(estado["paginas"]),
            })
        estado["texto"], estado["paginas"] = [], set()

    def adicionar(texto, pagina):
        if texto:
            estado["texto"].append(texto)
            estado["paginas"].add(pagina)

    def novo_capitulo(numero):
        salvar()
        estado["capitulo"], estado["versiculo"] = numero, 1

    def novo_versiculo(numero, texto, pagina):
        salvar()
        estado["versiculo"] = numero
        adicionar(texto, pagina)

    # Livro de capítulo único: sem a linha "1" antes do texto.
    if linhas and numero_isolado(linhas[0][1]) != 1:
        novo_capitulo(1)

    for i, (pagina, linha) in enumerate(linhas):
        candidato = numero_isolado(linha)
        if candidato is not None:
            tem_texto_depois = any(numero_isolado(l) is None for _, l in linhas[i + 1:i + 40])
            if candidato == estado["capitulo"] + 1 and tem_texto_depois:
                novo_capitulo(candidato)
            continue
        if estado["capitulo"] == 0:
            continue
        for parte in dividir_versiculos(linha):
            numero, conteudo = parte["numero"], parte["texto"]
            if parte["tipo"] == "continuacao":
                adicionar(conteudo, pagina)
            elif estado["versiculo"] is None or numero > estado["versiculo"]:
                novo_versiculo(numero, conteudo, pagina)
            else:
                adicionar(f"{numero} {conteudo}", pagina)  # regressivo/repetido: texto
    salvar()
    return registros


def extrair(pdf_path):
    from pypdf import PdfReader  # import tardio: os testes unitários não precisam do PDF

    reader = PdfReader(str(pdf_path))
    livros = livros_do_outline(reader)
    resultado, relatorio = [], []
    for k, (titulo, inicio) in enumerate(livros):
        fim = livros[k + 1][1] if k + 1 < len(livros) else len(reader.pages)
        paginas = [(p, reader.pages[p].extract_text() or "") for p in range(inicio, fim)]
        linhas, titulo_impresso, prologo = linhas_do_livro(paginas, titulo)
        registros = extrair_versiculos_livro(titulo, linhas)
        originais = {id(r): r["texto"] for r in registros}
        juntar_hifen_entre_versiculos(registros)
        for r in registros:
            if r["texto"] != originais[id(r)]:
                r.setdefault("texto_pdf", originais[id(r)])
        for r in registros:
            corrigido = corrigir_texto(r["texto"])
            if corrigido != r["texto"]:
                r.setdefault("texto_pdf", r["texto"])
                r["texto"] = corrigido
        resultado.extend(registros)
        relatorio.append({
            "livro": titulo, "pagina_inicial": inicio, "pagina_final": fim - 1,
            "titulo_impresso": titulo_impresso, "prologo_linhas_omitidas": len(prologo),
            "capitulos": len({r["capitulo"] for r in registros}),
            "versiculos": len(registros),
        })
    return resultado, relatorio


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pdf", default=str(PDF_PADRAO))
    parser.add_argument("--saida", default=str(SAIDA_PADRAO))
    args = parser.parse_args(argv)
    versiculos, relatorio = extrair(args.pdf)
    Path(args.saida).write_text(
        json.dumps({"fonte": "Biblia Sacra juxta Vulgatam Clementinam, editio electronica (Tweedale)",
                    "pdf_sha256": SHA256_OFICIAL, "livros": relatorio, "versiculos": versiculos},
                   ensure_ascii=False, indent=0),
        encoding="utf-8",
    )
    print(f"{len(relatorio)} livros, {len(versiculos)} versículos -> {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
