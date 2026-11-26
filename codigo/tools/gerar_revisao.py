#!/usr/bin/env python3
"""Gera REVISAO_<TIPO>.md: todos os pares de um detector determinístico sobre o
índice atual, com versículo(s), evidência(s) literal(is), modalidade e atributos,
para conferência do usuário.

Uso: python tools/gerar_revisao.py GENUIT   (ou outro tipo registrado em DETECTORES)
     python tools/gerar_revisao.py ATRIBUTOS (duracao_vida e morte, atributos de pessoa)
     python tools/gerar_revisao.py CREATED   (created + created_fecit, ordem do texto, verbo latino)
"""

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from vulgata_ref import carregar_indice, formatar_ref, versiculos_da_evidencia  # noqa: E402


def coluna_fato(tipo, ocorrencias):
    """Coluna 'Fato' (decisão do usuário, 2026-11-10): fala_humana não aparece como fato. Mesma regra do
    pipeline (conta_como_fato). ocorrencias: [(referência, modalidade)]."""
    sys.path.insert(0, str(ROOT))
    from extrair_grafo_estruturado_v2 import conta_como_fato
    nao = [ref for ref, m in ocorrencias if conta_como_fato(tipo, [m or "narrada"]) is False]
    if not nao:
        return "sim"
    if len(nao) == len(ocorrencias):
        return "**não**"
    return "sim; **não** em " + ", ".join(nao)


def coluna_fato_atributo(modalidade):
    return "sim" if (modalidade or "narrada") == "narrada" else "**não**"

