# Esquema dos dados (versão 1.0.0 = checkpoint v19)

Todos os arquivos estão em UTF-8. Os CSVs usam vírgula como separador e aspas quando precisam. Nas colunas de lista, os
itens vêm separados por `|`. As colunas marcadas como JSON trazem um objeto ou uma lista JSON. As referências seguem a
forma `Genesis C:V` ou `Genesis C:V-W`, esta quando a evidência atravessa versículos vizinhos.

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `dados/grafo/checkpoint_GEN_1_50_v19.json` | o grafo completo, como foi gerado (sha256 em `SHA256SUMS`) |
| `dados/grafo/nos.csv` | 389 entidades |
| `dados/grafo/arestas.csv` | 502 relações (todas SUPPORTED, todas de detector) |
| `dados/grafo/ocorrencias.csv` | 561 ocorrências: uma linha por versículo em que cada relação é atestada |
| `dados/grafo/atributos.csv` | 60 atributos de entidade (morte, duração da vida, papel, nome de lugar…) |
| `dados/neo4j/carga_v19.cypher` | carga do mesmo grafo para o Neo4j 5, com os versículos e as citações (`CITADA_EM`) |
| `dados/texto/versiculos_gen_1_50.json` | os 1530 versículos de Gênesis: `texto` (usado) e, quando difere, `texto_pdf` |
| `dados/texto/correcoes_ingestao.csv` | os 130 versículos em que `texto` ≠ `texto_pdf` (artefatos de extração, ver `FONTE.md`) |
| `dados/texto/chunks_gen_1_50.json` | os 211 trechos de até 8 versículos usados na extração e na busca |
| `dados/consulta/*.json` | camada de consulta em português: nomes (`apelidos_pt`), glosas, formas latinas |
| `dados/lexico/nomes.json` | léxico das formas de nome próprio da edição (formas, contagens, 1ª ocorrência; sem texto) |

## `nos.csv`

| Coluna | Significado |
|---|---|
| `id` | identificador do nó. É a forma latina canônica (`Abraham`, `TerraChanaan`). Homônimos levam `@` e a primeira aparição (`Henoch@Gen5:18`; `Saba@Gen10:7#1`) |
| `nome_exibicao` | nome legível em latim (`Henoch (de Gn 5:18)`) |
| `tipo` | `persona` (314), `locus` (27), `gens` (15, povo) ou `indeterminado` (33) |
| `rotulo_neo4j` | `Persona`, `Locus`, `Gens` ou `Indeterminado` |
| `descricao_homonimo` | como o homônimo é distinguido no texto |
| `tipos_por_ocorrencia` | JSON: quantas vezes o molde que atesta o nó o trata como cada tipo |

## `arestas.csv`

| Coluna | Significado |
|---|---|
| `aresta_id` | `A0001`…, em ordem de (origem, relação, destino); estável dentro da versão |
| `origem`, `relacao`, `destino` | a tripla; a direção está no glossário abaixo |
| `tipo_origem`, `tipo_destino` | tipo de cada ponta nesta relação |
| `fato` | `true` se ao menos uma ocorrência conta como fato (narração, ou fala divina performativa); `false` se a relação só existe em fala de personagem (7) |
| `modalidades` | lista: `narrada`, `fala_divina`, `fala_humana`, `ordem` |
| `n_ocorrencias` | número de versículos que atestam a relação |
| `referencias` | lista de todas as referências; `referencias_fato`: só as que contam como fato |
| `metodo_validacao` | detector que validou (24 métodos, todos `deterministic_*`) |
| `origens` | origem da tripla (detector ou molde explícito) |
| `atributos` | JSON com os detalhes do detector (veja abaixo) |

Campos comuns em `atributos`:
- `forma` e `verbo`/`verbos`: a palavra latina literal que sustenta a relação (`ancillam`, `genuit`, `creavit`);
- `genitor`: `pai` ou `mãe`;
- `sexo_genitor`;
- `idade_ao_gerar`;
- `evidencia_ancora`/`referencia_ancora`: o versículo vizinho que resolve um sujeito elíptico ou um pronome;
- `falante`: quem fala, nas relações só em fala;
- `nomeador_provavel`: inferência, marcada como tal; não é relação;
- `ordem` e `predecessor`: reis de Edom;
- `evento_coordenado`.

## `ocorrencias.csv`

