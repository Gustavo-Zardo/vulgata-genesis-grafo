#!/usr/bin/env python3

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class FecitCreationEvent:
    creator: str
    created: str
    evidence: str
    verbo: str = ""      # forma latina literal do verbo (ex.: "fecit", "Fecitque")
    ordem: int = 1       # posição do objeto na lista coordenada do mesmo verbo


# Canonicalização explícita: cada padrão mapeia para um único alvo (ou o par cælum et terram).
# Objetos coordenados do mesmo verbo (decisão 3 do usuário, 2026-11-14): Gen 1:25 em COORDENADOS, abaixo.
PATTERNS = (
    (
        re.compile(
            r"\b"
            r"fecit(?:que)?\s+"
            r"(?P<creator>Deus)\s+"
            r"duo\s+luminaria\s+magna\b",
            re.IGNORECASE,
        ),
        "Luminaria",
    ),
    (
        re.compile(
            r"\b"
            r"fecit(?:que)?\s+"
            r"(?P<creator>Deus)\s+"
            r"bestias\s+terr(?:æ|ae)\b",
            re.IGNORECASE,
        ),
        "BestiaeTerrae",
    ),
    (
        re.compile(
            r"\b"
            r"fecit(?:que)?\s+"
            r"(?P<creator>Deus)\s+"
            r"firmamentum\b",
            re.IGNORECASE,
        ),
        "Firmamentum",
    ),
    # T07-C (Gen 2:4): "in die quo fecit Dominus Deus cælum et terram".
    # D1: "Dominus Deus" = Deus. Par explícito "cælum et terram", como em
    # Gen 1:1 (T02_01). NÃO expande para "et omne virgultum agri" (v.5).
    (
        re.compile(
            r"\b"
            r"fecit(?:que)?\s+"
            r"(?P<creator>Dominus\s+Deus)\s+"
            r"c(?:æ|ae)lum\s+et\s+terram\b",
            re.IGNORECASE,
        ),
        ("Cælum", "Terra"),
    ),
    # T07-F (Gen 3:21): "Fecit quoque Dominus Deus Adæ et uxori ejus
    # tunicas pelliceas". D4: agente Deus + objeto explícito -> CREATED.
    # Os dativos (Adæ, uxori ejus) NÃO viram alvo.
    (
        re.compile(
            r"\b"
            r"fecit\s+quoque\s+"
            r"(?P<creator>Dominus\s+Deus)\s+"
            r"Ad(?:æ|ae)\s+et\s+uxori\s+ejus\s+"
            r"tunicas\s+pelliceas\b",
            re.IGNORECASE,
        ),
        "TunicaePelliceae",
    ),
)


# Decisão (3) (revoga "só o primeiro objeto" do T05-B, só para criação): Gen 1:25
# "fecit Deus bestias terræ juxta species suas, | et jumenta, | et omne reptile terræ". O 1º objeto continua vindo
# de PATTERNS (mesma evidência); aqui, do 2º em diante; evidência = do verbo até o fim do objeto.
# Gen 1:16 «… et stellas» ENTRA (decisão do usuário, 2026-11-14, pela regra da decisão 3): Deus CREATED Stellae,
# objeto 2 de «Fecitque»; «luminare majus/minus» são aposto de «duo luminaria», não objetos novos.
COORDENADOS = (
    (re.compile(
        r"\bfecit(?:que)?\s+Deus\s+duo\s+luminaria\s+magna:\s+luminare\s+majus,\s+ut\s+pr(?:æ|ae)esset\s+diei:\s+"
        r"et\s+luminare\s+minus,\s+ut\s+pr(?:æ|ae)esset\s+nocti:\s+et\s+(?P<o2>stellas)\b",
        re.IGNORECASE,
    ), {"o2": "Stellae"}),
    (re.compile(
        r"\bfecit\s+Deus\s+bestias\s+terr(?:æ|ae)\s+juxta\s+species\s+suas,\s+"
        r"et\s+(?P<o2>jumenta),\s+et\s+(?P<o3>omne\s+reptile\s+terr(?:æ|ae))\b",
        re.IGNORECASE,
    ), {"o2": "Jumenta", "o3": "ReptileTerrae"}),
)


# D1: canonicalização explícita do criador.
CREATOR_CANONICAL = {
    "deus": "Deus",
    "dominus deus": "Deus",
}


def extract_fecit_creations(
    text: str,
) -> list[FecitCreationEvent]:
    events = []

    for pattern, canonical in PATTERNS:
        targets = (
            (canonical,)
            if isinstance(canonical, str)
            else canonical
        )

        for match in pattern.finditer(text):
            raw_creator = " ".join(match.group("creator").split())

            for ordem, created in enumerate(targets, start=1):
                events.append(
                    FecitCreationEvent(
                        creator=CREATOR_CANONICAL[
                            raw_creator.casefold()
                        ],
                        created=created,
                        evidence=match.group(0).strip(),
                        verbo=match.group(0).split()[0],
                        ordem=ordem,
                    )
                )

    for pattern, alvos in COORDENADOS:
        for match in pattern.finditer(text):
            for grupo, created in alvos.items():
                events.append(
                    FecitCreationEvent(
                        creator="Deus",
                        created=created,
                        evidence=text[match.start():match.end(grupo)].strip(),
                        verbo=match.group(0).split()[0],
                        ordem=int(grupo[1:]),
                    )
                )

    return events


def derive_relationship(
    event: FecitCreationEvent,
) -> dict:
    relacao = {
        "source": event.creator,
        "relationship": "CREATED",
        "target": event.created,
        "evidence": event.evidence,
    }
    if event.verbo:
        relacao["atributos"] = {"verbos": [event.verbo], "ordem_objeto": event.ordem}
    return relacao


def derive_relationships(
    events: list[FecitCreationEvent],
) -> list[dict]:
    return [
        derive_relationship(event)
        for event in events
    ]


def main():
    text = (
        "16 Fecitque Deus duo luminaria magna: "
        "luminare majus, ut præesset diei: "
        "et luminare minus, ut præesset nocti: "
        "et stellas."
    )

    events = extract_fecit_creations(text)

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