# tipo -> (módulo, função de extração, descrição do critério)
DETECTORES = {
    "GENUIT": ("genuit_deterministic", "extract_genuit",
               "X GENUIT Y: pai/mãe e filho nomeados explicitamente no mesmo versículo "
               "+ listas coordenadas de nomes próprios na mesma frase; 'facti sunt dies X, postquam genuit Y'; "
               "homônimos como 'Nome@GenC:V' resolvidos pela passagem. sexo_genitor só com predicação direta "
               "no texto. idade_ao_gerar só de 'Vixit X N annis, et genuit Y' no mesmo versículo; em lista "
               "coordenada a idade vai para o evento coordenado (seção no fim), não para as arestas."),
    "FILIUS_DE": ("filius_deterministic", "extract_filius",
                  "A FILIUS_DE X: listas 'Filii X: A, et B…' no mesmo versículo e na mesma frase (decisão do usuário, "
                  "2026-11-10); relação própria (filho -> pai), não fundida com GENUIT. Nomes por dicionário explícito; "
                  "homônimos pela regra de tools/pessoas.py; Saba de 10:7 fora (dois homônimos no mesmo versículo)."),
    "FILIA_DE": ("parentesco_deterministic", "extract_filia",
                 "Parentesco explícito (2026-11-10), relação própria X -> Y, os dois nomes explícitos no mesmo versículo, moldes fechados de aposição sem pronome (tools/parentesco_deterministic.py); homônimos por tools/pessoas.py. X FILIA_DE Y: 'X filia Y' / 'X <verbo>, filia Y'."),
    "FRATER_DE": ("parentesco_deterministic", "extract_frater",
                  "Parentesco explícito (2026-11-10), relação própria X -> Y, os dois nomes explícitos no mesmo versículo, moldes fechados de aposição sem pronome (tools/parentesco_deterministic.py); homônimos por tools/pessoas.py. X FRATER_DE Y: 'X frater|fratris|fratri Y' (sem vírgula) / 'Habebat Y fratrem nomine X'."),
    "SOROR_DE": ("parentesco_deterministic", "extract_soror",
                 "Parentesco explícito (2026-11-10), relação própria X -> Y, os dois nomes explícitos no mesmo versículo, moldes fechados de aposição sem pronome (tools/parentesco_deterministic.py); homônimos por tools/pessoas.py. X SOROR_DE Y: 'Soror [vero] Y, X'."),
    "PATER_DE": ("parentesco_deterministic", "extract_pater",
                 "Parentesco explícito (2026-11-10), relação própria X -> Y, os dois nomes explícitos no mesmo versículo, moldes fechados de aposição sem pronome (tools/parentesco_deterministic.py); homônimos por tools/pessoas.py. X PATER_DE Y: 'X ipse est pater Y' / 'X, pater|patris Y [, et patris Z]'."),
    "RENAMED": ("renamed_deterministic", "extract_renamed",
                "X RENAMED Y (2026-11-10): fala divina performativa 'não te chamarás mais X, mas Y' no mesmo versículo "
                "(17:5 Abram->Abraham; 17:15 Sarai->Sara; 32:28 e 35:10 Jacob->Israel). Modalidade fala_divina."),
    "NOMINAVIT": ("nomen_deterministic", "extract_nominavit",
                  "X NOMINAVIT Y (nomeação de filho, 2026-11-10): agente explícito no mesmo versículo, narrado no "
                  "passado: 'Vocavit[que] X nomen filii sui, <oração>, Y' ou versículo 'Vixit X … genuit …, "
                  "vocavitque nomen ejus Y'. Destino = nó da pessoa nomeada (D2 segue valendo para nós descritivos). "
                  "Sujeito elíptico (4:25, 5:29, 5:2), relativas (4:26, 16:15), major/minor (19:37-38) e futuro "
                  "(16:11, 17:19) fora. Gen 21:3 só no índice novo (o antigo tem o artefato 'V ocavitque')."),
    "UXOR_DE": ("uxor_deterministic", "extract_uxor",
                "X UXOR_DE Y (2026-11-11): casamento explícito, esposa -> marido. 'Y duxit|accepit uxorem|uxores … X' "
                "(marido logo antes do verbo e não pode ser mulher conhecida: 29:28 'Rachel duxit uxorem' fica fora) "
                "e 'Dedit[que] [D] [illi|ei|<dativo> N] uxorem [, nomine] X' (com o pronome, a única outra pessoa "
                "nomeada no versículo: 41:45 Joseph). Relativas, pronome de objeto e aposições 'uxorem Abram' ficam fora."),
    "SEPULTUS_IN": ("sepultus_deterministic", "extract_sepultus",
                    "X SEPULTUS_IN L (2026-11-11): 'Mortu(us|a) est X, et sepult(us|a) est in|ad|juxta L' ou "
                    "'sepelivit S X … in L' (S = sepultor), pessoa e lugar explícitos no mesmo versículo; até 3 palavras "
                    "minúsculas antes do nome do lugar ('in via quæ ducit Ephratam'); lugar composto por tabela "
                    "(spelunca duplex). Pronomes ('sepelierunt eum', 48:7 'sepelivi eam') e 'ibi sepultus est' ficam fora."),
    "MORTUUS_IN": ("eventos_deterministic", "extract_mortuus",
                   "X MORTUUS_IN L: 'Mortuus(que) est X … in L' com sujeito nominativo explícito e local do "
                   "dicionário no mesmo versículo; 'dies X' como sujeito só na fórmula fixa 'facti sunt [omnes] dies X "
                   "<numeral> anni, et mortuus est in L' (decisão do usuário)."),
    "HABITAVIT_IN": ("residencia_deterministic", "extract_habitavit",
                     "X HABITAVIT_IN L (ampliado em 2026-11-10): 'habitavit|moratus est|peregrinatus est in|juxta L'; "
                     "sujeito = pessoa logo após o verbo ou a mais próxima antes dele na mesma frase (até '.'/';'), "
                     "nunca após relativo ('qui habitabat'); pessoas e locais por dicionário. Plural, sujeito "
                     "elíptico, local descritivo e 'inter A et B' ficam fora."),
    "MIGRAVIT_AD": ("residencia_deterministic", "extract_migravit_ad",
                    "X MIGRAVIT_AD L (destino, 2026-11-10): 'descendit|ascendit|perrexit|venit|ingressus est… in|ad L' "
                    "ou 'ingressus est/esset X L' (acusativo); mesma regra de sujeito do HABITAVIT_IN."),
    "MIGRAVIT_DE": ("residencia_deterministic", "extract_migravit_de",
                    "X MIGRAVIT_DE L (origem, 2026-11-10): 'ascendit|descendit|egressus est|egrederetur de L'; "
                    "mesma regra de sujeito do HABITAVIT_IN."),
    "AEDIFICAVIT": ("eventos_deterministic", "extract_aedificavit",
                    "X AEDIFICAVIT O: 'Ædificavit [autem] X <objeto>' com agente humano nomeado logo após o verbo "
                    "e objeto do dicionário (relação própria, não CREATED — D4). Relativas e sujeito elíptico fora."),
}