| Coluna | Significado |
|---|---|
| `aresta_id`, `ocorrencia` | a aresta e o número da ocorrência (1…n) |
| `referencia`, `evidencia` | versículo e **trecho literal** da edição que atesta a relação nesse versículo |
| `conta_como_fato` | `false` nas 15 ocorrências em fala de personagem (12:13, 14:19, 20:2, 20:12, 26:7, 48:7, 49:31) |
| `forma_origem`, `referencia_origem`, `fonte_origem` | forma literal da ponta de origem, versículo onde está e de onde veio |
| `forma_destino`, `referencia_destino`, `fonte_destino` | idem para a ponta de destino |

Valores de `fonte_*`:
- `evidencia_relacao`: a forma está na própria evidência;
- `atributo_detector`: veio de um trecho guardado pelo detector, como a mãe ou o filho num versículo vizinho;
- `versiculo_anterior`;
- `versiculo`.

Toda ocorrência tem as duas pontas atestadas por um trecho literal.

## `atributos.csv`

| Coluna | Significado |
|---|---|
| `entidade`, `atributo`, `valor` | ex.: `Abraham, duracao_vida, 175` |
| `conta_como_fato` | `false` quando só aparece em fala de personagem (morte de Raquel em 48:7, fala de Jacó) |
| `modalidades`, `referencias` | como nas arestas |
| `evidencias` | JSON: trechos literais |
| `detalhes` | JSON: forma literal, agente, sentido traduzido pelo próprio texto, notas |

Atributos:
- `morte`: o texto registra a morte;
- `duracao_vida`: anos, com o numeral latino;
- `papel`: aposição literal, como «eunuchus Pharaonis»;
- `nomen_loci`: nome dado a um lugar;
- `nome_dado`: nome dado a uma pessoa sem virar nó, como «Salvator mundi»;
- `gentilico`: «Hebræo», «Amorrhæi»;
- `outro_nome`: Segor «Bala».

## Glossário dos tipos de relação (direção: origem → destino)

| Relação | Português | English | Arestas |
|---|---|---|---|
| FILIUS_DE | é filho de (pai ou mãe, ver `genitor`) | is son of | 218 |
| GENUIT | gerou | begot | 66 |
| PEPERIT | deu à luz (mãe → filho) | gave birth to | 30 |
| UXOR_DE | é esposa de | is wife of | 21 |
| CREATED | criou / fez / formou (agente Deus; verbo literal em `verbos`) | created / made | 20 |
| REX_DE | é rei de (lugar ou povo) | is king of | 18 |
| NOMINAVIT | deu o nome a (pessoa) | named (a person) | 16 |
| PATER_GENTIS | é antepassado do povo | is ancestor of the people | 13 |
| COMMANDS_EXISTENCE_OF | ordena que exista («Fiat», «Producat»…) | commands into existence | 12 |
| FILIA_DE | é filha de | is daughter of | 12 |
| FRATER_DE | é irmão de | is brother of | 9 |
| SEPULTUS_IN | foi sepultado em | was buried in | 8 |
| SOROR_DE | é irmã de (só em fala, D-V5) | is sister of (in speech only) | 8 |
| HABITAVIT_IN | habitou em | dwelt in | 7 |
| NAMED / HAS_NAME | nomeou (algo) / tem o nome | named / has the name | 7 / 7 |
| MORTUUS_IN | morreu em | died in | 6 |
| ANCILLA_DE | é serva de | is handmaid of | 4 |
| MIGRAVIT_AD / MIGRAVIT_DE | foi para / saiu de | went to / left | 4 / 2 |
| CONCUBINA_DE | é concubina de | is concubine of | 3 |
| PATER_DE | é pai de (aposição «pater») | is father of | 3 |
| PRODUCES | produziu (agente não divino: a terra, as águas) | produced | 3 |
| RENAMED | passa a chamar-se (fala divina) | is renamed | 3 |
| AEDIFICAVIT | edificou (agente humano) | built | 1 |
| CAUSES_APPEARANCE_OF | faz aparecer («appareat arida») | causes to appear | 1 |

## Modalidade e fato

| Modalidade | Significado | Conta como fato |
|---|---|---|
| `narrada` | o narrador afirma | sim |
| `fala_divina` | fala de Deus performativa (17:5 «appellaberis Abraham») ou ordem criadora | sim, para nomeação e ordens |
| `ordem` | ordem jussiva («Fiat», «appareat») | sim, para COMMANDS_EXISTENCE_OF e CAUSES_APPEARANCE_OF |
| `fala_humana` | fala de personagem (marcas de 1ª e 2ª pessoa) | **não**: o grafo registra que alguém disse |
