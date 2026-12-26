# Regras e decisões

Decisões que definem o que entra no grafo e como a consulta responde, na ordem em que foram tomadas. Toda decisão
vale com evidência literal da edição; as que revogaram outras estão indicadas.

## Princípios

- **Uma fonte por camada:** nesta versão, só o texto da edição Tweedale; nada de outras bases, traduções ou dicionários. Camadas futuras serão separadas e identificadas.
- **Detector conservador:** canonicalização por dicionário explícito, sem regras genéricas de declinação, e sem
  expandir objetos coordenados além do que cada molde prevê.
- **Política do grafo:** SUPPORTED = só tripla de detector. A relação proposta só pelo modelo fica fora. Em conflito
  de tipo no mesmo par, vale o detector.
- **Fato × fala:** fala de personagem é registrada com o falante e não conta como fato. A fala divina performativa e
  as ordens criadoras contam.
- **Versículo exato:** toda relação cita o versículo do próprio trecho. Evidência que atravessa versículos vizinhos é
  citada versículo a versículo.

## Criação (Gn 1–2)

- «Dominus Deus» = o nó Deus (D1).
- Entidade descrita que o texto já nomeou usa esse nó: 3:20 «uxoris suæ» = Mulier (D2).
- 2:22 → Deus CREATED Mulier, o resultado e não a costela (D3).
- Verbo de criação (creavit, fecit, formavit, plantaverat, ædificavit, produxit) com agente Deus e objeto explícito →
  CREATED (D4, D9).
- Agentes humanos (altares, cidades, vinha) não são criação: viram AEDIFICAVIT quando o agente é nomeado.
- Objetos diretos coordenados do mesmo verbo de criação entram, inclusive 1:16 «et stellas» (decisão 3). Isso revoga
  «só o primeiro objeto» para criação; PRODUCES continua só com o primeiro.
- Ordens criadoras sem «Fiat» (Germinet, Producant, Producat, Faciamus) → COMMANDS_EXISTENCE_OF, em fala divina.
  «Faciamus» é exortação (façamos) e aparece assim na consulta.
- Fora do grafo, de propósito:
  - 2:19-20 (Adão dá nome aos animais, sem nome específico; D6);
  - relativas («qui creavit»), passivas e futuros;
  - «Virago» (2:23);
  - a maldição de 3:15-16;
  - 2:18 «faciamus ei adjutorium».

## Nomes e renomeações

- NAMED/HAS_NAME para as nomeações de Deus em Gn 1 e para 3:20 (Adão nomeia Heva).
- RENAMED pela fala divina performativa: 17:5 Abram → Abraham, 17:15 Sarai → Sara, 32:28 e 35:10 Jacob → Israel.
- NOMINAVIT (quem deu o nome a um filho) só com nomeador explícito, ou com sujeito elíptico no mesmo versículo ou no
  seguinte, que então é a mãe.
- Quando o sujeito oculto não é a mãe (41:51-52, Manassés e Efraim; 30:11, Gad), não há NOMINAVIT. A consulta diz que
  o texto não registra e acrescenta uma inferência marcada.
- 41:45, o nome egípcio dado a José, é o atributo `nome_dado` «Salvator mundi», com a nota de que o nome original não
  aparece na Vulgata.

## Família

- GENUIT («gerou») só com os dois nomes explícitos no mesmo versículo, incluindo listas coordenadas após «genuit». A
  idade ao gerar vem só do molde «Vixit X N annis, et genuit Y».
- FILIUS_DE pelas listas «Filii X: A, B…», por aposição («Isaac filius suus») e por moldes explícitos de genealogia.
  O genitor (pai ou mãe) é marcado onde o texto determina.
- PEPERIT (mãe → filho) pelo verbo de parto, com a mãe explícita ou na referência feminina mais próxima.
- FRATER_DE e SOROR_DE só com as palavras e os dois nomes:
  - «frater» também se usa em Gênesis para parentes próximos (Abrão e Ló; Jacó e Labão), e esses pares não viram
    FRATER_DE;
  - SOROR_DE de Sara/Sarai e Rebeca só existe em fala (12:13, 20:2, 20:12, 26:7), com a contestação literal de 26:9.