INDICE_NOVO = ROOT / "ingestao" / "indice_chunks_gen_1_24.json"


CHUNKS_OFICIAIS = ROOT / "ingestao" / "chunks_gen_1_50.json"


def chunks_referencia():
    """Chunks de referência das revisões. Desde 2026-11-10 (decisão do usuário): os chunks OFICIAIS de
    Gênesis 1–50 (ingestao/chunks_gen_1_50.json); o índice de Gen 1–24 é histórico."""
    import json as _json
    if CHUNKS_OFICIAIS.exists():
        return (_json.loads(CHUNKS_OFICIAIS.read_text(encoding="utf-8"))["chunks"],
                "ingestao/chunks_gen_1_50.json (Gênesis 1–50, oficial)")
    if INDICE_NOVO.exists():
        return _json.loads(INDICE_NOVO.read_text(encoding="utf-8")), "ingestao/indice_chunks_gen_1_24.json (Gen 1:1–24:67)"
    return carregar_indice(), "indice_chunks.json (Gen 1:1–24:45)"


def coletar(tipo):
    modulo_nome, funcao, _ = DETECTORES[tipo]
    modulo = importlib.import_module(modulo_nome)
    extrair = getattr(modulo, funcao)
    pares = {}
    for chunk in chunks_referencia()[0]:
        meta, texto = chunk["metadata"], chunk["text"]
        import inspect
        args = (texto, meta) if len(inspect.signature(extrair).parameters) > 1 else (texto,)
        for rel in modulo.derive_relationships(extrair(*args)):
            faixa = versiculos_da_evidencia(
                rel["evidence"], texto, meta["verse_start"], meta["verse_end"])
            ref = formatar_ref(meta["book"], meta["chapter"], *faixa)
            chave = (rel["source"], rel["relationship"], rel["target"])
            item = pares.setdefault(chave, {"ocorrencias": [], "rel": {**rel, "atributos": {}}})
            for k, v in (rel.get("atributos") or {}).items():  # completa atributos vazios
                if v not in (None, "") and item["rel"]["atributos"].get(k) in (None, ""):
                    item["rel"]["atributos"][k] = v
            item["ocorrencias"].append((ref, rel["evidence"], rel.get("modalidade", "")))
    return pares


def modulo_coord():
    return importlib.import_module("genuit_deterministic")


