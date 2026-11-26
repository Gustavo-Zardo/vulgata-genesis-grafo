#!/usr/bin/env python3

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class NamingEvent:
    agent: str
    entity: str
    name: str
    evidence: str
    # Modalidade (2026-11-09): "narrada" por padrão; a renomeação de Gen 17:5
    # (T08-A) é "fala_divina" performativa (conta como fato para NAMED/HAS_NAME).
    modalidade: str = "narrada"


PATTERN = re.compile(
    r"\b"
    r"(?P<verb>v\s*ocavit(?:que)?|appellavit(?:que)?)"
    r"\s+"
    r"(?P<agent>Deus)"
    r"\s+"
    r"(?P<entity>[^\s,;:.]+)"
    r"\s*,\s*"
    r"(?P<name>[^\s,;:.]+)",
    re.IGNORECASE,
)


COORDINATED_APPELLAVIT_PATTERN = re.compile(
    r"\b"
    r"(?P<verb>appellavit(?:que)?)"
    r"\s+"
    r"(?P<entity1>lucem)"
    r"\s+"
    r"(?P<name1>Diem)"
    r"\s*,\s*"
    r"et"
    r"\s+"
    r"(?P<entity2>tenebras)"
    r"\s+"
    r"(?P<name2>Noctem)"
    r"\b",
    re.IGNORECASE,
)


COORDINATED_ENTITY_CANONICAL = {
    "lucem": "Lux",
    "tenebras": "Tenebræ",
}


ARIDA_NAMING_PATTERN = re.compile(
    r"\b"
    r"(?P<verb>v\s*ocavit(?:que)?)"
    r"\s+"
    r"(?P<agent>Deus)"
    r"\s+"
    r"(?P<entity>aridam)"
    r"\s+"
    r"(?P<name>Terram)"
    r"\b",
    re.IGNORECASE,
)


ARIDA_NAMING_CANONICAL = {
    "aridam": "Arida",
    "terram": "Terra",
}


AQUARUM_NAMING_PATTERN = re.compile(
    r"\b"
    r"v\s*ocavit(?:que)?"
    r"\s+Deus"
    r"\s+aridam"
    r"\s+Terram"
    r"\s*,\s*"
    r"(?P<entity>congregationesque\s+aquarum)"
    r"\s+"
    r"appellavit(?:que)?"
    r"\s+"
    r"(?P<name>Maria)"
    r"\b",
    re.IGNORECASE,
)


AQUARUM_NAMING_CANONICAL = {
    "congregationesque aquarum": "CongregationesAquarum",
    "maria": "Maria",
}


# T07-B (Gen 3:20): "Et vocavit Adam nomen uxoris suæ, Heva".
# Decisão D2 do usuário: a entidade nomeada é a mulher formada em Gen 2:22
# ("in mulierem") -> nó Mulier. Não cria nó descritivo (UxorAdam).
# Específico deste versículo; "nomen ejus" (pronome) e futuros não casam.
HEVA_NAMING_PATTERN = re.compile(
    r"\b"
    r"v\s*ocavit(?:que)?"
    r"\s+"
    r"(?P<agent>Adam)"
    r"\s+nomen\s+"
    r"(?P<entity>uxoris\s+su(?:æ|ae))"
    r"\s*,\s*"
    r"(?P<name>Heva)"
    r"\b",
    re.IGNORECASE,
)


HEVA_NAMING_CANONICAL = {
    "adam": "Adam",
    "uxoris suæ": "Mulier",
    "uxoris suae": "Mulier",
    "heva": "Heva",
}


# T08-A (Gen 17:4-5): "Dixitque ei Deus: ... Nec ultra vocabitur nomen tuum
# Abram, sed appellaberis Abraham". Decisão D7: só esta renomeação divina.
# O agente (Deus) é exigido no próprio trecho ("Dixitque ei Deus:"), sem
# atravessar outra fala (nenhum ':' entre os dois). Gen 17:15 (Sarai -> Sara)
# fica fora.
ABRAHAM_RENAMING_PATTERN = re.compile(
    r"\b"
    r"dixitque\s+ei\s+(?P<agent>Deus)\s*:"
    r"[^:]{0,120}?"
    r"nec\s+ultra\s+vocabitur\s+nomen\s+tuum\s+"
    r"(?P<entity>Abram)"
    r"\s*,\s*sed\s+appellaberis\s+"
    r"(?P<name>Abraham)"
    r"\b",
    re.IGNORECASE,
)


