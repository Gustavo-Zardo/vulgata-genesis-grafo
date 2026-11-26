"""Nomes da pergunta -> nós do grafo (PLANO_FASE_CONSULTA.md 2.2; decisão (a) de 2026-11-10).

1. apelidos em português (consulta/apelidos_pt.json; só camada de consulta, nunca no grafo), multipalavra primeiro;
   nomes próprios só casam escritos com maiúscula ("exige_maiuscula");
2. formas latinas pelo léxico automático (tools/lexico.py): "Rachel", "Hevam", "Israël" -> id base -> todos os nós
   com essa base (homônimos entram todos e a resposta os separa).
"""

import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from consulta.caminhos import dado  # noqa: E402

APELIDOS = dado("consulta/apelidos_pt.json", "consulta/apelidos_pt.json")
GLOSAS = dado("consulta/glosas_pt.json", "consulta/glosas_pt.json")
PALAVRA = re.compile(r"[A-Za-zÀ-ÿæœÆŒ]+")


@dataclass
class Mencao:
    forma: str
    ids: list            # nós do grafo
    origem: str          # "apelido_pt" | "latim"
    revisado: bool = True
    formas_lexico: list = field(default_factory=list)   # nomes do texto sem nó no grafo (só recuperação)


def normalizar(texto):
    s = unicodedata.normalize("NFKD", texto)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().replace("æ", "ae").replace("œ", "oe").split())


def carregar_apelidos(caminho=APELIDOS):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))["apelidos"]


def glosas_de_dados(dados):
    """glosas_pt.json -> {id: glosa, "id|ref": glosa da ocorrência} (a da ocorrência vale primeiro)."""
    out = {}
    for i, g in dados["glosas"].items():
        out[i] = g["glosa"]
        for ref, glosa in (g.get("por_referencia") or {}).items():
            out[f"{i}|{ref}"] = glosa
    return out


