# Metodologia

## 1. Fonte desta versão

O grafo é 100% derivado do texto da *Biblia Sacra juxta Vulgatam Clementinam*, ed. Tweedale ([FONTE.md](../FONTE.md)).
Não se importa nenhuma entidade, relação, cronologia ou metadado de outras bases, traduções, dicionários ou
comentários. Ferramentas de análise do latim são permitidas, desde que toda tripla tenha como evidência um trecho
literal da edição.

Nesta versão, a única fonte é a Vulgata Clementina (ed. Tweedale). Camadas futuras (textos originais, doutrina da Igreja, Padres da Igreja) entrarão como fontes separadas e identificadas; nenhuma afirmação de uma camada será apresentada como se viesse de outra (ver README, «Para onde vai»).

## 2. Ingestão

- `codigo/ingestao/extrair_biblia.py` lê o PDF pelo sumário (73 livros, 35811 versículos) e corrige só os artefatos
  da camada de texto: trema separado, letra separada e hífen de quebra de linha. Guarda o texto do PDF ao lado do
  corrigido; `validar_ingestao.py` confere livros, páginas e a continuidade da numeração.
- `codigo/tools/gerar_chunks_gen_1_50.py` divide Gênesis em 211 trechos de até 8 versículos, sem misturar capítulos.
  Os trechos são a unidade de extração e de busca, mas toda referência é por **versículo**.

## 3. Extração: detectores determinísticos

Cada tipo de relação tem um detector (`codigo/tools/*_deterministic.py`) ou um **molde explícito por versículo**
(`codigo/tools/moldes_explicitos.py`):

- **Nomes** pelo léxico da edição (`dados/lexico/nomes.json`). Cada forma declinada é ligada ao nominativo por
  dicionário, sem regra genérica de declinação.
- **Homônimos** são nós distintos, com id pela primeira aparição (`Henoch@Gen4:17` × `Henoch@Gen5:18`). Cada menção
  é resolvida pela passagem, por uma tabela explícita (`codigo/tools/pessoas.py`).
- **Moldes conservadores:** sujeito na mesma oração do verbo; pronome ou sujeito elíptico só com uma âncora literal
  no versículo vizinho, que fica registrada (`evidencia_ancora`); objetos coordenados só onde o texto os coordena com
  o mesmo verbo.
- **Evidência por ponta** (`evidencia_pontas.py`): cada ocorrência guarda a forma literal de cada uma das duas pontas
  e onde ela está. Uma ocorrência sem as duas pontas atestadas é recusada (`checar_pontas.py`).

## 4. Modalidade e fato

A modalidade é decidida pelo texto (`modalidade_texto.py`):
- marcas de 1ª e 2ª pessoa na frase da evidência indicam fala de personagem;
- a fala divina performativa (17:5 «appellaberis Abraham») e as ordens criadoras («Fiat», «Producat») são fala divina
  ou ordem.

Fala de personagem **não conta como fato**. A relação fica no grafo, com `fato = false` e com o falante, para que a
consulta responda «segundo a fala de Jacó…» e não «o texto narra…».

## 5. Modelo de linguagem: só proposta, nunca fato

Numa execução antiga sobre Gn 1–24, um modelo de linguagem também propôs relações. A política adotada:
- uma relação proposta **só** pelo modelo nunca é aceita, e por isso não está neste pacote;
- uma rejeição do modelo nunca remove uma tripla de detector com evidência literal;
- ocorrências só do modelo não se fundem às relações de detector.

As 503 relações publicadas são todas de detector (`metodo_validacao = deterministic_*`).

## 6. Montagem e verificação

- `montar_checkpoint_gen_1_50.py` e `gerar_checkpoint_oficial.py` consolidam as relações por tripla canônica e unem
  as ocorrências entre trechos. O resultado é o checkpoint de cada versão (v19 = 1.0.0 e 1.0.1; v20 = 1.1.0).
- Cada versão nova é comparada com a anterior: nenhuma relação antiga muda sem decisão registrada. Ela passa também
  por casos de regressão por versículo, com relações esperadas e proibidas.
- `carregar_neo4j.py` gera a carga do Neo4j a partir do checkpoint. O `GrafoMemoria` da consulta usa a mesma
  montagem.

## 7. Camada de consulta (português)

`codigo/consulta/` responde **por código, sem modelo de linguagem**: perfil de pessoa, pai, mãe, filhos, cônjuges,
servidão, irmãos, nomeações, sepultamento, realeza, verificação de afirmações e leitura de versículos.
- Cada item cita o versículo e o trecho latino. A citação principal tem a forma de uma das pontas, e os versículos de
  âncora vão só para o rodapé.
- O que o grafo não registra é dito: «nem o texto nem o grafo registram».
- Inferências (como o nomeador provável de Gad) aparecem marcadas como inferência e não estão no grafo.

O modelo (Open WebUI + Ollama) só é chamado para perguntas que a camada por código não cobre. Mesmo assim, a resposta
passa por uma guarda que recusa:
- fala tratada como narração;
- parentesco, nomeação ou lugar ausentes do grafo;
- citação que não está no texto.

As respostas por código são a referência do projeto. No modo opcional por modelo, a redação é do modelo, sob a guarda descrita acima; em caso de divergência, vale a resposta por código.

## 8. Reprodução

- **Com os dados publicados:** a consulta, os CSVs e a carga do Neo4j funcionam direto (`codigo/` lê `../dados/`).
- **Do PDF:**
  1. obtenha o PDF (sha256 em [FONTE.md](../FONTE.md));
  2. rode `ingestao/extrair_biblia.py`, que gera `ingestao/versiculos_biblia.json`, e `tools/gerar_lexico.py`;
  3. rode os detectores (`tools/deterministico_livro.py`).

  O checkpoint v20 tem duas partes:
  - **Gn 25–50:** só a camada determinística;
  - **Gn 1–24:** a execução antiga recalculada sem modelo, com os detectores atuais.

  Na parte de Gn 1–24, só as triplas de detector entram, mas a estrutura por trecho daquela execução não está no
  pacote. Por isso a reprodução byte a byte do checkpoint não é garantida; as relações e as evidências, sim.
