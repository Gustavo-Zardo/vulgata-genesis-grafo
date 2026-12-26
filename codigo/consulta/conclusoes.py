"""Conclusões pré-calculadas (decisões do usuário, 2026-11-11): para os padrões de pergunta cobertos pelo grafo
(filiação, cônjuge, nomeação, morte e sepultamento, local, renomeação, idade/duração da vida, criação), o CÓDIGO escreve
a conclusão em uma frase com a citação latina literal; o modelo só redige e cita.

Regras de redação (revisão do teste no Open WebUI, 2026-11-11):
- primeiro o que a narração registra, depois o que falta (negativas sempre no fim, nunca abrindo);
- "quem nomeou": a conclusão cita sempre o versículo da nomeação e explica quando o sujeito está oculto;
- nomes parecidos (Putiphar × Putiphare): a conclusão afirma a distinção com os dois versículos;
- lugares em português (apelidos da consulta: Terra Chanaan -> terra de Canaã); pessoas na forma latina.
"""

import re
from dataclasses import dataclass, field

from consulta.equivalencias import RX_NOME, RX_REI, agentes_da_pergunta, genitores_da_pergunta, vinculo_parental


@dataclass
class Conclusao:
    frase: str                                     # português, com as citações já no formato (Gn C:V: «…»)
    negativa: bool = False
    citacoes: list = field(default_factory=list)   # [(ref 'Genesis C:V', evidência literal)]
    relacoes: list = field(default_factory=list)   # [(origem, relação, destino)] que sustentam a frase
    tipo: str = ""                                 # "distincao": nomes parecidos (a guarda exige que a resposta a diga);
    #                                                "inferencia": nota do contexto que o responder põe no corpo por código
    entidades: tuple = ()                          # ids envolvidos (distinção: as duas pessoas)
    ancoras: list = field(default_factory=list)    # (2026-12-10) refs só do rodapé declaradas na linha (âncora do
    #                                                falante de uma fala: 2:15-16 de 2:17), além das âncoras pelo fato


def ref_curta(ref):
    return ref.replace("Genesis ", "Gn ")


# negativa das relações (pedido do usuário, 2026-11-17, aplicado em 2026-11-24): antes «o texto (no grafo) não registra»
NAO_REGISTRAM = "nem o texto nem o grafo registram"


SUBSTANTIVOS_INICIAIS = ("Terra ", "Caverna ", "Poço ", "Vale ", "Monte ")


# Homônimo com epíteto do próprio texto, no lugar de «Nome (de Gn C:V)» (pedido do usuário, 2026-11-17): 26:34 «Elon
# ejusdem loci» (= de Beeri Hethæi) e 36:2 «Elon Hethæi»
EPITETOS = {"Elon@Gen26:34": "Elon, o heteu"}
# Epíteto do próprio texto para distinguir PESSOAS homônimas que ficam no mesmo trecho (teste real da Pipe 0.1.974a0d,
# 2026-11-26): «Nome (de Gn C:V)» vira «Nome, epíteto (C:V)». Com um só homônimo no trecho, só o nome.
EPITETOS_HOMONIMOS = {"Seir@Gen36:20": "o horreu",   # 36:20 «filii Seir Horræi»
                      # 10:28 «Ebal» filho de Jectan × o Ebal de 36:23 (revisão do usuário, 2026-11-26: «Ebal» no lugar
                      # de «Obal», distinguido pelo epíteto)
                      "Ebal@Gen10:28": "filho de Jectan"}   # 2026-11-27: «Jectan» (segunda leva)


def nome(ident, pt=None):
    """Id do grafo -> nome legível. Com pt (id -> nome em português, só lugares) usa o português:
    'TerraChanaan' -> 'terra de Canaã'; sem: 'Terra Chanaan'; 'Henoch@Gen5:18' -> 'Henoch (de Gn 5:18)'."""
    if pt and ident in pt:
        forma = pt[ident]
        return forma[:1].lower() + forma[1:] if forma.startswith(SUBSTANTIVOS_INICIAIS) else forma
    if ident in EPITETOS:
        return EPITETOS[ident]
    base, _, sufixo = str(ident).partition("@")
    legivel = re.sub(r"(?<=[a-zæœ])(?=[A-ZÆŒ])", " ", base)
    if sufixo:
        m = re.match(r"Gen(\d+):(\d+)(?:#(\d+))?", sufixo)
        if m:
            extra = f", {m.group(3)}º" if m.group(3) else ""
            return f"{legivel} (de Gn {m.group(1)}:{m.group(2)}{extra})"
    return legivel


_SUFIXO_HOMONIMO = re.compile(r"(?P<nome>[A-ZÆŒ][\wæœ]*(?: [A-ZÆŒ][\wæœ]*)*) \(de Gn (?P<ref>\d+:\d+(?:, \d+º)?)\)")
_CABECALHO_PERFIL = re.compile(r"^\*\*.+\*\* — o que o grafo registra", re.M)


def sem_sufixo_de_homonimo(texto, bases_sem_sufixo=()):
    """Tira o «(de Gn C:V)» do homônimo quando ele é o único com aquele nome no trecho (pedido do usuário, 2026-11-20:
    «Bela (de Gn 46:21)» -> «Bela» nas listas e perfis). Trecho = cada parte do perfil (cabeçalho «**X** — o que o
    grafo registra» até o próximo) e o resto; o rodapé (depois de «\n---\n») não muda. Fica o sufixo quando o mesmo
    trecho tem dois homônimos («Ada (de Gn 4:19)» e «Ada (de Gn 36:2)») ou, para os nomes de bases_sem_sufixo (há também
    um nó sem «@»: Ana, Aram…), o nome também aparece sem sufixo fora das citações «…»."""
    corpo, sep, rodape = texto.partition("\n---\n")
    cortes = [m.start() for m in _CABECALHO_PERFIL.finditer(corpo)]
    nao_cobre = corpo.find("**O que o grafo não cobre**")
    if cortes and nao_cobre > cortes[-1]:
        cortes.append(nao_cobre)
    limites = [0] + cortes + [len(corpo)]
    partes = [corpo[a:b] for a, b in zip(limites, limites[1:])]

    def limpar(trecho):
        refs = {}
        for m in _SUFIXO_HOMONIMO.finditer(trecho):
            refs.setdefault(m.group("nome"), set()).add(m.group("ref"))
        fora = re.sub(r"«[^»]*»", "", _SUFIXO_HOMONIMO.sub("", trecho))
        unicos = {n for n, rs in refs.items() if len(rs) == 1 and not (
            n in bases_sem_sufixo and re.search(rf"(?<![\wæœ]){re.escape(n)}(?![\wæœ])", fora))}
        def com_epiteto(m):
            ep = EPITETOS_HOMONIMOS.get(f"{m.group('nome')}@Gen{m.group('ref')}")
            return f"{m.group('nome')}, {ep} ({m.group('ref')})" if ep else m.group(0)

        def tirar(m):
            return m.group("nome") if m.group("nome") in unicos else com_epiteto(m)
        # perfil com várias pessoas: o título de cada parte fica com a marca (é ela que separa «Ada» de «Ada»), ou com o
        # epíteto do texto quando há (2026-11-26: «Ebal, filho de Jectã (10:28)»)
        return "".join(_SUFIXO_HOMONIMO.sub(com_epiteto, l)
                       if varias and _CABECALHO_PERFIL.match(l) else _SUFIXO_HOMONIMO.sub(tirar, l)
                       for l in trecho.splitlines(keepends=True))

    varias = len(_CABECALHO_PERFIL.findall(corpo)) > 1
    return "".join(limpar(t) for t in partes) + sep + rodape


def nome_com_glosa(ident, pt=None, glosas=None, ref=None):
    """Nó que não é pessoa nem lugar: SÓ a glosa em português ('céu'); o latim fica nas citações (revisão do usuário,
    2026-11-14: sem o id do nó entre parênteses). A glosa da ocorrência (ref) vale primeiro (2:9 «omne lignum» ->
    'toda árvore'). Sem glosa: o nome."""
    glosas = glosas or {}
    g = (ref and glosas.get(f"{ident}|{ref}")) or glosas.get(ident)
    return g if g else nome(ident, pt)


def cit(ref, evidencia):
    return f"({ref_curta(ref)}: «{evidencia}»)"


_REF_INTERVALO = re.compile(r"^(?P<livro>.+ \d+):(?P<a>\d+)-(?P<b>\d+)$")


# (2026-12-10, pedido do usuário) trecho que atravessa o FIM DA FRASE só para alcançar o nome de uma ponta, quando a
# outra ponta já está antes: cortado na oração literal (conferida no versículo por teste). 35:22: «Bala concubina patris
# sui: quod illum minime latuit. Erant autem filii Jacob» -> «dormivit cum Bala concubina patris sui».
TRECHOS_ATE_O_FIM_DA_FRASE = {
    ("Genesis 35:22", "Bala concubina patris sui: quod illum minime latuit. Erant autem filii Jacob"):
        "dormivit cum Bala concubina patris sui",
    # (2026-12-10, 3º pedido: da tabela do PENDENCIAS.md, só esta) o mais curto com as duas pontas
    ("Genesis 11:29", "Duxerunt autem Abram et Nachor uxores: nomen uxoris Abram, Sarai"): "nomen uxoris Abram, Sarai",
    # (2026-12-10, 2º pedido) 49:31 de Isaac, Rebeca e Lia: a oração com o nome, não desde «Ibi sepelierunt eum»
    ("Genesis 49:31", "Ibi sepelierunt eum, et Saram uxorem ejus: ibi sepultus est Isaac"):
        "ibi sepultus est Isaac cum Rebecca conjuge sua",
    ("Genesis 49:31", "Ibi sepelierunt eum, et Saram uxorem ejus: ibi sepultus est Isaac cum Rebecca"):
        "ibi sepultus est Isaac cum Rebecca conjuge sua",
    ("Genesis 49:31", "Ibi sepelierunt eum, et Saram uxorem ejus: ibi sepultus est Isaac cum Rebecca conjuge sua: ibi et "
                      "Lia condita jacet"): "ibi et Lia condita jacet",
}

# (pedido do usuário, 2026-12-19) citação de FALA que começava no meio da introdução narrativa passa a começar no verbo
# de fala, para mostrar onde a fala começa. Levantamento de 2026-12-19 (4935 respostas, evidências do v20 e tabelas da
# consulta): só 20:2. Tabela explícita, conferida no versículo por teste; o grafo não muda.
FALAS_DESDE_A_INTRODUCAO = {
    ("Genesis 20:2", "Sara uxore suo: Soror mea est"): "Dixitque de Sara uxore suo: Soror mea est",
}


def por_versiculo(pares):
    """Citações versículo a versículo (teste real de 2026-11-14: «(Gn 41:50-51: …)» não era conferida, porque a
    evidência em intervalo traz o número do versículo no meio, «… Heliopoleos. 51 Vocavitque …»). Cada (ref em
    intervalo, evidência) vira o trecho do 1º versículo e o do último (41:50 o parto, 41:51/52 o nome; 17:4 e 17:5),
    cortando nos marcadores de versículo da própria evidência; o meio (41:51 em Ephraim) sai. Pares repetidos, uma vez."""
    saida = []
    for ref, ev in pares:
        ev = TRECHOS_ATE_O_FIM_DA_FRASE.get((ref, ev), ev)
        ev = FALAS_DESDE_A_INTRODUCAO.get((ref, ev), ev)
        m = _REF_INTERVALO.match(ref or "")
        partes = [(ref, ev)]
        if m:
            a, b = int(m.group("a")), int(m.group("b"))
            cortes = [(n, x) for n in range(a + 1, b + 1)
                      for x in [re.search(rf"(?:^|\s){n}\s+(?=\S)", ev)] if x]
            if len(cortes) == b - a and all(c1[1].start() < c2[1].start() for c1, c2 in zip(cortes, cortes[1:])):
                inicio, trechos = 0, []
                for n, x in cortes:
                    trechos.append((n - 1, ev[inicio:x.start()]))
                    inicio = x.end()
                trechos.append((b, ev[inicio:]))
                trechos = [trechos[0], trechos[-1]]
                partes = [(f"{m.group('livro')}:{n}", t.strip().rstrip(",;:.").strip()) for n, t in trechos]
        for par in partes:
            if par not in saida:
                saida.append(par)
    return saida


def _cits(f):
    return por_versiculo([(r, e) for r, e in zip(f.referencias, f.evidencias)] or
                         ([(f.referencias[0], f.evidencias[0])] if f.referencias and f.evidencias else []))


def _ordem_ref(r):
    return tuple(int(n) for n in re.findall(r"\d+", r)[:2])


def _txt_cits(pares):
    # (decisão do usuário, 2026-12-19, C2) as citações de uma linha na ordem do texto (34:25 antes de 34:26); a escolha
    # da citação principal não muda, só a ordem em que aparecem
    return " ".join(cit(r, e) for r, e in sorted(pares, key=lambda p: _ordem_ref(p[0])))


# Citação principal (teste real da Pipe 0.1.235640, 2026-11-26: «Zelfa é serva de Lia (Gn 29:23: «Liam filiam suam
# introduxit ad eum»)» — a evidência de 29:23-24, cortada por versículo, deixava no corpo o pedaço que não tem Zelfa).
# Regra geral do usuário: no corpo, a citação principal de cada item contém a forma de pelo menos uma das pontas, de
# preferência as duas; versículos de âncora só no rodapé (`citacoes`).
def _formas_das_pontas(f):
    """(formas da origem, formas do destino): as formas das pontas registradas na relação e o nome-base do id."""
    o = {p.forma for p in f.pontas_origem if p.forma} | {f.origem.split("@")[0]}
    d = {p.forma for p in f.pontas_destino if p.forma} | {f.destino.split("@")[0]}
    return o, d


def _tem_forma(formas, ev):
    return any(re.search(rf"(?<!\w){re.escape(x)}(?!\w)", ev or "") for x in formas)


_PALAVRA = r"[\wÀ-ÿæœÆŒ]"


def _clausula_com(texto, ini, fim):
    """A oração do versículo (entre [.;:?!]) que contém texto[ini:fim]."""
    a = max(texto.rfind(c, 0, ini) for c in ".;:?!") + 1
    fs = [texto.find(c, fim) for c in ".;:?!"]
    b = min([x for x in fs if x >= 0] or [len(texto)])
    return texto[a:b].strip()


# (2026-12-04) âncoras EXPLÍCITAS, conferidas no texto por teste, onde a busca mecânica erra: (base do nó, versículo do
# fato) -> (versículo da âncora, trecho literal). 47:28 «vitæ illius» tem por sujeito o «Israël» de 47:27 (forma
# ambígua pessoa/povo, que a busca não aceita fora das pontas); 49:32 «Finitisque mandatis … obiit» fecha as ordens que
# começam em 49:1 (a busca acharia 49:24 «potentis Jacob», dentro da bênção, e 49:28 «tribubus Israël», o povo).
ANCORAS_EXPLICITAS = {
    ("Jacob", "Genesis 47:28"): ("Genesis 47:27",
                                 "Habitavit ergo Israël in Ægypto, id est, in terra Gessen, et possedit eam"),
    ("Jacob", "Genesis 49:32"): ("Genesis 49:1", "Vocavit autem Jacob filios suos"),
    # (2026-12-20, pedido do usuário) o trecho contínuo até «Joseph» atravessaria dois pontos finais («… Salvatorem
    # mundi. Deditque … Egressus est itaque Joseph»), contra a regra de pontuação de 2026-12-10: fica a oração do nome
    # dado e a âncora que nomeia José no mesmo diálogo, 41:44 «Dixit quoque rex ad Joseph»
    ("Joseph", "Genesis 41:45"): ("Genesis 41:44", "Dixit quoque rex ad Joseph"),
}
# (2026-12-20) versículos em que a âncora explícita vale ANTES do trecho contínuo até o nome (que atravessaria ponto final)
ANCORA_ANTES_DO_TRECHO = {("Joseph", "Genesis 41:45")}


def nome_na_citacao(pares, formas, versiculos_fn, max_span=220, max_atras=10, so_em=None, ident=None):
    """(2026-12-04, regra do usuário: a citação principal contém o nome de pelo menos uma ponta) para ATRIBUTOS de
    pessoa cujo trecho não traz o nome (50:22 «vixitque centum decem annis», 50:25 «mortuus est…»):
    (1) o nome no MESMO versículo: o trecho literal contínuo do fato até o nome (≤ max_span caracteres) vira a
        citação principal (50:22 «vixitque … in genibus Joseph»);
    (2) senão, ÂNCORA marcada: a oração com o nome no versículo anterior mais próximo do mesmo capítulo (até
        max_atras), devolvida à parte para a frase dizer que o versículo não repete o nome.
    Devolve (pares, ancora | None); sem versiculos_fn ou formas, ou com o nome já no trecho, nada muda.
    so_em {forma: {refs}}: forma que só vale nesses versículos — a que veio das PONTAS de outro nome do mesmo nó
    (renomeação: «Israël» é Jacob só onde o grafo ligou a ocorrência a ele; em 49:28 «in tribubus Israël» é o povo)."""
    so_em = so_em or {}
    if not pares or not formas or not versiculos_fn or any(_tem_forma(formas, e) for _, e in pares):
        return pares, None

    def rx_em(ref):
        fs = [x for x in formas if x not in so_em or ref in so_em[x]]
        if not fs:
            return None
        return re.compile(r"(?<!" + _PALAVRA + r")(?:" + "|".join(re.escape(x) for x in sorted(fs, key=len, reverse=True))
                          + r")(?!" + _PALAVRA + r")")
    r, e = pares[0]
    if ident and (str(ident).split("@")[0], r) in ANCORA_ANTES_DO_TRECHO:
        return pares, ANCORAS_EXPLICITAS[(str(ident).split("@")[0], r)]
    t = (versiculos_fn({r}) or {}).get(r, "")
    i = t.find(e)
    rx = rx_em(r)
    if i >= 0 and rx:
        spans = [(min(i, m.start()), max(i + len(e), m.end())) for m in rx.finditer(t)]
        spans = [x for x in spans if x[1] - x[0] <= max_span]
        if spans:
            a, b = min(spans, key=lambda x: x[1] - x[0])
            return [(r, t[a:b].strip(" ,;:"))] + list(pares[1:]), None
    if ident and (str(ident).split("@")[0], r) in ANCORAS_EXPLICITAS:
        return pares, ANCORAS_EXPLICITAS[(str(ident).split("@")[0], r)]
    m = re.match(r"(.*?)(\d+):(\d+)$", r)
    if not m:
        return pares, None
    cap, v = m.group(1) + m.group(2), int(m.group(3))
    for n in range(v - 1, max(0, v - max_atras) - 1, -1):
        ra = f"{cap}:{n}"
        ta = (versiculos_fn({ra}) or {}).get(ra, "")
        rxa = rx_em(ra)
        ms = list(rxa.finditer(ta)) if rxa else []
        if ms:
            return pares, (ra, _clausula_com(ta, ms[-1].start(), ms[-1].end()))
    return pares, None


def txt_ancora(ancora, nome_pt):
    """« (o versículo não repete o nome; José é nomeado antes, em Gn 50:22: «…»)» — âncora marcada, não é o fato."""
    if not ancora:
        return ""
    return f" (o versículo não repete o nome; {nome_pt} é nomeado antes, em {ref_curta(ancora[0])}: «{ancora[1]}»)"


def _n_pontas(f, ev):
    """Quantas pontas (0, 1, 2) da relação aparecem no trecho."""
    o, d = _formas_das_pontas(f)
    return _tem_forma(o, ev) + _tem_forma(d, ev)


def _chave_principal(f, ev):
    """Ordem de preferência: com alguma ponta; com as duas; com a forma literal da relação (atributo `forma`,
    «ancillam»), quando existe."""
    n = _n_pontas(f, ev)
    forma = (f.atributos or {}).get("forma")
    sem_forma = isinstance(forma, str) and len(forma) >= 4 and \
        _sem_acento(forma)[:max(4, len(forma) - 2)] not in _sem_acento(ev or "")
    return (n == 0, n < 2, sem_forma)


