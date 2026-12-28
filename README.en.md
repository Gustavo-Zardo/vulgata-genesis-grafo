# Knowledge graph of Genesis 1–50 (Clementine Vulgate)

*Versão em português: [README.md](README.md)*

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24563581.svg)](https://doi.org/10.5281/zenodo.24563581)

A graph of the people, places, peoples and relations in **Genesis 1–50**, extracted from the *Biblia Sacra juxta
Vulgatam Clementinam*, editio electronica, ed. Michael Tweedale (London, 2005). Every relation carries:
- the **verse**;
- the **literal Latin passage** that supports it;
- the literal form of each of its two ends;
- its **modality**: narration, divine speech, command, or a character's speech.

A character's speech does **not** count as fact.

- **Version:** 1.1.1 (= 1.1.0 with the 1.1.0 DOI in the metadata; graph = checkpoint v20; Genesis is now frozen: from here on, only corrections of wrong facts; changes since 1.0.1 in the [CHANGELOG](CHANGELOG.md); sha256 in `SHA256SUMS`)
- **Author:** Gustavo Guimarães Zardo
- **Repository:** <https://github.com/Gustavo-Zardo/vulgata-genesis-grafo>
- **DOI (all versions):** [10.5281/zenodo.24563581](https://doi.org/10.5281/zenodo.24563581); version 1.0.0: [10.5281/zenodo.24563582](https://doi.org/10.5281/zenodo.24563582); version 1.1.0: [10.5281/zenodo.25702219](https://doi.org/10.5281/zenodo.25702219)

## Why this project

This project was born of the desire to build a tool to help with the study of the Bible **focused on the truth**: one that answers questions about Scripture always showing where each statement comes from, without inventing, without paraphrasing freely and without attributing to the text what it does not say.

AI assistants speak about the Bible fluently, but they often mix sources or state with confidence what the text does not support. Here the path is the opposite: **no statement without the passage that supports it**, and what the text does not say is declared as such. The relations are extracted by deterministic rules and reviewed by a person. AI is not the judge.

### Where it is going

Genesis, in the Clementine Vulgate, is the first stage of a longer path:

1. **The whole Vulgate**, book by book, with the same method.
2. **The texts in the original languages** (Hebrew, Aramaic and Greek) and a **comparison between the Vulgate and the originals**.
3. **The doctrine of the Catholic Church.**
4. **The commentaries of the Fathers of the Church.**

The tool will be complete when it brings together all this material, to **answer questions** and to **support meditation** on passages and books of the Bible.

Each layer will be a **separate, identified source**. The answer will always say whether a statement comes from the biblical text, from the originals, from the teaching of the Church or from a Father, without mixing one with another.

There is no deadline: the priority is accuracy, not speed. Each stage will be published as a new version, with its own DOI, once it has been reviewed.

**For whom:** those who study the Bible (students, catechists, seminarians, researchers) and those who wish to meditate on Scripture with fidelity to the text and to Tradition.

**What this project is not:** it is not a translation nor a new commentary, and it does not replace the Magisterium or the guidance of a priest. It is a reference tool that shows what each source says.

## Figures

| | |
|---|---|
| Entities | 389 (314 persons, 27 places, 15 peoples, 33 of undetermined type) |
| Relations | 503, all produced by deterministic detectors with literal evidence (26 types: sonship, begetting, birth, marriage, creation, kingship, naming, burial, dwelling…) |
| Occurrences | 562 (one per verse attesting each relation); 15 in a character's speech |
| Attributes | 63 (death, lifespan, role, place name, given name, gentilic, other name) |
| Citations | 710 entity-to-verse links in the Neo4j load (`CITADA_EM`, from the endpoints of each occurrence) |
| Text | the 1530 verses of Genesis and the 211 passages used for extraction |

## Contents

| Folder | Contents |
|---|---|
| `dados/grafo/` | the graph as JSON (as generated) and as CSV: nodes, edges, occurrences, attributes |
| `dados/neo4j/` | `carga_v20.cypher`, a load script for Neo4j 5 |
| `dados/texto/` | the Genesis verses, the passages, and the corrections of PDF-extraction artifacts |
| `dados/consulta/` | Portuguese query layer (display names, glosses, Latin forms) |
| `dados/lexico/` | lexicon of the proper-name forms of the edition |
| `codigo/` | ingestion, detectors, graph assembly, Neo4j loader, query layer and the Open WebUI Pipe |
| `docs/` | schema, methodology, rules and decisions, limitations and coverage, Pipe installation, reviews per relation type |
| `avaliacao/` | real questions with the expected answer, including the cases where the text does not say |

The documentation is in Portuguese. The schema ([docs/esquema.md](docs/esquema.md)) has a Portuguese/English
glossary of the relation types. Column names are Portuguese: `origem` = source, `destino` = target, `relacao` =
relation, `referencia` = verse, `evidencia` = literal evidence, `conta_como_fato` = counts as fact,
`modalidades` = modalities.

## Quick start

```python
import csv
edges = list(csv.DictReader(open("dados/grafo/arestas.csv", encoding="utf-8")))
```

The query layer answers in Portuguese, by code and with the Latin citation (tested with Python 3.14;
`pip install -r requirements.txt`: `ollama`, `neo4j` and `pydantic` are imported by the pipeline, no service is
called). See README.md for the snippet. For Neo4j 5,
load `dados/neo4j/carga_v20.cypher` into an empty database.

## Method (summary)

1. Text extracted from the edition's PDF. The only changes fix extraction artifacts: diaeresis, split letter, and
   line-break hyphen. All 130 affected verses are listed in `dados/texto/correcoes_ingestao.csv`.
2. Deterministic detectors and explicit verse-level patterns. Every triple keeps its literal evidence, and both ends
   are attested by a literal passage.
3. A relation proposed only by a language model is never part of the graph: all 503 relations come from detectors.
4. Speech is recorded as speech: a relation that exists only in a character's speech has `fato = false`.

## Source, licences, citation

- **Latin text:** Clementine Text Project, **public domain**. As the project requests, this package acknowledges the
  source, makes the modifications clear, and forwards typographical errors to its maintainer. See
  [FONTE.md](FONTE.md), which quotes the terms verbatim.
- **Literal quotations:** the Latin passages in the graph are literal quotations of the edition, with no word changed.
- **Derived work:** the graph, CSVs, load script, glosses, Portuguese names and evaluation set are a separate derived
  work under **CC BY 4.0** ([LICENSE-DATA.md](LICENSE-DATA.md)). That licence covers only the derived work.
- **Code:** **MIT** ([LICENSE](LICENSE)), Copyright (c) 2026 Gustavo Guimarães Zardo.
- **How to cite:** [CITATION.cff](CITATION.cff) and the suggested citation below. Please also cite the source edition.

## Suggested citation

> Gustavo Guimarães Zardo (2026). *Grafo de conhecimento de Gênesis 1–50 (Vulgata Clementina, ed. Tweedale)*
> (version 1.1.1) [dataset and code]. Zenodo. <https://doi.org/10.5281/zenodo.24563581>

This is the concept DOI: it always resolves to the latest version. To cite a version exactly, use its DOI: 1.0.0
<https://doi.org/10.5281/zenodo.24563582>; 1.1.0 <https://doi.org/10.5281/zenodo.25702219>. Please also cite the source: *Biblia Sacra juxta Vulgatam Clementinam*, editio electronica, ed.
Michael Tweedale (London, 2005), Clementine Text Project (public domain).