def carregar_glosas(caminho=GLOSAS):
    """id -> glosa em português (nós que não são pessoa nem lugar; decisão 3, 2026-11-14). Sem o arquivo: {}."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    return glosas_de_dados(dados)


# D7 (2026-11-19): «mulher de X» / «homem de X» é a relação (cônjuge), não o nó Mulier/Homo
RELACIONAIS = {"mulher", "homem"}
# «mulher de/do/da X» (X nome) ou «mulher dele/dela»; «o homem do pó» continua sendo Homo
_DE = re.compile(r"\s+(?:d[eoa]s?\s+(?P<seguinte>[A-Za-zÀ-ÿ]+)|(?P<pronome>del[ea]s?)\b)", re.I)
_CACHE_INDICE = {}


def indice_apelidos(apelidos):
    """Chave normalizada -> entrada, com as VARIANTES de grafia (D6, 2026-11-19) apontando para a entrada delas
    (sem sobrescrever uma chave existente)."""
    guardado = _CACHE_INDICE.get(id(apelidos))
    if guardado and guardado[0] is apelidos and guardado[1] == len(apelidos):
        return guardado[2]
    idx = dict(apelidos)
    for ap in apelidos.values():
        for v in ap.get("variantes", []):
            idx.setdefault(normalizar(v), ap)
    _CACHE_INDICE[id(apelidos)] = (apelidos, len(apelidos), idx)
    return idx


def _aceita(ap, trecho):
    """Maiúscula obrigatória para nomes próprios, exceto os da lista de minúsculas (D2, 2026-11-19)."""
    return not ap.get("exige_maiuscula", True) or trecho[:1].isupper() or bool(ap.get("aceita_minuscula"))


def reconhecer(pergunta, ids_grafo, apelidos=None, resolver_latim=None):
    """[Mencao] na ordem em que aparecem na pergunta (sem repetir o mesmo conjunto de ids).
    resolver_latim: forma latina -> nome base (padrão: tools/lexico.py; a Pipe do Open WebUI injeta um dicionário)."""
    if resolver_latim is None:
        from tools.lexico import no as resolver_latim
    lexico_no = resolver_latim
    apelidos = carregar_apelidos() if apelidos is None else apelidos
    por_base = {}
    for i in ids_grafo:
        por_base.setdefault(i.split("@")[0], []).append(i)
    tokens = list(PALAVRA.finditer(pergunta))
    usados, mencoes, vistos = set(), [], set()
    indice = indice_apelidos(apelidos)
    maior = max((len(k.split()) for k in indice), default=1)
    for n in range(maior, 0, -1):
        for i in range(len(tokens) - n + 1):
            if any(j in usados for j in range(i, i + n)):
                continue
            trecho = pergunta[tokens[i].start():tokens[i + n - 1].end()]
            chave = normalizar(trecho)
            ap = indice.get(chave)
            if not ap or not _aceita(ap, trecho):
                continue
            de = _DE.match(pergunta, tokens[i + n - 1].end()) if chave in RELACIONAIS else None
            if de and (de.group("pronome") or de.group("seguinte")[:1].isupper()
                       or normalizar(de.group("seguinte")) in indice):
                continue   # D7: «a mulher de Isaac», «a mulher dele»
            ids = sorted(x for x in ap["ids"] if x in ids_grafo)
            lex = list(ap.get("formas_lexico", []))
            # Gn 14 (2026-11-26): forma latina do apelido cujo nome-base JÁ tem nó no grafo carregado vira id (como no
            # ramo latino abaixo), para o apelido gerado contra a referência anterior valer com o grafo novo
            # (Melquisedeque, Mambre, Gomorra… no v19); as demais seguem só para recuperação de trechos.
            com_no = [f for f in lex if por_base.get(lexico_no(f) or f)]
            if com_no:
                ids = sorted(set(ids) | {i for f in com_no for i in por_base[lexico_no(f) or f]})
                lex = [f for f in lex if f not in com_no]
            if (ids or lex) and tuple(ids + lex) not in vistos:
                mencoes.append((tokens[i].start(), Mencao(trecho, ids, "apelido_pt", ap.get("revisado", False), lex)))
                vistos.add(tuple(ids + lex))
            usados.update(range(i, i + n))
    for i, t in enumerate(tokens):
        if i in usados or not t.group(0)[:1].isupper():
            continue
        base = lexico_no(t.group(0)) or (t.group(0) if t.group(0) in por_base else None)
        ids = sorted(por_base.get(base or "", []))
        lex = [] if ids or not base else [base]   # nome do texto sem nó: só recuperação
        if (ids or lex) and tuple(ids + lex) not in vistos:
            mencoes.append((t.start(), Mencao(t.group(0), ids, "latim", True, lex)))
            vistos.add(tuple(ids + lex))
    return [m for _, m in sorted(mencoes, key=lambda x: x[0])]


# --- Nome não reconhecido -> pergunta, nunca resolução automática (D2/D6, PROPOSTA_USO_REAL.md item 2, 2026-11-19) ---
# Palavras comuns das perguntas (lista explícita): não são candidatas a nome quando a pergunta não tem menção nenhuma.
PALAVRAS_COMUNS = set("""
quem qual quais onde quando como porque porquê por que foi foram era eram sobre você voce sabe saber fale fala conte
conta contar história historia resuma resumo filho filhos filha filhas pai pais mãe mae mulher mulheres marido esposa
esposas nome nomes deu morreu morte viveu vida anos idade sepultado sepultada sepultados enterrado enterrada nasceu
nascimento teve tinha tiveram texto textos bíblia biblia gênesis genesis vulgata versículo versiculo versículos capítulo
capitulo diz dizer disse fez fazer feito criou criação criacao criado criados terra céu ceu luz dia dias noite homem
homens povo povos cidade cidades lugar lugares casa irmão irmao irmã irma irmãos irmaos neto netos descendentes depois
antes isso isto aquilo esse essa este esta dele dela deles delas ele ela eles elas também tambem mais muito muita
todos todas tudo algum alguma alguém alguem nenhum nenhuma houve existe existiu aconteceu acontece dilúvio diluvio arca
torre bênção benção abençoou abencoou primogênito primogenito herança heranca sonho sonhos escada anjo anjos sacrifício
sacrificio altar cordeiro carneiro poço poco poços pocos guerra reis rei rainha servo serva servos escrava escravo
concubina casou casamento gerou pariu verdade correto certo errado afirma afirmar bom boa dia tarde obrigado obrigada
favor olá ola pergunta resposta explique explica significa significado quer quero gostaria pode poderia mostre mostra
abra leia lista liste listar cite citar quantos quantas primeiro primeira último ultimo outro outra outros outras
sabe sabia tempo depois entre contra para pela pelo pelas pelos com sem uma uns umas seu sua seus suas meu minha
nosso nossa qualquer cada mesmo mesma então entao ainda agora aqui ali onde lá la sim não nao porém porem mas
bem mal grande pequeno velho velha jovem novo nova antigo antiga fizeram falou falaram respondeu chamou chamado
chamada nomeou deus senhor espírito espirito águas aguas mar rio rios monte montes deserto campo campos
""".split())
_PALAVRA_NOME = re.compile(r"[A-Za-zÀ-ÿ]+")
_COMUNS_NORM = {normalizar(x) for x in PALAVRAS_COMUNS}


def damerau(a, b):
    """Distância de Damerau–Levenshtein (versão de transposições adjacentes)."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            custo = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + custo)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def nao_reconhecidas(pergunta, mencoes, apelidos):
    """Palavras que parecem nome e não foram reconhecidas: maiúscula fora do início de frase; e, se a pergunta não
    teve menção nenhuma, qualquer palavra de 4+ letras fora de PALAVRAS_COMUNS. Sem as já reconhecidas."""
    reconhecidas = {normalizar(t) for m in mencoes for t in m.forma.split()}
    indice = indice_apelidos(apelidos)
    out = []
    for t in _PALAVRA_NOME.finditer(pergunta):
        w = t.group(0)
        chave = normalizar(w)
        if chave in reconhecidas or chave in _COMUNS_NORM or len(chave) < 3:
            continue
        antes = pergunta[:t.start()].rstrip()
        inicio_de_frase = not antes or antes[-1] in ".!?:;\n"
        maiuscula_no_meio = w[:1].isupper() and not inicio_de_frase
        if maiuscula_no_meio or (not mencoes and len(chave) >= 4) or (not mencoes and chave in indice):
            if w not in out:
                out.append(w)
    return out


def sugestoes(palavra, candidatos):
    """Formas mais próximas (Damerau–Levenshtein, acentos e maiúsculas normalizados): limite 1 para até 6 letras e 2
    para mais; só as de menor distância. candidatos: {forma exibida: [chaves normalizadas]}."""
    alvo = normalizar(palavra)
    limite = 1 if len(alvo) <= 6 else 2
    melhores, dist = [], limite + 1
    for exibida, chaves in candidatos.items():
        d = min(damerau(alvo, c) for c in chaves)
        if d < dist:
            melhores, dist = [exibida], d
        elif d == dist and exibida not in melhores:
            melhores.append(exibida)
    return melhores if dist <= limite else []