def _candidatos_com_pontas(f, pares):
    """Os pares e, se nenhum deles tem ponta (sujeito elíptico: 21:2 «Concepitque et peperit»), também as evidências
    das próprias pontas da relação, por versículo (21:3 «… quem genuit ei Sara, Isaac»; 30:12 «Peperit quoque
    Zelpha»)."""
    if any(_n_pontas(f, e) for _, e in pares):
        return list(pares)
    extra = por_versiculo([(p.referencia, p.evidencia) for p in f.pontas_origem + f.pontas_destino
                           if p.referencia and p.evidencia])
    extra = [pr for pr in extra if pr not in pares and _n_pontas(f, pr[1])]
    # versículo de âncora (30:4 «Deditque illi Balam», antes do parto de 30:5) só no rodapé, se houver outra ponta
    ancoras = {a for r, _ in pares for a in _ancoras(f, r)}
    sem_ancora = [pr for pr in extra if pr not in ancoras and pr[0] not in {a for a, _ in ancoras}]
    return list(pares) + (sem_ancora or extra)


def _principal(f, pares):
    """[o par principal] entre os pares (ref, evidência) por versículo de uma relação; [] se não houver pares.
    Evidência de ponta no MESMO versículo de um trecho curto do fato que ela continua (30:12 «Peperit» × «Peperit quoque
    Zelpha»): escolhe pela da ponta e devolve o trecho do fato, que completar_oracoes estende até a oração inteira
    («Peperit quoque Zelpha alterum», acabamento de 2026-11-20)."""
    if not pares:
        return []
    curtos = {r: e for r, e in pares if len(e.split()) < MIN_PALAVRAS_CITACAO}
    melhor = min(_candidatos_com_pontas(f, pares), key=lambda pr: _chave_principal(f, pr[1]) + (_ordem(pr[0]),))
    r, e = melhor
    if r in curtos and e != curtos[r] and e.startswith(curtos[r]):
        return [(r, curtos[r])]
    return [melhor]


def _com_pontas(f, pares):
    """Os pares que têm ao menos uma ponta (todos, se nenhum tiver), na ordem dada."""
    return [pr for pr in pares if _n_pontas(f, pr[1])] or pares