def gerar(tipo):
    pares = coletar(tipo)
    _, _, criterio = DETECTORES[tipo]
    nomes_attr = sorted({k for p in pares.values() for k in (p["rel"].get("atributos") or {})})
    linhas = [
        f"# Revisão {tipo}",
        "",
        f"Gerado por `tools/gerar_revisao.py {tipo}` sobre `{chunks_referencia()[1]}`.",
        f"Critério: {criterio}",
        "",
        f"Total: {len(pares)} pares únicos, "
        f"{sum(len(p['ocorrencias']) for p in pares.values())} evidências.",
        "",
        "| # | Origem | Destino | Versículo(s) | Evidência(s) literal(is) | Modalidade | Fato | "
        + " | ".join(nomes_attr) + (" |" if nomes_attr else ""),
        "|---|---|---|---|---|---|---|" + "---|" * len(nomes_attr),
    ]
    for i, ((origem, _, destino), item) in enumerate(pares.items(), 1):
        refs = ", ".join(r for r, _, _ in item["ocorrencias"])
        evid = " <br> ".join(f"«{e}»" for _, e, _ in item["ocorrencias"])
        mods = ", ".join(sorted({m for _, _, m in item["ocorrencias"] if m}))
        attrs = item["rel"].get("atributos") or {}
        celulas = [str(attrs.get(n, "")) or "—" for n in nomes_attr]
        fato = coluna_fato(tipo, [(r, m) for r, _, m in item["ocorrencias"]])
        linhas.append(
            f"| {i} | {origem} | {destino} | {refs} | {evid} | {mods} | {fato} | "
            + " | ".join(celulas) + (" |" if celulas else "")
        )
    if tipo == "GENUIT":
        linhas += ["", "## Eventos coordenados (idade dita uma vez para a lista; fora das arestas)", "",
                   "| Id | Sujeito | Objetos | idade_ao_gerar | Versículo | Evidência literal |",
                   "|---|---|---|---|---|---|"]
        for chunk in carregar_indice():
            for e in modulo_coord().extract_eventos_coordenados(chunk["text"], chunk["metadata"]):
                linhas.append(f"| {e.id.replace('|', chr(92) + '|')} | {e.sujeito} | {', '.join(e.objetos)} | {e.idade_ao_gerar} "
                              f"({e.idade_ao_gerar_numeral}) | {e.referencia} | «{e.evidence}» |")
    saida = ROOT / f"REVISAO_{tipo}.md"
    saida.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{saida.name}: {len(pares)} pares")


