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
from consulta.nomes import normalizar, reconhecer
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


# (2026-12-03, teste real de «O que é a árvore do conhecimento do bem e do mal?») ordem ou proibição afirmada: tem de
# citar o versículo e marcar a modalidade (fala divina / fala de personagem), na mesma frase
ORDEM_OU_PROIBICAO = re.compile(r"\b(?:proib\w*|proíb\w*|ordenou|ordena\w*|mandou|mandament\w*|ordem|"
                                r"não\s+(?:dev\w+|pod\w+)\s+comer|não\s+com(?:er|as|a|essem|esse|ais)\b)", re.I)
MARCA_DE_MODALIDADE = re.compile(r"\bfala\b|\bfalou\b|\bdisse\b|\bdiz\b|\bdizendo\b|\bpalavras\b|"
                                 r"\bfala divina\b|\bem discurso\b", re.I)


def ordem_sem_modalidade(resposta):
    """[motivo] para frase que afirma ordem/proibição sem citar versículo ou sem marcar que é fala (2:17 «ne comedas»
    é fala divina, não narração)."""
    motivos = []
    for frase in _frases(resposta):
        livre = _sem_citacoes(frase)
        if not ORDEM_OU_PROIBICAO.search(livre) or NEGACAO.search(livre):
            continue
        if not _refs(frase) or not MARCA_DE_MODALIDADE.search(livre):
            motivos.append("afirma ordem ou proibição sem citar o versículo e sem marcar que é fala (diga «na fala "
                           "de Deus, Gn C:V: «…»»)")
    return motivos


CRIOU = re.compile(r"\bcri(?:ou|ad[oa]s?|ar)\b", re.I)


def verbo_de_criacao_trocado(resposta, contexto):
    """[motivo] para «criou» em frase cujo versículo citado narra a criação com outro verbo (2:9 «Produxitque» = fez
    brotar; 3:21 «Fecit» = fez), sem «creavit» no versículo."""
    from consulta.conclusoes import verbo_criacao
    motivos = []
    for frase in _frases(resposta):
        refs = [r for r in _refs(frase) if r in contexto.versiculos]
        livre = _sem_citacoes(frase)
        if not refs or not CRIOU.search(livre) or NEGACAO.search(livre):
            continue
        if any(re.search(r"\bcrea(?:vit|ta|tum|verat)", contexto.versiculos[r], re.I) for r in refs):
            continue
        verbos = {v[0]: v[2] for f in getattr(contexto, "fatos", []) if f.relacao == "CREATED"
                  for r, e in zip(f.referencias, f.evidencias) if r in refs
                  for v in [verbo_criacao(e, f.atributos.get("verbos") or ())] if v}
        if verbos:
            motivos.append("usa «criou» onde o texto usa " + ", ".join(f"«{k}» ({g})" for k, g in verbos.items())
                           + "; use o verbo do texto")
    return motivos


def palavras_fora_do_trecho(resposta, contexto, ids_grafo, apelidos, resolver_latim, tipos, formas_fn):
    """[motivo] para frase que cita versículo(s) e nomeia um lugar ou coisa (nome com maiúscula; pessoas ficam de fora
    por causa dos pronomes) cuja forma latina não está em nenhum dos versículos citados nessa frase — o modelo
    atribuía «Éden» a 2:9, que diz «paradisi». O apelido com formas_lexico vale por elas («Éden» = «Eden»)."""
    from consulta.recuperacao import regex_forma
    por_forma = {normalizar(a["forma"]): a for a in (apelidos or {}).values()}
    por_forma.update({normalizar(v): a for a in (apelidos or {}).values() for v in a.get("variantes", [])})
    pontas = {}
    for f in getattr(contexto, "fatos", []):
        for i, ps in ((f.origem, f.pontas_origem), (f.destino, f.pontas_destino)):
            pontas.setdefault(i, set()).update(p.forma for p in ps if p.forma)
    motivos = []
    for frase in _frases(resposta):
        refs = [r for r in _refs(frase) if r in contexto.versiculos]
        livre = _sem_citacoes(frase)
        if not refs or NEGACAO.search(livre):
            continue
        textos = " ".join(contexto.versiculos[r] for r in refs)
        for m in reconhecer(livre, ids_grafo, apelidos, resolver_latim):
            if not m.ids or not m.forma[:1].isupper() or "Deus" in m.ids \
                    or any(tipos.get(i) in ("persona", None) for i in m.ids):
                continue
            ap = por_forma.get(normalizar(m.forma))
            lexico = (ap or {}).get("formas_lexico") or []
            formas = set()
            for x in (lexico or m.ids):
                formas |= set(formas_fn(x) if formas_fn else []) | {str(x).split("@")[0]}
                formas |= set() if lexico else pontas.get(x, set())
            if formas and not any(re.search(regex_forma(f), textos, re.I) for f in formas):
                motivos.append(f"«{m.forma}» não está no trecho citado ("
                               + ", ".join(r.replace("Genesis ", "Gn ") for r in refs)
                               + "); não atribua ao texto palavra que ele não traz")
    return motivos


def avaliar(resposta, contexto, ids_grafo, apelidos=None, resolver_latim=None, tipos=None, formas_fn=None,
            versiculos_texto=None):
    """[motivo] — vazio se a resposta passa."""
    if not (resposta or "").strip():   # o modelo devolveu texto vazio («?», teste real de 2026-11-19)
        return ["resposta vazia"]
    motivos = []
    if versiculos_texto:   # (2026-12-04) «o texto não menciona X» só com zero ocorrências no texto latino
        from consulta.ocorrencias import negacao_de_mencao
        motivos += negacao_de_mencao(resposta, versiculos_texto)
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
    motivos += ordem_sem_modalidade(resposta)
    motivos += verbo_de_criacao_trocado(resposta, contexto)
    if tipos is not None:   # (2026-12-03) palavra ausente do trecho citado
        motivos += palavras_fora_do_trecho(resposta, contexto, ids_grafo, apelidos, resolver_latim, tipos, formas_fn)
    return list(dict.fromkeys(motivos))