def _sem_acento(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


def parecidos(a, b):
    """Nomes distintos mas parecidos (Putiphar × Putiphare): mesmo início de 6+ letras."""
    a, b = _sem_acento(a), _sem_acento(b)
    return a != b and len(a) >= 6 and len(b) >= 6 and a[:6] == b[:6]


P = {
    "mae": re.compile(r"\bm[ãa]e\b", re.I),
    "pai": re.compile(r"\bpai\b|\bgenitor", re.I),
    "filhos": re.compile(r"\bfilh[oa]s\b|\bdescend", re.I),          # plural: "quais são os filhos de X"
    # povos descendentes (PATER_GENTIS, 2026-11-20): separados dos filhos
    "povos": re.compile(r"\bdescend|\bpovos?\b|\bna[cç](?:ão|ao|ões|oes)\b|\bgentes\b", re.I),
    "filho_de": re.compile(r"\bfilh[oa]\s+de\s+([A-Za-zÀ-ÿ]+)", re.I),  # "X era filha de Y?"
    "conjuge": re.compile(r"\bmulher de\b|\besposa\b|\bmarido\b|\bcasou\b|\bcasad[oa]\b|\bcasamento\b|"
                          r"\bconcubina\b", re.I),
    "filiacao": re.compile(r"\bfilh[oa]\b|\bpais\b|\bde quem\b", re.I),
    "rei": RX_REI,
    "servidao": re.compile(r"\bserva\b|\bescrava\b|\bancila\b|\bcriada\b", re.I),
    # irmãos (Gn 14:13, 2026-11-26): formas explícitas
    "irmaos": re.compile(r"\birm[ãa]os?\b|\birm[ãa]s?\b", re.I),
    # outro nome de lugar (atributo outro_nome; Gn 14:2/14:8 Segor = Bala, 2026-11-26): formas explícitas
    "outro_nome": re.compile(r"\boutros?\s+nomes?\b|\btamb[eé]m\s+(?:se\s+)?chamad|\btamb[eé]m\s+se\s+chama|"
                             r"\bnome\s+antigo\b", re.I),
    "nome": RX_NOME,   # variantes explícitas (equivalencias.VARIANTES_NOME; «noma», 2026-11-16)
    "novo_nome": re.compile(r"novo nome|passou a (?:se )?chamar|renome|mudou o nome|mudança de nome", re.I),
    "morte": re.compile(r"morr|morte|faleceu|sepult|enterr", re.I),
    "onde": re.compile(r"\bonde\b|\blugar\b|\bem que terra\b", re.I),
    "idade": re.compile(r"\bidade\b|com quantos anos|que idade", re.I),
    "gerou": re.compile(r"\bgerou\b|\bgerar\b|\bteve o filho\b", re.I),
    "viveu": re.compile(r"\bviveu\b|\banos\b", re.I),
    "habitou": re.compile(r"morou|habitou|viveu em|para onde|saiu de|foi para", re.I),
    "criou": re.compile(r"\bcri(?:ou|ação|ador|ados?)\b|\bfez\b|\bformou\b", re.I),
}


# Pessoas sem genitor no texto (pedido do usuário, 2026-11-24): «pai/mãe de Adão» e «de Eva» respondem por código com a
# origem narrada, citação literal (Adão = o «hominem» formado em 2:7; Eva = a «mulierem» de 2:22, D2/D3)
ORIGEM_SEM_GENITOR = {
    "Adam": ("Deus o formou do barro da terra", "Genesis 2:7", "Formavit igitur Dominus Deus hominem de limo terræ"),
    "Heva": ("Deus a formou da costela que tirou de Adão", "Genesis 2:22",
             "Et ædificavit Dominus Deus costam, quam tulerat de Adam, in mulierem"),
}


# Artigo dos lugares em português (pedido do usuário, 2026-11-24: «foi para o Egito», «saiu do Egito», «em Canaã»):
# tabela EXPLÍCITA por id de lugar; lugar fora dela vai sem artigo («em Harã», «de Ur dos Caldeus»)
ARTIGO_LUGAR = {"ConvallisMambre": "o",   # «no Vale de Mambré» (nome exibido católico, 2026-11-26)
                "Ægyptus": "o", "TerraChanaan": "a", "SpeluncaDuplex": "a", "PuteusJuramenti": "o"}
_CONTRACOES = {("em", "o"): "no", ("em", "a"): "na", ("de", "o"): "do", ("de", "a"): "da", ("a", "o"): "ao",
               ("a", "a"): "à", ("para", "o"): "para o", ("para", "a"): "para a"}


def lugar_com(prep, ident, pt=None, forma=None):
    """'em'/'de'/'para'/'a' + lugar, com o artigo da tabela: ('em', 'Ægyptus') -> 'no Egito'; ('para', 'TerraChanaan')
    -> 'para a terra de Canaã'; ('em', 'Haran') -> 'em Harã'."""
    art = ARTIGO_LUGAR.get(ident)
    return f"{_CONTRACOES[(prep, art)] if art else prep} {forma or nome(ident, pt)}"


def _local_pt(f, pt, pt_lexico):
    """Frase em português do lugar de sepultamento, a partir dos atributos literais do detector."""
    a = f.atributos
    lugar = nome(f.destino, pt)
    literal = a.get("local_literal", "")
    if "via" in literal:
        txt = f"no caminho de {lugar}"
    elif "radices" in literal:
        txt = f"ao pé de {lugar}"
    else:
        txt = lugar_com("em", f.destino, pt)
    ident = re.match(r"(?:hæc|hic|quæ)\s+est\s+(\S+)", a.get("identificacao", ""))
    if ident:
        base = ident.group(1).strip(" ,.")
        txt += f", que é {pt_lexico.get(base, base)}"
    return txt


# Verbos de criação (decisão 3, 2026-11-14): forma literal do texto (sem "-que", minúscula) -> (forma de grupo, glosa).
# O agrupamento da resposta é por esse verbo; formavit e formatis são o mesmo verbo (formare).
VERBOS_CRIACAO = {
    "creavit": ("creavit", "criou"), "fecit": ("fecit", "fez"), "formavit": ("formavit", "formou"),
    "formatis": ("formavit", "formou"), "plantaverat": ("plantaverat", "plantara"),
    "ædificavit": ("ædificavit", "edificou"), "aedificavit": ("ædificavit", "edificou"),
    "produxit": ("produxit", "fez brotar"),
}


def verbo_criacao(evidencia, verbos_da_aresta=()):
    """Verbo latino da ocorrência: a 1ª palavra da evidência (todos os moldes de CREATED começam no verbo), conferida
    com o atributo `verbos` da aresta. -> (forma literal, verbo do grupo, glosa) ou None."""
    palavra = (evidencia or "").split()[0] if (evidencia or "").split() else ""
    if verbos_da_aresta and palavra not in verbos_da_aresta:
        return None
    chave = palavra.lower()
    chave = chave[:-3] if chave.endswith("que") and chave[:-3] in VERBOS_CRIACAO else chave
    if chave not in VERBOS_CRIACAO:
        return None
    grupo, glosa = VERBOS_CRIACAO[chave]
    return palavra, grupo, glosa


AVISO_CRIACAO = ("Esta lista é o que o grafo registra: a criação narrada (verbo de criação com Deus como sujeito "
                 "explícito), as ordens criadoras de Deus (Fiat/Fiant, Germinet, Producant/Producat) e a exortação "
                 "«Faciamus» (1:26), em Gênesis 1–50; trechos que o grafo ainda não cobre não aparecem nela.")

# Ordens criadoras (decisões do usuário, 2026-11-14): forma literal (minúscula) -> (verbo do grupo, glosa DA FORMA).
VERBOS_ORDEM = {
    "fiat": ("fiat", "haja"), "fiant": ("fiat", "hajam"),   # «haja/hajam» (revisão do usuário, 2026-11-14)
    "germinet": ("germinet", "germine"),
    "producant": ("producat", "produzam"), "producat": ("producat", "produza"), "faciamus": ("faciamus", "façamos"),
}
# Subjuntivo exortativo de 1ª pessoa do plural (decisão do usuário, 2026-11-14): no grafo continua
# COMMANDS_EXISTENCE_OF (fala_divina), mas não é ordem dirigida a outro; a resposta o apresenta em frase própria.
EXORTACOES = {"faciamus"}
GLOSA_EXORTACAO = {"Faciamus hominem": "façamos o homem"}


def verbo_ordem(evidencia, verbos_da_aresta=()):
    """Verbo da ordem: a palavra da evidência que é um verbo de ordem (a evidência começa no falante: «Dixitque
    Deus: Fiat lux»), conferida com o atributo `verbos` da aresta quando ele existe. -> (forma, grupo, glosa) | None."""
    for palavra in re.findall(r"[A-Za-zæœ]+", evidencia or ""):
        if palavra.lower() in VERBOS_ORDEM and (not verbos_da_aresta or palavra in verbos_da_aresta):
            grupo, glosa = VERBOS_ORDEM[palavra.lower()]
            return palavra, grupo, glosa
    return None


def _agrupar_por_verbo(ocorrencias, nome_g, rotulo=lambda v: f"«{v}»"):
    """ocorrencias: [(ordem do versículo, ordem do objeto, ref, evidência, fato, (forma, grupo, glosa))].
    -> [(formas, glosa, partes, citações, fatos)]: grupos na ordem em que o verbo aparece no texto; dentro do grupo,
    objetos na ordem do texto, os coordenados do mesmo versículo numa citação só (a evidência mais longa), e o mesmo
    conjunto repetido adiante (Homo: 1:27 e 5:1) uma vez, com as duas citações."""
    ocorrencias = sorted(ocorrencias, key=lambda o: (o[0], o[1], o[4].destino))
    grupos = {}
    for _, _, ref, ev, f, (forma, grupo, glosa) in ocorrencias:
        g = grupos.setdefault(grupo, {"formas": [], "glosa": glosa, "itens": [], "fatos": []})
        if forma not in g["formas"]:
            g["formas"].append(forma)
        if f not in g["fatos"]:
            g["fatos"].append(f)
        if g["itens"] and g["itens"][-1][0] == ref:
            r_, dest, ev_ = g["itens"][-1]
            if f.destino not in dest:
                dest.append(f.destino)
            g["itens"][-1] = (r_, dest, max(ev_, ev, key=len))
        else:
            g["itens"].append((ref, [f.destino], ev))
    saida = []
    for g in grupos.values():
        juntos = []
        for ref, dest, ev in g["itens"]:
            igual = next((j for j in juntos if j[0] == dest), None)
            if igual:
                igual[1].append((ref, ev))
            else:
                juntos.append((dest, [(ref, ev)]))
        partes, citacoes = [], []
        for dest, pares in juntos:
            nomes = [nome_g(d, pares[0][0]) for d in dest]
            lista = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
            partes.append(f"{lista} {' '.join(cit(r, e) for r, e in pares)}")
            citacoes += pares
        saida.append((" / ".join(rotulo(v) for v in g["formas"]), g["glosa"], partes, citacoes, g["fatos"]))
    return saida


# (nomeador provável do atributo nomeador_provavel, versículo da nomeação) -> justificativa do contexto, com citação
# literal da fala da PRÓPRIA nomeação (pedidos do usuário, 2026-11-14): Manassés 41:51, Efraim 41:52.
CONTEXTO_NOMEADOR_PROVAVEL = {
    ("Joseph", "Genesis 41:51"): ("pela fala em 1ª pessoa de quem dá o nome", [("Genesis 41:51", "domus patris mei")]),
    ("Joseph", "Genesis 41:52"): ("pela fala em 1ª pessoa de quem dá o nome",
                                  [("Genesis 41:52", "in terra paupertatis meæ")]),
}
# Nomeação com sujeito oculto SEM atributo no grafo, com a justificativa já registrada (PENDENCIAS.md, P09 de
# consulta/perguntas_teste.json, tools/peperit_deterministic.py): filho -> (nomeador provável, justificativa, citações).
# (2026-12-10, pedido do usuário) nome de pessoa na justificativa só como marcador {id}: a nota usa o NOME EXIBIDO
# («Zelfa»), nunca a forma latina, que fica só dentro das citações «…» (justificativa_pt).
NOMEADOR_PROVAVEL_REGISTRADO = {
    "Gad": ("Lia", "porque a serva {Zelpha} foi entregue por {Lia} e, no parto seguinte da mesma serva, é {Lia} quem dá o "
                   "nome",
            [("Genesis 30:9", "Zelpham ancillam suam marito tradidit"),
             ("Genesis 30:13", "Dixitque Lia: … propterea appellavit eum Aser")]),
}
MARCA_INFERENCIA = "Inferência do contexto (não está escrita no texto nem registrada no grafo)"

# (2026-12-10, pedido do usuário) «Onde foi sepultada Sara?»: pergunta pelo SEPULTAMENTO de uma pessoa (não pela morte)
PERGUNTA_SEPULTAMENTO = re.compile(r"sepult|enterr|t[uú]mulo|sepulcro|sepultura", re.I)
# Onde fica o lugar de sepultamento, SÓ pelo que o texto diz (tabela explícita por nó, trechos conferidos no versículo
# por teste): a dupla caverna está no campo de Efron e olha para Mambré (23:17, 23:19, 25:9) — nunca «em Mambré».
# Nomes de pessoa como marcador {id} (nome exibido); «Mambré» é o lugar, sem nó, na forma da edição de referência.
LOCALIZACAO_PELO_TEXTO = {
    "SpeluncaDuplex": ("fica no campo de {Ephron}, defronte de Mambré",
                       [("Genesis 23:17", "ager quondam Ephronis, in quo erat spelunca duplex, respiciens Mambre"),
                        ("Genesis 23:19", "in spelunca agri duplici, quæ respiciebat Mambre"),
                        ("Genesis 25:9", "in agro Ephron filii Seor Hethæi, e regione Mambre")]),
}


def _conclusao_lugar_da_morte(f, nome_x, local, tipo=""):
    """«Sara morreu em Arbea, que é Hebron (Gn 23:2: «Et mortua est in civitate Arbee»)» — (2026-12-10, pedido do
    usuário) cita o versículo do verbo de morte; o anterior que só nomeia a pessoa (23:1 «Vixit autem Sara») vai ao
    rodapé como âncora."""
    cits_m = _cits(f)
    com_verbo = [pr for pr in cits_m if re.search(r"\bmortu", pr[1], re.I)]
    principal = com_verbo[:1] or _com_pontas(f, cits_m)
    resto = [pr for pr in cits_m if pr not in principal]
    return Conclusao(f"{nome_x} morreu {local} {_txt_cits(principal)}.", citacoes=principal + resto,
                     relacoes=[f.chave], tipo=tipo,
                     ancoras=[r for r, _ in resto if _ordem(r) < _ordem(principal[0][0])])


# (2026-12-10, pedido do usuário) âncoras de uma fala de sepultamento que não nomeia o falante nem o pronome:
# o versículo que nomeia o falante (49:29 «Et præcepit eis, dicens» não traz o nome) e o que dá o nome do pronome
# («Ibi sepelierunt eum» = Abraão, 49:30 «quam emit Abraham»). Tabelas explícitas, conferidas no texto por teste.
ANCORAS_DO_FALANTE = {"Genesis 49:31": ("Genesis 49:1", "Vocavit autem Jacob filios suos")}
ANCORAS_DE_PRONOME = {"Genesis 49:31": (r"\beum\b", "Genesis 49:30", "quam emit Abraham")}

# «Onde morreu X?» POR CÓDIGO (pedido do usuário, 2026-12-17). Tabelas explícitas, trechos conferidos no versículo por
# teste (tests/test_morte_e_rodape.py):
# - RELATO_DA_MORTE: versículos do relato da morte que vão SÓ ao rodapé, como âncoras da linha da morte narrada
#   (Raquel: 35:19 é citado; 35:16-18 contam o parto em que ela morre, «cum parturiret Rachel», «egrediente autem
#   anima»);
# - FALAS_DA_MORTE: morte contada em fala de personagem, com o falante, as âncoras do falante (só rodapé) e o que a fala
#   diz do lugar, inteiro (48:7: «in ipso itinere», «ingrediebar Ephratam»), para não afirmar que o texto não situa a
#   morte. {id} = nome exibido.
RELATO_DA_MORTE = {
    "Rachel": [("Genesis 35:16", "in qua cum parturiret Rachel"),
               ("Genesis 35:17", "ob difficultatem partus periclitari cœpit"),
               ("Genesis 35:18", "Egrediente autem anima præ dolore, et imminente jam morte")],
}
FALAS_DA_MORTE = {
    ("Rachel", "Genesis 48:7"): {
        "falante": "Jacob",
        # (2026-12-17) a âncora do falante nomeia o falante; (2026-12-19, pedido do usuário) do MESMO diálogo: 48:1 abre
        # cena nova, e 48:10 «Oculi enim Israël caligabant» nomeia quem fala (regra a3); antes, 47:31
        "ancoras": [("Genesis 48:10", "Oculi enim Israël caligabant")],
        "trecho": "mortua est Rachel in terra Chanaan in ipso itinere, eratque vernum tempus: et ingrediebar Ephratam",
        "onde": "na terra de Canaã, no próprio caminho, quando ele entrava em Efrata",
    },
}
# (v20, 2026-12-17) MORTE POR AÇÃO DE OUTRO: vem do grafo (atributo `morte` com detalhes agentes/lugar_literal; Abel
# 4:8, Hemor e Siquém 34:26). Só a tradução do lugar literal é da consulta (tabela explícita); sem entrada, sem lugar.
# (2026-12-17) falas de personagem sobre uma morte que o grafo registra como narração (só a fala, sem nota de fonte):
# 4:25 «uxorem suam» = Eva (decisão do usuário, 2026-12-19: descrição + um só nome no contexto = fato, âncora 4:1;
# reverte o «fala da mulher de Adão (Eva, por dedução …)» do pedido de 2026-12-17)
FALAS_SOBRE_A_MORTE = {
    "Abel": [{"falante": "Heva", "ref": "Genesis 4:25",
              "trecho": "semen aliud pro Abel, quem occidit Cain", "frase": "Caim matou Abel",
              "ancoras": [("Genesis 4:1", "Adam vero cognovit uxorem suam Hevam")]}],
}


def agentes_da_morte(atributo):
    """[ids dos agentes] do atributo `morte` por ação de outro (detalhes.agentes «Simeon; Levi»); [] se não houver."""
    return [s.strip() for s in str((atributo.detalhes or {}).get("agentes") or "").split(";") if s.strip()]


def conclusao_morte_por_acao(x, atributo, N):
    """«Caim matou Abel no campo (Gn 4:8: «…»)» a partir do atributo `morte` de x com detalhes de agentes (v20). Usada na
    pergunta pela morte, no perfil da vítima e (2026-12-19, pedido do usuário) no perfil de cada agente."""
    d = atributo.detalhes
    pares = por_versiculo(list(zip(atributo.referencias, atributo.evidencias))[:1])
    agentes = agentes_da_morte(atributo)
    quem = " e ".join(N(a) for a in agentes)
    extra = [(d["referencia_agentes"], d["agentes_literal"])] if d.get("referencia_agentes") and \
        d["referencia_agentes"] not in {r for r, _ in pares} and d.get("agentes_literal") else []
    onde = LUGAR_DA_MORTE_PT.get(d.get("lugar_literal", ""))
    juntos = [s.strip() for s in str(d.get("mortos_juntos") or x).split(";") if s.strip()]
    if x not in juntos:
        juntos = [x]
    return Conclusao(f"{quem} {'mataram' if len(agentes) > 1 else 'matou'} {' e '.join(N(j) for j in juntos)}"
                     f"{(', ' if ';' in onde else ' ') + onde if onde else ''} {_txt_cits(pares + extra)}.",
                     citacoes=pares + extra)


def fala_de(falante, N):
    """«fala de Jacob» / «fala da mulher de Adão» / «fala dos …» (falante com artigo, como falas_texto.rotulo)."""
    for art, contr in (("a ", "da "), ("o ", "do "), ("as ", "das "), ("os ", "dos ")):
        if falante.startswith(art):
            return "fala " + contr + falante[len(art):]
    return "fala de " + N(falante)


LUGAR_DA_MORTE_PT = {
    "in agro": "no campo",
    "ingressi sunt urbem": "na cidade em que tinham entrado; o nome da cidade não aparece nesses versículos",
}


# Pergunta pela MORTE (não pelo sepultamento): conclusões tipo "morte", respondidas por código quando há ao menos uma
# positiva (tem_morte); sem nada registrado sobre a morte, continua indo ao modelo.
PERGUNTA_MORTE = re.compile(r"morr|morte|falec", re.I)


def ancoras_da_fala(pares):
    """[(ref, trecho)] das âncoras de falante e de pronome dos trechos citados (tabelas acima)."""
    out = []
    for r, e in pares:
        a = ANCORAS_DO_FALANTE.get(r)
        p = ANCORAS_DE_PRONOME.get(r)
        for x in ([a] if a else []) + ([(p[1], p[2])] if p and re.search(p[0], e) else []):
            if x not in out:
                out.append(x)
    return out


def _ancora_do_lugar(f, ref, ev):
    """Âncora de um trecho que não nomeia o lugar (25:10 «ibi sepultus est ipse»; 49:31 «Ibi sepelierunt eum»): a
    evidência da ponta do lugar no versículo anterior mais próximo, no mesmo capítulo, até 10 antes (25:9, 49:29)."""
    _, d = _formas_das_pontas(f)
    if _tem_forma(d, ev):
        return None
    c, v = _ordem(ref)
    antes = [(p.referencia, p.evidencia) for p in f.pontas_destino if p.referencia and p.evidencia
             and _ordem(p.referencia)[0] == c and 0 < v - _ordem(p.referencia)[1] <= 10]
    return max(antes, key=lambda pr: _ordem(pr[0])) if antes else None


def justificativa_pt(justificativa, N):
    """Troca os marcadores {id} da justificativa pelo nome exibido (2026-12-10: «{Zelpha}» -> «Zelfa»)."""
    return re.sub(r"\{([^{}]+)\}", lambda m: N(m.group(1)), justificativa)


def conclusao_inferencia(nomeado, provavel, justificativa, citacoes, relacoes, N):
    """Nota de inferência DETERMINÍSTICA (teste real de 2026-11-14: o modelo omitia «provavelmente José»/«provável
    Lia»): conclusão própria, tipo "inferencia", que o responder põe no corpo por código se a resposta não a trouxer."""
    frase = (f"{MARCA_INFERENCIA}: provavelmente {N(provavel)} deu o nome a {N(nomeado)}, {justificativa_pt(justificativa, N)} "
             f"{_txt_cits(citacoes)}.")
    return Conclusao(frase, citacoes=list(citacoes), relacoes=relacoes, tipo="inferencia")


# Reino que é POVO (gens), com artigo em português (tabela explícita, 2026-11-17): «Abimelech regem Palæstinorum» (26:1)
# Palaestini: «dos palestinos» (nome exibido «Palestinos», segunda leva de 2026-11-27; antes «dos filisteus»)
REINO_POVO_PT = {"Palaestini": "dos palestinos", "Elamitae": "dos elamitas"}   # Elamitae: Gn 14:1 (2026-11-26)

# Reis SEM NOME no texto (Gn 14, decisão do usuário, 2026-11-26, REVISAO_GN14.md dúvida 1): «rex Sodomorum» em 14:8,
# 14:10, 14:17 e 14:21 não é ligado a Bara (14:2) — o texto não diz (e 14:10 «cecideruntque ibi» × 14:17 «Egressus est
# autem rex Sodomorum»). A consulta só diz, com a citação literal, que esses versículos não dão o nome. Trechos
# conferidos no versículo por teste.
REIS_SEM_NOME = {"Sodoma": [("Genesis 14:8", "Et egressi sunt rex Sodomorum"), ("Genesis 14:10", "Itaque rex Sodomorum"),
                            ("Genesis 14:17", "Egressus est autem rex Sodomorum"),
                            ("Genesis 14:21", "Dixit autem rex Sodomorum")]}

# Povos de PATER_GENTIS em português, com artigo (tabela explícita só da consulta, 2026-11-20): 10:15-18 gentílicos de
# Chanaan, 19:37-38, 22:21. Plural do nome exibido aprovado pelo usuário em 2026-11-27 (apelidos_pt.json, exibir_em:
# Heteu -> «os heteus»; Sineu -> «os sineus», não mais «cineus»; Siros -> «os siros»); conferido por teste.
POVOS_PT = {"Hethæi": "os heteus", "Jebusæi": "os jebuseus", "Amorrhæi": "os amorreus", "Gergesæi": "os gergeseus",
            "Hevæi": "os heveus", "Aracæi": "os araceus", "Sinæi": "os sineus", "Aradii": "os aradeus",
            "Samaræi": "os samareus", "Amathæi": "os amateus", "Moabitae": "os moabitas", "Ammonitae": "os amonitas",
            "Syri": "os siros"}

# Mãe provável sem relação no grafo (decisão do usuário, 2026-11-17, dúvida 17): Phares e Zara (38:27-30) — o texto
# não tem verbo de parto com o nome da mãe; nota de inferência MARCADA, como em Manassés. filho -> (mãe, justificativa,
# citações literais).
_GEMEOS_THAMAR = ("Thamar", "porque a gravidez dela é anunciada a {Juda} e, logo depois, o texto narra o parto dos "
                  "gêmeos", [("Genesis 38:24", "Fornicata est Thamar nurus tua, et videtur uterus illius intumescere"),
                             ("Genesis 38:27", "Instante autem partu, apparuerunt gemini in utero")])
MAE_PROVAVEL_REGISTRADA = {"Phares": _GEMEOS_THAMAR, "Zara@Gen38:30": _GEMEOS_THAMAR}


def conclusao_inferencia_mae(filho, provavel, justificativa, citacoes, N):
    frase = (f"{MARCA_INFERENCIA}: provavelmente {N(provavel)} é a mãe de {N(filho)}, {justificativa_pt(justificativa, N)} "
             f"{_txt_cits(citacoes)}.")
    return Conclusao(frase, citacoes=list(citacoes), relacoes=[], tipo="inferencia")


# Gênero só pelo grafo (a Pipe não embute tools/): origem de relação feminina ou mãe de PEPERIT (2026-11-17)
REL_FEMININAS = {"UXOR_DE", "CONCUBINA_DE", "ANCILLA_DE", "FILIA_DE", "SOROR_DE", "PEPERIT"}


def feminino(x, fatos):
    return any(f.origem == x and f.relacao in REL_FEMININAS for f in fatos)


# (2026-11-29) gênero pelo GRAFO para os irmãos/filhos por dedução: relações que só um homem tem (origem de FILIUS_DE,
# FRATER_DE, PATER_DE; GENUIT com sexo_genitor masculino; marido em UXOR_DE/CONCUBINA_DE). Nunca pela terminação latina
# nem pela tradição. Sem marca ou com marcas dos dois lados: desconhecido (None).
REL_MASCULINAS = {"FILIUS_DE", "FRATER_DE", "PATER_DE"}
REL_MARIDO = {"UXOR_DE", "CONCUBINA_DE"}


def marca_genero(f, x):
    """'f' / 'm' se a relação f marca o gênero de x pelo grafo; senão None."""
    if f.origem == x:
        if f.relacao in REL_FEMININAS:
            return "f"
        if f.relacao in REL_MASCULINAS:
            return "m"
        if f.relacao == "GENUIT":
            return {"feminino": "f", "masculino": "m"}.get(f.atributos.get("sexo_genitor"))
    if f.destino == x and f.relacao in REL_MARIDO:
        return "m"
    return None


def genero_pelo_grafo(x, fatos):
    marcas = {m for f in fatos if (m := marca_genero(f, x))}
    return marcas.pop() if len(marcas) == 1 else None


def grupos_renomeacao(fatos):
    """id -> tupla dos ids da mesma pessoa pelas RENAMED entre pessoas, na ordem do nome (Sarai, Sara; Abram, Abraham)."""
    lig = {}
    for f in fatos:
        if f.relacao == "RENAMED" and f.tipo_origem == "persona" and f.tipo_destino == "persona":
            lig.setdefault(f.origem, []).append(f.destino)
    grupos = {}
    for a, ds in lig.items():
        if any(a in v for v in lig.values()):
            continue   # não é o primeiro nome da cadeia
        cadeia, atual = [a], a
        while lig.get(atual):
            atual = lig[atual][0]
            if atual in cadeia:
                break
            cadeia.append(atual)
        for i in cadeia:
            grupos[i] = tuple(cadeia)
    return grupos


def _ref_cv(ref):
    m = re.match(r"(.+?) (\d+):(\d+)", ref or "")
    return (m.group(1), int(m.group(2)), int(m.group(3))) if m else None


def _ocorrencias_cv(f):
    """(livro, capítulo, versículo) de cada versículo das ocorrências de f (intervalos abertos), em ordem."""
    return sorted({cv for oc in _ocorrencias_de(f) for cv in oc})


def _ocorrencias_de(f):
    """Cada ocorrência de f como conjunto de (livro, capítulo, versículo) — «29:22-23» é UMA ocorrência — e os versículos
    que o molde registra como parte da relação além dela (VERSOS_DA_RELACAO: a contestação de 26:9)."""
    out = []
    refs = list(f.referencias or []) + [v for k in VERSOS_DA_RELACAO if isinstance(v := (f.atributos or {}).get(k), str)]
    for r in refs:
        oc = frozenset(cv for v in _versos_ref(r) if (cv := _ref_cv(v)))
        if oc and oc not in out:
            out.append(oc)
    return out


# atributos de molde que registram um versículo da PRÓPRIA relação (não âncora): 26:9 «cur mentitus es eam sororem
# tuam esse?», contestação literal da fala de 26:7 (v18), citada na mesma linha
VERSOS_DA_RELACAO = ("referencia_contestacao",)


def _dona_da_ancora(f, cv):
    """A ocorrência que a âncora resolve (conjunto de versículos): a primeira ocorrência de f — ou versículo registrado
    da relação (VERSOS_DA_RELACAO) — DEPOIS dela, no mesmo capítulo (26:8 «cum Rebecca uxore sua» -> 26:9). Nunca por
    distância, nunca para trás."""
    depois = sorted((oc for oc in _ocorrencias_de(f) if all(x[:2] == cv[:2] and x[2] > cv[2] for x in oc)), key=min)
    return depois[0] if depois else frozenset()


def _ancoras(f, ref):
    """Versículos-âncora de uma ocorrência (sujeito elíptico ou pronome resolvido por versículo vizinho): atributos de
    âncora do molde e pontas do versículo anterior (2026-11-17, teste real: «pai de Jacó» citava só 35:29 «Esau et Jacob
    filii sui», sem 35:28 «dies Isaac»).
    (2026-12-10, pedido do usuário) só da ocorrência citada: a âncora vale para a ocorrência de f que ela resolve (a
    primeira depois dela no mesmo capítulo) e só quando `ref` é (parte de) essa ocorrência — nunca por distância no
    capítulo
    («mãe de Benjamim» cita 35:24, e 35:16 é âncora do parto de 35:18, que a linha não cita)."""
    alvo = _ref_cv(ref)
    if not alvo:
        return []
    cand = []
    a = f.atributos or {}
    for ke, kr in (("evidencia_ancora", "referencia_ancora"), ("evidencia_mae", "referencia_mae"),
                   ("evidencia_cabecalho", "referencia_cabecalho")):
        if a.get(ke) and a.get(kr):
            cand.append((a[kr], a[ke]))
    cand += [(p.referencia, p.evidencia) for p in f.pontas_origem + f.pontas_destino
             if p.fonte == "versiculo_anterior" and p.referencia and p.evidencia]
    out = []
    for r, e in cand:
        cv = _ref_cv(r)
        if cv and _dona_da_ancora(f, cv) & {_ref_cv(v) for v in _versos_ref(ref)} and (r, e) not in out:
            out.append((r, e))
    return sorted(out, key=lambda x: _ordem(x[0]))


def _cits_ancoradas(f, pares):
    """Cada (ref, evidência) precedida das suas âncoras, sem repetir."""
    out = []
    for r, e in pares:
        for anc in _ancoras(f, r) + [(r, e)]:
            if anc not in out:
                out.append(anc)
    return out


def _versos_ref(ref):
    """'Genesis 29:22-23' -> {'Genesis 29:22', 'Genesis 29:23'}."""
    m = re.match(r"(.+? \d+):(\d+)(?:-(\d+))?$", ref or "")
    if not m:
        return {ref}
    a, b = int(m.group(2)), int(m.group(3) or m.group(2))
    return {f"{m.group(1)}:{v}" for v in range(a, b + 1)}


def _cits_fato(f):
    """Ocorrências que contam como fato, por versículo (todas as citações se a relação só existe em fala)."""
    return por_versiculo(f.ocorrencias_fato()) if f.fato else _cits(f)


def _conclusao_de_fato(f, frase, N):
    """Conclusão de uma relação citando só as ocorrências que contam como fato (1ª, por versículo); se a relação só
    existe em fala de personagem, marca a fala e o falante (atributo `falante`)."""
    if f.fato:
        pares = _principal(f, por_versiculo(f.ocorrencias_fato()))
        return Conclusao(f"{frase} {_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave])
    pares = _principal(f, _cits(f))
    falante = f.atributos.get("falante")
    quem = f"segundo a fala de {N(falante)}" if falante else "numa fala de personagem"
    return Conclusao(f"{quem[0].upper()}{quem[1:]} (não é narração), {frase[0].lower()}{frase[1:]} {_txt_cits(pares)}.",
                     citacoes=pares, relacoes=[f.chave])


# Acabamento (pedido do usuário, 2026-11-19, depois do teste real do v16): no máximo 3 citações no texto de cada item,
# a evidência principal primeiro; âncoras e as demais ficam só em `citacoes` (rodapé de fontes).
MAX_CITACOES = 3
PRIORIDADE_RELACAO = {"GENUIT": 0, "PEPERIT": 0, "PATER_DE": 0}   # verbo explícito antes do aposto «filius suus»


def _ocorrencias_de_fato(f):
    """[(ref, evidência)] de TODAS as ocorrências que contam como fato, por versículo e na ordem do texto: as alinhadas
    pelas pontas e, para as ancoradas que as pontas não trazem (24:67 «accepit eam uxorem»), o par das listas."""
    if not f.fato:
        return _cits(f)
    pares = dict(por_versiculo(f.ocorrencias_fato()))
    vs_fato = {v for r in (f.referencias_fato or f.referencias) for v in _versos_ref(r)}
    for r, e in por_versiculo(list(zip(f.referencias, f.evidencias))):
        if r in vs_fato and r not in pares:
            pares[r] = e
    return sorted(pares.items(), key=lambda pr: _ordem(pr[0]))


def _formas_do_foco(f, foco):
    """Formas, na relação f, das pontas que são o foco da linha (o filho em «Filhos de X»); None sem foco na relação."""
    if not foco:
        return None
    o, d = _formas_das_pontas(f)
    formas = (o if f.origem in foco else set()) | (d if f.destino in foco else set())
    return formas or None


def _pares_do_foco(f, foco):
    """Evidências das pontas do foco que trazem o nome dele, uma por versículo (30:8 «vocavitque eum Nephthali»)."""
    formas = _formas_do_foco(f, foco) or set()
    pontas = (f.pontas_origem if f.origem in foco else []) + (f.pontas_destino if f.destino in foco else [])
    return [pr for pr in por_versiculo([(p.referencia, p.evidencia) for p in pontas if p.referencia and p.evidencia])
            if _tem_forma(formas, pr[1])]


def _escolher_citacoes(fs, maximo=MAX_CITACOES, foco=None):
    """(pares para o texto, todas as citações) de um item sustentado pelas relações fs: primeiro as ocorrências que não
    precisam de âncora (o nome está no próprio trecho), depois o verbo explícito, depois a ordem do texto; até
    `maximo` versículos, exibidos na ordem do texto. Âncoras e as demais vão só para `todas` (rodapé).
    foco (2026-12-10, pedido do usuário): ids da pessoa de que a linha fala (o filho em «Filhos de Jacob»). Quando
    nenhuma ocorrência traz o nome dela, mas uma ponta dela tem evidência com o nome num versículo próximo (30:8
    «vocavitque eum Nephthali», depois do parto de 30:7 «Rursumque Bala concipiens, peperit»), essa evidência vira a
    principal; o trecho sem o nome fica no rodapé como âncora (mesmo padrão de José: 30:24 no texto, 30:23 no rodapé)."""
    cand, todas = [], []
    for f in fs:
        formas = _formas_do_foco(f, foco)
        ocorr = _ocorrencias_de_fato(f)
        extra = []
        if formas and not any(_tem_forma(formas, e) for _, e in ocorr):
            # só a evidência que CONTINUA a ocorrência (mesmo capítulo, 1 ou 2 versículos depois: a nomeação logo após o
            # parto); a anterior é âncora de nome e fica no rodapé (34:1 de Dina, com a marca de dedução de 34:7)
            extra = [pr for pr in _pares_do_foco(f, foco) if pr[0] not in {r for r, _ in ocorr}
                     and any(_ordem(pr[0])[0] == _ordem(r)[0] and 0 < _ordem(pr[0])[1] - _ordem(r)[1] <= 2
                             for r, _ in ocorr)]
        for r, e in ocorr + extra:
            anc = _ancoras(f, r)
            sem_foco = bool(formas) and not _tem_forma(formas, e)
            cand.append((sem_foco,) + _chave_principal(f, e) +
                        (bool(anc), PRIORIDADE_RELACAO.get(f.relacao, 1), _ordem(r), (r, e)))
            todas += anc + [(r, e)]
    if any(not c[1] for c in cand):   # trecho sem nenhuma ponta: só no rodapé (2026-11-26)
        cand = [c for c in cand if not c[1]]
    elif cand:   # nenhuma ocorrência tem ponta (sujeito elíptico): só a principal, pela evidência das pontas
        principal = min((pr for f in fs for pr in _principal(f, _ocorrencias_de_fato(f))),
                        key=lambda pr: (_chave_principal(fs[0], pr[1]), _ordem(pr[0])))
        return [principal], list(dict.fromkeys([principal] + todas))
    if any(not c[0] for c in cand):   # (2026-12-10) com foco: só os trechos com o nome dele vão ao texto
        cand = [c for c in cand if not c[0]]
    texto = []
    for *_, par in sorted(cand, key=lambda c: c[:7]):
        if par[0] not in {r for r, _ in texto}:
            texto.append(par)
        if len(texto) == maximo:
            break
    texto = sorted(texto, key=lambda pr: _ordem(pr[0]))
    return texto, list(dict.fromkeys(texto + todas))


def _pares_nomeacao(f):
    """Citações de uma NOMINAVIT: o versículo da nomeação («vocavit nomen ejus…», que pode vir depois do parto) e o do
    nomeador explícito («Dixitque Lia»), unidos quando são o mesmo versículo."""
    a = f.atributos
    pares = [(a["referencia_nomeacao"], a["evidencia_nomeacao"])] if a.get("evidencia_nomeacao") else _cits(f)
    if a.get("evidencia_nomeador") and a.get("referencia_nomeador") != pares[0][0]:
        pares.insert(0, (a["referencia_nomeador"], a["evidencia_nomeador"]))
    elif a.get("evidencia_nomeador"):
        pares = [(pares[0][0], f"{a['evidencia_nomeador']} … {pares[0][1]}")]
    return pares


NOTA_DOIS_PAIS = "o texto dá dois pais, em versículos diferentes"


def _filiacoes_divergentes(x, fatos):
    """FILIA_DE/FILIUS_DE de x sem papel do genitor, com dois ou mais genitores que não são mãe (mulher pelo grafo ou
    PEPERIT): Basemath 26:34 × 36:3 (decisão do usuário, 2026-11-17, dúvida 3). [] se não houver divergência."""
    sem_papel = [f for f in fatos if f.relacao in ("FILIA_DE", "FILIUS_DE") and f.origem == x and f.fato
                 and not f.atributos.get("genitor")]
    sem_papel = [f for f in sem_papel if not feminino(f.destino, fatos) and not any(
        g.relacao == "PEPERIT" and g.origem == f.destino and g.destino == x for g in fatos)]
    return sem_papel if len({f.destino for f in sem_papel}) >= 2 else []


def _itens_filhos(pessoa, fatos, N, nome_grupo):
    """Filhos de uma pessoa (ids da mesma pessoa pela RENAMED), POR CÓDIGO (2026-11-19, uso real): um filho por linha,
    na ordem do texto, com a citação literal do vínculo com o genitor (a ocorrência de fato mais antiga, com a âncora),
    o outro genitor registrado (mãe ou pai) com a sua citação, e o nome dado pelo genitor (NOMINAVIT). Filhos com a
    mesma descrição e as mesmas citações (25:2) ficam numa linha só. Vínculo só em fala de personagem: linha à parte."""
    links = {}
    for f in fatos:
        v = vinculo_parental(f)
        if v and v.genitor in pessoa:
            links.setdefault(v.filho, []).append(f)
    grupos, falas, entradas = {}, [], []
    for filho, fs in links.items():
        narr = sorted((f for f in fs if f.fato), key=lambda f: _ordem(f.ocorrencias_fato()[0][0]) if f.ocorrencias_fato()
                      else (999, 0))
        divergentes = _filiacoes_divergentes(filho, fatos)
        if narr and any(f in divergentes for f in narr):
            # (2026-12-25, pedido do usuário) dois pais em versículos diferentes (Basemath: «filiam Elon» 26:34 ×
            # «filiam Ismaël» 36:3): «filha de X e de Y» trataria os dois como pai e mãe. Uma linha por pai, na ordem do
            # texto, e a nota no fim; o grafo não muda
            linhas_div = []
            for f in sorted(divergentes, key=lambda f: _ordem(_cits(f)[0][0]) if _cits(f) else (999, 0)):
                pares = _principal(f, _cits(f))
                rel = "filha" if f.relacao == "FILIA_DE" else "filho"
                linhas_div.append((f, f"{N(filho)} é {rel} de {N(f.destino)} {_txt_cits(pares)}", pares))
            # as linhas ficam juntas numa conclusão (o filtro de relevância não separa um pai do outro)
            ordem = _ordem(linhas_div[0][2][0][0]) if linhas_div[0][2] else (999, 0)
            frase = ".\n- ".join(fr for _, fr, _ in linhas_div) + f"; {NOTA_DOIS_PAIS}."
            falas.append(((ordem, 0, ordem, 0), Conclusao(frase, citacoes=[pr for *_, ps in linhas_div for pr in ps],
                                                          relacoes=[f.chave for f, _, _ in linhas_div])))
            continue
        if narr:
            # (2026-11-19) no texto: 1 citação do vínculo com o genitor (a principal), 1 por outro genitor e a da
            # nomeação, no máximo 3; âncoras e as demais só no rodapé (citacoes)
            pares, todas = _escolher_citacoes(narr, 1, foco={filho})
            outros, nomes_outros = {}, []
            for f in fatos:
                v = vinculo_parental(f)
                if v and v.filho == filho and v.genitor not in pessoa and f.fato:
                    if v.genitor not in outros or _ordem(f.ocorrencias_fato()[0][0]) < _ordem(outros[v.genitor].ocorrencias_fato()[0][0]):
                        outros[v.genitor] = f
            for g, f in sorted(outros.items(), key=lambda kv: _ordem(kv[1].ocorrencias_fato()[0][0])):
                nomes_outros.append(N(g))
                t, a = _escolher_citacoes([f], 1, foco={filho})
                pares, todas = pares + t, todas + a
            # uma citação por versículo, a mais longa (25:1 âncora do pai e da mãe; 25:2 prefixos da mesma lista)
            por_ref = {}
            for r, e in pares:
                if r not in por_ref or len(e) > len(por_ref[r]):
                    por_ref[r] = e
            pares = sorted(por_ref.items(), key=lambda pr: _ordem(pr[0]))[:MAX_CITACOES]
            nomeacao = next((f for f in fatos if f.relacao == "NOMINAVIT" and f.destino == filho and f.origem in pessoa
                             and f.fato), None)
            fem = any(f.relacao == "FILIA_DE" for f in fs) or feminino(filho, fatos)
            genitor = nome_grupo([vinculo_parental(f).genitor for f in narr])
            # ordem do texto: a 1ª ocorrência de qualquer vínculo do filho (pai ou mãe; Ismael pela mãe em 16:15), sem as
            # âncoras (29:31 «Liam» vale para Rúben…Judá)
            ordem = min(_ordem(f.ocorrencias_fato()[0][0]) for f in narr + list(outros.values()) if f.ocorrencias_fato())
            refs = tuple(sorted({_ordem(r) for f in narr + list(outros.values()) for r, _ in _ocorrencias_de_fato(f)}))
            # (2026-11-20) desempate no 1º versículo: a posição do nome no trecho desse versículo (10:25 «nomen uni
            # Phaleg … nomen fratris ejus Jectan»: Pelegue antes de Joctã, embora Pelegue cite 11:16 pelo verbo)
            base = filho.split("@")[0].split("#")[0][:5]
            pos = min((m.start() for f in narr + list(outros.values()) for r, e in f.ocorrencias_fato()
                       if _ordem(r) == ordem for m in re.finditer(rf"(?<![\wæœ]){re.escape(base)}", e)),
                      default=10 ** 6)
            entradas.append((filho, fem, genitor, tuple(nomes_outros), pares, nomeacao, (ordem, pos), todas, refs,
                             [f.chave for f in narr] + [f.chave for f in outros.values()]))
        for f in fs:   # fala de personagem à parte — só quando o vínculo não está narrado (2026-11-19)
            if narr:
                continue
            fala = _cits(f)
            if fala:
                falante = f.atributos.get("falante")
                quem = f"Segundo a fala de {N(falante)}" if falante else "Numa fala de personagem"
                v = vinculo_parental(f)
                falas.append(((_ordem(fala[0][0]), 10 ** 6, (999, 0), 10 ** 6), Conclusao(
                    f"{quem} (não é narração), {N(v.filho)} é {'filha' if f.relacao == 'FILIA_DE' else 'filho'} de "
                    f"{N(v.genitor)} {_txt_cits(_principal(f, fala))}.", citacoes=_principal(f, fala), relacoes=[f.chave])))
    # (2026-11-20, genealogias) uma citação por versículo, a mais longa, também ENTRE irmãos: o item de uma lista cita o
    # trecho da lista até o último irmão do versículo (25:14 «Masma quoque, et Duma, et Massa»), e os irmãos com as
    # mesmas citações ficam numa linha
    longas = {}
    for entrada in entradas:
        for r, e in entrada[4]:
            longas.setdefault(r, set()).add(e)
    for filho, fem, genitor, nomes_outros, proprios, nomeacao, ordem, todas, refs, rels in entradas:
        pares = tuple((r, max((x for x in longas[r] if e in x), key=len)) for r, e in proprios)
        chave = (fem, genitor, nomes_outros, pares, tuple(_pares_nomeacao(nomeacao)) if nomeacao else None)
        g = grupos.setdefault(chave, {"filhos": [], "rels": [], "nomeacao": nomeacao, "ordem": ordem, "todas": []})
        g["proprios"] = tuple(proprios)   # filho sozinho na linha: a citação dele, não a da lista inteira (Rúben 35:23)
        g["ordem"] = min(g["ordem"], ordem)
        g["todas"] += [pr for pr in todas if pr not in g["todas"]]
        g["filhos"].append(filho)
        g.setdefault("refs", {})[filho] = refs
        g["rels"] += rels

    def posicao(filho, pares):   # ordem do texto dentro do versículo (listas: 9:18, 25:2)
        base = filho.split("@")[0].split("#")[0]
        evs = " ".join(e for _, e in pares)
        achados = [m.start() for m in re.finditer(rf"(?<![\wæœ]){re.escape(base[:5])}", evs)]
        return achados[0] if achados else 10 ** 6

    itens = []
    for (fem, genitor, nomes_outros, pares, _), g in grupos.items():
        if len(g["filhos"]) == 1:
            pares = g["proprios"]
        # ordem no trecho (listas 9:18, 25:2); sem o nome no trecho (41:50 «filii duo»), a sequência dos versículos de
        # cada filho (Manassés 41:51 antes de Efraim 41:52)
        g["filhos"].sort(key=lambda i: (posicao(i, pares), g["refs"][i]))
        nomes = [N(i) for i in g["filhos"]]
        lista = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
        rel = ("filha" if fem else "filho") + ("s" if len(nomes) > 1 else "")
        frase = f"{lista}, {rel} de {genitor}" + "".join(f" e de {o}" for o in nomes_outros) + f" {_txt_cits(list(pares))}"
        citacoes = list(dict.fromkeys(list(pares) + g["todas"]))   # rodapé: também as âncoras e as demais
        if g["nomeacao"]:
            f = g["nomeacao"]
            # trecho da nomeação já contido na citação do mesmo versículo (29:32 «… vocavitque nomen ejus Ruben»): não repete
            npares = [pr for pr in _pares_nomeacao(f) if not any(pr[0] == r and pr[1] in e for r, e in pares)]
            citacoes += [pr for pr in _pares_nomeacao(f) if pr not in citacoes]
            npares = npares[-1:][:max(0, MAX_CITACOES - len(pares))]   # o versículo do «vocavit», se couber
            if not npares:   # a mesma citação já está na linha (ou não cabe: fica no rodapé)
                frase += f"; {N(f.origem)} deu o nome a {lista}"
            else:
                frase += f"; {N(f.origem)} deu o nome a {lista} {_txt_cits(npares)}"
            g["rels"].append(f.chave)
        ultimo = max((_ordem(r) for r, _ in pares), default=(999, 0))   # 41:51 Manassés antes de 41:52 Efraim
        itens.append(((g["ordem"][0], g["ordem"][1], ultimo, posicao(g["filhos"][0], pares)), Conclusao(frase + ".", citacoes=citacoes, relacoes=list(dict.fromkeys(g["rels"])))))
    return [c for _, c in sorted(itens + falas, key=lambda it: it[0])]


def _por_genitor(fs):
    """[(genitor, [relações])] na ordem da 1ª ocorrência."""
    grupos = {}
    for f in fs:
        grupos.setdefault(vinculo_parental(f).genitor, []).append(f)
    return sorted(grupos.items(), key=lambda kv: min((_ordem(r) for f in kv[1] for r, _ in _ocorrencias_de_fato(f)),
                                                     default=(999, 0)))


def _genuit_feminino(f):
    """GENUIT cujo genitor é mulher pelo texto (sexo_genitor feminino: Sella 4:19, Melcha 11:29, uxores de Esaú)."""
    return f.relacao == "GENUIT" and f.atributos.get("sexo_genitor") == "feminino"


def _filius_genitor(fatos, filho, papel=None):
    """FILIUS_DE do filho com o atributo genitor ("pai"/"mãe"; moldes explícitos de 41:50-52 e 46:20)."""
    return [f for f in fatos if f.relacao == "FILIUS_DE" and f.origem == filho and f.atributos.get("genitor")
            and (papel is None or f.atributos["genitor"] == papel)]


def conclusoes_criacao(fatos, nome_g):
    """«O que Deus criou?» (decisão 3 e decisões de 2026-11-14): uma conclusão por verbo de criação (CREATED), depois
    uma por verbo de ORDEM criadora (COMMANDS_EXISTENCE_OF: Fiat/Fiant, Germinet, Producant/Producat, Faciamus), cada
    parte na ordem do texto e só com ocorrências que contam como fato; o «appareat» (CAUSES_APPEARANCE_OF) à parte;
    por fim o aviso. nome_g(id, ref) -> glosa (da ocorrência, se houver)."""
    criacoes, ordens, exortacoes = [], [], []
    for f in fatos:
        if f.origem != "Deus" or f.fato is False or f.relacao not in ("CREATED", "COMMANDS_EXISTENCE_OF"):
            continue
        for ref, ev in f.ocorrencias_fato():
            if f.relacao == "CREATED":   # exibe em minúscula, sem "-que" («Creavitque» -> «creavit»)
                v = verbo_criacao(ev, f.atributos.get("verbos") or ())
                if v:
                    minuscula = v[0].lower()
                    v = (minuscula[:-3] if minuscula.endswith("que") and minuscula[:-3] in VERBOS_CRIACAO
                         else minuscula, v[1], v[2])
            else:                        # ordens: a forma literal («Fiat», «Producant»)
                v = verbo_ordem(ev, f.atributos.get("verbos") or ())
            if v:
                destino = (criacoes if f.relacao == "CREATED" else
                           exortacoes if v[1] in EXORTACOES else ordens)
                destino.append((_ordem(ref), int(f.atributos.get("ordem_objeto") or 1), ref, ev, f, v))
    out = []
    for formas, glosa, partes, citacoes, fs in _agrupar_por_verbo(criacoes, nome_g):
        # decisão do usuário (2026-11-14): o verbo da glosa no lugar de "criou" ("Deus fez:", "Deus formou:" …)
        out.append(Conclusao(f"Com o verbo {formas}, Deus {glosa}: {'; '.join(partes)}.", citacoes=citacoes,
                             relacoes=[f.chave for f in fs], tipo="criacao"))
    # glosa de cada forma («Fiat» (faça-se) / «Fiant» (façam-se)); Faciamus fica fora: é exortação, não ordem
    rotulo = lambda v: f"«{v}» ({VERBOS_ORDEM[v.lower()][1]})"   # noqa: E731
    for formas, _, partes, citacoes, fs in _agrupar_por_verbo(ordens, nome_g, rotulo):
        out.append(Conclusao(f"Com a ordem {formas}, Deus mandou que existissem: {'; '.join(partes)}.",
                             citacoes=citacoes, relacoes=[f.chave for f in fs], tipo="ordem"))
    aparecer = sorted(((ref, ev, f) for f in fatos if f.relacao == "CAUSES_APPEARANCE_OF" and f.origem == "Deus"
                       and f.fato is not False for ref, ev in f.ocorrencias_fato()), key=lambda o: _ordem(o[0]))
    if aparecer:
        partes = [f"{nome_g(f.destino, ref)} {cit(ref, ev)}" for ref, ev, f in aparecer]
        out.append(Conclusao(f"Também por ordem falada, Deus mandou que aparecesse: {'; '.join(partes)}.",
                             citacoes=[(r, e) for r, e, _ in aparecer],
                             relacoes=list(dict.fromkeys(f.chave for _, _, f in aparecer)), tipo="aparecimento"))
    vistos = set()
    for _, _, ref, ev, f, (forma, _, glosa) in sorted(exortacoes, key=lambda o: (o[0], o[1])):
        trecho = ev[ev.index(forma):]          # «et ait: Faciamus hominem» -> «Faciamus hominem»
        if (ref, trecho) in vistos:
            continue
        vistos.add((ref, trecho))
        sentido = GLOSA_EXORTACAO.get(trecho, f"{glosa} {nome_g(f.destino, ref)}")
        out.append(Conclusao(f"Deus disse, exortando na 1ª pessoa do plural (não é ordem dirigida a outro): "
                             f"«{trecho}» ({sentido}, {ref_curta(ref)}).", citacoes=[(ref, ev)],
                             relacoes=[f.chave], tipo="exortacao"))
    if out:
        out.append(Conclusao(AVISO_CRIACAO, tipo="aviso"))
    return out


INTENCOES_PARENTESCO = ("mae", "pai", "filhos", "filho_de", "conjuge", "filiacao", "servidao", "irmaos")


def calcular(pergunta, mencoes, fatos, entidades, ids_expandidos=None, nomes_pt=None, nomes_pt_lexico=None,
             buscar_verso=None, glosas=None, formas_de=None, versiculos_fn=None):
    """[Conclusao] para a pergunta, a partir só dos fatos SUPPORTED e atributos de entidade recuperados.
    nomes_pt: id de LUGAR -> português; nomes_pt_lexico: nome do texto sem nó -> português (identificações);
    buscar_verso(nome base) -> (ref, trecho literal) | None, para nomes do texto sem nó no grafo (ex.: Putiphar).
    glosas: id de nó que não é pessoa/lugar -> glosa em português (consulta/glosas_pt.json; só na resposta).
    formas_de(id) -> formas latinas do nó (léxico; para achar o trecho com os dois nomes, 2026-11-26).
    versiculos_fn({ref}) -> {ref: texto}: nome da pessoa na citação de idade/morte (nome_na_citacao, 2026-12-04)."""
    p = pergunta

    formas_pontas, refs_pontas = {}, {}
    for f in fatos:
        for lado, pontas in ((f.origem, f.pontas_origem), (f.destino, f.pontas_destino)):
            formas_pontas.setdefault(lado, set()).update(pt.forma for pt in pontas if pt.forma)
            for pt in pontas:
                if pt.forma:
                    refs_pontas.setdefault(lado, {}).setdefault(pt.forma, set()).add(pt.referencia)

    def formas_no(i):
        return formas_pontas.get(i, set()) | {i.split("@")[0]} | (set(formas_de(i)) if formas_de else set())

    def so_em_no(i):
        """(2026-12-04) formas que o nó só tem pelas pontas (outro nome: «Israël» de Jacob): valem só nos versículos
        dessas pontas (nome_na_citacao(so_em=…))."""
        proprias = {i.split("@")[0]} | (set(formas_de(i)) if formas_de else set())
        base = lambda x: x.translate(str.maketrans("ëïüËÏÜ", "eiuEIU"))
        return {fo: refs for fo, refs in refs_pontas.get(i, {}).items()
                if fo not in proprias and base(fo) not in {base(x) for x in proprias}}

    def com_os_dois_nomes(genitor, filhos, texto, todas):
        """(2026-11-26, pedido do usuário: mãe de Gad -> 35:26 «Filii Zelphæ ancillæ Liæ: Gad») linha de pai/mãe: se a
        citação principal não traz os dois nomes e alguma ocorrência de fato de uma filiação do mesmo filho traz (formas
        do genitor e do filho no trecho), ela vira a principal; as demais vão para o rodapé."""
        fg = set().union(*(formas_no(i) for i in genitor))
        ff = set().union(*(formas_no(i) for i in filhos))
        if any(_tem_forma(fg, e) and _tem_forma(ff, e) for _, e in texto):
            return texto, todas
        cand = []
        for f in fatos:
            v = vinculo_parental(f)
            if v and v.filho in filhos and f.fato:
                cand += [pr for pr in por_versiculo(f.ocorrencias_fato())
                         if _tem_forma(fg, pr[1]) and _tem_forma(ff, pr[1])]
        if not cand:
            return texto, todas
        principal = min(cand, key=lambda pr: _ordem(pr[0]))
        return [principal], list(dict.fromkeys([principal] + list(todas) + list(texto)))
    pt, ptl = nomes_pt or {}, nomes_pt_lexico or {}
    ids_mencionados = [i for m in mencoes for i in m.ids]
    lexico_so = [(m.forma, lx) for m in mencoes for lx in m.formas_lexico]
    alvo = [i for i in ids_mencionados if i != "Deus"] or ids_mencionados
    grupo = set(ids_expandidos or ids_mencionados)
    ents = {e.id: e for e in entidades}
    out, usados = [], set()

    def N(ident):
        return nome(ident, pt)

    def NG(ident, ref=None):   # nós que não são pessoa nem lugar: só a glosa ("céu"; por versículo, se houver)
        return nome_com_glosa(ident, pt, glosas, ref)

    def add(c):
        if c.frase not in usados:
            usados.add(c.frase)
            out.append(c)

    tem = {k: bool(rx.search(p)) for k, rx in P.items()}
    # intenção «filhos» (2026-11-19, uso real: «qual o nome do filho de Abraão?» respondia só a nomeação de Isaac):
    # o nome dos filhos É a resposta — «nome», «pai/mãe de X» e «X é filho de Y» deixam de valer
    # (teste real da Pipe 0.1.974a0d, 2026-11-26: «Quem é a mãe de Seir?» repetia a linha por Seir@Gen14:6, o monte)
    # pergunta de parentesco: homônimo que não é pessoa sai quando há um homônimo pessoa com o mesmo nome
    fora = set()
    if any(tem[k] for k in INTENCOES_PARENTESCO):
        bases_pessoa = {i.split("@")[0] for i in ids_mencionados if getattr(ents.get(i), "tipo", None) == "persona"}
        fora = {i for i in ids_mencionados if i.split("@")[0] in bases_pessoa
                and getattr(ents.get(i), "tipo", None) not in (None, "persona")}
        if fora:
            ids_mencionados = [i for i in ids_mencionados if i not in fora]
            alvo = [i for i in alvo if i not in fora]
            grupo -= fora
    genitores = [i for i in genitores_da_pergunta(p, mencoes) if i != "Deus" and i not in fora]
    if genitores:
        tem.update(nome=False, novo_nome=False, filho_de=False, pai=False, mae=False, filiacao=False, filhos=True)

    def add_n(c):   # conclusões de nomeação (teste real do v17, 2026-11-20): resposta inteira por código, sem LLM
        c.tipo = c.tipo or "nomeacao"
        add(c)

    # renomeação (fala divina performativa)
    if tem["novo_nome"] or (tem["nome"] and any(f.relacao == "RENAMED" and f.origem in grupo for f in fatos)):
        for f in fatos:
            if f.relacao == "RENAMED" and f.origem in grupo:
                add_n(Conclusao(f"Deus declara que {N(f.origem)} passa a chamar-se {N(f.destino)} "
                              f"{_txt_cits(_cits(f))}.", citacoes=_cits(f), relacoes=[f.chave]))

    # nomeação (sempre com o versículo da nomeação)
    # quando a pergunta cita o agente ("Que nome o faraó deu a José?"), só as nomeações desse agente (2026-11-14)
    if tem["nome"] and not tem["novo_nome"]:
        for x in alvo:
            achou, filtradas = False, []
            agentes = agentes_da_pergunta(p, mencoes, x)
            for f in fatos:
                if f.relacao in ("NOMINAVIT", "NAMED") and f.destino == x and agentes \
                        and f.origem.split("@")[0] not in agentes:
                    filtradas.append(f)
            # (2026-11-20) dois nomeadores (Set: Eva 4:25 e Adão 5:3): na ordem do texto
            for f in sorted(fatos, key=lambda f: _ordem(_pares_nomeacao(f)[0][0]) if f.relacao == "NOMINAVIT"
                            and _pares_nomeacao(f) else (999, 0)):
                if f in filtradas:
                    continue
                if f.relacao == "NOMINAVIT" and f.destino == x:
                    pares = _pares_nomeacao(f)
                    add_n(Conclusao(f"Quem deu o nome a {N(x)} foi {N(f.origem)} {_txt_cits(pares)}.",
                                  citacoes=pares, relacoes=[f.chave]))
                    achou = True
            for f in fatos:
                if f.relacao == "NAMED" and f.destino == x and f not in filtradas:
                    for g in [g for g in fatos if g.relacao == "HAS_NAME" and g.origem == x]:
                        pares = _cits(g)
                        glosa = NG(x, pares[0][0] if pares else None)   # «luz», «trevas»: sem artigo nem crase
                        add_n(Conclusao(f"{glosa[:1].upper() + glosa[1:]}: nome dado por {N(f.origem)}, «{g.destino}» "
                                       f"{_txt_cits(pares)}.",
                                      citacoes=pares, relacoes=[f.chave, g.chave]))
                        achou = True
            # (2026-11-20) o nome perguntado é o próprio nome dado (HAS_NAME): «Quem deu o nome a Eva?» -> 3:20
            for h in fatos:
                if h.relacao == "HAS_NAME" and h.destino == x and h.origem not in alvo:
                    for f in fatos:
                        if f.relacao == "NAMED" and f.destino == h.origem and f not in filtradas:
                            pares = _cits(h)
                            glosa = NG(h.origem, pares[0][0] if pares else None)
                            add_n(Conclusao(f"{glosa[:1].upper() + glosa[1:]}: nome dado por {N(f.origem)}, «{h.destino}» "
                                            f"{_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave, h.chave]))
                            achou = True
            # (2026-11-20) Abraão: o nome vem da renomeação/HAS_NAME (17:5) — nada de «o texto não registra» ao lado
            achou = achou or any((f.relacao == "RENAMED" and x in (f.origem, f.destino) and f.origem in grupo)
                                 or (f.relacao == "HAS_NAME" and f.destino == x) for f in fatos)
            nome_do_farao = "Pharao" in agentes and any(a.nome == "nome_dado" and a.fato
                                                         for a in getattr(ents.get(x), "atributos", []))
            if agentes and not achou:
                # agente citado sem nomeação registrada (as de outros agentes ficam fora da resposta)
                for ag in sorted(agentes):
                    if filtradas and not (ag == "Pharao" and nome_do_farao) and ag != "Deus":
                        add_n(Conclusao(f"Que {N(ag)} tenha dado nome a {N(x)}: o texto não registra.", negativa=True))
            elif not achou and ents.get(x) and ents[x].tipo == "persona":
                partos = [f for f in fatos if f.relacao == "PEPERIT" and f.destino == x]
                if partos:
                    f = partos[0]
                    a = f.atributos
                    pares = _cits(f)
                    nomeacao = None
                    # só com verbo de nomeação no trecho (2026-11-20: 4:2 «peperit fratrem ejus Abel» não nomeia)
                    if a.get("evidencia_filho") and a.get("referencia_filho") and a["evidencia_filho"] not in f.evidencias \
                            and re.search(r"\b(?:vocavit|appellavit|vocatum|vocabitur)", a["evidencia_filho"], re.I):
                        nomeacao = (a["referencia_filho"], a["evidencia_filho"])
                    frase = f"{N(x)} nasceu de {N(f.origem)} {_txt_cits(pares)}."
                    if nomeacao:
                        frase += (f" O nome é dado logo depois {cit(*nomeacao)}, mas o sujeito de «vocavit» está "
                                  "oculto: o texto não diz quem deu o nome.")
                        pares = pares + [nomeacao]
                    elif any(m.group(1).startswith(x.split("@")[0][:4])   # «nomine Dinam» (o nome do filho, não o
                             for _, e in pares + (                          # da mãe: 22:24 «nomine Roma, peperit Tabee»)
                            [(a["referencia_filho"], a["evidencia_filho"])] if a.get("evidencia_filho") else [])
                             for m in re.finditer(r"\bnomine\s+([A-ZÆŒ]\w+)", e)):
                        # (2026-12-19, pedido do usuário) 30:21 «Post quem peperit filiam, nomine Dinam»: o nome vem no
                        # próprio parto, sem verbo de nomeação nem nomeador; é nascimento, não nomeação
                        frase += " O nome aparece no texto, mas o texto não diz quem o deu."
                    add_n(Conclusao(frase, citacoes=pares, relacoes=[f.chave]))
                    if nomeacao and x in NOMEADOR_PROVAVEL_REGISTRADO:
                        prov, just, cits_inf = NOMEADOR_PROVAVEL_REGISTRADO[x]
                        add_n(conclusao_inferencia(x, prov, just, cits_inf, [f.chave], N))
                filiacoes = sorted((f for f in _filius_genitor(fatos, x) if f.atributos.get("evidencia_nomeacao")),
                                   key=lambda f: f.atributos["genitor"] != "pai")   # pai, depois mãe
                if not partos and filiacoes:
                    # 41:51-52 (decisão do usuário, 2026-11-14): sujeito oculto que não é a mãe; sem NOMINAVIT. O
                    # «provável Joseph» (atributo nomeador_provavel) entra MARCADO como inferência, com o trecho.
                    pais = " e ".join(N(f.destino) for f in filiacoes)
                    a = filiacoes[0].atributos
                    nomeacao = (a["referencia_nomeacao"], a["evidencia_nomeacao"])
                    pares = _principal(filiacoes[0], _cits(filiacoes[0]))
                    verbo = next((w for w in a["evidencia_nomeacao"].split()
                                  if w.lower().startswith(("vocavit", "appellavit"))), "vocavit")
                    frase = (f"{N(x)} é filho de {pais} {_txt_cits(pares)}. O nome é dado logo depois "
                             f"{cit(*nomeacao)}, mas o sujeito de «{verbo}» está oculto: o texto não diz quem deu o nome.")
                    citacoes = pares + [nomeacao]
                    add_n(Conclusao(frase, citacoes=citacoes, relacoes=[f.chave for f in filiacoes]))
                    provavel = a.get("nomeador_provavel")
                    if (provavel, a["referencia_nomeacao"]) in CONTEXTO_NOMEADOR_PROVAVEL:
                        just, cits_inf = CONTEXTO_NOMEADOR_PROVAVEL[(provavel, a["referencia_nomeacao"])]
                        add_n(conclusao_inferencia(x, provavel, just, cits_inf, [f.chave for f in filiacoes], N))
                    partos = filiacoes
                add_n(Conclusao(f"Quem deu o nome a {N(x)}: o texto não registra.", negativa=True,
                              relacoes=[f.chave for f in partos[:1]]))

    # nome dado por agente humano em outra língua (atributo nome_dado; 41:45 Joseph)
    if tem["nome"] or tem["novo_nome"]:
        for x in alvo:
            agentes = agentes_da_pergunta(p, mencoes, x)
            for at in getattr(ents.get(x), "atributos", []):
                if at.nome == "nome_dado" and at.fato:
                    # (2026-11-20) agente pelo atributo (41:45 faraó; 35:18 Rachel «Benomi»); sem agente: o faraó (v9)
                    agente = str(at.detalhes.get("agente") or "Pharao@Gen37:36")
                    if agentes and agente.split("@")[0] not in agentes:
                        continue   # a pergunta cita outro agente: este nome dado não é o que se pergunta
                    pares = list(zip(at.referencias, at.evidencias))[:1]
                    # (2026-12-04) a citação principal com o nome da pessoa (41:45 «… Egressus est itaque Joseph»)
                    pares, anc = nome_na_citacao(pares, formas_no(x), versiculos_fn, so_em=so_em_no(x), ident=x)
                    extra = [anc] if anc else []
                    if agente.startswith("Pharao"):
                        add_n(Conclusao(f"O faraó deu a {N(x)} um nome em língua egípcia; o texto não traz o nome egípcio, "
                                      f"só o traduz pelo sentido, “{at.valor}” {_txt_cits(pares)}{txt_ancora(anc, N(x))}.",
                                      citacoes=pares + extra))
                    else:
                        sentido = at.detalhes.get("sentido_literal")
                        add_n(Conclusao(f"{N(agente)} chamou {N(x)} de “{at.valor}”"
                                      + (f" (o texto explica: «{sentido}»)" if sentido else "")
                                      + f" {_txt_cits(pares)}{txt_ancora(anc, N(x))}.", citacoes=pares + extra,
                                      # (2026-12-10) âncora declarada do agente (35:16 «cum parturiret Rachel»)
                                      ancoras=[r for r in [at.detalhes.get("ancora_referencia")]
                                               if r and r not in {c for c, _ in pares}]))

    # cônjuge (UXOR_DE) e concubinato (CONCUBINA_DE, Gn 36:12 «Thamna concubina Eliphaz»; 2026-11-17)
    # (patriarcas, 2026-11-17) com as renomeações (Sarai/Sara, Abram/Abraham) e só ocorrências que contam como fato;
    # aresta só em fala de personagem sai marcada com o falante
    pessoas_alvo = set(alvo) | {i for i in grupo if i != "Deus"}
    renomes = grupos_renomeacao(fatos)

    def add_p(c):   # conclusões de parentesco (cônjuge, servidão, filiação): resposta inteira por código (2026-11-17)
        c.tipo = c.tipo or "parentesco"
        add(c)

    def _aposto(nomes):   # «Sarai, depois Sara, foi esposa…»: vírgula de fecho quando há mais de um nome
        return f"{nomes}," if ", depois " in nomes else nomes

    def nome_grupo(ids):
        """«Sarai, depois Sara»: os nomes da mesma pessoa presentes, na ordem da renomeação."""
        ids = list(dict.fromkeys(ids))
        ordem_g = renomes.get(ids[0], tuple(ids))
        presentes = [i for i in ordem_g if i in ids] + [i for i in ids if i not in ordem_g]
        return ", depois ".join(N(i) for i in presentes)

    if tem["conjuge"]:
        # (teste real do v14, 2026-11-17) TODOS os cônjuges (UXOR_DE e CONCUBINA_DE) da pessoa, unindo os nomes pela
        # RENAMED, na ordem do texto; narração separada de fala; ocorrências ancoradas citam também a âncora
        feitos = set()
        for x in alvo:
            pessoa = set(renomes.get(x, (x,))) | {x}
            if frozenset(pessoa) in feitos:
                continue
            feitos.add(frozenset(pessoa))
            rels = [f for f in fatos if f.relacao in ("UXOR_DE", "CONCUBINA_DE")
                    and (f.origem in pessoa or f.destino in pessoa)]
            por_conjuge = {}
            for f in rels:
                outro = f.destino if f.origem in pessoa else f.origem
                chave_c = renomes.get(outro, (outro,))
                por_conjuge.setdefault(chave_c, []).append(f)
            itens = []
            for chave_c, fs in por_conjuge.items():
                narr = [f for f in fs if f.fato]
                if narr:
                    # (2026-11-19) o versículo do casamento primeiro (a 1ª ocorrência de fato de cada aresta, na ordem do
                    # texto: Rebeca 24:67 «accepit eam uxorem»), completando até 2; no máximo 3 no texto; âncoras e as
                    # demais só no rodapé
                    ocs = {f.chave: _ocorrencias_de_fato(f) for f in narr}
                    # (2026-11-27, pedido do usuário) no corpo, só ocorrências cujo trecho tem o nome de uma das pontas
                    # («Lia foi esposa de Jacob» cita 29:23 «Liam … introduxit ad eum», não 29:22 «fecit nuptias»); sem
                    # nenhuma, a principal pela evidência das pontas; as demais só no rodapé
                    com_nome = {f.chave: [pr for pr in ocs[f.chave] if _n_pontas(f, pr[1])] or _principal(f, ocs[f.chave])
                                for f in narr}
                    texto = sorted({oc[0] for oc in com_nome.values() if oc}, key=lambda pr: _ordem(pr[0]))[:MAX_CITACOES]
                    for pr in sorted((pr for oc in com_nome.values() for pr in oc), key=lambda pr: _ordem(pr[0])):
                        if len(texto) >= 2:
                            break
                        if pr[0] not in {r for r, _ in texto}:
                            texto.append(pr)
                    texto = sorted(texto, key=lambda pr: _ordem(pr[0]))
                    todas = list(dict.fromkeys(texto + [a for f in narr for r, e in ocs[f.chave]
                                                        for a in _ancoras(f, r) + [(r, e)]]))
                    papeis = sorted({"esposa" if f.relacao == "UXOR_DE" else "concubina" for f in narr},
                                    key=lambda s: s != "esposa")
                    esposa_lado = [f.origem for f in narr]
                    marido_lado = [f.destino for f in narr]
                    itens.append((_ordem(texto[0][0]) if texto else (0, 0),
                                  Conclusao(f"{_aposto(nome_grupo(esposa_lado))} foi {' e '.join(papeis)} de "
                                            f"{nome_grupo(marido_lado)} {_txt_cits(texto)}.",
                                            citacoes=todas, relacoes=[f.chave for f in narr])))
                for f in fs:   # fala de personagem à parte — só quando a relação não está narrada (2026-11-19)
                    if narr:
                        continue
                    fala = _cits(f)
                    if fala:
                        falante = f.atributos.get("falante")
                        quem = f"Segundo a fala de {N(falante)}" if falante else "Numa fala de personagem"
                        papel = "esposa" if f.relacao == "UXOR_DE" else "concubina"
                        itens.append((_ordem(fala[0][0]),
                                      Conclusao(f"{quem} (não é narração), {N(f.origem)} é {papel} de {N(f.destino)} "
                                                f"{_txt_cits(_principal(f, fala))}.", citacoes=_principal(f, fala),
                                                relacoes=[f.chave])))
            for _, c in sorted(itens, key=lambda it: it[0]):
                add_p(c)
    if tem["servidao"]:
        for f in fatos:
            if f.relacao == "ANCILLA_DE" and (f.origem in pessoas_alvo or f.destino in pessoas_alvo):
                todas = _ocorrencias_de_fato(f)
                pares = _principal(f, todas)   # âncoras e as demais ocorrências só no rodapé (2026-11-26)
                add_p(Conclusao(f"{N(f.origem)} é serva de {N(f.destino)} {_txt_cits(pares)}.",
                                citacoes=list(dict.fromkeys(pares + _cits_ancoradas(f, todas))), relacoes=[f.chave]))

    # realeza (REX_DE, 2026-11-17): o rei e o que governou, com a forma latina; o reino com os reis na ordem do texto.
    # Gn 14 (2026-11-26): resposta inteira por código (add_p), reino com um só rei nomeado e reis sem nome (REIS_SEM_NOME)
    if tem["rei"]:
        for x in alvo:
            for f in fatos:
                if f.relacao == "REX_DE" and f.origem == x:
                    suc = f.atributos.get("predecessor")
                    extra = f", sucedendo a {N(suc)}" if suc else ""
                    reino = REINO_POVO_PT.get(f.destino) or f"de {N(f.destino)}"
                    add_p(Conclusao(f"{N(x)} foi rei {reino}{extra} {_txt_cits(_cits(f))}.",
                                    citacoes=_cits(f), relacoes=[f.chave]))
            reis = sorted((f for f in fatos if f.relacao == "REX_DE" and f.destino == x),
                          key=lambda f: (f.atributos.get("ordem") or 0, _ordem(_cits(f)[-1][0]) if _cits(f) else (0, 0)))
            if len(reis) >= 2:
                cab = next(((f.atributos["referencia_cabecalho"], f.atributos["evidencia_cabecalho"]) for f in reis
                            if f.atributos.get("evidencia_cabecalho")), None)
                pares = [cab] if cab else []
                lista = ", ".join(f"{N(f.origem)} ({ref_curta(_cits(f)[-1][0])})" for f in reis if _cits(f))
                add_p(Conclusao(f"Reis de {N(x)} registrados no texto, na ordem"
                                + (f" {_txt_cits(pares)}" if pares else "") + f": {lista}.",
                                citacoes=pares + [_cits(f)[-1] for f in reis if _cits(f)],
                                relacoes=[f.chave for f in reis]))
            elif len(reis) == 1 and _cits(reis[0]):
                f = reis[0]
                add_p(Conclusao(f"O rei {REINO_POVO_PT.get(x) or 'de ' + N(x)} com nome no texto é {N(f.origem)} "
                                f"{_txt_cits(_cits(f))}.", citacoes=_cits(f), relacoes=[f.chave]))
            sem_nome = REIS_SEM_NOME.get(x)
            if sem_nome:
                refs = [ref_curta(r) for r, _ in sem_nome]
                lista_refs = ", ".join(refs[:-1]) + " e " + refs[-1] if len(refs) > 1 else refs[0]
                nomeados = sorted({N(f.origem) for f in reis})
                add_p(Conclusao(f"Em {lista_refs}, o texto fala do rei {REINO_POVO_PT.get(x) or 'de ' + N(x)} sem dar "
                                f"o nome {_txt_cits(sem_nome)}; {NAO_REGISTRAM} que é "
                                + (" ou ".join(nomeados) if nomeados else "alguém nomeado") + ".",
                                citacoes=list(sem_nome)))

    # irmãos (FRATER_DE/SOROR_DE; Gn 14:13 «Mambre Amorrhæi, fratris Escol, et fratris Aner», 2026-11-26): por código,
    # a irmandade só em fala marcada com o falante
    if tem["irmaos"]:
        for c in irmandades(set(alvo), fatos, N):
            add_p(c)

    # outro nome de lugar (atributo outro_nome, Gn 14:2/14:8: «Balæ, ipsa est Segor»; decisão do usuário, 2026-11-26)
    if tem["outro_nome"]:
        for x in alvo:
            for at in getattr(ents.get(x), "atributos", []):
                if at.nome == "outro_nome" and at.fato:
                    pares = list(zip(at.referencias, at.evidencias))
                    add_p(Conclusao(f"{N(x)} tem outro nome no texto: “{at.valor}” {_txt_cits(pares)}.",
                                    citacoes=pares))

    # filiações divergentes (decisão do usuário, 2026-11-17, dúvida 3): a mesma pessoa com DOIS ou mais genitores
    # registrados sem papel (FILIA_DE/FILIUS_DE sem genitor) — Basemath: «filiam Elon» (26:34) e «filiam Ismaël»
    # (36:3). Um nó só; a consulta diz que o texto dá N filiações, cada uma com o seu versículo, sem escolher.
    if tem["mae"] or tem["pai"] or tem["filho_de"] or tem["filiacao"]:
        for x in alvo:
            sem_papel = [f for f in fatos if f.relacao in ("FILIA_DE", "FILIUS_DE") and f.origem == x
                         and not f.atributos.get("genitor")]
            # (2026-12-04) a mãe (mulher pelo grafo, ou mãe por PEPERIT) não é filiação «divergente»: Dina filha de Lia
            # (34:1) e de Jacob (34:7) são mãe e pai, não duas alternativas (Basemath 26:34 × 36:3 continua)
            sem_papel = [f for f in sem_papel if not feminino(f.destino, fatos) and not any(
                g.relacao == "PEPERIT" and g.origem == f.destino and g.destino == x for g in fatos)]
            if len({f.destino for f in sem_papel}) >= 2:
                partes, citacoes = [], []
                for f in sorted(sem_papel, key=lambda f: _ordem(_cits(f)[0][0]) if _cits(f) else (0, 0)):
                    pares = _principal(f, _cits(f))
                    rel = "filha" if f.relacao == "FILIA_DE" else "filho"
                    partes.append(f"{rel} de {N(f.destino)} {_txt_cits(pares)}")
                    citacoes += pares
                qtd = {2: "duas", 3: "três"}.get(len(partes), str(len(partes)))
                add_p(Conclusao(f"O texto dá {qtd} filiações para {N(x)}: " + "; e ".join(partes)
                              + ". Não se escolhe entre elas.", citacoes=citacoes, relacoes=[f.chave for f in sem_papel]))

    # filiação
    def filiacao_paterna(pessoa):
        """(2026-11-24) [Conclusao] da filiação pelo lado do genitor que não é mãe, por PESSOA (nós ligados por RENAMED
        nas duas pontas: Abram/Abraham) e por genitor, numa linha: GENUIT/PATER_DE, FILIUS_DE com genitor "pai" e
        FILIUS_DE/FILIA_DE sem sexo do genitor (11:26 «genuit Abram» + 11:31 «Abram filium suum»: uma linha, não duas).
        O nome do filho é o da 1ª ocorrência citada (Abrão em 11:26)."""
        com_sexo = [f for f in fatos if f.relacao in ("GENUIT", "PATER_DE") and f.destino in pessoa
                    and not _genuit_feminino(f)] + [f for y in pessoa for f in _filius_genitor(fatos, y, "pai")]
        sem_sexo = [f for f in fatos if f.relacao in ("FILIUS_DE", "FILIA_DE") and f.origem in pessoa
                    and not f.atributos.get("genitor") and not f.atributos.get("mae_literal")]
        # genitor que é mãe (35:23 «Filii Liæ»: Lia PEPERIT Ruben) não entra na linha do pai
        maes_de = {vinculo_parental(f).genitor for f in fatos if (f.relacao == "PEPERIT" or _genuit_feminino(f)
                   or (f.relacao == "FILIUS_DE" and f.atributos.get("genitor") == "mãe"))}
        sem_sexo = [f for f in sem_sexo if f.destino not in maes_de and not feminino(f.destino, fatos)]
        if len({f.destino for f in sem_sexo}) >= 2 and not com_sexo:
            sem_sexo = []   # Basemath (26:34 × 36:3): a frase «O texto dá duas filiações» já as diz
        grupos = {}
        for g, fs in _por_genitor(com_sexo + sem_sexo):
            grupos.setdefault(frozenset(set(renomes.get(g, (g,))) | {g}), (g, []))[1].extend(fs)
        out = []
        for g, fs in grupos.values():
            texto, todas = _escolher_citacoes(fs)
            texto, todas = com_os_dois_nomes(set(renomes.get(g, (g,))) | {g}, set(pessoa), texto, todas)
            filho = N(vinculo_parental(fs[0]).filho)
            certo = any(f.relacao == "PATER_DE" or (f.relacao == "FILIUS_DE" and f.atributos.get("genitor"))
                        or f.atributos.get("sexo_genitor") == "masculino" for f in fs)
            gerou = any(f.relacao in ("GENUIT", "PATER_DE") for f in fs)
            filia = next((f for f in fs if f.relacao in ("FILIUS_DE", "FILIA_DE") and not f.atributos.get("genitor")),
                         None)
            if certo:
                frase = f"{N(g)} é o pai de {filho}"
            elif gerou and filia:
                o = "a" if filia.relacao == "FILIA_DE" else "o"
                frase = f"{filho} é filh{o} de {N(g)}, que {o} gerou"
            elif gerou:
                frase = f"{N(g)} gerou {filho}"
            else:   # lista «Filii X:» sem o sexo do genitor (25:3): a filiação, sem afirmar «pai»
                frase = f"{filho} é {'filha' if filia.relacao == 'FILIA_DE' else 'filho'} de {N(g)}"
            out.append(Conclusao(f"{frase} {_txt_cits(texto)}.", citacoes=todas, relacoes=[f.chave for f in fs]))
        return out

    filhos_feitos, pais_feitos, maes_feitas = set(), set(), set()
    if tem["mae"] or tem["pai"] or tem["filhos"] or tem["filho_de"]:
        for x in (genitores or alvo):
            if x in ORIGEM_SEM_GENITOR and (tem["mae"] or tem["pai"]):
                frase, ref, ev = ORIGEM_SEM_GENITOR[x]
                add_p(Conclusao(f"O texto não dá pai nem mãe a {N(x)}: {frase} {_txt_cits([(ref, ev)])}.",
                                citacoes=[(ref, ev)]))
                continue
            if tem["mae"]:
                # PEPERIT e FILIUS_DE com genitor "mãe" (41:50-52, 46:20) do mesmo par numa linha (2026-11-19)
                # (2026-11-20) e GENUIT com o sexo do genitor feminino no texto (22:20-23 Melcha, 4:20 Ada)
                maes = [f for f in fatos if (f.relacao == "PEPERIT" or _genuit_feminino(f)) and f.destino == x] + \
                    _filius_genitor(fatos, x, "mãe")
                for g, fs in _por_genitor(maes):
                    texto, todas = _escolher_citacoes(fs)
                    texto, todas = com_os_dois_nomes({g}, set(renomes.get(x, (x,))) | {x}, texto, todas)
                    add_p(Conclusao(f"{N(g)} é a mãe de {N(x)} {_txt_cits(texto)}.", citacoes=todas,
                                    relacoes=[f.chave for f in fs]))
                pessoa = frozenset(set(renomes.get(x, (x,))) | {x})
                if not maes and pessoa in maes_feitas:
                    continue
                maes_feitas.add(pessoa)
                if not maes:
                    # o que o texto registra (2026-11-17, teste real «Quem é a mãe de Perez?»): a filiação conhecida,
                    # numa linha por genitor (2026-11-24); não quando o pai também foi pedido (a linha do pai já a diz)
                    # (2026-11-20, dúvida 7) mãe descrita sem nome (19:37-38 «major»/«minor»): diz quem é, com o versículo
                    descritas = [f for f in fatos if f.relacao == "FILIUS_DE" and f.origem == x
                                 and f.atributos.get("mae_literal")]
                    for c in ([] if tem["pai"] or descritas else filiacao_paterna(pessoa)):   # Ló já está na linha da mãe
                        add_p(c)
                    for f in descritas:
                        ancora = f.atributos.get("referencia_ancora"), f.atributos.get("evidencia_ancora")
                        pares = _principal(f, _cits(f))   # 19:37; a âncora 19:36 «duæ filiæ Lot» só no rodapé
                        filhas = {"major": "a filha mais velha", "minor": "a filha mais nova"}
                        quem = filhas.get(f.atributos["mae_literal"], f"«{f.atributos['mae_literal']}»")
                        add_p(Conclusao(f"A mãe de {N(x)} não tem nome no texto: é {quem} de {N(f.destino)} "
                                        f"{_txt_cits(pares)}.",
                                        citacoes=([ancora] if all(ancora) else []) + pares,
                                        # (2026-12-10) 19:36 «duæ filiæ Lot» resolve «major»/«minor»: âncora de nome
                                        ancoras=[ancora[0]] if all(ancora) else []))   # sem relacoes: o pai sai à parte
                    if not descritas:
                        add_p(Conclusao(f"A mãe de {N(x)}: {NAO_REGISTRAM}.", negativa=True))
                    if x in MAE_PROVAVEL_REGISTRADA:   # Phares/Zara (38:27-30): nota marcada, sem FILIUS_DE Thamar
                        add(conclusao_inferencia_mae(x, *MAE_PROVAVEL_REGISTRADA[x], N))
            if tem["pai"]:
                pessoa = frozenset(set(renomes.get(x, (x,))) | {x})
                if pessoa in pais_feitos:
                    continue
                pais_feitos.add(pessoa)
                linhas = filiacao_paterna(pessoa)
                for c in linhas:
                    add_p(c)
                if not linhas:
                    # só a mãe no grafo (4:20 Ada GENUIT Jabel; 22:24 Roma PEPERIT Maacha): ela, e o pai não registrado
                    maes = [f for f in fatos if (f.relacao == "PEPERIT" or _genuit_feminino(f)) and f.destino in pessoa] \
                        + [f for y in pessoa for f in _filius_genitor(fatos, y, "mãe")]
                    for g, fs in _por_genitor(maes):
                        texto, todas = _escolher_citacoes(fs)
                        texto, todas = com_os_dois_nomes({g}, set(pessoa), texto, todas)
                        add_p(Conclusao(f"{N(g)} é a mãe de {N(vinculo_parental(fs[0]).filho)} {_txt_cits(texto)}.",
                                        citacoes=todas, relacoes=[f.chave for f in fs]))
                    if maes:
                        add_p(Conclusao(f"O pai de {N(x)}: {NAO_REGISTRAM}.", negativa=True))
            if tem["filhos"] and not (tem["mae"] or tem["pai"]):
                pessoa = frozenset(set(renomes.get(x, (x,))) | {x})
                if pessoa in filhos_feitos or (genitores and x not in genitores):
                    continue
                filhos_feitos.add(pessoa)
                itens = _itens_filhos(pessoa, fatos, N, nome_grupo)
                for c in itens:
                    add_p(c)
                so_povos = tem["povos"] and not re.search(r"\bfilh", p, re.I) and any(
                    f.relacao == "PATER_GENTIS" and (f.origem in pessoa or f.destino in pessoa)
                    for f in fatos)   # «Que povos descendem de Moab?», «De quem descendem os moabitas?»
                if not itens and (x == (genitores or alvo)[0]) and not so_povos:
                    add_p(Conclusao(f"Filhos de {nome_grupo(sorted(pessoa))}: {NAO_REGISTRAM}.",
                                    negativa=True))
        if tem["povos"] and not (tem["mae"] or tem["pai"]):
            # (2026-11-20, dúvida 4 opção B) povos descendentes (PATER_GENTIS), à parte dos filhos: «Quem descende de
            # Canaã?» -> Sidom (filho) + os dez povos de 10:15-18
            for x in (genitores or alvo):
                # ordem do texto: versículo e, dentro dele, o item da lista (as evidências crescem item a item)
                povos = sorted((f for f in fatos if f.relacao == "PATER_GENTIS" and f.origem == x and f.fato),
                               key=lambda f: (_ordem(f.ocorrencias_fato()[0][0]), len(f.ocorrencias_fato()[0][1]))
                               if f.ocorrencias_fato() else ((999, 0), 0))
                if not povos:
                    continue
                por_ref = {}
                for f in povos:
                    for r, e in f.ocorrencias_fato():
                        if r not in por_ref or len(e) > len(por_ref[r]):
                            por_ref[r] = e
                pares = sorted(por_ref.items(), key=lambda pr: _ordem(pr[0]))
                nomes = [POVOS_PT.get(f.destino, N(f.destino)) for f in povos]
                lista = nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]
                # (teste real do v17) o limite cortava o fim da lista (10:18): com mais versículos que o limite, cita o
                # primeiro e o último; os demais vão para o rodapé
                # (2026-12-10, pedido do usuário; mantém a decisão de 2026-11-20) os povos do meio são nomeados na
                # linha, então os versículos deles são evidência DELA: «(Gn 10:15: «…») (Gn 10:16-17) (Gn 10:18: «…»)»
                if len(pares) <= MAX_CITACOES:
                    txt = _txt_cits(pares)
                else:
                    meio = [r for r, _ in pares[1:-1]]
                    a, b = _ref_cv(meio[0]), _ref_cv(meio[-1])
                    ref_meio = f"Gn {a[1]}:{a[2]}" + (f"-{b[2]}" if b != a and b[1] == a[1] else "")
                    txt = f"{_txt_cits([pares[0]])} ({ref_meio}) {_txt_cits([pares[-1]])}"
                add_p(Conclusao(f"{'Povos' if len(nomes) > 1 else 'Povo'} que descende{'m' if len(nomes) > 1 else ''} de "
                                f"{N(x)}, segundo o texto (povos, não filhos): {lista} {txt}.",
                                citacoes=pares, relacoes=[f.chave for f in povos]))
            # direção inversa (troca para o v17, 2026-11-20): o povo na pergunta -> o antepassado que o texto lhe dá
            for x in alvo:
                origens = [f for f in fatos if f.relacao == "PATER_GENTIS" and f.destino == x and f.fato]
                for f in origens:
                    pares = []   # a âncora (versículo do antepassado, 10:15) entra no texto: é uma frase só
                    for r, e in f.ocorrencias_fato():
                        pares += [c for c in _ancoras(f, r) + [(r, e)] if c not in pares]
                    pares.sort(key=lambda c: _ordem(c[0]))
                    povo = POVOS_PT.get(x, N(x))
                    add_p(Conclusao(f"{povo[:1].upper() + povo[1:]} descendem de {N(f.origem)}, segundo o texto (um "
                                    f"povo, não um filho) {_txt_cits(pares[:MAX_CITACOES])}.",
                                    citacoes=pares, relacoes=[f.chave]))
        if tem["filho_de"] and alvo:
            x = alvo[0]   # o sujeito: "X era filha de Y?"; todas as relações do mesmo par numa linha (2026-11-19)
            vinculos = [f for f in fatos if (v := vinculo_parental(f)) and v.filho == x]
            fem = any(f.relacao == "FILIA_DE" for f in vinculos) or feminino(x, fatos)
            for g, fs in _por_genitor(vinculos):
                texto, todas = _escolher_citacoes(fs)
                add_p(Conclusao(f"{N(x)} é {'filha' if fem else 'filho'} de {N(g)} {_txt_cits(texto)}.",
                                citacoes=todas, relacoes=[f.chave for f in fs]))

    # nomes parecidos (decisão do usuário, 2026-11-11): Putiphar × Putiphare são PESSOAS DIFERENTES — cada uma com o
    # papel literal que o texto lhe dá (atributo `papel`), ou, sem o atributo, o versículo onde o nome aparece
    def apresentacao(ident):
        """(texto, [(ref, evidência)]) de uma pessoa: «papel» (Gn r) ou o versículo do nome."""
        e = ents.get(ident)
        papel = next((a for a in getattr(e, "atributos", []) if a.nome == "papel" and a.fato), None)
        base = ident.split("@")[0]
        if papel:
            pares = sorted(zip(papel.referencias, papel.evidencias),
                           key=lambda x: (not x[1].startswith(base + " "), _ordem(x[0])))[:1]
            return N(ident), pares
        achado = buscar_verso(base) if buscar_verso else None
        if achado:
            return N(ident), [achado]
        fato = next((f for f in fatos if ident in (f.origem, f.destino)), None)   # ex.: 41:50 «Aseneth filia Putiphare»
        return N(ident), _principal(fato, _cits(fato)) if fato else []

    mencionados_todos = [i for i in ids_mencionados if i != "Deus"] + [lx for _, lx in lexico_so]
    nos_dos_fatos = {i for f in fatos for i in (f.origem, f.destino)} | set(ids_mencionados)
    # formas latinas da MESMA menção (uma entrada de apelido: «heteus» = Hethæi + Hethæis/Hethæas) são flexões do mesmo
    # nome, não pessoas diferentes (troca para o v17, 2026-11-20: Hethæi e Hevæi ganharam nó)
    vistos_pares = {frozenset((lx, i)) for m in mencoes for lx in m.formas_lexico for i in m.ids}
    for a_id in mencionados_todos:
        for g in sorted(nos_dos_fatos):
            par = frozenset((a_id, g))
            if g == a_id or par in vistos_pares or not parecidos(a_id.split("@")[0], g.split("@")[0]):
                continue
            vistos_pares.add(par)
            txt_a, pares_a = apresentacao(a_id)
            txt_g, pares_g = apresentacao(g)
            fg = next((f for f in fatos if g in (f.origem, f.destino)), None)
            parte_a = " ".join(x for x in (txt_a, _txt_cits(pares_a)) if x)
            parte_g = " ".join(x for x in (txt_g, _txt_cits(pares_g)) if x)
            add(Conclusao(f"{parte_a}, e {parte_g}, são pessoas diferentes no texto.", citacoes=pares_a + pares_g,
                          relacoes=[fg.chave] if fg else [], tipo="distincao", entidades=(a_id, g)))
            if tem["filho_de"] and alvo and alvo[0] != a_id:
                fem = any(f.relacao == "FILIA_DE" and f.origem == alvo[0] for f in fatos)
                add(Conclusao(f"Que {N(alvo[0])} seja {'filha' if fem else 'filho'} de {N(a_id)}: o texto não diz.",
                              negativa=True))

    # idade ao gerar
    if tem["idade"] or (tem["viveu"] and tem["gerou"]):
        for f in fatos:
            if f.relacao == "GENUIT" and f.origem in alvo and f.atributos.get("idade_ao_gerar") \
                    and (len(alvo) < 2 or f.destino in alvo):
                ev = f.atributos.get("idade_ao_gerar_evidencia") or f.evidencias[0]
                # (2026-12-10) o versículo da ocorrência que traz a idade, não o 1º (Arphaxad: 10:24 sem idade × 11:12)
                ref = next((r for r, e in zip(f.referencias, f.evidencias) if e in ev or ev in e), f.referencias[0])
                pares = por_versiculo([(ref, ev)])
                add(Conclusao(f"{N(f.origem)} gerou {N(f.destino)} aos {f.atributos['idade_ao_gerar']} anos "
                              f"{_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave]))

    # duração da vida
    for x in alvo:
        for a in getattr(ents.get(x), "atributos", []):
            # (2026-12-10) intervalo versículo a versículo (Noé 9:28-29 saía «[citação não conferida]»)
            pares = por_versiculo(list(zip(a.referencias, a.evidencias))[:1])
            if a.nome == "duracao_vida" and tem["viveu"] and not tem["gerou"] and a.fato:
                pares, anc = nome_na_citacao(pares, formas_no(x), versiculos_fn, so_em=so_em_no(x), ident=x)
                add(Conclusao(f"{N(x)} viveu {a.valor} anos {_txt_cits(pares)}{txt_ancora(anc, N(x))}.",
                              citacoes=pares + ([anc] if anc else [])))

    # morte e sepultamento: primeiro o que a narração registra, depois a fala, por último o que falta
    negativas_lugar = set()
    if tem["morte"]:
        for x in alvo:
            n_antes = len(out)
            e = ents.get(x)
            mortes = [a for a in getattr(e, "atributos", []) if a.nome == "morte"]
            sepult = [f for f in fatos if f.relacao == "SEPULTUS_IN" and f.origem == x and f.fato]
            lugares = [f for f in fatos if f.relacao == "MORTUUS_IN" and f.origem == x]
            narrada = [a for a in mortes if a.fato]
            sepult_fala = [f for f in fatos if f.relacao == "SEPULTUS_IN" and f.origem == x and f.fato is False]
            # só a pergunta SÓ pelo sepultamento (não «Onde X morreu e foi sepultado?», a pergunta-modelo do perfil)
            sep_q = (bool(PERGUNTA_SEPULTAMENTO.search(p)) and not re.search(r"morr|morte|falec", p, re.I)
                     and bool(sepult or sepult_fala))
            if sep_q:
                # (2026-12-10, pedido do usuário) «Onde foi sepultada Sara?» POR CÓDIGO: cada sepultamento narrado por
                # versículo (23:19, 25:10), a fala de personagem à parte mesmo havendo narração (49:31, fala de Jacó),
                # âncoras do lugar e do falante só no rodapé (25:9, 49:29), onde fica o lugar pelo texto
                tipo_s = "sepultamento"
                # gênero: pelo grafo; sem marca no grafo, o particípio feminino literal do texto («sepulta est», 35:8
                # Débora). «sepultus est» não decide: em 25:10 e 49:31 é de outra pessoa (Abraão, Isaac)
                evs_s = " ".join(e for f in sepult + sepult_fala for e in f.evidencias)
                fem = feminino(x, fatos) or bool(re.search(r"\bsepulta\b", evs_s, re.I))
                sep = "sepultada" if fem else "sepultado"
                for f in lugares:   # a morte primeiro, pelo versículo do verbo (23:2), 23:1 só no rodapé
                    if f.fato:
                        add(_conclusao_lugar_da_morte(f, N(x), _local_pt(f, pt, ptl), tipo_s))
                # morte narrada no MESMO versículo do sepultamento (35:8, 35:19): uma frase só
                refs_sep = {r for f in sepult for r, _ in por_versiculo(f.ocorrencias_fato())}
                morte_junto = bool(narrada) and not any(l.fato for l in lugares) and \
                    {r for r, _ in por_versiculo(list(zip(narrada[0].referencias, narrada[0].evidencias)))} <= refs_sep
                if narrada and not any(l.fato for l in lugares) and not morte_junto:
                    pares = por_versiculo(list(zip(narrada[0].referencias, narrada[0].evidencias))[:1])
                    pares, anc = nome_na_citacao(pares, formas_no(x), versiculos_fn, so_em=so_em_no(x), ident=x)
                    add(Conclusao(f"A narração registra a morte de {N(x)} {_txt_cits(pares)}"
                                  f"{txt_ancora(anc, N(x))}.", citacoes=pares + ([anc] if anc else []), tipo=tipo_s))
                for f in sepult:
                    ident = f.atributos.get("identificacao")
                    pares, ancs = [], []
                    for r, e in por_versiculo(f.ocorrencias_fato()):
                        if ident and ident not in e and not pares:
                            e = f"{e}, {ident}"
                        pares.append((r, e))
                        a = _ancora_do_lugar(f, r, e)
                        if a and a not in ancs:
                            ancs.append(a)
                    o_que = f"a morte de {N(x)} e que {'ela' if fem else 'ele'} foi" if morte_junto else \
                        f"que {N(x)} foi"
                    add(Conclusao(f"A narração registra {o_que} {sep} {_local_pt(f, pt, ptl)} "
                                  f"{_txt_cits(pares)}.", citacoes=pares + ancs, relacoes=[f.chave], tipo=tipo_s,
                                  ancoras=[r for r, _ in ancs]))
                for f in sepult + sepult_fala:
                    # relação toda em fala: ocorrencias_fato() devolve todas, e todas são fala
                    de_fato = set() if f.fato is False else set(por_versiculo(f.ocorrencias_fato()))
                    fala = [pr for pr in por_versiculo(list(zip(f.referencias, f.evidencias))) if pr not in de_fato]
                    if not fala:
                        continue
                    falante = f.atributos.get("falante")
                    quem = f"Segundo a fala de {N(falante)}" if falante else "Numa fala de personagem"
                    ancs = [a for r, e in fala if (a := _ancora_do_lugar(f, r, e))]
                    ancs += [a for a in ancoras_da_fala(fala) if a not in ancs]
                    add(Conclusao(f"{quem} (não é narração), {N(x)} foi {sep} {_local_pt(f, pt, ptl)} "
                                  f"{_txt_cits(fala)}.", citacoes=fala + ancs, relacoes=[f.chave], tipo=tipo_s,
                                  ancoras=[r for r, _ in ancs]))
                for d in dict.fromkeys(f.destino for f in sepult + sepult_fala):
                    if d in LOCALIZACAO_PELO_TEXTO:
                        onde, cits_l = LOCALIZACAO_PELO_TEXTO[d]
                        art = ARTIGO_LUGAR.get(d)
                        add(Conclusao(f"Onde fica, pelo texto: {(art + ' ') if art else ''}{nome(d, pt)} "
                                      f"{justificativa_pt(onde, N)} "
                                      f"{_txt_cits(cits_l)}.", citacoes=list(cits_l), tipo=tipo_s))
            elif sepult:
                f = sepult[0]
                ref, ev = (f.ocorrencias_fato() or list(zip(f.referencias, f.evidencias)))[0]   # só narração
                ident = f.atributos.get("identificacao")
                pares = por_versiculo([(ref, f"{ev}, {ident}" if ident and ident not in ev else ev)])
                o_que = "a morte de {} e o sepultamento".format(N(x)) if narrada else f"o sepultamento de {N(x)}"
                anc = None
                if narrada:   # cita também o versículo da morte, se for outro (25:8 morte × 25:9 sepultamento)
                    morte = por_versiculo(list(zip(narrada[0].referencias, narrada[0].evidencias))[:1])
                    refs = {r for r, _ in pares}
                    # (2026-12-04) a morte com o nome da pessoa (ou âncora marcada), como na linha só da morte
                    morte, anc = nome_na_citacao([m for m in morte if m[0] not in refs], formas_no(x), versiculos_fn,
                                                  so_em=so_em_no(x), ident=x)
                    pares = morte + pares
                relato = RELATO_DA_MORTE.get(x, []) if narrada else []   # (2026-12-17) só rodapé: 35:16-18
                add(Conclusao(f"A narração registra {o_que} {_local_pt(f, pt, ptl)} {_txt_cits(pares)}"
                              f"{txt_ancora(anc, N(x))}.", citacoes=pares + ([anc] if anc else []) + relato,
                              relacoes=[f.chave], ancoras=[r for r, _ in relato]))
            elif narrada and (narrada[0].detalhes or {}).get("agentes"):
                # (v20) morte por ação de outro: quem matou e o lugar literal, dos detalhes do atributo no grafo
                add(conclusao_morte_por_acao(x, narrada[0], N))
                if PERGUNTA_MORTE.search(p) and not re.search(r"sepult|enterr", p, re.I):
                    for fl in FALAS_SOBRE_A_MORTE.get(x, []):
                        add(Conclusao(f"Segundo a {fala_de(fl['falante'], N)} (não é narração), "
                                      f"{fl['frase'].replace('Caim', N('Cain')).replace('Abel', N('Abel'))} "
                                      f"{_txt_cits([(fl['ref'], fl['trecho'])])}.",
                                      citacoes=[(fl["ref"], fl["trecho"])] + fl["ancoras"],
                                      ancoras=[r for r, _ in fl["ancoras"]]))
            elif narrada:
                pares = por_versiculo(list(zip(narrada[0].referencias, narrada[0].evidencias))[:1])
                pares, anc = nome_na_citacao(pares, formas_no(x), versiculos_fn, so_em=so_em_no(x), ident=x)
                add(Conclusao(f"A narração registra a morte de {N(x)} {_txt_cits(pares)}{txt_ancora(anc, N(x))}.",
                              citacoes=pares + ([anc] if anc else [])))
            if not sepult and not sep_q:
                # sepultamento só em fala de personagem (patriarcas, 2026-11-17: Isaac, Rebecca, Lia em 49:31)
                for f in sepult_fala:
                    pares = _principal(f, _cits(f))
                    falante = f.atributos.get("falante")
                    quem = f"Segundo a fala de {N(falante)}" if falante else "Numa fala de personagem"
                    sep = "sepultada" if feminino(x, fatos) else "sepultado"
                    ancs = ancoras_da_fala(pares)
                    add(Conclusao(f"{quem} (não é narração), {N(x)} foi {sep} {_local_pt(f, pt, ptl)} "
                                  f"{_txt_cits(pares)}.", citacoes=pares + ancs, relacoes=[f.chave],
                                  ancoras=[r for r, _ in ancs]))
            for f in lugares:
                if f.fato:
                    if not sep_q:   # (no sepultamento, já dita no início)
                        add(_conclusao_lugar_da_morte(f, N(x), _local_pt(f, pt, ptl)))
                elif (x, f.referencias[0]) in FALAS_DA_MORTE and len(f.referencias) == 1:
                    # (2026-12-17) 48:7: «fala de Jacob», o que a fala diz do lugar, âncoras do falante no rodapé
                    fm = FALAS_DA_MORTE[(x, f.referencias[0])]
                    pares = [(f.referencias[0], fm["trecho"])] + fm["ancoras"]
                    add(Conclusao(f"Segundo a fala de {N(fm['falante'])} (não é narração), {N(x)} morreu "
                                  f"{justificativa_pt(fm['onde'], N)} {_txt_cits(pares[:1])}.", citacoes=pares,
                                  relacoes=[f.chave], ancoras=[r for r, _ in fm["ancoras"]]))
                else:
                    add(Conclusao(f"Numa fala de personagem (não é narração), diz-se que {N(x)} morreu na "
                                  f"{N(f.destino)} {_txt_cits(_cits(f))}." if N(f.destino)[:1].islower() else
                                  f"Numa fala de personagem (não é narração), diz-se que {N(x)} morreu "
                                  f"{lugar_com('em', f.destino, pt)} {_txt_cits(_cits(f))}.", citacoes=_cits(f), relacoes=[f.chave]))
            if not lugares:
                for a in mortes:
                    if not a.fato:
                        pares = list(zip(a.referencias, a.evidencias))[:1]
                        add(Conclusao(f"A morte de {N(x)} também é mencionada numa fala de personagem (não é "
                                      f"narração) {_txt_cits(pares)}.", citacoes=pares))
            # (2026-11-17) só se a pergunta é sobre a MORTE (não sobre o sepultamento) e uma vez por pessoa: renomeação
            # (Sarai/Sara, Abram/Abraham) com lugar de morte registrado não gera negativa
            mesmo = {x} | {i for f in fatos if f.relacao == "RENAMED" and x in (f.origem, f.destino)
                           for i in (f.origem, f.destino)}
            # (v20) morte por ação de outro com o lugar literal no grafo (4:8 «in agro», 34:25 «ingressi sunt urbem»)
            com_lugar = any(f.relacao == "MORTUUS_IN" and f.fato and f.origem in mesmo for f in fatos) or any(
                (a.detalhes or {}).get("lugar_literal") in LUGAR_DA_MORTE_PT for a in narrada)
            # (2026-12-17, pedido do usuário) o texto situa a morte quando a narra no MESMO versículo do sepultamento
            # narrado com lugar (35:19 Raquel, 35:8 Débora): diz-se o que o texto diz, sem a negativa
            refs_sep_n = {r for f in sepult for r, _ in por_versiculo(f.ocorrencias_fato())}
            if narrada and refs_sep_n and {r for r, _ in por_versiculo(
                    list(zip(narrada[0].referencias, narrada[0].evidencias)))} <= refs_sep_n:
                com_lugar = True
            if (tem["onde"] and e and not com_lugar and re.search(r"morr|morte|falec", p, re.I)
                    and not (mesmo - {x}) & negativas_lugar):
                negativas_lugar.add(x)
                add(Conclusao(f"O lugar exato da morte de {N(x)}: a narração não o registra como fato.", negativa=True))
            # (2026-12-17, pedido do usuário) pergunta pela MORTE: as linhas desta pessoa respondem por código (tipo
            # "morte"); a do sepultamento (sep_q) já tem tipo próprio
            if PERGUNTA_MORTE.search(p) and not sep_q:
                for c in out[n_antes:]:
                    if not c.tipo:
                        c.tipo = "morte"

    # quem foi sepultado num LUGAR mencionado (2026-11-17: «Quem foi sepultado na caverna dupla / em Macpela?»):
    # primeiro a narração, na ordem do texto; depois quem só aparece em fala de personagem, com o falante
    if tem["morte"]:
        for x in ids_mencionados:
            sep = [f for f in fatos if f.relacao == "SEPULTUS_IN" and f.destino == x]
            if not sep:
                continue
            narr = sorted((f for f in sep if f.fato), key=lambda f: _ordem(f.ocorrencias_fato()[0][0]))
            if narr:
                pares = [_principal(f, por_versiculo(f.ocorrencias_fato()))[0] for f in narr]
                lista = ", ".join(f"{N(f.origem)} ({ref_curta(r)})" for f, (r, _) in zip(narr, pares))
                add(Conclusao(f"Sepultados {_local_pt(narr[0], pt, ptl)} segundo a narração: {lista} "
                              f"{_txt_cits(pares)}.", citacoes=pares, relacoes=[f.chave for f in narr],
                              tipo="sepultamento"))
            fala = [f for f in sep if f.fato is False]
            if fala:
                # a evidência mais longa da mesma fala cobre todos os nomes (49:31: «… ibi et Lia condita jacet»)
                pares = [max((c for f in fala for c in _cits(f)), key=lambda c: len(c[1]))]
                # (2026-12-10) com os trechos cortados na oração do nome (TRECHOS_ATE_O_FIM_DA_FRASE), o trecho que
                # cobre todos os nomes: da 1ª à última oração, dentro da evidência crua mais longa do mesmo versículo
                ref0 = pares[0][0]
                cru = max((e for f in fala for r, e in zip(f.referencias, f.evidencias) if r == ref0), key=len,
                          default="")
                pos = [(cru.find(e), cru.find(e) + len(e)) for f in fala for r, e in _cits(f)
                       if r == ref0 and cru.find(e) >= 0]
                if pos:
                    pares = [(ref0, cru[min(a for a, _ in pos):max(b for _, b in pos)])]
                falante = fala[0].atributos.get("falante")
                quem = f"Segundo a fala de {N(falante)}" if falante else "Numa fala de personagem"
                ancs = ancoras_da_fala(pares)
                add(Conclusao(f"{quem} (não é narração), também foram sepultados {_local_pt(fala[0], pt, ptl)}: "
                              f"{', '.join(N(f.origem) for f in fala)} {_txt_cits(pares)}.",
                              citacoes=pares + ancs, relacoes=[f.chave for f in fala], tipo="sepultamento",
                              ancoras=[r for r, _ in ancs]))

    # residência e deslocamento
    if tem["habitou"]:
        for f in fatos:
            if f.relacao in ("HABITAVIT_IN", "MIGRAVIT_AD", "MIGRAVIT_DE") and f.origem in alvo:
                verbo, prep = {"HABITAVIT_IN": ("habitou", "em"), "MIGRAVIT_AD": ("foi", "para"),
                               "MIGRAVIT_DE": ("saiu", "de")}[f.relacao]
                marca = "" if f.fato is not False else " (numa fala de personagem, não narração)"
                add(Conclusao(f"{N(f.origem)} {verbo} {lugar_com(prep, f.destino, pt)}{marca} "
                              f"{_txt_cits(_com_pontas(f, _cits(f)))}.", citacoes=_cits(f), relacoes=[f.chave]))

    # criação
    if tem["criou"]:
        criados_mencionados = [i for i in ids_mencionados if any(f.relacao == "CREATED" and f.destino == i
                                                                 for f in fatos)]
        if criados_mencionados:
            # pergunta sobre uma criatura ("Quem criou o céu?"): criações citadas pela mesma evidência numa só frase
            por_ev = {}
            for f in fatos:
                if f.relacao == "CREATED" and f.destino in criados_mencionados:
                    por_ev.setdefault((f.origem,) + tuple(f.ocorrencias_fato()[:1]), []).append(f)
            for (origem, *pares), fs in por_ev.items():
                pares = por_versiculo(pares)
                add(Conclusao(f"{N(origem)} criou {' e '.join(NG(f.destino) for f in fs)} {_txt_cits(pares)}.",
                              citacoes=pares, relacoes=[f.chave for f in fs]))
        elif not ids_mencionados or ids_mencionados == ["Deus"]:
            # "O que Deus criou?" (decisão 3): agrupado por verbo, na ordem do texto, ordens à parte, aviso
            for c in conclusoes_criacao(fatos, NG):
                add(c)
    # só conclusões que envolvem as entidades da pergunta (2026-11-14): positiva sustentada por relações em que nenhuma
    # ponta é entidade da pergunta (ou homônimo/expansão dela) sai
    da_pergunta = set(ids_mencionados) | grupo | {lx for _, lx in lexico_so}
    bases = {str(i).split("@")[0] for i in da_pergunta}
    if da_pergunta:   # pergunta sem nome nenhum ("O que foi criado?"): nada a filtrar
        out = [c for c in out if c.negativa or not c.relacoes
               or any(i in da_pergunta or str(i).split("@")[0] in bases for r in c.relacoes for i in (r[0], r[2]))]
    # o que a narração registra vem antes; avisos depois; o que falta, por último
    return ([c for c in out if not c.negativa and c.tipo != "aviso"] + [c for c in out if c.tipo == "aviso"]
            + [c for c in out if c.negativa])


def irmandades(ids, fatos, N):
    """FRATER_DE/SOROR_DE das pessoas (perfil e intenção «irmãos»). Irmandade SÓ EM FALA (v18, D-V5: 12:13, 20:2,
    20:12, 26:7) sai marcada com o falante («Segundo a fala de …», que o perfil põe em «Em falas de personagens»), com a
    contestação literal da narração quando o atributo a traz (26:9). Achado de 2026-11-26: o perfil a punha em «Pais e
    irmãos» como narração."""
    out = []
    ordem = lambda f: (_ordem(f.referencias[0]) if f.referencias else (999, 0), len(f.evidencias[0]) if f.evidencias else 0)
    for f in sorted(fatos, key=ordem):   # na ordem do texto (14:13: Escol antes de Aner)
        if f.relacao in ("FRATER_DE", "SOROR_DE") and (f.origem in ids or f.destino in ids):
            rel = "irmão" if f.relacao == "FRATER_DE" else "irmã"
            if f.fato is False:
                pares = [(r, FALAS_DESDE_A_INTRODUCAO.get((r, e), e)) for r, e in zip(f.referencias, f.evidencias)]
                falante = f.atributos.get("falante")
                frase = (f"Segundo a fala de {N(falante) if falante else 'personagem'} (não é narração), {N(f.origem)} é "
                         f"{rel} de {N(f.destino)} {_txt_cits(pares)}")
                contest = (f.atributos.get("referencia_contestacao"), f.atributos.get("evidencia_contestacao"))
                if all(contest):
                    frase += f"; a narração desmente {_txt_cits([contest])}"
                    pares = pares + [contest]
                out.append(Conclusao(frase + ".", citacoes=pares, relacoes=[f.chave]))
                continue
            pares = _principal(f, _cits(f))
            out.append(Conclusao(f"{N(f.origem)} é {rel} de {N(f.destino)} {_txt_cits(pares)}.", citacoes=pares,
                                 relacoes=[f.chave]))
    return out


def _ordem(ref):
    n = re.findall(r"\d+", ref)
    return (int(n[0]), int(n[1])) if len(n) >= 2 else (0, 0)


def eh_pergunta_de_criacao(conclusoes):
    """A pergunta é o inventário da criação («O que Deus criou?»): há conclusões por verbo (tipo "criacao")."""
    return any(c.tipo == "criacao" for c in conclusoes)


def resposta_criacao(conclusoes):
    """Corpo da resposta de «O que Deus criou?» montado POR CÓDIGO (sem LLM; teste real de 2026-11-14: o modelo copiou
    só o grupo «creavit»): uma linha por verbo, na ordem do texto, depois as ordens («Fiat lux») e, por último, o aviso."""
    grupos = [c.frase for c in conclusoes if c.tipo == "criacao"]
    ordens = [c.frase for c in conclusoes if c.tipo == "ordem"]
    outros = [c.frase for c in conclusoes if c.tipo in ("aparecimento", "exortacao", "aviso")]
    linhas = ["Segundo o texto da Vulgata (Gênesis 1–50), agrupado pelo verbo latino de cada criação, na ordem do "
              "texto:", ""]
    linhas += [f"- {g}" for g in grupos]
    if ordens:   # ordens criadoras (fala divina), também por verbo e na ordem do texto (decisão de 2026-11-14)
        linhas += ["", "Ordens faladas de Deus (fala divina; não são a narração acima), por verbo, na ordem do texto:",
                   ""] + [f"- {o}" for o in ordens]
    for frase in outros:   # parágrafos separados (Markdown junta linhas coladas)
        linhas += ["", frase]
    return "\n".join(linhas)


def com_inferencias(resposta, conclusoes):
    """Notas de inferência (tipo "inferencia") entram no corpo POR CÓDIGO quando a resposta não as traz literalmente
    (teste real de 2026-11-14: o modelo omitia «provavelmente José» e «provável Lia»): cada uma num parágrafo próprio,
    já marcada como inferência do contexto, depois do texto do modelo. -> (resposta, [frases acrescentadas])"""
    novas = [c.frase for c in conclusoes if c.tipo == "inferencia" and c.frase not in resposta]
    for frase in novas:
        resposta = resposta.rstrip() + "\n\n" + frase
    return resposta, novas


def evidencias_por_versiculo(contexto):
    """{ref 'Genesis C:V': trecho literal} a partir SÓ da evidência do grafo: citações das conclusões e ocorrências dos
    fatos do contexto, cortadas por versículo (por_versiculo). Só trechos literais no versículo do contexto; o 1º vence."""
    from consulta.verificador import literal_em
    mapa = {}
    # (2026-11-19) versículo sustentado só por fala de personagem fica fora: o trecho dele entra marcado como fala
    # (falas_por_versiculo); relação inteira em fala (fato False) também
    so_fala = set(getattr(contexto, "refs_so_fala", set()) or set())
    pares = [par for c in getattr(contexto, "conclusoes", []) for par in c.citacoes if par[0] not in so_fala]
    for f in getattr(contexto, "fatos", []):
        if f.fato is not False:
            pares += por_versiculo(f.ocorrencias_fato() if f.fato else list(zip(f.referencias, f.evidencias)))
    for ref, ev in pares:
        texto = contexto.versiculos.get(ref)
        if ref and ev and ref not in mapa and texto and literal_em(ev, texto):
            mapa[ref] = ev
    return mapa


def _refs_sem_trecho(resposta):
    """[(match REF, [refs 'Genesis C:V'])] das referências do corpo sem trecho latino: nenhuma citação «…» atribuída a
    elas pela regra do verificador (citação depois da referência, na mesma frase, até 60 caracteres antes) nem logo
    antes delas («…» (Gn 41:51))."""
    from consulta.verificador import CITACAO, REF, _refs_em
    refs = list(REF.finditer(resposta))
    cobertas = set()
    for m in CITACAO.finditer(resposta):
        ini = max(0, m.start() - 60)
        ultimas = [r for r in refs if ini <= r.start() and r.end() <= m.start()]
        if ultimas and not re.search(r"[.!?]\s|\)", resposta[ultimas[-1].end():m.start()]):
            cobertas.add(ultimas[-1].start())
        seguinte = next((r for r in refs if r.start() >= m.end()), None)
        if seguinte and re.fullmatch(r"\s*\(?\s*", resposta[m.end():seguinte.start()]):
            cobertas.add(seguinte.start())
    return [(r, _refs_em(r.group(0))[0]) for r in refs if r.start() not in cobertas]


def falas_por_versiculo(contexto):
    """{ref 'Genesis C:V': (trecho literal, falante exibido | None)} das ocorrências EM FALA de personagem dos fatos do
    contexto (decisão do usuário, 2026-11-19: 14:19, fala de Melquisedeque): a relação inteira em fala (fato False) e
    a parte em fala de uma relação mista (referências fora de referencias_fato). O trecho de cada versículo é a
    evidência da relação que é literal NAQUELE versículo (as listas referencias/evidencias podem desalinhar)."""
    from consulta.verificador import literal_em
    nomes = getattr(contexto, "nomes_falantes", {}) or {}
    mapa = {}
    for f in getattr(contexto, "fatos", []):
        if f.fato is False:
            refs = f.referencias
        elif f.fato and f.referencias_fato:
            refs = [r for r in f.referencias if r not in set(f.referencias_fato)]
        else:
            continue
        falante = f.atributos.get("falante")
        for ref in refs:
            texto = contexto.versiculos.get(ref)
            if ref in mapa or not texto:
                continue
            ev = next((e for _, e in por_versiculo([(ref, e) for e in f.evidencias]) if e and literal_em(e, texto)),
                      None)
            if ev:
                mapa[ref] = (ev, nomes.get(falante) or (nome(falante) if falante else None))
    return mapa


def _trecho_de_fala(ev, falante):
    return f"segundo a fala de {falante}" if falante else "numa fala de personagem", ev


def refs_sem_evidencia(resposta, contexto):
    """Versículos citados no corpo sem trecho latino E sem evidência do grafo para inserir (a guarda pede nova
    tentativa só nesse caso; com evidência — de fato ou de fala marcada —, com_trechos insere o trecho por código)."""
    mapa, falas = evidencias_por_versiculo(contexto), falas_por_versiculo(contexto)
    return list(dict.fromkeys(r for _, grupo in _refs_sem_trecho(resposta) for r in grupo
                              if r not in mapa and r not in falas))


def com_trechos(resposta, contexto):
    """Referência sem trecho latino no corpo («conforme registrado em Gn 41:50 e Gn 46:20», teste real de 2026-11-14):
    o CÓDIGO insere o trecho literal do versículo a partir da evidência do grafo (como a nota de inferência,
    2026-11-16). «Gn 41:50» -> «Gn 41:50 («…»)»; dentro de parênteses «(Gn 41:50)» -> «(Gn 41:50: «…»)»; intervalo ->
    um trecho por versículo com evidência. Versículo só com evidência EM FALA (2026-11-19, 14:19): o trecho entra
    marcado como fala — «Gn 14:19 (segundo a fala de Melquisedeque: «…»)». -> (resposta, [refs completadas])"""
    mapa, falas = evidencias_por_versiculo(contexto), falas_por_versiculo(contexto)

    def trecho(r, sep):   # sep: ": " depois da referência (lista/parênteses) ou "" (logo depois de « (»)
        if r in mapa:
            return f"«{mapa[r]}»"
        quem, ev = _trecho_de_fala(*falas[r])
        return f"{quem}{sep}«{ev}»"

    saida, ultimo, feitas = [], 0, []
    for m, grupo in _refs_sem_trecho(resposta):
        com_ev = [r for r in grupo if r in mapa or r in falas]
        if not com_ev:
            continue
        if len(grupo) == 1:
            dentro = resposta[m.end():m.end() + 1] == ")"
            if grupo[0] in mapa:
                inserir = f": «{mapa[grupo[0]]}»" if dentro else f" («{mapa[grupo[0]]}»)"
            else:
                inserir = f": {trecho(grupo[0], ', ')}" if dentro else f" ({trecho(grupo[0], ': ')})"
        else:
            inserir = " (" + "; ".join(f"{ref_curta(r)}: {trecho(r, ', ')}" for r in com_ev) + ")"
        saida.append(resposta[ultimo:m.end()] + inserir)
        ultimo = m.end()
        feitas += com_ev
    saida.append(resposta[ultimo:])
    return "".join(saida), feitas


def tem_inferencia(conclusoes):
    return any(c.tipo == "inferencia" for c in conclusoes)


def tem_parentesco(conclusoes):
    """Pergunta de cônjuge/servidão/pai/mãe/filhos (2026-11-17): a resposta sai inteira por código, das conclusões."""
    return any(c.tipo == "parentesco" for c in conclusoes)


def _positiva_de_nomeacao(c):
    return c.tipo == "nomeacao" and not c.negativa and c.citacoes


def explicar_e_ordenar_nomeacoes(conclusoes, versiculos):
    """(teste real do v17, 2026-11-20) Nomeações na ordem do texto — versículo e, dentro dele, a posição do trecho (35:18:
    Raquel/«Benomi» antes de «pater vero appellavit eum Benjamin») — e o sentido que o próprio texto dá logo depois do
    nome («, id est, Filius dextræ»), no mesmo formato do nome_dado: «(o texto explica: «…»)». Só a consulta: o trecho é
    o literal do versículo. versiculos: refs -> {ref: texto}."""
    idx = [i for i, c in enumerate(conclusoes) if _positiva_de_nomeacao(c)]
    if not idx:
        return conclusoes
    textos = versiculos(sorted({r for i in idx for r, _ in conclusoes[i].citacoes})) or {}
    for i in idx:
        c = conclusoes[i]
        if "o texto explica" in c.frase:
            continue
        for r, e in c.citacoes:
            t = textos.get(r, "")
            pos = t.find(e)
            m = re.match(r",\s*id est,\s*([^.;:]+)", t[pos + len(e):]) if pos >= 0 else None
            if m and cit(r, e) in c.frase:
                c.frase = c.frase.replace(cit(r, e), f"(o texto explica: «{m.group(1).strip(' ,')}») {cit(r, e)}", 1)
                break

    def chave(c):
        r, e = c.citacoes[0]
        pos = textos.get(r, "").find(e)
        return (_ordem(r), pos if pos >= 0 else 10 ** 6)
    ordenadas = sorted((conclusoes[i] for i in idx), key=chave)
    for i, c in zip(idx, ordenadas):
        conclusoes[i] = c
    return conclusoes


def tem_morte(conclusoes):
    """(2026-12-17, pedido do usuário) «Onde morreu X?»: há ao menos uma linha positiva sobre a morte -> por código."""
    return any(c.tipo == "morte" and not c.negativa for c in conclusoes)


def tem_sepultamento(conclusoes):
    """«Quem foi sepultado na dupla caverna?» (teste real, 2026-12-03: o modelo copiava a forma da pergunta, «caverna
    dupla», e a conclusão dizia «dupla caverna»): resposta inteira por código, com o nome exibido do nó."""
    return any(c.tipo == "sepultamento" for c in conclusoes)


def tem_nomeacao(conclusoes):
    """Pergunta de nomeação com conclusões (teste real do v17, 2026-11-20: «Quem deu o nome a Benjamin?» ia ao modelo,
    a guarda rejeitou duas vezes e saiu a reserva com trechos irrelevantes): resposta inteira por código."""
    return any(c.tipo == "nomeacao" for c in conclusoes)


# citação mínima = a oração (teste real do v17, 2026-11-20: Aser «Peperit», 30:12): trecho com menos de 3 palavras se
# estende, no texto do versículo, até a pontuação forte mais próxima de cada lado
MIN_PALAVRAS_CITACAO = 3
_FIM_ORACAO = ".;:?!"


def oracao_do_trecho(texto_verso, evidencia):
    """A oração do versículo que contém a evidência (ou a própria evidência, se não a achar)."""
    m = re.search(r"(?<!\w)" + re.escape(evidencia) + r"(?!\w)", texto_verso or "")
    if not m:
        return evidencia
    ini = max(texto_verso.rfind(ch, 0, m.start()) for ch in _FIM_ORACAO) + 1
    fins = [i for i in (texto_verso.find(ch, m.end()) for ch in _FIM_ORACAO) if i >= 0]
    fim = min(fins) if fins else len(texto_verso)
    return texto_verso[ini:fim].strip(" ,") or evidencia


def completar_oracoes(conclusoes, versiculos):
    """Troca, na frase e nas citações, todo trecho curto (< MIN_PALAVRAS_CITACAO palavras) pela oração inteira.
    versiculos: refs -> {ref: texto}."""
    curtos = {r for c in conclusoes for r, e in c.citacoes if len(e.split()) < MIN_PALAVRAS_CITACAO}
    if not curtos:
        return conclusoes
    textos = versiculos(sorted(curtos)) or {}
    for c in conclusoes:
        novas = []
        for r, e in c.citacoes:
            if len(e.split()) < MIN_PALAVRAS_CITACAO and textos.get(r):
                o = oracao_do_trecho(textos[r], e)
                if o != e:
                    c.frase = c.frase.replace(cit(r, e), cit(r, o))
                    e = o
            novas.append((r, e))
        c.citacoes = novas
    return conclusoes


def resposta_inferencia(conclusoes):
    """Corpo montado POR CÓDIGO, sem LLM, quando a pergunta é por uma relação que o grafo não tem e há nota de inferência
    (decisão do usuário, 2026-11-17; teste real do v13: em «Quem é a mãe de Perez?» o modelo atribuiu 38:24 à «fala de
    Judá», afirmou «Thamar concebeu Perez» e se contradisse). Ordem: o que o texto registra, o que não diz, a nota."""
    registra = [c.frase for c in conclusoes if not c.negativa and c.tipo != "inferencia"]
    nao_diz = [c.frase for c in conclusoes if c.negativa]
    notas = [c.frase for c in conclusoes if c.tipo == "inferencia"]
    linhas = []
    if registra:
        linhas += ["O que o texto registra:", ""] + [f"- {f}" for f in registra] + [""]
    if nao_diz:
        linhas += ["O que o texto não diz:", ""] + [f"- {f}" for f in nao_diz] + [""]
    for n in notas:   # parágrafos próprios, já marcados como inferência
        linhas += [n, ""]
    return "\n".join(linhas).rstrip() + "\n"


# Reserva e ajuda por código (decisões sobre PROPOSTA_USO_REAL.md, 2026-11-19, item 5): a reserva nunca é só a frase
# «Não há conclusão pré-calculada…» — mostra o que o grafo e a busca encontraram
INTRO_RESERVA = "Não consegui formular uma resposta verificada. Isto é o que o grafo e a busca encontraram:"
SEM_NADA = "Não encontrei nada sobre esta pergunta no grafo nem na busca (Gênesis 1–50, Vulgata Clementina)."
AJUDA = ("Faça uma pergunta sobre Gênesis 1–50 (Vulgata Clementina). Exemplos:\n\n"
         "- Quem foi Isaac?\n- Quem são os filhos de Abraão?\n- Quem deu o nome a Gad?\n- Onde Raquel foi sepultada?\n"
         "- O que Deus criou?\n- abra Gênesis 21:3 (ou um intervalo: Gênesis 21:1-3)")
SECOES_RESERVA = (("Fatos narrados", "O que o grafo registra (narração):"),
                  ("Fala divina", "Fala divina (Deus declara ou ordena):"),
                  ("Falas de personagens", "Em falas de personagens (não é narração):"))


def resposta_reserva(contexto, versos_trechos=(), max_fatos=10, extra=()):
    """Resposta de reserva POR CÓDIGO (a guarda rejeitou as duas tentativas do modelo): uma frase honesta; as
    conclusões, se houver; senão até max_fatos fatos do contexto por seção (narração, fala divina e falas de
    personagens separadas); depois os versículos dos trechos da busca [(ref, texto latino)]; extra: parágrafos
    finais (sugestão de nome não reconhecido)."""
    linhas = [INTRO_RESERVA, ""]
    conclusoes = list(getattr(contexto, "conclusoes", []))
    achou = False
    if conclusoes:
        linhas += ["Segundo o texto da Vulgata (conclusões do grafo):"] + [f"- {c.frase}" for c in conclusoes] + [""]
        achou = True
    else:
        secoes, n = getattr(contexto, "secoes", {}) or {}, 0
        for secao, titulo in SECOES_RESERVA:
            itens = (secoes.get(secao) or [])[:max(0, max_fatos - n)]
            if itens:
                linhas += [titulo] + [f"- {x}" for x in itens] + [""]
                n += len(itens)
                achou = True
    if versos_trechos:
        linhas += ["Trechos encontrados pela busca (texto latino da Vulgata):"] + \
            [f"- {ref_curta(r)}: «{t}»" for r, t in versos_trechos] + [""]
        achou = True
    if not achou:
        linhas = [SEM_NADA, ""]
    for e in extra:
        linhas += [e, ""]
    return "\n".join(linhas).rstrip() + "\n"


def resposta_so_com_conclusoes(conclusoes):
    """Resposta de reserva (guarda falhou duas vezes): só as conclusões, com as citações (positivas primeiro)."""
    if not conclusoes:
        return ("Não há conclusão pré-calculada no grafo para esta pergunta; consulte os versículos citados no contexto.")
    return "Segundo o texto da Vulgata (conclusões do grafo):\n" + "\n".join(f"- {c.frase}" for c in conclusoes)