ABRAHAM_RENAMING_CANONICAL = {
    "deus": "Deus",
    "abram": "Abram",
    "abraham": "Abraham",
}


def canonical_id(value: str) -> str:
    value = value.strip(" ,.:;!?")
    if not value:
        return value
    return value[:1].upper() + value[1:]


def extract_namings(text: str) -> list[NamingEvent]:
    events = []

    for match in COORDINATED_APPELLAVIT_PATTERN.finditer(text):
        evidence = match.group(0)

        for entity_group, name_group in (
            ("entity1", "name1"),
            ("entity2", "name2"),
        ):
            raw_entity = match.group(entity_group)

            events.append(
                NamingEvent(
                    agent="Deus",
                    entity=COORDINATED_ENTITY_CANONICAL[
                        raw_entity.casefold()
                    ],
                    name=canonical_id(match.group(name_group)),
                    evidence=evidence,
                )
            )

    for match in ARIDA_NAMING_PATTERN.finditer(text):
        events.append(
            NamingEvent(
                agent=canonical_id(match.group("agent")),
                entity=ARIDA_NAMING_CANONICAL[
                    match.group("entity").casefold()
                ],
                name=ARIDA_NAMING_CANONICAL[
                    match.group("name").casefold()
                ],
                evidence=match.group(0),
            )
        )

    for match in AQUARUM_NAMING_PATTERN.finditer(text):
        events.append(
            NamingEvent(
                agent="Deus",
                entity=AQUARUM_NAMING_CANONICAL[
                    match.group("entity").casefold()
                ],
                name=AQUARUM_NAMING_CANONICAL[
                    match.group("name").casefold()
                ],
                evidence=match.group(0),
            )
        )

    for match in HEVA_NAMING_PATTERN.finditer(text):
        raw_entity = " ".join(match.group("entity").split())
        events.append(
            NamingEvent(
                agent=HEVA_NAMING_CANONICAL[
                    match.group("agent").casefold()
                ],
                entity=HEVA_NAMING_CANONICAL[raw_entity.casefold()],
                name=HEVA_NAMING_CANONICAL[
                    match.group("name").casefold()
                ],
                evidence=match.group(0),
            )
        )

    for match in ABRAHAM_RENAMING_PATTERN.finditer(text):
        events.append(
            NamingEvent(
                agent=ABRAHAM_RENAMING_CANONICAL[
                    match.group("agent").casefold()
                ],
                entity=ABRAHAM_RENAMING_CANONICAL[
                    match.group("entity").casefold()
                ],
                name=ABRAHAM_RENAMING_CANONICAL[
                    match.group("name").casefold()
                ],
                evidence=" ".join(match.group(0).split()),
                modalidade="fala_divina",
            )
        )

    for match in PATTERN.finditer(text):
        events.append(
            NamingEvent(
                agent=canonical_id(match.group("agent")),
                entity=canonical_id(match.group("entity")),
                name=canonical_id(match.group("name")),
                evidence=match.group(0),
            )
        )

    return events


def derive_relationships(event: NamingEvent) -> list[dict]:
    return [
        {
            "source": event.agent,
            "relationship": "NAMED",
            "target": event.entity,
            "evidence": event.evidence,
            "modalidade": event.modalidade,
        },
        {
            "source": event.entity,
            "relationship": "HAS_NAME",
            "target": event.name,
            "evidence": event.evidence,
            "modalidade": event.modalidade,
        },
    ]


def main():
    text = (
        "8 Vocavitque Deus firmamentum, Cælum: "
        "et factum est vespere et mane, dies secundus."
    )

    events = extract_namings(text)

    print("EVENTOS:", len(events))

    for event in events:
        print(
            "EVENTO:",
            f"agent={event.agent}",
            f"entity={event.entity}",
            f"name={event.name}",
        )

        for relation in derive_relationships(event):
            print(
                relation["source"],
                "--" + relation["relationship"] + "-->",
                relation["target"],
            )


if __name__ == "__main__":
    main()
