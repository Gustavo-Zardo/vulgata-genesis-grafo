#!/usr/bin/env python3

import re


CONCLUSION_PATTERNS = {
    "SUPPORTED": [
        r"\btripla\b.{0,120}\bé\s+SUPPORTED\b",
        r"\btripla\b.{0,120}\be\s+SUPPORTED\b",
        r"\brela[cç][aã]o\b.{0,120}\bé\s+SUPPORTED\b",
        r"\brela[cç][aã]o\b.{0,120}\be\s+SUPPORTED\b",
    ],
    "UNSUPPORTED": [
        r"\btripla\b.{0,120}\bé\s+UNSUPPORTED\b",
        r"\btripla\b.{0,120}\be\s+UNSUPPORTED\b",
        r"\brela[cç][aã]o\b.{0,120}\bé\s+UNSUPPORTED\b",
        r"\brela[cç][aã]o\b.{0,120}\be\s+UNSUPPORTED\b",
        r"\bn[aã]o\s+[ée]\s+sustentad[ao]\b",
        r"\bn[aã]o\s+deve\s+ser\s+SUPPORTED\b",
    ],
    "UNCERTAIN": [
        r"\btripla\b.{0,120}\bé\s+UNCERTAIN\b",
        r"\btripla\b.{0,120}\be\s+UNCERTAIN\b",
    ],
}


def conclusoes_na_justificativa(justificativa: str) -> set[str]:
    texto = justificativa or ""
    encontrados = set()

    for classificacao, patterns in CONCLUSION_PATTERNS.items():
        for pattern in patterns:
            if re.search(
                pattern,
                texto,
                flags=re.IGNORECASE | re.DOTALL,
            ):
                encontrados.add(classificacao)
                break

    return encontrados


def julgamento_inconsistente(
    classificacao: str,
    justificativa: str,
) -> bool:
    classificacao = (classificacao or "").upper().strip()

    conclusoes = conclusoes_na_justificativa(
        justificativa
    )

    if not conclusoes:
        return False

    contraditorias = {
        conclusao
        for conclusao in conclusoes
        if conclusao != classificacao
    }

    return bool(contraditorias)
