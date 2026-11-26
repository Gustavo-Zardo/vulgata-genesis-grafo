#!/usr/bin/env python3

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CreationEvent:
    creator: str
    created: str
    evidence: str
    verbo: str = ""      # forma latina literal do verbo de criação (ex.: "Creavitque", "Formatis")
    ordem: int = 1       # posição do objeto na lista coordenada do mesmo verbo (1 = primeiro)


def _verbo(match) -> str:
    """Forma literal do verbo: a primeira palavra do trecho casado (todos os moldes começam no verbo)."""
    return match.group(0).split()[0]


CREATION_PATTERN = re.compile(
    r"\b"
    r"creavit(?:que)?\s+"
    r"(?P<creator>Deus)\s+"
    r"(?P<first>[^\s,;:.]+)"
    r"\s+et\s+"
    r"(?P<second>[^\s,;:.]+)",
    re.IGNORECASE,
)


CETE_GRANDIA_CREATION_PATTERN = re.compile(
    r"\b"
    r"creavit(?:que)?"
    r"\s+"
    r"(?P<creator>Deus)"
    r"\s+"
    r"(?P<created>cete\s+grandia)"
    r"\b",
    re.IGNORECASE,
)


CETE_GRANDIA_CANONICAL = {
    "cete grandia": "CeteGrandia",
}


HOMINEM_CREATION_PATTERN = re.compile(
    r"\b"
    r"creavit\s+"
    r"(?P<creator>Deus)"
    r"\s+"
    r"(?P<created>hominem)"
    r"\b",
    re.IGNORECASE,
)

HOMINEM_CANONICAL = {
    "hominem": "Homo",
}


# T07-A (Gen 2:7): "Formavit igitur Dominus Deus hominem de limo terræ".
# Decisão D1 do usuário: "Dominus Deus" (Senhor Deus) é o nó Deus.
# Sem expandir "de limo terræ"; não casa a relativa "quem formaverat".
FORMAVIT_HOMINEM_PATTERN = re.compile(
    r"\b"
    r"formavit(?:que)?\s+"
    r"(?:igitur\s+)?"
    r"(?P<creator>Dominus\s+Deus)"
    r"\s+"
    r"(?P<created>hominem)"
    r"\b",
    re.IGNORECASE,
)

CREATOR_CANONICAL = {
    "dominus deus": "Deus",
}


# T07-D (Gen 2:8): "Plantaverat autem Dominus Deus paradisum voluptatis".
# D4: verbo de criação com agente Deus e objeto explícito -> CREATED.
# Agentes humanos (plantavit vineam/nemus) ficam fora. Não expande
# "voluptatis" nem "a principio".
PLANTAVERAT_PARADISUM_PATTERN = re.compile(
    r"\b"
    r"plantaverat\s+"
    r"(?:autem\s+)?"
    r"(?P<creator>Dominus\s+Deus)"
    r"\s+"
    r"(?P<created>paradisum)"
    r"\b",
    re.IGNORECASE,
)

PARADISUM_CANONICAL = {
    "paradisum": "Paradisus",
}


# T07-E (Gen 2:22): "ædificavit Dominus Deus costam, quam tulerat de Adam,
# in mulierem". D3: o criado é o resultado (Mulier, mesmo nó do T07-B),
# não a costela. D4: só agente Deus; ædificavit humano (altares, cidades,
# Niniven) fica fora.
AEDIFICAVIT_MULIEREM_PATTERN = re.compile(
    r"\b"
    r"(?:æ|ae)dificavit\s+"
    r"(?P<creator>Dominus\s+Deus)\s+"
    r"costam\s*,\s*quam\s+tulerat\s+de\s+Adam\s*,\s*"
    r"in\s+(?P<created>mulierem)"
    r"\b",
    re.IGNORECASE,
)

MULIEREM_CANONICAL = {
    "mulierem": "Mulier",
}


# D8 (Gen 2:19): "Formatis igitur Dominus Deus de humo cunctis animantibus
# terræ, et universis volatilibus cæli". Ablativo absoluto com agente Deus
# explícito. O 2º objeto (volatilibus cæli) vem de COORDENADOS (decisão 3).
# Não casa Gen 1:30 (dativo) nem Gen 3:1 (relativa "quæ fecerat").
FORMATIS_ANIMANTIBUS_PATTERN = re.compile(
    r"\b"
    r"formatis\s+"
    r"(?:igitur\s+)?"
    r"(?P<creator>Dominus\s+Deus)\s+"
    r"de\s+humo\s+cunctis\s+"
    r"(?P<created>animantibus\s+terr(?:æ|ae))"
    r"\b",
    re.IGNORECASE,
)

