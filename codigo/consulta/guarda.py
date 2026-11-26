"""Guarda pós-resposta (decisão do usuário, 2026-11-11). Rejeita a resposta do modelo que:
  1. trate FALA DE PERSONAGEM como narração (frase que cita versículo sustentado só por fala, sem marca de fala ou
     dizendo "narra");
  2. afirme relação ausente do grafo (nomeação, parentesco ou lugar de morte entre nomes reconhecidos na frase, sem o
     fato correspondente no contexto; frases negativas não contam);
  3. cite versículo fora do contexto — ou citação «…» que não consta no texto latino;
  4. omita a DISTINÇÃO de nomes parecidos quando o contexto tem essa conclusão (2026-11-14: o modelo respondeu sobre
     Aseneth/Putiphare sem dizer que Putiphar, 39:1, é outra pessoa) — exige os DOIS nomes na resposta e a marca de
     diferença (diferentes, distintos, outra pessoa, não é o mesmo…) numa frase com ao menos um deles.
  5. cite versículo sem trecho latino quando o grafo não tem evidência desse versículo (com evidência, o código
     insere o trecho: conclusoes.com_trechos, 2026-11-16).
O responder tenta UMA vez de novo com os motivos; se falhar, responde só com as conclusões pré-calculadas.
A análise ignora o que está dentro das citações «…» (o latim citado não é afirmação do modelo).
"""

import re

from consulta.equivalencias import vinculo_parental
from consulta.nomes import reconhecer
from consulta.verificador import REF, verificar

MARCAS_DE_FALA = re.compile(r"\bfala\b|\bdiz\b|\bdisse\b|\bdeclara|\bafirma|\brelata|\bconta\b|\bpalavras\b|"
                            r"\bsegundo\b|\bpersonagem|\bdiscurso|\blembra|\brecorda|\bmenciona", re.I)
NARRA = re.compile(r"\bnarra", re.I)
# narração NEGADA não conta ("(não é narração)", "não como fato narrado", "não na narração")
NARRA_NEGADA = re.compile(r"\bnão\s+(?:é\s+|foi\s+|está\s+|como\s+(?:um\s+)?(?:fato\s+)?|na\s+|em\s+)?"
                          r"(?:fato\s+)?narra\w*", re.I)
# "deu à luz" é parto, não a entidade Lux
DAR_A_LUZ = re.compile(r"\b(?:deu|dá|dar|dera|dando)\s+(?:à|a)\s+luz\b", re.I)
NEGACAO = re.compile(r"\bnão\b|\bnenhum|\boculto|\bnão registra|\bsem registro|\bnão diz|\bnão informa|\bnem o texto nem o grafo", re.I)
VERBO_NOME = re.compile(r"\bdeu (?:o )?nome|\bnomeou|\bchamou\b|\bpôs o nome|\bvocavit|\bappellavit|\bnomead[oa] por",
                        re.I)
VERBO_PARENTESCO = re.compile(r"\bgerou\b|\bpariu\b|\bmãe de\b|\bpai de\b|\bfilh[oa]s? de\b|"
                              r"\bgenuit\b|\bperperit\b|\bpeperit\b", re.I)
MORTE_LOCAL = re.compile(r"\bmorreu (?:em|na|no|nas|nos)\b", re.I)
RELACOES_NOME = {"NOMINAVIT", "NAMED", "HAS_NAME", "RENAMED"}
# abrir a resposta com o que falta, havendo informação relacionada (revisão do teste no Open WebUI, 2026-11-11)
ABRE_NEGANDO = re.compile(r"^\W*(?:o texto (?:não|nada)|não há (?:registro|informação|menção)|nada (?:se )?diz|"
                          r"a narração não)", re.I)


def _frases(texto):
    """Frases e orações separadas por ';' (fora das citações)."""
    return [f for f in re.split(r"(?<=[.!?;])\s+|\n+", texto) if f.strip()]


def _sem_citacoes(frase):
    return re.sub(r"«[^»]*»", " ", frase)


def _refs(frase):
    out = []
    for m in REF.finditer(frase):
        cap, a, b = int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(2))
        out += [f"Genesis {cap}:{n}" for n in range(a, b + 1)]
    return out


def _todos_ligados(grupos, ligados):
    """Ids das menções que não participam de nenhuma ligação (par) com OUTRA menção. Cada menção é um grupo de ids:
    «Abraão» = {Abram, Abraham} conta como ligada se QUALQUER um deles estiver ligado (falso positivo do uso real,
    2026-11-19: «Abraão é pai de Isaac» acusava Abram, porque o grafo liga só Abraham a Isaac)."""
    grupos = [set(g) for g in grupos if g]
    soltos = []
    for k, g in enumerate(grupos):
        outros = set().union(*(h for j, h in enumerate(grupos) if j != k)) - g
        if not any(par & g and (par - g) & outros for par in ligados):
            soltos += sorted(g)
    return soltos


DIFERENCA = re.compile(r"\bdiferentes?\b|\bdistint[oa]s?\b|\boutr[oa] (?:pessoa|personagem|homem)\b|"
                       r"\bnão (?:é|são|seja|se trata d[aoe]) (?:[oa]s? )?mesm[oa]s?\b|\bnão confund", re.I)


def _formas_do_id(ident, apelidos):
    """Nome do id (sem '@…') e as formas em português da tabela de apelidos que apontam para ele."""
    base = ident.split("@")[0]
    formas = {base}
    for ap in (apelidos or {}).values():
        if ident in ap.get("ids", []) or base in ap.get("ids", []) or base in ap.get("formas_lexico", []):
            formas.add(ap.get("forma") or "")
    return [f for f in formas if f]


