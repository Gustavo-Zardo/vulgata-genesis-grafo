#!/usr/bin/env python3
"""UXOR_DE — casamento explícito: X UXOR_DE Y (X é esposa de Y). Pedido do usuário, 2026-11-11.

Moldes fechados, nomes explícitos no mesmo versículo:
  A  "Y [vero|autem|…] duxit|accepit uxorem|uxores [de filiabus Z:] [nomine] X[ filiam …][, et X2 …]"
     marido = nome logo antes do verbo (até 2 palavras minúsculas entre eles), que não pode ser mulher conhecida
     (29:28 «Rachel duxit uxorem»: Rachel é o objeto, o sujeito Jacob está oculto -> nada);
     esposas = o 1º nome da lista e cada nome depois de ", et " (genitivos de aposição "filiam N" não contam).
     (25:1 Cetura; 26:34 Judith, Basemath; 36:2 Ada, Oolibama — todas de Esau/Abraham)
  B  "Dedit[que] [D] [illi|ei|<dativo> N] uxorem [, nomine] X"
     marido = nome no dativo (38:6 «uxorem primogenito suo Her, nomine Thamar»), ou, com o pronome illi/ei, a ÚNICA
     outra pessoa nomeada no versículo (41:45 «Deditque illi uxorem Aseneth … Egressus est itaque Joseph»); doador em
     atributo.
Fora (PENDENCIAS.md): relativas («Qui accepit duas uxores», 4:19; «qui … duxit uxorem Rebeccam», 25:20), pronome de
objeto («accepit eam uxorem», 24:67; «dedit eam viro suo uxorem», 16:3), «Deditque illi Balam in conjugium» (30:4, sem
o marido nomeado no versículo), aposições «uxorem Abram» (11:31).
"""

import re

try:
    from tools.lexico import eh_divino, no as lexico_no
    from tools.modalidade_texto import modalidade
    from tools.nomes_latinos import FIM_NOME, NOME
    from tools.peperit_deterministic import FEMININAS
    from tools.pessoas import nome_exibicao, resolver
    from tools.vulgata_ref import spans_versiculos
except ImportError:
    from lexico import eh_divino, no as lexico_no
    from modalidade_texto import modalidade
    from nomes_latinos import FIM_NOME, NOME
    from peperit_deterministic import FEMININAS
    from pessoas import nome_exibicao, resolver
    from vulgata_ref import spans_versiculos

N = rf"(?:{NOME}){FIM_NOME}"
TOMAR = re.compile(rf"(?P<y>{N})(?:\s+[a-zæœ]+){{0,2}}\s+(?P<v>duxit|accepit)\s+(?P<u>uxor(?:em|es))\b")
DAR = re.compile(rf"\b(?P<v>[Dd]edit(?:que)?)(?:\s+(?:autem|vero|ergo))?(?:\s+(?P<d>{N}))?\s+(?:(?P<pron>illi|ei)\s+)?"
                 rf"uxorem\b")
DATIVO = re.compile(rf"^\s+(?:[a-zæœ]+\s+){{0,2}}(?P<m>{N}),?\s+nomine\s+(?P<x>{N})")
DIRETO = re.compile(rf"^\s+(?:nomine\s+)?(?P<x>{N})")
NAO_ESPOSA = re.compile(r"(?:filiam|filiæ|filii|filius|sororem|patris|fratris)\s+$")


def _ref(verso, metadata):
    m = re.match(r"\s*(\d{1,3})\b", verso)
    return f"{metadata.get('book')} {metadata.get('chapter')}:{int(m.group(1))}" if metadata and m else None


def _pessoa(bruto, ref):
    if eh_divino(bruto):
        return None
    nome = lexico_no(bruto, "persona")
    return resolver(nome, ref) if nome else None


def _fim_frase(verso, ini):
    m = re.search(r"[.;]", verso[ini:])
    return ini + m.start() if m else len(verso)