# T10-B / D9 (Gen 2:9): "Produxitque Dominus Deus de humo omne lignum pulchrum
# visu, ... lignum etiam vitæ ..., lignumque scientiæ boni et mali".
# D9: agente Deus = CREATED (vale para produxit, formavit etc.). LignumVitae e
# LignumScientiaeBoniEtMali vêm de COORDENADOS (decisão 3). Não casa "quam
# produxerant aquæ" (Gen 1:21).
PRODUXIT_LIGNUM_PATTERN = re.compile(
    r"\b"
    r"produxitque\s+"
    r"(?P<creator>Dominus\s+Deus)\s+"
    r"de\s+humo\s+omne\s+"
    r"(?P<created>lignum)"
    r"\b",
    re.IGNORECASE,
)

LIGNUM_CANONICAL = {
    "lignum": "Lignum",
}


# Decisão (3) do usuário (2026-11-11; alcance confirmado em 2026-11-14): para VERBOS DE CRIAÇÃO com agente Deus, os
# objetos diretos coordenados do MESMO verbo entram (revoga "só o primeiro objeto" de T04, D8 e D9 — e T05-B em
# tools/fecit_created_deterministic.py —, só para criação). Moldes EXPLÍCITOS por versículo, ancorados no texto
# literal; o 1º objeto continua vindo do molde de origem (mesma evidência de antes); aqui, do 2º em diante.
# Evidência de cada objeto = do verbo até o fim do objeto (inclui a relativa intermediária, ex.: 1:21).
# Nós pela expressão latina (como BestiaeTerrae/AnimantiaTerrae); fusão Volatile × VolatiliaCaeli em PENDENCIAS.md.
COORDENADOS = (
    # Gen 1:21 (T04): cete grandia, | omnem animam viventem atque motabilem (quam produxerant aquæ …), | omne volatile
    (re.compile(
        r"\bcreavit(?:que)?\s+Deus\s+cete\s+grandia,\s+et\s+"
        r"(?P<o2>omnem\s+animam\s+viventem\s+atque\s+motabilem),\s+"
        r"quam\s+produxerant\s+aqu(?:æ|ae)\s+in\s+species\s+suas,\s+et\s+"
        r"(?P<o3>omne\s+volatile)\b",
        re.IGNORECASE,
    ), {"o2": "AnimaVivens", "o3": "Volatile"}),
    # Gen 2:19 (D8): cunctis animantibus terræ, | universis volatilibus cæli (ablativo absoluto)
    (re.compile(
        r"\bformatis\s+(?:igitur\s+)?Dominus\s+Deus\s+de\s+humo\s+cunctis\s+"
        r"animantibus\s+terr(?:æ|ae),\s+et\s+"
        r"(?P<o2>universis\s+volatilibus\s+c(?:æ|ae)li)\b",
        re.IGNORECASE,
    ), {"o2": "VolatiliaCaeli"}),
    # Gen 2:9 (D9): omne lignum …, | lignum etiam vitæ …, | lignumque scientiæ boni et mali
    (re.compile(
        r"\bproduxitque\s+Dominus\s+Deus\s+de\s+humo\s+omne\s+lignum\s+pulchrum\s+visu,\s+"
        r"et\s+ad\s+vescendum\s+suave\s+"
        r"(?P<o2>lignum\s+etiam\s+vit(?:æ|ae))\s+in\s+medio\s+paradisi,\s+"
        r"(?P<o3>lignumque\s+scienti(?:æ|ae)\s+boni\s+et\s+mali)\b",
        re.IGNORECASE,
    ), {"o2": "LignumVitae", "o3": "LignumScientiaeBoniEtMali"}),
)

ANIMANTIBUS_CANONICAL = {
    "animantibus terræ": "AnimantiaTerrae",
    "animantibus terrae": "AnimantiaTerrae",
}


def canonical_id(value: str) -> str:
    value = value.strip(" ,.:;!?")

    if not value:
        return value

    canonical = {"terram": "Terra", "cælum": "Cælum", "caelum": "Cælum"}.get(value.casefold())

    if canonical:
        return canonical

    return value[:1].upper() + value[1:]


