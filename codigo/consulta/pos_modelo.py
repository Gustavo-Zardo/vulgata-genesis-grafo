"""Correções POR CÓDIGO na resposta do modelo (só nos modos «modelo» e «modelo_2a_tentativa»; nunca dentro de «…»),
pedido do usuário de 2026-12-03 a partir do teste real:
  - nome exibido do nó no lugar da forma de busca que o usuário escreveu («caverna dupla» -> «dupla caverna»: o modelo
    copiava a forma da pergunta, e a mesma resposta trazia as duas);
  - gênero do português para substantivos que o modelo erra a partir do latim (GENERO_FEMININO: «serpens» -> «a
    serpente», nunca «o serpente»);
  - citação idêntica repetida no mesmo parágrafo sai (fica a primeira).
"""

import re

from consulta.nomes import normalizar

# substantivos femininos em português (lista explícita; o modelo escreveu «o serpente» por causa de «serpens»)
GENERO_FEMININO = ("serpente",)
_ARTIGOS_F = {"o": "a", "do": "da", "no": "na", "ao": "à", "pelo": "pela", "um": "uma", "este": "esta",
              "esse": "essa", "aquele": "aquela", "num": "numa", "dum": "duma"}
_CITACAO = re.compile(r"«[^»]*»")


def _fora_das_citacoes(texto, fn):
    """Aplica fn só aos pedaços fora de «…»."""
    partes, pos = [], 0
    for m in _CITACAO.finditer(texto):
        partes += [fn(texto[pos:m.start()]), m.group(0)]
        pos = m.end()
    return "".join(partes + [fn(texto[pos:])])


def corrigir_genero(texto):
    """«o serpente» -> «a serpente», «do serpente» -> «da serpente», «O serpente» -> «A serpente»."""
    def fn(s):
        for nome in GENERO_FEMININO:
            rx = re.compile(r"\b(" + "|".join(_ARTIGOS_F) + r")\s+(" + nome + r"s?)\b", re.I)

            def troca(m):
                art = _ARTIGOS_F[m.group(1).lower()]
                art = art[:1].upper() + art[1:] if m.group(1)[:1].isupper() else art
                return f"{art} {m.group(2)}"
            s = rx.sub(troca, s)
        return s
    return _fora_das_citacoes(texto, fn)


def nomes_exibidos(texto, mencoes, exibido):
    """A forma que o usuário escreveu (menção por apelido de UM nó) vira o nome exibido do nó, fora de «…».
    exibido: id -> nome exibido (ou None). A maiúscula inicial da ocorrência se conserva."""
    trocas = []
    for m in mencoes:
        if getattr(m, "origem", "") != "apelido_pt" or len(m.ids) != 1:
            continue
        nome = exibido(m.ids[0])
        if not nome or normalizar(nome) == normalizar(m.forma):
            continue
        trocas.append((m.forma, nome))
    if not trocas:
        return texto

    def fn(s):
        for forma, nome in trocas:
            def troca(mt, nome=nome):
                if mt.group(0)[:1].isupper():   # início de frase ou nome próprio: maiúscula
                    return nome[:1].upper() + nome[1:]
                if nome.split()[0].lower() in _COMUNS:   # «poço do que vive…» no meio da frase
                    return nome[:1].lower() + nome[1:]
                return nome
            s = re.sub(r"(?<![\wÀ-ÿ])" + re.escape(forma) + r"(?![\wÀ-ÿ])", troca, s, flags=re.I)
        return s
    return _fora_das_citacoes(texto, fn)


# nomes exibidos que começam por palavra comum (ficam em minúscula no meio da frase)
_COMUNS = {"poço", "dupla", "árvore", "o", "elemento", "túnicas", "animais", "grandes", "conjunto", "répteis"}

_CIT_PAREN = re.compile(r"\s*\((?:Gn|Gênesis|Genesis)\s*\d+:\d+(?:-\d+)?:\s*«[^»]*»\)")


def sem_citacoes_repetidas(texto):
    """Citação «(Gn C:V: «…»)» idêntica a outra já feita no mesmo parágrafo sai."""
    out = []
    for par in texto.split("\n"):
        vistas = set()

        def troca(m):
            chave = normalizar(m.group(0))
            if chave in vistas:
                return ""
            vistas.add(chave)
            return m.group(0)
        out.append(_CIT_PAREN.sub(troca, par))
    return "\n".join(out)


def corrigir(texto, mencoes=(), exibido=lambda i: None):
    return sem_citacoes_repetidas(corrigir_genero(nomes_exibidos(texto, mencoes, exibido)))
