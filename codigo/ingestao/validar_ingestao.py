#!/usr/bin/env python3
"""Valida ingestao/versiculos_biblia.json (offline). Imprime relatório e grava
ingestao/validacao_ingestao.json (usado no INGESTAO.md).

1. Livros: extraídos x outline do PDF x "Index Generalis" impresso (págs. 2-3).
2. Capítulos/versículos: continuidade por livro (saltos, regressões, capítulo sem v.1).
3. Gen 1:1–24:44 x tests/fixtures/versiculos_sha256.json: texto do PDF (sem a
   correção do trema) deve bater 100%; com a correção, as diferenças devem ser
   exatamente os versículos com trema.
"""

import hashlib
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ingestao"))
sys.path.insert(0, str(ROOT / "tools"))

ARQ = ROOT / "ingestao" / "versiculos_biblia.json"
FIXTURE = ROOT / "tests" / "fixtures" / "versiculos_sha256.json"
SAIDA = ROOT / "ingestao" / "validacao_ingestao.json"


def sha(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def index_generalis(pdf):
    """[(nome, página impressa)] das linhas 'Nome . . . . 123' das págs. 2-3."""
    from pypdf import PdfReader
    reader = PdfReader(str(pdf))
    itens = []
    for p in (2, 3):
        for linha in (reader.pages[p].extract_text() or "").split("\n"):
            m = re.match(r"^\s*(.+?)\s*(?:\.\s*){3,}\s*([0-9ivxlcdm]+)\s*$", linha)
            if m:
                itens.append((m.group(1).strip(), m.group(2)))
    return itens


def main():
    dados = json.loads(ARQ.read_text(encoding="utf-8"))
    versos, livros = dados["versiculos"], dados["livros"]
    out = OrderedDict()

    # 1. livros
    ig = index_generalis(ROOT / "books" / "vulgate.pdf")
    ig_biblia = [(n, int(p)) for n, p in ig if p.isdigit()]
    out["livros_extraidos"] = len(livros)
    out["livros_index_generalis"] = len(ig_biblia)
    out["index_generalis_prefacios"] = [n for n, p in ig if not p.isdigit()]
    paginas_ok, divergencias_pagina = 0, []
    for livro, (nome_ig, pag_ig) in zip(livros, ig_biblia):
        impressa = livro["pagina_inicial"] - 10  # página impressa = índice - 10
        if impressa == pag_ig:
            paginas_ok += 1
        else:
            divergencias_pagina.append((livro["livro"], nome_ig, impressa, pag_ig))
    out["paginas_iniciais_conferem"] = paginas_ok
    out["divergencias_pagina"] = divergencias_pagina
    out["pares_nome_outline_index"] = [(l["livro"], n) for l, (n, _) in zip(livros, ig_biblia)]

    # 2. continuidade
    anomalias, por_livro = [], OrderedDict()
    for v in versos:
        por_livro.setdefault(v["livro"], OrderedDict()).setdefault(v["capitulo"], []).append(v["versiculo"])
    for livro, caps in por_livro.items():
        numeros = list(caps)
        if numeros != list(range(1, len(numeros) + 1)):
            anomalias.append((livro, "capitulos", f"{numeros[:5]}…{numeros[-3:]}"))
        for cap, vs in caps.items():
            if vs[0] != 1:
                anomalias.append((livro, cap, f"começa em {vs[0]}"))
            for a, b in zip(vs, vs[1:]):
                if b != a + 1:
                    anomalias.append((livro, cap, f"{a} -> {b}"))
    out["capitulos_por_livro"] = {l: len(c) for l, c in por_livro.items()}
    out["total_capitulos"] = sum(len(c) for c in por_livro.values())
    out["total_versiculos"] = len(versos)
    out["anomalias_continuidade"] = anomalias

    # 3. Gen 1:1–24:44 x fixture de deriva
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    from vulgata_ref import texto_versiculo  # índice atual (indice_chunks.json)
    idx = {f"{v['livro']} {v['capitulo']}:{v['versiculo']}": v for v in versos if v["livro"] == "Genesis"}
    # 3a. texto do PDF (sem correção) == texto do índice atual, versículo a versículo
    iguais_indice, difs_indice = 0, []
    for ref in fixture["versiculos"]:
        v = idx.get(ref)
        numero = ref.split(":")[1]
        if v and f"{numero} {v.get('texto_pdf', v['texto'])}" == texto_versiculo(ref):
            iguais_indice += 1
        else:
            difs_indice.append(ref)
    out["indice_iguais_texto_pdf"] = iguais_indice
    out["indice_diferentes_texto_pdf"] = difs_indice
    iguais_pdf, difs_pdf, difs_corrigido, faltando = 0, [], [], []
    for ref, h in fixture["versiculos"].items():
        v = idx.get(ref)
        if v is None:
            faltando.append(ref)
            continue
        numero = ref.split(":")[1]
        corrigido = f"{numero} {v['texto']}"
        if sha(corrigido) == h:  # fixture v2 = texto corrigido
            iguais_pdf += 1
        else:
            difs_pdf.append(ref)
        if "texto_pdf" in v:
            difs_corrigido.append((ref, v["texto_pdf"], v["texto"]))
    out["fixture_versiculos"] = len(fixture["versiculos"])
    out["fixture_iguais_texto_corrigido"] = iguais_pdf
    out["fixture_diferentes_texto_corrigido"] = difs_pdf
    out["fixture_faltando"] = faltando
    out["correcoes_gen_1_24"] = difs_corrigido  # trema + letra separada
    v2445 = idx.get("Genesis 24:45")
    out["gen_24_45_completo"] = v2445["texto"] if v2445 else None
    out["trema_total_versiculos_corrigidos"] = sum(1 for v in versos if "texto_pdf" in v)
    out["trema_restante"] = sum(1 for v in versos if "¨" in v["texto"])

    SAIDA.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, val in out.items():
        if isinstance(val, (list, dict)) and len(val) > 6:
            print(f"{k}: {len(val)} itens")
        else:
            print(f"{k}: {val}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
