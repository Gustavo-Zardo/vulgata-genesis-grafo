#!/usr/bin/env python3

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandExistenceEvent:
    commander: str
    entity: str
    evidence: str
    verbo: str = ""              # forma latina literal da ordem ("Fiat", "Germinet", "Producant", "Faciamus" …)
    ordem: int = 1               # posição do objeto na lista coordenada da mesma ordem
    modalidade: str = "ordem"    # Fiat/Fiant: "ordem" (como antes); ordens sem Fiat: "fala_divina" (2026-11-14)


PATTERN = re.compile(
    r"\b"
    # T06-A: 'dixit quoque' explícito (Gen 1:6).
    # T06-C: 'dixit autem' + plural 'fiant' (Gen 1:14). Sem vero/etiam.
    r"(?P<speech>dixit(?:que)?|dixit\s+quoque|dixit\s+autem)\s+"
    r"(?P<commander>Deus)\s*:\s*"
    r"(?P<command>fiat|fiant)\s+"
    r"(?P<entity>[^\s,;:.]+)",
    re.IGNORECASE,
)


# Ordens criadoras SEM Fiat (decisão do usuário, 2026-11-14; revoga T06-D e "Faciamus hominem = intenção" só para
# estes versículos): Deus COMMANDS_EXISTENCE_OF, modalidade fala_divina, verbo latino literal na aresta; objetos
# coordenados do mesmo verbo entram (como a decisão 3). Moldes EXPLÍCITOS por versículo, ancorados no texto; o falante
# de «ait» (1:11, 1:26) é Deus, sujeito do versículo anterior (1:10 «vocavit Deus», 1:25 «fecit Deus»).
# Nós: reaproveita o mesmo ser da execução narrada (1:11 -> 1:12 Herba/Lignum; 1:20 -> 1:21 Volatile;
# 1:24 -> 1:25 Jumenta/ReptileTerrae/BestiaeTerrae; 1:26 -> 1:27 Homo). Novos, sem fusão (dúvida para o usuário):
# ReptileAnimaeViventis (1:20) e AnimaVivens@Gen1:24 («animam viventem» da terra; AnimaVivens é a das águas, 1:21).
# 2:18 «faciamus ei adjutorium» NÃO entra (fora da decisão; R2b continua bloqueando Adjutorium).
ORDENS_SEM_FIAT = (
    (re.compile(r"\bEt\s+ait\s*:\s*(?P<v>Germinet)\s+terra\s+(?P<o1>herbam\s+virentem),\s+et\s+facientem\s+"
                r"semen,\s+et\s+(?P<o2>lignum\s+pomiferum)\b", re.IGNORECASE),
     {"o1": "Herba", "o2": "Lignum"}),
    (re.compile(r"\bDixit\s+etiam\s+(?P<c>Deus)\s*:\s*(?P<v>Producant)\s+aqu(?:æ|ae)\s+"
                r"(?P<o1>reptile\s+anim(?:æ|ae)\s+viventis),\s+et\s+(?P<o2>volatile)\b", re.IGNORECASE),
     {"o1": "ReptileAnimaeViventis", "o2": "Volatile"}),
    (re.compile(r"\bDixit\s+quoque\s+(?P<c>Deus)\s*:\s*(?P<v>Producat)\s+terra\s+(?P<o1>animam\s+viventem)\s+in\s+"
                r"genere\s+suo,\s+(?P<o2>jumenta),\s+et\s+(?P<o3>reptilia),\s+et\s+(?P<o4>bestias\s+terr(?:æ|ae))\b",
                re.IGNORECASE),
     {"o1": "AnimaVivens@Gen1:24", "o2": "Jumenta", "o3": "ReptileTerrae", "o4": "BestiaeTerrae"}),
    (re.compile(r"\bet\s+ait\s*:\s*(?P<v>Faciamus)\s+(?P<o1>hominem)\b", re.IGNORECASE),
     {"o1": "Homo"}),
)


CANONICAL_FORMS = {
    "lux": "Lux",
    "firmamentum": "Firmamentum",
    "luminaria": "Luminaria",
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


def extract_commands_existence(
    text: str,
) -> list[CommandExistenceEvent]:
    events = []

    for match in PATTERN.finditer(text):
        events.append(
            CommandExistenceEvent(
                commander=canonical_id(
                    match.group("commander")
                ),
                entity=canonical_id(
                    match.group("entity")
                ),
                evidence=match.group(0).strip(),
                verbo=match.group("command"),
            )
        )

    for pattern, alvos in ORDENS_SEM_FIAT:
        for match in pattern.finditer(text):
            for grupo, entidade in alvos.items():
                events.append(
                    CommandExistenceEvent(
                        commander="Deus",
                        entity=entidade,
                        evidence=text[match.start():match.end(grupo)].strip(),
                        verbo=match.group("v"),
                        ordem=int(grupo[1:]),
                        modalidade="fala_divina",
                    )
                )

    return events


def derive_relationship(
    event: CommandExistenceEvent,
) -> dict:
    relacao = {
        "source": event.commander,
        "relationship": "COMMANDS_EXISTENCE_OF",
        "target": event.entity,
        "evidence": event.evidence,
    }
    if event.verbo:
        relacao["atributos"] = {"verbos": [event.verbo], "ordem_objeto": event.ordem}
    if event.modalidade != "ordem":
        relacao["modalidade"] = event.modalidade
    return relacao


def derive_relationships(
    events: list[CommandExistenceEvent],
) -> list[dict]:
    return [
        derive_relationship(event)
        for event in events
    ]


def main():
    text = "3 Dixitque Deus: Fiat lux. Et facta est lux."

    events = extract_commands_existence(text)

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
