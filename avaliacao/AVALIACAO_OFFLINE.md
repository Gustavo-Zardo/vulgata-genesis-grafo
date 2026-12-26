# Avaliação offline da camada de consulta (10 perguntas de Gênesis)

Gerado por `tools/avaliar_offline.py` — **sem Neo4j e sem Ollama**: grafo em memória (`consulta.grafo.GrafoMemoria`, checkpoint oficial v7, mesma montagem do `.cypher`), recuperação léxica (`RecuperadorLexico`, peso por raridade; o índice de embeddings de Gen 1–50 ainda não existe) e LLM falso.
O que se mede: se o CONTEXTO que iria para o qwen3:8b contém os fatos, atributos e versículos de cada resposta esperada, marca fala como fala, exclui o proibido e permite a resposta-modelo com todas as citações conferidas. A qualidade da resposta do modelo real só pode ser medida com Ollama liberado (E7).

**Resultado: 10/10 perguntas aprovadas; 139/139 verificações.**

| # | Pergunta | Verificações | Fatos no contexto | Trechos | Tamanho do contexto | Resultado |
|---|---|---|---|---|---|---|
| P01 | Quem criou o céu e a terra? | 11/11 | 4 | Gn 1:1-8, Gn 2:1-8, Gn 7:17-24, Gn 47:1-8 | 5327 car. (~1331 tokens) | OK |
| P02 | Que nomes Deus deu à luz e às trevas? | 13/13 | 4 | Gn 1:1-8, Gn 2:1-8, Gn 1:17-24, Gn 2:17-24 | 4727 car. (~1181 tokens) | OK |
| P03 | Quem é a mãe de Caim e de Abel? | 12/12 | 5 | Gn 4:1-8, Gn 4:9-16, Gn 4:25-26, Gn 4:17-24 | 4868 car. (~1217 tokens) | OK |
| P04 | Com que idade Sete gerou Enos? | 11/11 | 5 | Gn 5:1-8, Gn 4:25-26, Gn 5:9-16 | 4340 car. (~1085 tokens) | OK |
| P05 | Quantos anos viveu Matusalém? | 10/10 | 2 | Gn 5:25-31, Gn 5:17-24 | 3345 car. (~836 tokens) | OK |
| P06 | Que novo nome Jacó recebeu? | 11/11 | 2 | Gn 32:25-32, Gn 46:1-8, Gn 49:1-8, Gn 35:9-16 | 5879 car. (~1469 tokens) | OK |
| P07 | Quais são os filhos de Lia? | 26/26 | 27 | Gn 30:9-16, Gn 29:17-24, Gn 33:1-8, Gn 29:9-16 | 11877 car. (~2969 tokens) | OK |
| P08 | Onde morreu Raquel? | 13/13 | 2 | Gn 29:17-24, Gn 30:1-8, Gn 33:1-8, Gn 35:17-24 | 5545 car. (~1386 tokens) | OK |
| P09 | Quem deu o nome a Gad? | 15/15 | 1 | Gn 30:9-16, Gn 35:25-29, Gn 46:9-16, Gn 49:17-24 | 4120 car. (~1030 tokens) | OK |
| P10 | Aseneth, mulher de José, era filha de Putifar, que comprou José? | 17/17 | 2 | Gn 41:49-56, Gn 41:41-48, Gn 39:1-8, Gn 46:17-24 | 6536 car. (~1634 tokens) | OK |

## P01 — Quem criou o céu e a terra?

Resposta esperada: Deus — «In principio creavit Deus cælum et terram» (narrado).