def _lista_de_esposas(verso, ini):
    """[(nome bruto, fim)] das esposas na lista que começa em ini (até '.'/';')."""
    fim = _fim_frase(verso, ini)
    trecho = verso[ini:fim]
    cab = re.match(rf"\s*(?:de\s+filiabus\s+{N}\s*:|[,:])?\s*(?:nomine\s+)?", trecho)
    pos = cab.end() if cab else 0
    out = []
    m = re.match(N, trecho[pos:])
    if m:
        out.append((m.group(0), ini + pos + m.end()))
    for e in re.finditer(rf",\s+et\s+(?P<x>{N})", trecho):
        if not NAO_ESPOSA.search(trecho[:e.start("x")]):
            out.append((e.group("x"), ini + e.end()))
    return out


def extract_uxor(text, metadata=None):
    rels, vistos = [], set()

    def emitir(esposa, marido, ini_ev, fim_ev, verso, base, attrs, ref):
        if not esposa or not marido or esposa == marido:
            return
        evidencia = verso[ini_ev:fim_ev].strip(" ,:")
        chave = (esposa, marido, evidencia)
        if chave in vistos:
            return
        vistos.add(chave)
        if esposa != nome_exibicao(esposa):
            attrs["origem_exibicao"] = nome_exibicao(esposa)
        if marido != nome_exibicao(marido):
            attrs["destino_exibicao"] = nome_exibicao(marido)
        rels.append({"source": esposa, "relationship": "UXOR_DE", "target": marido, "evidence": evidencia,
                     "modalidade": modalidade(verso, ini_ev, fim_ev), "atributos": attrs})

    for ini, fim in spans_versiculos(text):
        verso = text[ini:fim]
        ref = _ref(verso, metadata)
        for m in TOMAR.finditer(verso):
            if re.search(r"\b(?:qui|quæ|quem|quam)\s*$", verso[:m.start()]):
                continue
            marido = _pessoa(m.group("y"), ref)
            if not marido or marido in FEMININAS or marido.split("@")[0] in FEMININAS:
                continue   # 29:28 «Rachel duxit uxorem»: Rachel é objeto (sujeito oculto)
            for bruto, fim_x in _lista_de_esposas(verso, m.end()):
                emitir(_pessoa(bruto, ref), marido, m.start(), fim_x, verso, ini,
                       {"verbo": m.group("v"), "forma": m.group("u")}, ref)
        for m in DAR.finditer(verso):
            resto = verso[m.end():]
            doador = _pessoa(m.group("d"), ref) if m.group("d") else None
            dat = DATIVO.match(resto)
            if dat and not m.group("pron"):
                esposa, marido = _pessoa(dat.group("x"), ref), _pessoa(dat.group("m"), ref)
                emitir(esposa, marido, m.start(), m.end() + dat.end(), verso, ini,
                       {"verbo": m.group("v"), **({"doador": doador} if doador else {})}, ref)
                continue
            dire = DIRETO.match(resto)
            if not dire or not m.group("pron"):
                continue
            esposa = _pessoa(dire.group("x"), ref)
            # pronome illi/ei: a ÚNICA outra pessoa nomeada no versículo (fora a esposa e as aposições dela)
            # não contam: a aposição da esposa (resto da frase dela: «filiam Putiphare sacerdotis Heliopoleos») e
            # nomes DADOS por «vocavit eum/eam … N» («Salvatorem mundi», 41:45)
            ini_x = m.end() + dire.start("x")
            fim_frase_esposa = _fim_frase(verso, ini_x)
            dados = [(a.end(), _fim_frase(verso, a.end())) for a in re.finditer(r"\bvocavit(?:que)?\s+(?:eum|eam)\b", verso)]
            excluir = {esposa, doador}
            outros = []
            for n in re.finditer(N, verso):
                if NAO_ESPOSA.search(verso[:n.start()]) or ini_x <= n.start() < fim_frase_esposa:
                    continue
                if any(a <= n.start() < b for a, b in dados):
                    continue
                # candidato a marido: "persona" como tipo PREDOMINANTE (ad terram Ægypti não conta)
                p = lexico_no(n.group(0), "persona", predominante="estrito")
                p = resolver(p, ref) if p and not eh_divino(n.group(0)) else None
                if p and p not in excluir and p not in outros:
                    outros.append(p)
            if len(outros) == 1:
                emitir(esposa, outros[0], m.start(), m.end() + dire.end(), verso, ini,
                       {"verbo": m.group("v"), "marido_por_pronome": m.group("pron"),
                        **({"doador": doador} if doador else {})}, ref)
    return rels


def derive_relationships(relacoes):
    return list(relacoes)
