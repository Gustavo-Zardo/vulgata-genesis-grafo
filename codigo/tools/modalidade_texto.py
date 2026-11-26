#!/usr/bin/env python3
"""Modalidade pelo texto (decisão do usuário, 2026-11-10): fala_humana = fala de personagem.

A frase da evidência (entre . ; ? ! e início/fim do versículo) com marca de 1a/2a pessoa
(ego, mihi, me, meus…, nos, nobis, noster…, tu, tibi, te, tuus…, vos, vobis, vester…) é fala
de personagem -> "fala_humana"; senão "narrada". Usado pelos detectores de evento
(MORTUUS_IN, HABITAVIT_IN, MIGRAVIT_AD/DE, AEDIFICAVIT, morte, PEPERIT). A fala DIVINA
continua marcada pelo próprio molde (RENAMED, NAMED de 17:5).
"""

import re

MARCADORES = re.compile(
    r"\b(?:ego|mihi|me|meus|mea|meum|mei|meo|meam|meos|meas|meis|nos|nobis|noster|nostra|nostrum|"
    r"nostri|nostro|nostram|tu|tibi|te|tuus|tua|tuum|tui|tuo|tuam|tuos|tuas|tuis|vos|vobis|vester|"
    r"vestra|vestrum|vestri|vestro|mecum|tecum|nobiscum|vobiscum)\b", re.IGNORECASE)
FIM_FRASE = re.compile(r"[.;?!]")


def frase_em_torno(texto, ini, fim):
    a = max((m.end() for m in FIM_FRASE.finditer(texto, 0, ini)), default=0)
    b = FIM_FRASE.search(texto, fim)
    return texto[a:b.start() if b else len(texto)]


def modalidade(texto, ini, fim):
    """'fala_humana' se a frase em torno de texto[ini:fim] tem marca de 1a/2a pessoa; senão 'narrada'."""
    return "fala_humana" if MARCADORES.search(frase_em_torno(texto, ini, fim)) else "narrada"
