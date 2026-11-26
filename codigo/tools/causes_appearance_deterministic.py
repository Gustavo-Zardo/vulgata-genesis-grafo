#!/usr/bin/env python3

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class AppearanceEvent:
    causer: str
    entity: str
    evidence: str


PATTERN = re.compile(
    r"\b"
    r"dixit\s+vero\s+"
    r"(?P<causer>Deus)\s*:"
    r"(?P<body>[^.]+?"
    r"\bappareat\s+"
    r"(?P<entity>[^\s,;:.]+))",
    re.IGNORECASE,
)


CANONICAL_FORMS = {
    "arida": "Arida",
}


def canonical_id(value: str) -> str:
    value = value.strip(" ,.:;!?")

    if not value:
        return value

    canonical = CANONICAL_FORMS.get(
        value.casefold()
    )

    if canonical:
        return canonical

    return value[:1].upper() + value[1:]


def extract_causes_appearance(
    text: str,
) -> list[AppearanceEvent]:
    events = []

    for match in PATTERN.finditer(text):
        events.append(
            AppearanceEvent(
                causer=canonical_id(
                    match.group("causer")
                ),
                entity=canonical_id(
                    match.group("entity")
                ),
                evidence=match.group(0).strip(),
            )
        )

    return events


def derive_relationship(
    event: AppearanceEvent,
) -> dict:
    return {
        "source": event.causer,
        "relationship": "CAUSES_APPEARANCE_OF",
        "target": event.entity,
        "evidence": event.evidence,
    }


def derive_relationships(
    events: list[AppearanceEvent],
) -> list[dict]:
    return [
        derive_relationship(event)
        for event in events
    ]


def main():
    text = (
        "9 Dixit vero Deus: Congregentur aquæ, "
        "quæ sub cælo sunt, in locum unum: "
        "et appareat arida. Et factum est ita."
    )

    events = extract_causes_appearance(text)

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
