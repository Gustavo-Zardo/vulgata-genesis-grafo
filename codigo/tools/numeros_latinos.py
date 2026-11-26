"""Numerais cardinais latinos por extenso -> inteiro (dicionário explícito).

Aditivo ("nongenti triginta" = 900 + 30). Aceita as formas que aparecem nas
genealogias (nominativo, genitivo e ablativo: "nongenti", "nongentorum",
"nongentis"). Palavra fora do dicionário -> None (nunca adivinha).
"""

_BASE = {
    "unus": 1, "duo": 2, "tres": 3, "quatuor": 4, "quattuor": 4, "quinque": 5,
    "sex": 6, "septem": 7, "octo": 8, "novem": 9, "decem": 10,
    "undecim": 11, "duodecim": 12, "tredecim": 13, "quatuordecim": 14,
    "quindecim": 15, "sedecim": 16, "septemdecim": 17, "decem et octo": 18,
    "viginti": 20, "triginta": 30, "quadraginta": 40, "quinquaginta": 50,
    "sexaginta": 60, "septuaginta": 70, "octoginta": 80, "nonaginta": 90,
    "centum": 100,
}

# Centenas: radical -> valor, com as terminações -i, -orum, -is (e -a, -ae).
_CENTENAS = {
    "ducent": 200, "trecent": 300, "quadringent": 400, "quingent": 500,
    "sexcent": 600, "sescent": 600, "septingent": 700, "octingent": 800,
    "nongent": 900,
}
_FINAIS = ("i", "orum", "is", "a", "ae", "os", "as")

# Formas declinadas das unidades que aparecem com genitivo/ablativo.
_DECLINADAS = {
    "duorum": 2, "duobus": 2, "trium": 3, "tribus": 3, "unius": 1, "uno": 1,
}


def valor_palavra(palavra):
    p = palavra.lower()
    if p in _BASE:
        return _BASE[p]
    if p in _DECLINADAS:
        return _DECLINADAS[p]
    for radical, valor in _CENTENAS.items():
        if p.startswith(radical) and p[len(radical):] in _FINAIS:
            return valor
    return None


def numeral_para_int(texto):
    """'nongenti triginta' -> 930; qualquer palavra desconhecida -> None."""
    palavras = texto.replace(",", " ").split()
    if not palavras:
        return None
    total = 0
    for palavra in palavras:
        if palavra == "et":
            continue
        valor = valor_palavra(palavra)
        if valor is None:
            return None
        total += valor
    return total or None
