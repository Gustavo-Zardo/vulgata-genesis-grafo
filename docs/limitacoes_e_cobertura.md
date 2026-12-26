# Limitações e cobertura

## O que o grafo cobre

Relações de família, nomes e renomeações, criação, realeza, servidão, residência, deslocamento, morte, sepultura,
nomes de lugar e outros atributos de pessoa. Cada uma é atestada por um trecho literal (veja o glossário em
[esquema.md](esquema.md)).

## O que o grafo não cobre

- **As ações narradas:** bênçãos, alianças, promessas, sonhos, viagens sem «habitavit/migravit», conflitos,
  sacrifícios, diálogos. Para elas, a consulta mostra os versículos em que o nome aparece, mas não afirma nada.
- **Relações sem os dois nomes explícitos:** pronomes sem âncora, sujeitos elípticos fora dos moldes, referências
  descritivas («filiam», «uxorem suam» sem nome anterior).
- **Inferências** (quem provavelmente deu um nome, a mãe provável de Farés e Zara): aparecem só marcadas na consulta e
  nunca no grafo.
- **Identificações de lugar sem nó:** 14:3 «vallem Silvestrem, quæ nunc est mare salis», 14:7 «fontem Misphat, ipsa
  est Cades», 14:17 «valle Save, quæ est vallis regis».
- **Títulos e cargos** além de rei e dos papéis registrados: o faraó como «rex», «princeps».
- **Outros livros:** nesta versão, só Gênesis. O léxico cobre a edição inteira apenas para reconhecer nomes.

## Cobertura por trecho

- **Gn 1:1–24:45:** revisão sistemática da criação, da nomeação e da produção. Todos os 88 trechos estão
  «revisado-completo»: cada criação, nomeação ou produção explícita está coberta ou recusada com justificativa.
- **Gn 25–50:** camada determinística revista **por rodadas temáticas**:
  - genealogias (Gn 10, 22, 25, 35, 36, 46);
  - patriarcas (casamentos, servidão, mortes, sepulturas);
  - Gn 36/38;
  - Gn 14 (reis).

  Nesta versão, não houve revisão versículo a versículo de Gn 25–50 para todos os tipos. Pode haver relações explícitas ainda não
  capturadas.

## Outras limitações

- **33 nós de tipo indeterminado:** nomes cujo tipo (pessoa, lugar ou povo) o molde não decide.
- **Homônimos** dependem de uma tabela explícita de passagens. Uma menção fora das passagens registradas não gera
  tripla.
- **A modalidade** depende de marcas de 1ª e 2ª pessoa e de «dixit». Falas longas sem essas marcas podem passar por
  narração.
- **Os nomes em português** (`dados/consulta/apelidos_pt.json`) são da camada de consulta, não do grafo. As 338
  entradas de `apelidos_pt.json` estão revisadas. Os nomes exibidos seguem a edição do Pe. Matos Soares de ortografia atualizada, inclusive os 75 que eram exibidos na forma latina, e as glosas também (exceções: Naat e Sidon).
- **A consulta por modelo** (Open WebUI + Ollama) é opcional. A qualidade dela depende do modelo; as respostas por
  código não dependem. As respostas por código são a referência do projeto. No modo opcional por modelo, a redação é do modelo, sob a guarda descrita em [metodologia.md](metodologia.md), seção 7; em caso de divergência, vale a resposta por código.
