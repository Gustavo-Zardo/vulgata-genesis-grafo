# Revisão dos nomes exibidos (formas católicas, que seguem a Vulgata)

Pedido do usuário em 2026-11-26, depois do teste real do v19 («outro nome de Segor» exibiu «Zoar»). Commit de referência: `47fcf70` (Pipe 0.1.235640). Só a camada de consulta muda (`consulta/apelidos_pt.json`, gerado por `tools/gerar_apelidos_pt.py`): ids, evidências e grafo ficam como estão.

**Critério:** o nome exibido é a forma das Bíblias católicas que seguem a Vulgata (Segor, não Zoar). A forma antiga (hebraica/protestante) fica só para a busca: como **variante** da entrada ou, quando a diferença é só o acento, pela própria chave sem acento («Selá» acha Sela).

**Estado revisado:** todas com `revisado: true`. As 11 formas que você deu e Semeber, Salém e Ponto já estavam assim; as 64 propostas dos grupos B, C e D foram aprovadas por você em 2026-11-26 e movidas para `EXIBICAO_DO_USUARIO` (`EXIBICAO_REVISAO` ficou vazio, para propostas futuras). A coluna «revisado antes» mostra o estado da forma antiga em `8abf86a`.

Colunas: **Revisado antes** = `revisado` da entrada antiga em `8abf86a`; **Revisado agora** = no `apelidos_pt.json` atual; **Forma antiga na busca** = como a forma antiga continua sendo reconhecida.

## A. do usuário — 11 entradas

| id | nome antigo | nome novo | grupo | motivo / fonte do critério | revisado antes | revisado agora | forma antiga na busca |
|---|---|---|---|---|---|---|---|
| `Segor` | Zoar | **Segor** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | sim | sim | variante |
| `Bara` | Bera | **Bara** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Bersa` | Birsa | **Bersa** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Sennaab` | Sinabe | **Senaab** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Adama` | Admá | **Adama** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | sim | sim | variante |
| `Seboim` | Zeboim | **Seboim** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | sim | sim | variante |
| `Sennaar` | Sinear | **Senaar** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Thadal` | Tidal | **Tadal** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Amraphel` | Anrafel | **Amrafel** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Arioch` | Arioque | **Arioc** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | não | sim | variante |
| `Chodorlahomor` | Quedorlaomer | **Codorlaomor** | do usuário | forma dada pelo usuário (Bíblias católicas, que seguem a Vulgata), 2026-11-26 | sim | sim | variante |

## B. patriarcas e genealogias (aprovada em 2026-11-26) — 35 entradas

| id | nome antigo | nome novo | grupo | motivo / fonte do critério | revisado antes | revisado agora | forma antiga na busca |
|---|---|---|---|---|---|---|---|
| `Bala` | Bila | **Bala** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Zelpha` | Zilpa | **Zelfa** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Cetura` | Quetura | **Cetura** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Bathuel` | Betuel | **Batuel** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Melcha` | Milca | **Melca** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Thare` | Tera / Terá | **Taré** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Nemrod` | Ninrode | **Nemrod** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Abimelech` | Abimeleque | **Abimelec** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Amalech` | Amaleque | **Amalec** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Her` | Er | **Her** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Phaleg` | Pelegue | **Faleg** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Sarug` | Serugue | **Sarug** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Sale` | Salá | **Salé** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Jectan` | Joctã | **Jectã** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Jared` | Jarede | **Jared** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Noema` | Naamá | **Noema** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Rahuel` | Reuel | **Rahuel** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Basemath` | Basemate | **Basemat** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Sebeon` | Zibeão | **Sebeon** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Eser` | Ezer | **Eser** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Hemor` | Hamor | **Hemor** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Aseneth` | Asenate | **Asenet** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Zabulon` | Zebulom | **Zabulon** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Nephthali` | Naftali | **Neftali** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Nabaioth` | Nebaiote | **Nabaiot** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Madian` | Midiã | **Madiã** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Cenez` | Quenaz | **Cenez** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Core` | Corá | **Coré** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Sidon` | Sidom | **Sidon** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Ephron` | Efrom | **Efron** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Sela` | Selá | **Sela** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | mesma chave sem acento |
| `Dina` | Diná | **Dina** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | mesma chave sem acento |
| `Reu` | Reú | **Reu** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | mesma chave sem acento |
| `Melchisedech` | Melquisedeque | **Melquisedec** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Mambre@Gen14:13` | Mambre / Mamre | **Mambré** | patriarcas e genealogias | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | mesma chave sem acento; variante |

## C. lugares (aprovada em 2026-11-26) — 3 entradas

| id | nome antigo | nome novo | grupo | motivo / fonte do critério | revisado antes | revisado agora | forma antiga na busca |
|---|---|---|---|---|---|---|---|
| `Bersabee` | Berseba | **Bersabéia** | lugares | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `Gerara` | Gerar | **Gerara** | lugares | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |
| `ConvallisMambre` | Manre | **Vale de Mambré** | lugares | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | sim | sim | variante |

## D. rascunho do v17 (aprovada em 2026-11-26) — 26 entradas

| id | nome antigo | nome novo | grupo | motivo / fonte do critério | revisado antes | revisado agora | forma antiga na busca |
|---|---|---|---|---|---|---|---|
| `Cedar` | Quedar | **Cedar** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Mabsam` | Mibsão | **Mabsam** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Masma` | Misma | **Masma** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Duma` | Dumá | **Duma** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | mesma chave sem acento |
| `Massa` | Massá | **Massa** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | mesma chave sem acento |
| `Hadar` | Hadade | **Hadar** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Cedma` | Quedemá | **Cedma** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Camuel` | Quemuel | **Camuel** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Cased` | Quésede | **Cased** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Azau` | Hazo | **Azau** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Pheldas` | Pildas | **Feldas** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Jedlaph` | Jidlafe | **Jedlaf** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Roma` | Reumá | **Roma** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Aduram` | Adorão | **Aduram** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Decla` | Dicla | **Decla** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Latusim` | Letusim | **Latusim** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Loomin` | Leumim | **Loomim** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Epha` | Efá | **Efa** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | mesma chave sem acento |
| `Opher` | Éfer | **Ofer** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Eldaa` | Elda | **Eldaa** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Mesraim` | Mizraim | **Mesraim** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Phetrusim` | Patrusim | **Fetrusim** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Moab` | Moabe | **Moab** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Ammon` | Amom | **Amon** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Jabel` | Jabal | **Jabel** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | variante |
| `Saba@Gen10:28`, `Saba@Gen10:7#1`, `Saba@Gen10:7#2`, `Saba@Gen25:3` | Sabá | **Saba** | rascunho do v17 | proposta minha pelo mesmo critério (forma católica pela grafia da Vulgata), aprovada pelo usuário em 2026-11-26 | não | sim | mesma chave sem acento |

