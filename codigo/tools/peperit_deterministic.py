#!/usr/bin/env python3
"""PEPERIT — mãe -> filho, com nomeação pela mãe (decisão do usuário, 2026-11-10).

Verbo de parto no versículo ("peperit", "edente filium", "genuit filium" junto de concepit/conceptum).
MÃE:
  1. explícita na oração do parto: "Lia concipiens, peperit…", "Peperit quoque Zelpha…",
     "peperit ei Agar…", "Concubina …, nomine Roma, peperit…";
  2. senão, a referência feminina mais próxima ANTES do verbo, recuando até 2 versículos
     (mesmo capítulo; lidos do texto da edição se estiverem fora do chunk). Se essa referência
     for descritiva sem nome ("uxorem suam", "major", "filiam"), NÃO dispara.
  Mulheres: lista EXPLÍCITA com evidência literal (FEMININAS), como o sexo_genitor.
FILHO: nome explícito após o verbo ("peperit Cain", listas, "fratrem ejus Abel", "filiam, nomine
  Dinam"); senão a nomeação no mesmo versículo ou no seguinte ("vocavit(que) nomen ejus X",
  "vocavit/appellavit eum X", "Vocavitque X nomen filii sui, …, Y").
NOMINAVIT (nomeador -> filho): nomeador explícito ("Dixitque Rachel: … appellavit nomen ejus
  Dan"; "ait Rachel: … vocavitque eum Nephthali") ou sujeito elíptico no mesmo versículo do parto
  ou no IMEDIATAMENTE seguinte = a mãe, se não houver outra pessoa (fora Deus/Dominus) entre o
  parto e a nomeação (decisão do usuário, 2026-11-10: 30:18, 30:20, 30:24) e se a mãe NÃO foi
  apresentada como serva entregue pela senhora ("ancillam suam … tradidit", 30:3-4, 30:9: a nomeação
  é da senhora — 30:11 Gad fica sem nomeador, provável Lia). Relativo
  ("qui vocavit", 16:15: quem nomeia é Abram) não gera NOMINAVIT (pendência).
Fora (PENDENCIAS.md): relativas ("quem/quos peperit ei X"), filho sem nome, 35:18 (Benoni/Benjamin,
  sem "peperit"). Modalidade: fala_humana quando a frase tem marca de 1a/2a pessoa.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

try:
    from tools.lexico import no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.pessoas import nome_exibicao, resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import no as lexico_no
    from modalidade_texto import modalidade
    from nomes_latinos import FIM_NOME, NOME
    from pessoas import nome_exibicao, resolver
    from vulgata_ref import spans_versiculos

ROOT = Path(__file__).resolve().parent.parent
VERSICULOS = ROOT / "ingestao" / "versiculos_biblia.json"

# Mulher (id do nó) -> (referência, evidência literal de que é mulher). Lista explícita (2026-11-10).
FEMININAS = {
    "Heva": ("Genesis 4:1", "uxorem suam Hevam"),
    "Agar": ("Genesis 16:3", "Agar ægyptiam ancillam suam"),
    "Sara": ("Genesis 17:19", "Sara uxor tua"),
    "Roma": ("Genesis 22:24", "Concubina vero illius, nomine Roma"),
    "Cetura": ("Genesis 25:1", "aliam duxit uxorem nomine Ceturam"),
    "Rachel": ("Genesis 29:6", "Rachel filia ejus"),
    "Lia": ("Genesis 30:19", "Lia concipiens"),
    "Bala": ("Genesis 30:3", "famulam Balam"),
    "Zelpha": ("Genesis 30:9", "Zelpham ancillam suam"),
    "Ada@Gen36:2": ("Genesis 36:2", "Ada filiam Elon"),
    "Thamna@Gen36:12": ("Genesis 36:12", "Thamna concubina Eliphaz"),
    "Aseneth": ("Genesis 41:45", "Aseneth filiam Putiphare"),
    "Melcha": ("Genesis 11:29", "Melcha filia Aran"),
}
DESCRITORES = re.compile(r"\b(?:uxor\w*|mulier\w*|filia|filiam|filiæ|major|minor|ancilla\w*|famula\w*|"
                         r"concubina\w*)\b")  # sem pronomes ("nocte illa", 30:16)
N = rf"(?:{NOME}){FIM_NOME}"
PARTO = re.compile(r"\b(?:[Pp]eperit(?:que)?|edente\s+filium|genuit\s+(?:alium\s+)?filium)\b")
CONCEPCAO = re.compile(r"\b(?:[Cc]oncep\w+|concipiens)\b")
MAE_EXPLICITA = [
    re.compile(rf"(?P<m>{N})\s+(?:concipiens|concepit)\b"),
    re.compile(rf"[Pp]eperit(?:que)?\s+(?:quoque\s+|autem\s+|vero\s+)?(?:ei\s+|ipsi\s+)?(?P<m>{N})"),
    re.compile(rf"\bnomine\s+(?P<m>{N}),?\s+peperit"),
]
FILHOS_APOS = re.compile(rf"[Pp]eperit(?:que)?\s+(?:quoque\s+|autem\s+|vero\s+)?(?:ei\s+|ipsi\s+)?(?:(?P<m>{N})\s+)?"
                         rf"(?:(?:fratrem|sororem)\s+ejus\s+)?(?=[A-ZÆŒ])")
FILHA_NOMINE = re.compile(rf"peperit\s+(?:filiam|filium),\s+nomine\s+(?P<c>{N})")
NOMEACAO = re.compile(rf"(?P<v>[Vv]ocavit(?:que)?|[Aa]ppellavit(?:que)?)\s+(?:nomen\s+ejus|eum)\s+(?P<c>{N})")
NOMEACAO_FILII_SUI = re.compile(rf"[Vv]ocavit(?:que)?\s+(?P<x>{N})\s+nomen\s+filii\s+sui,\s+[^.;:]*?,\s+(?P<c>{N})")
# Nomeador explícito: "Dixitque Rachel: …" (30:6) ou "ait Rachel: …" (30:8; decisão do usuário, 2026-11-10).
NOMEADOR_EXPLICITO = re.compile(rf"\b(?:[Dd]ixit(?:que)?|[Aa]it)\s+(?P<x>{N})\s*:")
# Nomes divinos não contam como "outra pessoa" entre o parto e a nomeação (falam dentro da fala da mãe).
DIVINOS = {"Deus", "Dominus"}
RELATIVA_OBJETO = re.compile(r"(?<![Pp]ost\s)\b(?:quem|quos|quam|quas)\s+$")  # "Post quem peperit" (30:21) não
SEPARADOR = re.compile(r"\s*,\s*(?:et\s+)?|\s+et\s+")


@lru_cache(maxsize=1)
def _edicao():
    dados = json.loads(VERSICULOS.read_text(encoding="utf-8"))["versiculos"]
    return {(v["livro"], v["capitulo"], v["versiculo"]): v["texto"] for v in dados}


def _no(bruto, ref):
    nome = lexico_no(bruto)
    return resolver(nome, ref) if nome else None


def _feminina(bruto, ref):
    no = _no(bruto, ref)
    return no if no in FEMININAS else None


def _mae_no_trecho(texto, ref):
    """Referência feminina mais próxima do FIM do trecho: (id, evidência) ou ('', descritor) ou None."""
    candidatos = []
    for m in re.finditer(N, texto):
        f = _feminina(m.group(0), ref)
        if f:
            candidatos.append((m.start(), f, m.group(0)))
    for d in DESCRITORES.finditer(texto):
        depois = texto[d.end():d.end() + 40]
        antes = texto[max(0, d.start() - 30):d.start()]
        nomeado = re.match(rf"\s+(?:\w+\s+)?(?:vero\s+)?(?:illius,\s+)?nomine\s+({N})", depois) or \
            re.search(rf"({N})\s+(?:\w+\s+)?$", antes)
        if nomeado and _feminina(nomeado.group(1), ref):
            candidatos.append((d.start(), _feminina(nomeado.group(1), ref), nomeado.group(0).strip()))
        else:
            candidatos.append((d.start(), "", d.group(0)))
    if not candidatos:
        return None
    _, ident, ev = max(candidatos, key=lambda c: c[0])
    return ident, ev


def _ref(metadata, verso):
    m = re.match(r"\s*(\d{1,3})\b", verso)
    if not metadata or not m:
        return None, None
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}", int(m.group(1))


def _versiculo_edicao(metadata, numero):
    return _edicao().get((metadata.get("book"), metadata.get("chapter"), numero))


def _outra_pessoa(trecho, mae, filho, ref):
    """Há pessoa (léxico, tipo predominante persona) diferente da mãe, do filho e dos nomes divinos no trecho?"""
    for m in re.finditer(N, trecho):
        no = lexico_no(m.group(0), "persona", predominante="estrito")
        no = resolver(no, ref) if no else None
        if no and no not in (mae, filho) and no not in DIVINOS:
            return True
    return False


SERVA = re.compile(r"\b(?:ancill|famul)\w*")
ENTREGA = re.compile(r"\b(?:tradidit|[Dd]edit(?:que)?)\b")


def _serva_entregue(metadata, numero, mae, ref):
    """A mãe foi apresentada como serva entregue pela senhora? No versículo do parto ou nos 3 anteriores (mesmo
    capítulo): (a) a forma da mãe colada (até 2 palavras) a 'ancilla/famula' ("Zelpham ancillam suam", "famulam
    Balam") e (b) 'tradidit/dedit' num versículo em que a mãe aparece ("… marito tradidit", "Deditque illi Balam")."""
    if not numero:
        return False
    aposto, entrega = False, False
    for n in range(max(1, numero - 3), numero + 1):
        verso = _versiculo_edicao(metadata, n) or ""
        formas = [m for m in re.finditer(N, verso) if _feminina(m.group(0), ref) == mae]
        if not formas:
            continue
        for m in formas:
            perto = verso[max(0, m.start() - 30):m.end() + 30]
            if re.search(rf"(?:{SERVA.pattern})(?:\s+\w+)?\s+{re.escape(m.group(0))}\b", perto) or \
                    re.search(rf"\b{re.escape(m.group(0))}(?:\s+\w+)?\s+(?:{SERVA.pattern})", perto):
                aposto = True
        if ENTREGA.search(verso):
            entrega = True
    return aposto and entrega


def _mae_anterior(metadata, numero, ref, nivel=0):
    """Referência feminina nos até 2 versículos anteriores: (id, evidência, referência) ou None.
    Encadeamento (29:32-35): um versículo anterior com parto e sem referência feminina própria
    herda a mãe do parto dele (até 4 partos seguidos)."""
    for k in (1, 2):
        if numero - k < 1:
            break
        anterior = _versiculo_edicao(metadata, numero - k)
        if not anterior:
            continue
        ref_k = f"{metadata['book']} {metadata['chapter']}:{numero - k}"
        achado = _mae_no_trecho(anterior, ref)
        if achado is not None:
            return (*achado, ref_k)
        if PARTO.search(anterior) and nivel < 4:
            return _mae_anterior(metadata, numero - k, ref, nivel + 1)
    return None


def extract_peperit(text: str, metadata: dict | None = None) -> list[dict]:
    """PEPERIT (mãe -> filho) e NOMINAVIT pela mãe/nomeador explícito (dicts com 'relationship')."""
    rels, vistos = [], set()
    if not metadata:
        return rels
    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref, numero = _ref(metadata, verso)
        for p in PARTO.finditer(verso):
            if p.group(0).startswith("genuit") and not CONCEPCAO.search(verso):
                continue  # "genuit filium" só é parto com concepção no versículo
            if RELATIVA_OBJETO.search(verso[:p.start()]):
                continue  # "quem/quos peperit ei X": relativa (PENDENCIAS.md)
            # --- mãe
            mae, ev_mae, ref_mae = None, "", ref
            frase_ini = max([0] + [m.end() for m in re.finditer(r"[.;:]", verso[:p.start()])])
            for regex in MAE_EXPLICITA:
                for m in regex.finditer(verso):
                    if frase_ini <= m.start() <= p.end() + 40 and _feminina(m.group("m"), ref):
                        mae, ev_mae = _feminina(m.group("m"), ref), m.group(0)
            if not mae:
                achado = _mae_no_trecho(verso[:p.start()], ref)
                if achado is None and numero:
                    achado = _mae_anterior(metadata, numero, ref)
                elif achado is not None:
                    achado = (*achado, ref)
                if not achado or not achado[0]:
                    continue  # sem referência feminina, ou referência descritiva sem nome
                mae, ev_mae, ref_mae = achado
            # --- filho(s)
            filhos, ev_filho, ref_filho, nomeador, ev_nomeador = [], "", ref, None, ""
            fa = FILHOS_APOS.match(verso, p.start())
            if fa:
                pos = fa.end()
                while True:
                    m = re.match(N, verso[pos:])
                    if not m:
                        break
                    if re.match(r"\s+fili(?:um|am|os)\b", verso[pos + m.end():]):
                        break  # "Peperitque Agar Abræ filium": dativo, não filho
                    c = _no(m.group(0), ref)
                    if c and c != mae:
                        filhos.append(c)
                    pos += m.end()
                    fim_nome = pos
                    s = SEPARADOR.match(verso, pos)
                    if not s:
                        break
                    pos = s.end()
                if filhos:
                    ev_filho = verso[p.start():fim_nome].strip()
            fn = FILHA_NOMINE.match(verso, p.start())
            if not filhos and fn:
                filhos, ev_filho = [_no(fn.group("c"), ref)], fn.group(0)
            if not filhos:
                for k, alvo in ((0, verso[p.end():]), (1, _versiculo_edicao(metadata, (numero or 0) + 1) or "")):
                    if k == 1 and (PARTO.search(alvo) or not alvo):
                        break
                    nm = NOMEACAO_FILII_SUI.search(alvo) or NOMEACAO.search(alvo)
                    if nm:
                        r_alvo = ref if k == 0 else f"{metadata['book']} {metadata['chapter']}:{numero + 1}"
                        filhos, ev_filho, ref_filho = [_no(nm.group("c"), r_alvo)], nm.group(0), r_alvo
                        explicito = nm.groupdict().get("x") or (NOMEADOR_EXPLICITO.search(alvo[:nm.start()]) or
                                                               NOMEADOR_EXPLICITO.search(alvo))
                        x = explicito if isinstance(explicito, str) else (explicito.group("x") if explicito else None)
                        ev_nomeador = (explicito.group(0).rstrip(":").strip()
                                       if explicito is not None and not isinstance(explicito, str) else "")
                        if nm.re is NOMEACAO_FILII_SUI:
                            nomeador = None  # já é NOMINAVIT do tools/nomen_deterministic.py (21:3)
                        elif x:
                            nomeador = _no(x, r_alvo)
                        elif re.search(r"\bqu(?:i|æ)\s*$", alvo[:nm.start()]):
                            nomeador = None  # "qui vocavit nomen ejus" (16:15): relativo, não a mãe
                        elif _outra_pessoa((verso[p.end():] + " " if k == 1 else "") + alvo[:nm.start()],
                                           mae, filhos[0], ref):
                            nomeador = None  # outra pessoa entre o parto e a nomeação: sujeito incerto
                        elif _serva_entregue(metadata, numero, mae, ref):
                            # Exceção (decisão do usuário, 2026-11-10): mãe apresentada como serva entregue pela
                            # senhora ("Zelpham ancillam suam marito tradidit", 30:9; "famulam Balam … Deditque
                            # illi Balam", 30:3-4): a nomeação é da senhora, não da serva — sem nomeador (30:11 Gad;
                            # provável Lia, paralelo 30:13, em PENDENCIAS.md).
                            nomeador = None
                        else:
                            # Sujeito elíptico no mesmo versículo ("concepit et peperit filium, vocavitque nomen
                            # ejus X") ou no versículo IMEDIATAMENTE seguinte (30:11, 30:18, 30:20, 30:24; decisão
                            # do usuário, 2026-11-10) = a mãe do parto.
                            nomeador = mae
                        break
            filhos = [f for f in filhos if f]
            if not filhos:
                continue
            ini_ev = frase_ini
            num = re.match(r"\s*\d{1,3}\s+", verso)
            if num and ini_ev < num.end():
                ini_ev = num.end()
            fim_ev = p.end()
            if ev_filho and ev_filho in verso and verso.find(ev_filho) >= ini_ev:
                fim_ev = max(fim_ev, verso.find(ev_filho) + len(ev_filho))
            evidencia = text[ini + ini_ev:ini + fim_ev].strip()
            fala = re.search(r"[:.;]", verso[p.end():])
            mod = modalidade(verso[:p.end() + fala.start()] if fala else verso, p.start(), p.end())
            for filho in filhos:
                chave = ("PEPERIT", mae, filho, evidencia)
                if chave in vistos:
                    continue
                vistos.add(chave)
                attrs = {"evidencia_mae": ev_mae, "referencia_mae": ref_mae,
                         "evidencia_filho": ev_filho, "referencia_filho": ref_filho}
                if mae != nome_exibicao(mae):
                    attrs["origem_exibicao"] = nome_exibicao(mae)
                rels.append({"source": mae, "relationship": "PEPERIT", "target": filho, "evidence": evidencia,
                             "modalidade": mod, "atributos": attrs})
                if nomeador and len(filhos) == 1:
                    chave_n = ("NOMINAVIT", nomeador, filho, evidencia)
                    if chave_n not in vistos:
                        vistos.add(chave_n)
                        rels.append({"source": nomeador, "relationship": "NOMINAVIT", "target": filho,
                                     "evidence": evidencia, "modalidade": mod,
                                     "atributos": {"evidencia_nomeacao": ev_filho, "referencia_nomeacao": ref_filho,
                                                   "nomeador": "mae" if nomeador == mae else "explicito",
                                                   # evidência por ponta (2026-11-10): a mãe-nomeadora
                                                   **({"evidencia_mae": ev_mae, "referencia_mae": ref_mae}
                                                      if nomeador == mae else {}),
                                                   **({"evidencia_nomeador": ev_nomeador, "referencia_nomeador": ref_filho}
                                                      if nomeador != mae and ev_nomeador else {})}})
    return rels


def extract_peperit_so(text, metadata=None):
    return [r for r in extract_peperit(text, metadata) if r["relationship"] == "PEPERIT"]


def extract_nominavit_parto(text, metadata=None):
    return [r for r in extract_peperit(text, metadata) if r["relationship"] == "NOMINAVIT"]


def derive_relationships(relacoes):
    return list(relacoes)
