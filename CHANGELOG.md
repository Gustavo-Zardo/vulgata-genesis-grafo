# Histórico de versões

Versionamento:
- **major:** mudança de esquema (colunas, ids, tipos);
- **minor:** checkpoint novo com relações ou atributos novos;
- **patch:** correção de dados, metadados ou documentação.

## [Não lançado]

- README: seção sobre o objetivo e o rumo do projeto; dados e grafo inalterados.

## 1.0.1 — 2026-11-26

- Metadados: DOI do Zenodo e data; dados e grafo idênticos à 1.0.0.
- O DOI do conceito ([10.5281/zenodo.24563581](https://doi.org/10.5281/zenodo.24563581)) passa a constar no README (pt e en), no `CITATION.cff` e em
  `LICENSE-DATA.md`.

## 1.0.0 — 2026-11-26

- DOI desta versão: [10.5281/zenodo.24563582](https://doi.org/10.5281/zenodo.24563582).
- Primeira publicação. Grafo = checkpoint **v19** (sha256
  `1a01ad920e08bd0ca23bb14690a39f68699f2ab10d74fea7c9a1b93cd94defbd`): 389 entidades, 502 relações, 561 ocorrências,
  60 atributos.
- Inclui a rodada de Gênesis 14: reis da guerra dos quatro contra cinco reis, Melquisedec, Mambré e os seus irmãos,
  e o atributo `outro_nome` (Segor, «Bala»).
- Camada de consulta em português, com nomes exibidos pelas formas das Bíblias católicas traduzidas da Vulgata.
  As formas hebraicas e protestantes ficam só como variantes de busca.
- A Pipe do Open WebUI deste pacote é gerada do código publicado e tem versão própria (cabeçalho `version:` de
  `codigo/openwebui/vulgata_pipe.py`).