## E. Confirmadas sem mudança de nome — 3 entradas

| id | nome | grupo | motivo / fonte do critério | revisado antes | revisado agora |
|---|---|---|---|---|---|
| `Pontus` | Ponto | do usuário | já na forma católica (confirmado pelo usuário, 2026-11-26) | não | sim |
| `Salem` | Salém | do usuário | já na forma católica (confirmado pelo usuário, 2026-11-26) | não | sim |
| `Semeber` | Semeber | do usuário | já na forma católica (confirmado pelo usuário, 2026-11-26) | não | sim |

## Resumo

- 75 entradas mudam de nome exibido (78 nós; Sabá → Saba cobre os 4 homônimos «Saba»): 11 dadas por você e 64 propostas minhas aprovadas por você em 2026-11-26. Todas com `revisado: true`.
- 38 das propostas trocaram um nome que você tinha revisado com a forma antiga (grupos B e C); as do grupo D eram rascunho do v17. Com a aprovação, todas passaram a `revisado: true`.
- Entradas juntadas: Mambre e Mamre viraram «Mambré»; Tera e Terá já eram uma entrada só e viraram «Taré». Corá → Coré se juntou à entrada «Coré» que já existia (aprovada com as demais). Por isso o arquivo foi de 243 para 241 entradas.
- «Bala» não é aceito em minúscula, porque «bala» é palavra do português (`PALAVRAS_PT_EXIBICAO`).
- **Ficaram de fora, de propósito:** Obal, porque «Ebal» também é o nó de 36:23; Temá, porque «tema» é palavra comum. Também não mudam os nomes que já coincidem com a forma católica (Abraão, Isaac, Jacó, José, Raquel, Lia, Labão…).
- **Critério (CLAUDE.md, «Decisões do usuário»):** forma das Bíblias católicas traduzidas da Vulgata (Pe. Matos Soares, Ave-Maria); na dúvida, a mais próxima do latim; formas hebraicas/protestantes só como variantes de busca. Nome novo entra como proposta em `EXIBICAO_REVISAO` (`revisado: false`) até a aprovação.
- Continuam em rascunho (`revisado: false`) 25 entradas do v17 e de Gn 14 que não mudaram de nome (Obal, Temá, Escol, Aner, Elamita, gentílicos…).

## F. Revisão dos 25 rascunhos do v17 e de Gn 14 (usuário, 2026-11-26)

Conferida pelo usuário com a Bíblia do Pe. Manuel de Matos Soares, que passa a ser a referência de desempate. 20
ficaram como propostos (Jubal, Casluim, Gergeseu, Jebuseu, Araceu, Amateu, Samareu, Abimael, Ofir, Elamita, Aner,
Escol, Moabita, Amonita, Buz, Assurim, Abida, Adbeel, Jetur, Nafis). Todos os 25 estão com `revisado: true`.

| id | nome antigo | nome novo | motivo / fonte do critério | forma antiga na busca |
|---|---|---|---|---|
| `Sinæi` | Sineu | **Cineus** | Matos Soares | variante (Sineu, Sineus) |
| `Aradii` | Arádio | **Aradeus** | Matos Soares | variante (Arádio, Arádios) |
| `Uzal` | Uzal | **Usal** | Matos Soares | variante |
| `Ebal@Gen10:28` | Obal | **Ebal** («Ebal, filho de Jectã (10:28)» quando é preciso distinguir do Ebal de 36:23) | Matos Soares + epíteto pedido pelo usuário | variante (Obal); a busca por «Ebal» traz os dois |
| `Thema` | Temá | **Tema** (exige maiúscula: «tema» é palavra comum) | pedido do usuário | mesma chave sem acento |