def gerar_peperit():
    """REVISAO_PEPERIT.md: PEPERIT (mãe -> filho) e NOMINAVIT ligado ao parto, Gênesis 1–50 inteiro
    (chunks em memória de ingestao/versiculos_biblia.json, como tools/deterministico_livro.py)."""
    import deterministico_livro as dl
    import peperit_deterministic as pp
    linhas_p, linhas_n = [], []
    for chunk in dl.chunks_do_livro("Genesis"):
        meta, texto = chunk["metadata"], chunk["text"]
        for r in pp.extract_peperit(texto, meta):
            faixa = versiculos_da_evidencia(r["evidence"], texto, meta["verse_start"], meta["verse_end"])
            ref = formatar_ref(meta["book"], meta["chapter"], *faixa)
            a = r["atributos"]
            if r["relationship"] == "PEPERIT":
                linhas_p.append(f"| {len(linhas_p) + 1} | {r['source']} | {r['target']} | {ref} | «{r['evidence']}» | "
                                f"{a['referencia_mae']}: «{a['evidencia_mae']}» | {a['referencia_filho']}: "
                                f"«{a['evidencia_filho'] or '—'}» | {r['modalidade']} | "
                                f"{coluna_fato('PEPERIT', [(ref, r['modalidade'])])} |")
            else:
                sys.path.insert(0, str(ROOT))
                from tools.evidencia_pontas import ponta
                pn = ponta(r["source"], {"origem": r["source"], "evidencias": [r["evidence"]],
                                         "referencias_versiculo": [ref], "atributos": a}, "origem")
                quem = f"{pn['referencia']}: «{pn['evidencia']}»" if pn else "**FALTA**"
                linhas_n.append(f"| {len(linhas_n) + 1} | {r['source']} | {r['target']} | {a['nomeador']} | {quem} | "
                                f"{a['referencia_nomeacao']}: «{a['evidencia_nomeacao']}» | {ref} | {r['modalidade']} | "
                                f"{coluna_fato('NOMINAVIT', [(ref, r['modalidade'])])} |")
    linhas = [
        "# Revisão PEPERIT", "",
        "Gerado por `tools/gerar_revisao.py PEPERIT` sobre Gênesis 1–50 (`ingestao/versiculos_biblia.json`, chunks em "
        "memória de `tools/deterministico_livro.py`).",
        "Critério (decisão do usuário, 2026-11-10): verbo de parto ('peperit', 'edente filium', 'genuit filium' com "
        "concepção no versículo). Mãe explícita na oração do parto, senão a referência feminina mais próxima antes do "
        "verbo, até 2 versículos (encadeando partos seguidos, 29:32-35); referência descritiva sem nome ('uxorem suam', "
        "'filiam') não dispara. Mulheres: lista explícita FEMININAS com evidência literal. Filho: nome após o verbo, "
        "'filiam, nomine X', ou nomeação no mesmo versículo ou no seguinte. NOMINAVIT: nomeador explícito ('Dixitque "
        "Rachel: … appellavit nomen ejus Dan', 'ait Rachel: …') ou sujeito elíptico no mesmo versículo do parto ou no "
        "IMEDIATAMENTE seguinte (= a mãe, sem outra pessoa entre o parto e a nomeação; Deus/Dominus não contam; "
        "decisão 2026-11-10), exceto se a mãe foi apresentada como serva entregue pela senhora ('Zelpham ancillam suam "
        "marito tradidit', 30:9; 30:3-4): 30:11 Gad fica sem nomeador (provável Lia, paralelo 30:13). 16:15 ('qui vocavit': quem nomeia é Abram) não gera NOMINAVIT — Abram NOMINAVIT Ismael "
        "pendente. Relativas de objeto ('quem/quos peperit ei X'), filho sem nome, 35:18 e 4:25 ('uxorem suam') ficam "
        "fora (PENDENCIAS.md). Evidência por ponta (mãe, filho, nomeador) com versículo; colunas Modalidade e Fato.",
        "", f"## PEPERIT ({len(linhas_p)} arestas)", "",
        "| # | Mãe | Filho | Versículo | Evidência literal | Mãe: referência e evidência | Filho: referência e evidência | Modalidade | Fato |",
        "|---|---|---|---|---|---|---|---|---|",
        *linhas_p,
        "", f"## NOMINAVIT ligado ao parto ({len(linhas_n)} arestas)", "",
        "| # | Nomeador | Filho | Quem nomeia | Nomeador: referência e evidência | Nomeação (referência e evidência) | Versículo do parto | Modalidade | Fato |",
        "|---|---|---|---|---|---|---|---|---|",
        *linhas_n,
    ]
    saida = ROOT / "REVISAO_PEPERIT.md"
    saida.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{saida.name}: {len(linhas_p)} PEPERIT, {len(linhas_n)} NOMINAVIT")


def gerar_atributos():
    """REVISAO_ATRIBUTOS_PESSOA.md: duracao_vida e morte (atributos do nó da pessoa)."""
    import vita_deterministic as vi
    linhas_dados = []
    for chunk in carregar_indice():
        meta, texto = chunk["metadata"], chunk["text"]
        for a in vi.derive_atributos(vi.extract_atributos(texto, meta)):
            faixa = versiculos_da_evidencia(
                a["evidence"], texto, meta["verse_start"], meta["verse_end"])
            ref = formatar_ref(meta["book"], meta["chapter"], *faixa)
            linhas_dados.append((a["entidade"], a["atributo"], a["valor"], a.get("numeral_latino", ""),
                                 ref, a["evidence"], a.get("modalidade") or "narrada"))
    linhas = [
        "# Revisão ATRIBUTOS_PESSOA",
        "",
        "Gerado por `tools/gerar_revisao.py ATRIBUTOS` sobre `indice_chunks.json` (Gen 1:1–24:45).",
        "Critério (decisões do usuário, 2026-11-09/10): atributos do nó da pessoa, só determinísticos, mesmo versículo, "
        "sem somas nem inferências. duracao_vida: 'facti sunt [omnes] dies X <numeral> anni/annorum' ou "
        "'factum est omne tempus quod vixit X, anni <numeral>' (substitui a relação VIXIT_ANNOS). morte: 'dies X' "
        "como sujeito só na fórmula fixa 'facti sunt [omnes] dies X <numeral> anni/annorum, et mortuus est', "
        "ou 'factum est omne tempus quod vixit X, anni <numeral>, et mortuus est' (Adam 5:5). "
        "Numerais por tools/numeros_latinos.py (dicionário explícito). Homônimos resolvidos pela passagem.",
        "",
        f"Total: {len(linhas_dados)} atributos "
        f"({sum(1 for l in linhas_dados if l[1] == 'duracao_vida')} duracao_vida, "
        f"{sum(1 for l in linhas_dados if l[1] == 'morte')} morte).",
        "",
        "| # | Pessoa | Atributo | Valor | Numeral latino | Versículo | Evidência literal | Modalidade | Fato |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, (pessoa, attr, valor, numeral, ref, ev, mod) in enumerate(linhas_dados, 1):
        valor = "sim" if valor is True else valor
        linhas.append(f"| {i} | {pessoa} | {attr} | {valor} | {numeral or '—'} | {ref} | «{ev}» | {mod} | "
                      f"{coluna_fato_atributo(mod)} |")
    saida = ROOT / "REVISAO_ATRIBUTOS_PESSOA.md"
    saida.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"{saida.name}: {len(linhas_dados)} atributos")