def _cita_nome(frase, formas):
    return any(re.search(rf"(?<!\w){re.escape(f)}(?!\w)", frase) for f in formas)


def falta_distincao(resposta, contexto, apelidos=None):
    """[motivo] para cada conclusão de nomes parecidos que a resposta não diz (fora das citações): os dois nomes na
    resposta e a marca de diferença numa frase com um deles («Quem comprou José foi Putiphar, outra pessoa»)."""
    motivos = []
    frases = [_sem_citacoes(f) for f in _frases(resposta)]
    for c in getattr(contexto, "conclusoes", []):
        if getattr(c, "tipo", "") != "distincao" or len(c.entidades) != 2:
            continue
        fa, fb = (_formas_do_id(i, apelidos) for i in c.entidades)
        ambos = any(_cita_nome(f, fa) for f in frases) and any(_cita_nome(f, fb) for f in frases)
        marcada = any(DIFERENCA.search(f) and (_cita_nome(f, fa) or _cita_nome(f, fb)) for f in frases)
        if not (ambos and marcada):
            a, b = (i.split("@")[0] for i in c.entidades)
            motivos.append(f"omite que {a} e {b} são pessoas diferentes (diga isso numa frase, com o versículo de cada um)")
    return motivos


def avaliar(resposta, contexto, ids_grafo, apelidos=None, resolver_latim=None):
    """[motivo] — vazio se a resposta passa."""
    if not (resposta or "").strip():   # o modelo devolveu texto vazio («?», teste real de 2026-11-19)
        return ["resposta vazia"]
    motivos = []
    ver = verificar(resposta, contexto.versiculos)
    for r in ver.refs_fora_do_contexto:
        motivos.append(f"cita versículo fora do contexto ({r.replace('Genesis ', 'Gn ')})")
    for ref, c in ver.removidas:
        motivos.append(f"citação que não consta no texto latino («{c[:60]}»)")
    if ABRE_NEGANDO.search(resposta) and any(not c.negativa for c in getattr(contexto, "conclusoes", [])):
        motivos.append("abre com o que o texto não diz, mas há informação relacionada (comece pelo que a narração "
                       "registra)")
    motivos += falta_distincao(resposta, contexto, apelidos)
    # 5. referência sem trecho latino: o código insere o trecho da evidência do grafo (conclusoes.com_trechos);
    #    sem evidência para o versículo, nova tentativa (decisão do usuário, 2026-11-16)
    from consulta.conclusoes import refs_sem_evidencia
    for r in refs_sem_evidencia(resposta, contexto):
        if r in contexto.versiculos:   # fora do contexto já é motivo acima
            motivos.append(f"cita {r.replace('Genesis ', 'Gn ')} sem o trecho latino (cite «…» literal do versículo)")
    nomes_rel = [{f.origem, f.destino} for f in contexto.fatos if f.relacao in RELACOES_NOME]
    parentesco = [{v.genitor, v.filho} for f in contexto.fatos if (v := vinculo_parental(f))] + \
        [{f.origem, f.destino} for f in contexto.fatos if f.relacao in ("UXOR_DE", "CONCUBINA_DE", "ANCILLA_DE")]   # cônjuge também
    mortes_fato = {f.origem for f in contexto.fatos if f.relacao == "MORTUUS_IN" and f.fato}
    mortes_fala = {f.origem for f in contexto.fatos if f.relacao == "MORTUUS_IN" and f.fato is False}
    for frase in _frases(resposta):
        refs_fala = set(_refs(frase)) & set(contexto.refs_so_fala)
        livre = DAR_A_LUZ.sub("pariu", _sem_citacoes(frase))   # sem "luz" (o reconhecedor separa palavras)
        tem_fala = bool(MARCAS_DE_FALA.search(livre))
        if refs_fala and (NARRA.search(NARRA_NEGADA.sub(" ", livre)) or not tem_fala):
            motivos.append("trata fala de personagem como narração ("
                           + ", ".join(sorted(r.replace("Genesis ", "Gn ") for r in refs_fala)) + ")")
        if NEGACAO.search(livre):
            continue
        grupos = [set(m.ids) for m in reconhecer(livre, ids_grafo, apelidos, resolver_latim) if m.ids]
        ids = set().union(*grupos) if grupos else set()
        if len(grupos) >= 2 and VERBO_NOME.search(livre):
            soltos = _todos_ligados(grupos, nomes_rel)
            if soltos:
                motivos.append("afirma nomeação ausente do grafo (" + ", ".join(sorted(soltos)) + ")")
        if len(grupos) >= 2 and VERBO_PARENTESCO.search(livre):
            soltos = _todos_ligados(grupos, parentesco)
            if soltos:
                motivos.append("afirma parentesco ausente do grafo (" + ", ".join(sorted(soltos)) + ")")
        if MORTE_LOCAL.search(livre) and ids:
            # aceita fato narrado da pessoa, ou frase marcada como fala que cita o versículo da fala (pessoa pode vir
            # como pronome: "Na fala de Jacob, ela morreu na terra de Canaã (Gn 48:7 …)")
            ok = ids & mortes_fato or (tem_fala and (ids & mortes_fala or refs_fala))
            if not ok:
                motivos.append("afirma lugar de morte ausente do grafo como fato (" + ", ".join(sorted(ids)) + ")")
    return list(dict.fromkeys(motivos))
