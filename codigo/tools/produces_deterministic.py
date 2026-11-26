#!/usr/bin/env python3

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ProductionEvent:
    producer: str
    product: str
    evidence: str


PRODUCTION_PATTERN = re.compile(
    r"\b"
    r"(?:et\s+)?"
    r"protulit\s+"
    r"terra\b"
    r"(?P<body>[^.]+)"
    r"\.",
    re.IGNORECASE,
)


# T10-A (Gen 1:21): "omnem animam viventem atque motabilem, quam produxerant
# aquæ" -> Aquæ PRODUCES AnimaVivens (decisão do usuário: produção narrada,
# ainda que em oração relativa). "Producant aquæ" (Gen 1:20) é ordem: não casa.
# Não expande para "omne volatile"; não gera Deus CREATED AnimaVivens (T04).
QUAM_PRODUXERANT_AQUAE_PATTERN = re.compile(
    r"\b"
    r"omnem\s+animam\s+viventem\s+atque\s+motabilem\s*,\s*"
    r"quam\s+produxerant\s+aqu(?:æ|ae)"
    r"\b",
    re.IGNORECASE,
)


def canonical_id(value: str) -> str:
    value = value.strip(" ,.:;!?")

    if not value:
        return value

    return value[:1].upper() + value[1:]


def extract_productions(text: str) -> list[ProductionEvent]:
    events = []

    for match in PRODUCTION_PATTERN.finditer(text):
        body = match.group("body")
        body_lower = body.lower()
        evidence = match.group(0).strip()

        products = []

        if re.search(r"\bherbam\b", body_lower):
            products.append("Herba")

        if re.search(r"\blignum(?:que)?\b", body_lower):
            products.append("Lignum")

        for product in products:
            events.append(
                ProductionEvent(
                    producer="Terra",
                    product=product,
                    evidence=evidence,
                )
            )

    for match in QUAM_PRODUXERANT_AQUAE_PATTERN.finditer(text):
        events.append(
            ProductionEvent(
                producer="Aquæ",
                product="AnimaVivens",
                evidence=match.group(0).strip(),
            )
        )

    return events


def derive_relationship(
    event: ProductionEvent,
) -> dict:
    return {
        "source": canonical_id(event.producer),
        "relationship": "PRODUCES",
        "target": canonical_id(event.product),
        "evidence": event.evidence,
    }


def derive_relationships(
    events: list[ProductionEvent],
) -> list[dict]:
    return [
        derive_relationship(event)
        for event in events
    ]


def main():
    text = (
        "12 Et protulit terra herbam virentem, "
        "et facientem semen juxta genus suum, "
        "lignumque faciens fructum, et habens "
        "unumquodque sementem secundum speciem suam."
    )

    events = extract_productions(text)

    print("EVENTOS:", len(events))

    for event in events:
        print(
            "EVENTO:",
            f"producer={event.producer}",
            f"product={event.product}",
        )

        relation = derive_relationship(event)

        print(
            relation["source"],
            "--" + relation["relationship"] + "-->",
            relation["target"],
        )
        print("EVIDENCIA:", relation["evidence"])


if __name__ == "__main__":
    main()