def gerar_nomen_loci():
    """REVISAO_NOMEN_LOCI.md: nomeação de lugar (atributo nomen_loci do nó do lugar)."""
    import nomen_deterministic as nd
    linhas = [
        "# Revisão NOMEN_LOCI", "",
        "Gerado por `tools/gerar_revisao.py NOMEN_LOCI` sobre `indice_chunks.json` (Gen 1:1–24:45) e, para o que só "
        "existe no índice novo, `ingestao/indice_chunks_gen_1_24.json` (Gen 1:1–24:67).",
        "Critério (decisão do usuário, 2026-11-10): o texto diz que um lugar recebeu um nome ('vocatus/vocatum est … N', "
        "'Appellavit … N', 'cujus nomen est N'). Referente demonstrativo -> atributo nomen_loci do nó do NOME (D2: sem "
        "nó descritivo). Agente vazio: nenhum destes versículos nomeia o agente. 4:17 (cidade Henoch) e equivalências "
        "'X, ipsa/quæ est Y' fora (PENDENCIAS).", "",
        "| # | Lugar (nó) | Nome literal | Referente literal | Verbo | Versículo | Evidência literal | Índice | Modalidade | Fato |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    import json as _json
    vistos, i = set(), 0
    for nome_indice, chunks in (("antigo+novo", carregar_indice()),
                                ("só novo", _json.loads((ROOT / "ingestao" / "indice_chunks_gen_1_24.json")
                                                        .read_text(encoding="utf-8")))):
        for chunk in chunks:
            meta, texto = chunk["metadata"], chunk["text"]
            for a in nd.extract_nomen_loci(texto, meta):
                if a["evidence"] in vistos:
                    continue
                vistos.add(a["evidence"])
                faixa = versiculos_da_evidencia(a["evidence"], texto, meta["verse_start"], meta["verse_end"])
                i += 1
                d = a["detalhes"]
                linhas.append(f"| {i} | {a['entidade']} | {a['valor']} | {d['referente_literal']} | {d['verbo']} | "
                              f"{formatar_ref(meta['book'], meta['chapter'], *faixa)} | «{a['evidence']}» | {nome_indice} | "
                              f"{a.get('modalidade') or 'narrada'} | {coluna_fato_atributo(a.get('modalidade'))} |")
    (ROOT / "REVISAO_NOMEN_LOCI.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"REVISAO_NOMEN_LOCI.md: {i} nomeações")


def gerar_created():
    """REVISAO_CREATED.md (decisão 3 do usuário, 2026-11-14): CREATED vem de DOIS detectores (created e
    created_fecit). Uma linha por ocorrência, na ordem do texto (versículo, ordem do objeto), com o verbo latino."""
    import re as _re
    modulos = (("created", "created_deterministic", "extract_creations"),
               ("created_fecit", "fecit_created_deterministic", "extract_fecit_creations"))
    ocorrencias = []
    for nome_det, modulo_nome, funcao in modulos:
        modulo = importlib.import_module(modulo_nome)
        for chunk in chunks_referencia()[0]:
            meta, texto = chunk["metadata"], chunk["text"]
            for rel in modulo.derive_relationships(getattr(modulo, funcao)(texto)):
                faixa = versiculos_da_evidencia(rel["evidence"], texto, meta["verse_start"], meta["verse_end"])
                attrs = rel.get("atributos") or {}
                ocorrencias.append({"cap": meta["chapter"], "vers": faixa[0], "ordem": attrs.get("ordem_objeto", 1),
                                    "ref": formatar_ref(meta["book"], meta["chapter"], *faixa), "rel": rel,
                                    "verbo": ", ".join(attrs.get("verbos", [])), "detector": nome_det})
    ocorrencias.sort(key=lambda o: (o["cap"], o["vers"], o["ordem"]))
    pares = {}
    for o in ocorrencias:
        pares.setdefault((o["rel"]["source"], o["rel"]["target"]), []).append(o)
    linhas = [
        "# Revisão CREATED",
        "",
        f"Gerado por `tools/gerar_revisao.py CREATED` sobre `{chunks_referencia()[1]}` (detectores "
        "`tools/created_deterministic.py` e `tools/fecit_created_deterministic.py`).",
        "Critério: verbo de criação (creavit, fecit, formavit/formatis, plantaverat, ædificavit, produxit) com agente "
        "Deus explícito (D1: «Dominus Deus» = Deus; D4/D9) e objeto direto explícito, por molde ancorado no texto. "
        "**Decisão 3 (2026-11-14):** objetos diretos coordenados do MESMO verbo entram, inclusive com oração relativa "
        "no meio (revoga «só o primeiro objeto» de T04, T05-B, D8 e D9, só para criação); a evidência de cada objeto "
        "vai do verbo até o fim do objeto. Cada aresta guarda o verbo latino literal (`verbos`) e a posição na lista "
        "(`ordem_objeto`). Ordens («Fiat lux») são COMMANDS_EXISTENCE_OF, não CREATED. Agentes humanos (D4), "
        "relativas («qui creavit», «quæ fecerat»), passivas e pronomes ficam fora.",
        "",
        f"Total: {len(pares)} pares únicos, {len(ocorrencias)} ocorrências.",
        "",
        "## Ocorrências na ordem do texto",
        "",
        "| # | Versículo | Verbo | Objeto (nó) | Ordem | Evidência literal | Detector | Modalidade | Fato |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for i, o in enumerate(ocorrencias, 1):
        rel = o["rel"]
        linhas.append(f"| {i} | {o['ref']} | {o['verbo']} | {rel['target']} | {o['ordem']} | «{rel['evidence']}» | "
                      f"{o['detector']} | narrada | {coluna_fato('CREATED', [(o['ref'], 'narrada')])} |")
    linhas += ["", "## Pares (Deus CREATED X), na ordem da primeira ocorrência", "",
               "| # | Destino | Versículo(s) | Verbo(s) |", "|---|---|---|---|"]
    for i, ((_, destino), ocs) in enumerate(pares.items(), 1):
        verbos = list(dict.fromkeys(o["verbo"] for o in ocs))
        linhas.append(f"| {i} | {destino} | {', '.join(o['ref'] for o in ocs)} | {', '.join(verbos)} |")
    # ordens criadoras (COMMANDS_EXISTENCE_OF; decisão do usuário, 2026-11-14): Fiat/Fiant (modalidade ordem) e as
    # sem Fiat (Germinet, Producant, Producat, Faciamus; fala_divina), com o verbo latino e a ordem do objeto
    cmd = importlib.import_module("commands_existence_deterministic")
    ordens = []
    for chunk in chunks_referencia()[0]:
        meta, texto = chunk["metadata"], chunk["text"]
        for rel in cmd.derive_relationships(cmd.extract_commands_existence(texto)):
            faixa = versiculos_da_evidencia(rel["evidence"], texto, meta["verse_start"], meta["verse_end"])
            attrs = rel.get("atributos") or {}
            ordens.append((meta["chapter"], faixa[0], attrs.get("ordem_objeto", 1),
                           formatar_ref(meta["book"], meta["chapter"], *faixa), rel))
    ordens.sort(key=lambda o: o[:3])
    linhas += ["", "## Ordens criadoras (Deus COMMANDS_EXISTENCE_OF), na ordem do texto", "",
               f"Total: {len(ordens)} ordens. Não são CREATED: a resposta as mostra à parte, também por verbo. Nós "
               "reaproveitados (o mesmo ser da execução narrada): Herba e Lignum (1:11 → 1:12), Volatile (1:20 → 1:21), "
               "Jumenta, ReptileTerrae e BestiaeTerrae (1:24 → 1:25), Homo (1:26 → 1:27). Nós novos, sem fusão "
               "(decisão do usuário pendente): ReptileAnimaeViventis (1:20) e AnimaVivens@Gen1:24 (a «anima vivens» da "
               "terra; AnimaVivens é a das águas, 1:21).", "",
               "| # | Versículo | Verbo | Objeto (nó) | Ordem | Evidência literal | Modalidade |",
               "|---|---|---|---|---|---|---|"]
    for i, (_, _, _, ref, rel) in enumerate(ordens, 1):
        attrs = rel.get("atributos") or {}
        linhas.append(f"| {i} | {ref} | {', '.join(attrs.get('verbos', []))} | {rel['target']} | "
                      f"{attrs.get('ordem_objeto', 1)} | «{rel['evidence']}» | {rel.get('modalidade', 'ordem')} |")
    linhas += ["", "## Fora (pendências e recusas)", "",
               "- Gen 1:16 «luminare majus … luminare minus»: aposto de «duo luminaria», não objetos novos (sem "
               "LuminareMajus/LuminareMinus); «et stellas» ENTRA como Stellae (decisão do usuário, 2026-11-14).",
               "- Volatile (1:21 «omne volatile») × VolatiliaCaeli (2:19 «universis volatilibus cæli») e "
               "ReptileAnimaeViventis (1:20) × AnimaVivens (1:21): nós separados, SEM fusão (decisão do usuário, "
               "2026-11-14; encerrado).",
               "- Gen 1:27 «masculum et feminam creavit eos» e 5:2 (descrevem Homo); «creavit illum» (pronome); "
               "«Faciamus hominem» (intenção); 14:19/14:22 «qui creavit cælum et terram» (relativa em fala).",
               "- «Producat terra …» (1:24) e «Producant aquæ …» (1:20) são ordens (COMMANDS_EXISTENCE_OF, acima), não "
               "produção narrada; «quam produxerant aquæ» (1:21) é Aquæ PRODUCES AnimaVivens (T10-A), mantido.",
               "- 2:18 «faciamus ei adjutorium»: fora (R2b continua bloqueando Adjutorium)."]
    texto_saida = "\n".join(linhas) + "\n"
    (ROOT / "REVISAO_CREATED.md").write_text(texto_saida, encoding="utf-8")
    print(f"REVISAO_CREATED.md: {len(pares)} pares, {len(ocorrencias)} ocorrências")
    return texto_saida


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "CREATED":
        gerar_created()
    elif len(sys.argv) == 2 and sys.argv[1] == "NOMEN_LOCI":
        gerar_nomen_loci()
    elif len(sys.argv) == 2 and sys.argv[1] == "PEPERIT":
        gerar_peperit()
    elif len(sys.argv) == 2 and sys.argv[1] == "ATRIBUTOS":
        gerar_atributos()
    elif len(sys.argv) != 2 or sys.argv[1] not in DETECTORES:
        raise SystemExit(__doc__)
    else:
        gerar(sys.argv[1])