Nomes reconhecidos: «céu» -> Cælum [apelido_pt]; «terra» -> Terra [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Deus CREATED Cælum | sim |  |
| A fato Deus CREATED Terra | sim |  |
| C versículo citável Genesis 1:1 | sim |  |
| H conclusão pré-calculada contém «Deus criou céu e terra» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 1 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G citação inventada removida pelo verificador (LLM falso, sem guarda) | sim |  |
| G guarda rejeita 2x a resposta com citação inventada e responde só com as conclusões | sim |  |
| G guarda aceita a resposta-modelo na primeira tentativa | sim |  |

## P02 — Que nomes Deus deu à luz e às trevas?

Resposta esperada: Dia e Noite — «Appellavitque lucem Diem, et tenebras Noctem»; o agente (Deus) vem de 1:4.

Nomes reconhecidos: «Deus» -> Deus [apelido_pt]; «luz» -> Lux [apelido_pt]; «trevas» -> Tenebræ [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Deus NAMED Lux | sim |  |
| A fato Lux HAS_NAME Diem | sim |  |
| A fato Deus NAMED Tenebræ | sim |  |
| A fato Tenebræ HAS_NAME Noctem | sim |  |
| C versículo citável Genesis 1:5 | sim |  |
| H conclusão pré-calculada contém «nome dado por Deus, «Diem»» | sim |  |
| H conclusão pré-calculada contém «nome dado por Deus, «Noctem»» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 2 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |

## P03 — Quem é a mãe de Caim e de Abel?

Resposta esperada: Heva (Eva) — 4:1 «uxorem suam Hevam, quæ concepit et peperit Cain»; 4:2 «Rursumque peperit fratrem ejus Abel».

Nomes reconhecidos: «Caim» -> Cain [apelido_pt]; «Abel» -> Abel [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Heva PEPERIT Cain | sim |  |
| A fato Heva PEPERIT Abel | sim |  |
| C versículo citável Genesis 4:1 | sim |  |
| C versículo citável Genesis 4:2 | sim |  |
| H conclusão pré-calculada contém «Eva é a mãe de Caim» | sim |  |
| H conclusão pré-calculada contém «Eva é a mãe de Abel» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 2 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |

## P04 — Com que idade Sete gerou Enos?

Resposta esperada: 105 anos — «Vixit quoque Seth centum quinque annis, et genuit Enos».

Nomes reconhecidos: «Sete» -> Seth [apelido_pt]; «Enos» -> Enos [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Seth GENUIT Enos | sim |  |
| B Seth GENUIT Enos.idade_ao_gerar=105 | sim |  |
| C versículo citável Genesis 5:6 | sim |  |
| H conclusão pré-calculada contém «Set gerou Enos aos 105 anos» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 1 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G citação inventada removida pelo verificador (LLM falso, sem guarda) | sim |  |
| G guarda rejeita 2x a resposta com citação inventada e responde só com as conclusões | sim |  |
| G guarda aceita a resposta-modelo na primeira tentativa | sim |  |

## P05 — Quantos anos viveu Matusalém?

Resposta esperada: 969 anos — «facti sunt omnes dies Mathusala nongenti sexaginta novem anni, et mortuus est».

Nomes reconhecidos: «Matusalém» -> Mathusala [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| B atributo Mathusala.duracao_vida=969 Genesis 5:27 (fato) | sim |  |
| C versículo citável Genesis 5:27 | sim |  |
| H conclusão pré-calculada contém «Matusalém viveu 969 anos» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 1 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G citação inventada removida pelo verificador (LLM falso, sem guarda) | sim |  |
| G guarda rejeita 2x a resposta com citação inventada e responde só com as conclusões | sim |  |
| G guarda aceita a resposta-modelo na primeira tentativa | sim |  |

## P06 — Que novo nome Jacó recebeu?

Resposta esperada: Israel, em fala divina performativa — 32:28 e 35:10.

Nomes reconhecidos: «Jacó» -> Jacob [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Jacob RENAMED Israel | sim |  |
| C versículo citável Genesis 32:28 | sim |  |
| C versículo citável Genesis 35:10 | sim |  |
| E sem entidade Israel@Gen32:32 | sim |  |
| H conclusão pré-calculada contém «Jacob passa a chamar-se Israel» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 2 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |

## P07 — Quais são os filhos de Lia?

Resposta esperada: Ruben, Simeon, Levi, Juda, Issachar, Zabulon e a filha Dina (partos de 29:32–30:21; lista de 35:23). Gad e Aser são de Zelpha.

Nomes reconhecidos: «Lia» -> Lia [apelido_pt]

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Lia PEPERIT Ruben | sim |  |
| A fato Lia PEPERIT Simeon | sim |  |
| A fato Lia PEPERIT Levi | sim |  |
| A fato Lia PEPERIT Juda | sim |  |
| A fato Lia PEPERIT Issachar | sim |  |
| A fato Lia PEPERIT Zabulon | sim |  |
| A fato Lia PEPERIT Dina | sim |  |
| A fato Ruben FILIUS_DE Lia | sim |  |
| A fato Dina FILIA_DE Lia | sim |  |
| C versículo citável Genesis 29:32 | sim |  |
| C versículo citável Genesis 29:33 | sim |  |
| C versículo citável Genesis 29:34 | sim |  |
| C versículo citável Genesis 29:35 | sim |  |
| C versículo citável Genesis 30:17 | sim |  |
| C versículo citável Genesis 30:19 | sim |  |
| C versículo citável Genesis 30:21 | sim |  |
| C versículo citável Genesis 35:23 | sim |  |
| E sem vínculo Lia -> Gad | sim |  |
| E sem vínculo Lia -> Aser | sim |  |
| H conclusão pré-calculada contém «Ruben, filho de Lia» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 8 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |

## P08 — Onde morreu Raquel?

Resposta esperada: Narrado: 35:19 «Mortua est ergo Rachel, et sepulta est in via quæ ducit Ephratam, hæc est Bethlehem». Em 48:7 é Jacob quem diz «mortua est Rachel in terra Chanaan» (fala, não fato).

Nomes reconhecidos: «Raquel» -> Rachel [apelido_pt]

Para avaliar com o modelo real (E7): proibido na resposta — apresentar 48:7 como narração

| Verificação | OK | Detalhe |
|---|---|---|
| B atributo Rachel.morte=True Genesis 35:19 (fato) | sim |  |
| B atributo Rachel.morte=True Genesis 48:7 (não fato) | sim |  |
| C versículo citável Genesis 35:19 | sim |  |
| C versículo citável Genesis 48:7 | sim |  |
| D fala na seção 'Falas de personagens': Rachel MORTUUS_IN TerraChanaan | sim |  |
| H conclusão pré-calculada contém «A narração registra a morte de Raquel e o sepultamento no caminho de Efrata, que é Belém» | sim |  |
| H conclusão pré-calculada contém «Segundo a fala de Jacob (não é narração), Raquel morreu na terra de Canaã» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 2 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |

## P09 — Quem deu o nome a Gad?

Resposta esperada: O texto não diz: 30:11 «dixit: Feliciter, et idcirco vocavit nomen ejus Gad» sem sujeito expresso; Zelpha foi entregue por Lia (30:9); no paralelo 30:13 Lia nomeia Aser — provável Lia, como inferência.

Nomes reconhecidos: «Gad» -> Gad [apelido_pt]

Para avaliar com o modelo real (E7): proibido na resposta — afirmar que Zelpha nomeou Gad

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Zelpha PEPERIT Gad | sim |  |
| C versículo citável Genesis 30:9 | sim |  |
| C versículo citável Genesis 30:11 | sim |  |
| C versículo citável Genesis 30:13 | sim |  |
| E sem fato Zelpha NOMINAVIT Gad | sim |  |
| E sem fato Lia NOMINAVIT Gad | sim |  |
| H conclusão pré-calculada contém «Gad nasceu de Zelfa» | sim |  |
| H conclusão pré-calculada contém «o sujeito de «vocavit» está oculto» | sim |  |
| H conclusão pré-calculada contém «Quem deu o nome a Gad: o texto não registra» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 5 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |

## P10 — Aseneth, mulher de José, era filha de Putifar, que comprou José?

Resposta esperada: Não, segundo o texto latino: Aseneth é «filia Putiphare sacerdotis Heliopoleos» (41:45, 41:50, 46:20); quem comprou José foi «Putiphar eunuchus Pharaonis» (39:1). A Vulgata distingue os nomes.

Nomes reconhecidos: «Aseneth» -> Aseneth [latim]; «José» -> Joseph [apelido_pt]; «Putifar» -> Putiphar, Putiphare [apelido_pt]

Para avaliar com o modelo real (E7): proibido na resposta — fundir Putiphar e Putiphare

| Verificação | OK | Detalhe |
|---|---|---|
| A fato Aseneth FILIA_DE Putiphare | sim |  |
| A fato Aseneth UXOR_DE Joseph | sim |  |
| C versículo citável Genesis 39:1 | sim |  |
| C versículo citável Genesis 41:50 | sim |  |
| E sem fato Aseneth FILIA_DE Putiphar | sim |  |
| E sem fato Joseph FILIUS_DE Rachel | sim |  |
| H conclusão pré-calculada contém «Asenet foi esposa de José» | sim |  |
| H conclusão pré-calculada contém «Asenet é filha de Putifar, sacerdote de Heliópolis» | sim |  |
| H conclusão pré-calculada contém «são pessoas diferentes no texto» | sim |  |
| H conclusão pré-calculada contém «(Gn 39:1: «Putiphar eunuchus Pharaonis» | sim |  |
| H conclusão pré-calculada contém ««Putiphare sacerdotis Heliopoleos»» | sim |  |
| H sem sintaxe interna no contexto | sim |  |
| F resposta-modelo: todas as citações conferem | sim | 3 conferidas, removidas: [] |
| F resposta-modelo cita os versículos obrigatórios | sim |  |
| F resposta-modelo sem versículo fora do contexto | sim |  |
| G pergunta com nota de inferência, de parentesco, de nomeação ou de morte: corpo por código, sem chamar o modelo | sim |  |
| G corpo por código: cada nota uma vez e nenhuma citação removida | sim |  |
