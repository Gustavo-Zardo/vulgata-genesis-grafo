# Histórico de versões

Versionamento:
- **major:** mudança de esquema (colunas, ids, tipos);
- **minor:** checkpoint novo com relações ou atributos novos;
- **patch:** correção de dados, metadados ou documentação.

## 1.1.1 — 2026-12-27

- Metadados: DOI da 1.1.0 ([10.5281/zenodo.25702219](https://doi.org/10.5281/zenodo.25702219)) no README (pt e en), no `CITATION.cff` e neste
  histórico; dados, grafo, código, respostas e avaliação idênticos à 1.1.0.

## 1.1.0 — 2026-12-25

- DOI desta versão: [10.5281/zenodo.25702219](https://doi.org/10.5281/zenodo.25702219).

Gênesis fica **congelado** nesta versão: daqui em diante, só correção de fato errado. Ajustes de estilo ficam para a
etapa do Êxodo.

**Grafo (checkpoint v20, sha256 `9a1c99d12497a32a358fd039e9f8555d3ff8219d08f4723a97077436b2ea6408`):** 389 entidades,
503 relações, 562 ocorrências, 63 atributos; 710 citações (entidade → versículo) na carga do Neo4j.
- Correções e acréscimos de fato: Dina é filha de Jacob (Gn 34:7 «violata filia Jacob», com o nome em Gn 34:1); a morte
  de Abel (Gn 4:8) e a de Hemor e Siquém (Gn 34:26), mortos por outros, com quem os matou e onde; nas quatro gerações de
  Gn 10:26, o fecho da lista de Gn 10:29 («omnes isti, filii Jectan»). Nenhuma relação antiga saiu ou mudou.

**Respostas (camada de consulta):**
- **Quem fala.** Cada fala citada diz quem fala, pela regra de identificação de pessoas: se o texto descreve a pessoa
  («filia Jacob», «uxorem suam») ou usa um pronome com um só antecedente nomeado, ou se o sujeito continua o mesmo da
  frase anterior, o falante é dado como fato, com o versículo do nome no rodapé; se não há sujeito escrito e o sujeito
  muda, a resposta diz «por dedução». Quando o código não consegue identificar o falante, diz isso. O que é fala nunca é
  apresentado como narração.
- **Pontuação dos trechos.** O trecho latino citado não atravessa ponto final só para alcançar um nome; pode atravessar
  «:» e «;» quando isso mantém os dois nomes; entre trechos válidos, vale o mais curto (ex.: Gn 11:29 «nomen uxoris
  Abram, Sarai»). A citação principal de cada linha traz o nome da pessoa; quando o versículo não repete o nome, a
  resposta mostra onde ele aparece antes.
- **Rodapé.** Em todas as respostas, o rodapé de fontes tem os versículos citados no corpo e os versículos de apoio de
  cada linha (onde está o nome, quem fala), em ordem de livro, capítulo e versículo; nada solto.
- **Trechos dos perfis.** Em «Quem foi X?», os trechos de «O que o grafo não cobre» não repetem versículo já citado,
  vêm na ordem do texto (até 12), completados com versículos que trazem o nome quando a busca traz poucos, e cada um diz
  se é narração ou fala, e de quem. Irmãos por dedução: todos os filhos do mesmo pai, separados por gênero quando o
  texto o informa, com a palavra do próprio texto.
- **Perguntas novas respondidas por código:** onde alguém morreu, onde foi sepultado, menções de objetos ligados a uma
  pessoa (a túnica de José), perfil de coisas (a árvore da ciência do bem e do mal, a dupla caverna).
- **Correções antes da publicação:** os trechos dos perfis só casam o nome como palavra inteira («Quem foi Uz?» não traz
  mais versículos com «usque»); falas diretas que estavam dentro de trechos marcados como narração passam a ser
  separadas (Gn 29:6, e Gn 42:4, fala de Jacob); Basemat, que o texto dá como filha de Elon (Gn 26:34) e de Ismael
  (Gn 36:3), aparece em duas linhas, com a nota «o texto dá dois pais, em versículos diferentes», e não mais como
  «filha de Ismael e de Elon»; «Adão deu à mulher o nome de Eva»; os dois Putifar voltam a «é descrito como “…” (papel
  no texto)»; quando todos os trechos da busca já estão citados no perfil, a resposta diz isso, em vez de «a busca não
  encontrou trechos».
- **Nomes exibidos** pela edição do Pe. Matos Soares de ortografia atualizada (Jacob, Ruben, Lot, Madian, Hebron…),
  também as glosas («grandes peixes», «elemento árido», «dupla caverna»). As formas antigas continuam valendo na busca.

**Documentação:** README com a seção sobre o objetivo e o rumo do projeto; documentos com «uma fonte por camada» e o
papel do modo por modelo (a resposta por código é a referência).

**Avaliação:** `avaliacao/perguntas.jsonl` passa de 184 para 223 perguntas, com IDs estáveis (Q001–Q223). Das 184
perguntas da 1.0.1, 95 têm resposta esperada diferente (nomes exibidos, citações, perfis, fatos novos).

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