- UXOR_DE, CONCUBINA_DE e ANCILLA_DE por casamento ou servidão explícitos. Os cônjuges aparecem com as renomeações
  (Sarai/Sara, Abram/Abraham).
- PATER_GENTIS: antepassado → povo (os povos de Canaã, os moabitas, os amonitas). GENUIT e PATER_DE ficam só entre
  pessoas.
- Putiphar (eunuco, 39:1) e Putiphare (sacerdote, 41:45) são pessoas diferentes, distinguidas pelo atributo `papel`.
- Os faraós são homônimos por título: o de Abraão (12:15) e o de José (37:36).

## Morte, sepultura, lugares

- MORTUUS_IN e SEPULTUS_IN com sujeito nominativo e lugar explícito. As de 48:7 e 49:31 estão em fala de Jacó.
- HABITAVIT_IN e MIGRAVIT_AD/DE com o sujeito na mesma oração do verbo.
- Atributos `morte` e `duracao_vida` só nas fórmulas fixas («facti sunt omnes dies X N anni, et mortuus est»), com o
  numeral latino e sem somas.
- Nome de lugar (`nomen_loci`), outro nome (Segor «Bala», 14:2) e gentílico («Abram Hebræo») são atributos.

## Gênesis 14 e realeza

- REX_DE pelos moldes explícitos de 14:1, 14:2, 14:9 e 14:18 e pelos reis de Edom (36:31-39, com ordem e
  predecessor).
- Os «rex Sodomorum» sem nome não são ligados a Bara.
- Thadal «rex gentium» é só o papel literal, sem lugar.

## Consulta

- Respostas por código, sem modelo, para os casos cobertos.
- A citação principal de cada item tem a forma de uma das pontas, de preferência das duas; versículos de âncora só no
  rodapé de fontes. Todo versículo citado no corpo também aparece no rodapé.
- Nenhuma afirmação além do grafo. Quando falta o registro: «nem o texto nem o grafo registram». Inferência só
  marcada como inferência.
- Em perguntas de parentesco, só homônimos que são pessoas. Com várias pessoas de mesmo nome, uma linha por pessoa,
  com o epíteto do texto quando houver («Seir, o horreu (36:20)»).
- **Nomes exibidos — hierarquia** (decisão do usuário, 2026-12-03). Decidem só traduções da Vulgata; o nível de baixo
  só entra quando o de cima não resolve (não é votação):
  1. Pe. Matos Soares, edição com ortografia atualizada (Baixe Livros, 2026, rev. Elder Franca) — sempre;
  2. Pe. Matos Soares, edição de 1932 — só quando a de 2026 tem erro evidente ou diverge de si mesma;
  3. Pe. Antônio Pereira de Figueiredo (traduzida da Vulgata, domínio público) — só quando a Matos Soares não dá o nome
     (pronome, paráfrase).

  As Bíblias católicas traduzidas das línguas originais (Ave-Maria, CNBB, Pastoral, Jerusalém) entram só como variantes
  de busca e nunca decidem a exibição; delas guardamos só nomes próprios, nunca texto. As formas hebraicas e
  protestantes também ficam só como variantes de busca: Segor, não Zoar; Zelfa, não Zilpa. Exceções já decididas pelo
  usuário: Naat (36:13) e Sidon (10:15) ficam como estão. As glosas dos nós que não são nomes próprios (árvore da ciência
  do bem e do mal, dupla caverna…) também seguem o nível 1; a forma anterior continua na busca.
- Nesta versão, o texto de outros livros não entra nas respostas. Para nomes ausentes de Gênesis, só a primeira ocorrência na
  Vulgata (ex.: «Moyses», Êxodo 2:10), sem texto.