def extract_creations(text: str) -> list[CreationEvent]:
    events = []

    for match in HOMINEM_CREATION_PATTERN.finditer(text):
        raw_created = match.group("created")
        events.append(
            CreationEvent(
                creator=canonical_id(match.group("creator")),
                created=HOMINEM_CANONICAL[raw_created.casefold()],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in FORMAVIT_HOMINEM_PATTERN.finditer(text):
        raw_creator = " ".join(match.group("creator").split())
        events.append(
            CreationEvent(
                creator=CREATOR_CANONICAL[raw_creator.casefold()],
                created=HOMINEM_CANONICAL[
                    match.group("created").casefold()
                ],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in PLANTAVERAT_PARADISUM_PATTERN.finditer(text):
        raw_creator = " ".join(match.group("creator").split())
        events.append(
            CreationEvent(
                creator=CREATOR_CANONICAL[raw_creator.casefold()],
                created=PARADISUM_CANONICAL[
                    match.group("created").casefold()
                ],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in AEDIFICAVIT_MULIEREM_PATTERN.finditer(text):
        raw_creator = " ".join(match.group("creator").split())
        events.append(
            CreationEvent(
                creator=CREATOR_CANONICAL[raw_creator.casefold()],
                created=MULIEREM_CANONICAL[
                    match.group("created").casefold()
                ],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in PRODUXIT_LIGNUM_PATTERN.finditer(text):
        raw_creator = " ".join(match.group("creator").split())
        events.append(
            CreationEvent(
                creator=CREATOR_CANONICAL[raw_creator.casefold()],
                created=LIGNUM_CANONICAL[match.group("created").casefold()],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in FORMATIS_ANIMANTIBUS_PATTERN.finditer(text):
        raw_creator = " ".join(match.group("creator").split())
        raw_created = " ".join(match.group("created").split())
        events.append(
            CreationEvent(
                creator=CREATOR_CANONICAL[raw_creator.casefold()],
                created=ANIMANTIBUS_CANONICAL[raw_created.casefold()],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in CETE_GRANDIA_CREATION_PATTERN.finditer(text):
        raw_created = " ".join(
            match.group("created").split()
        )

        events.append(
            CreationEvent(
                creator=canonical_id(
                    match.group("creator")
                ),
                created=CETE_GRANDIA_CANONICAL[
                    raw_created.casefold()
                ],
                evidence=match.group(0).strip(),
                verbo=_verbo(match),
            )
        )

    for match in CREATION_PATTERN.finditer(text):
        evidence = match.group(0).strip()

        creator = canonical_id(
            match.group("creator")
        )

        for ordem, group_name in enumerate(("first", "second"), start=1):
            created = canonical_id(
                match.group(group_name)
            )

            events.append(
                CreationEvent(
                    creator=creator,
                    created=created,
                    evidence=evidence,
                    verbo=_verbo(match),
                    ordem=ordem,
                )
            )

    # Decisão (3): objetos coordenados do mesmo verbo (2º em diante)
    for pattern, alvos in COORDENADOS:
        for match in pattern.finditer(text):
            for grupo, created in alvos.items():
                events.append(
                    CreationEvent(
                        creator="Deus",
                        created=created,
                        evidence=text[match.start():match.end(grupo)].strip(),
                        verbo=_verbo(match),
                        ordem=int(grupo[1:]),
                    )
                )

    return events


def derive_relationship(
    event: CreationEvent,
) -> dict:
    relacao = {
        "source": event.creator,
        "relationship": "CREATED",
        "target": event.created,
        "evidence": event.evidence,
    }
    if event.verbo:
        # verbo latino literal na aresta (decisão 3) e ordem do objeto na lista do mesmo verbo
        relacao["atributos"] = {"verbos": [event.verbo], "ordem_objeto": event.ordem}
    return relacao


def derive_relationships(
    events: list[CreationEvent],
) -> list[dict]:
    return [
        derive_relationship(event)
        for event in events
    ]


def main():
    text = (
        "1 In principio creavit Deus "
        "cælum et terram."
    )

    events = extract_creations(text)

    print("EVENTOS:", len(events))

    for relation in derive_relationships(events):
        print(
            relation["source"],
            "--" + relation["relationship"] + "-->",
            relation["target"],
        )
        print(
            "EVIDENCIA:",
            relation["evidence"],
        )


if __name__ == "__main__":
    main()
