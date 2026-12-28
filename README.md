# Grafo de conhecimento de Gênesis 1–50 (Vulgata Clementina)

*English version: [README.en.md](README.en.md)*

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24563581.svg)](https://doi.org/10.5281/zenodo.24563581)

Grafo de pessoas, lugares, povos e relações de **Gênesis 1–50**, extraído da *Biblia Sacra juxta Vulgatam
Clementinam*, editio electronica, ed. Michael Tweedale (Londres, 2005). Cada relação traz:
- o **versículo**;
- o **trecho latino literal** que a sustenta;
- a forma literal de cada uma das duas pontas;
- a **modalidade**: narração, fala divina, ordem ou fala de personagem.

Fala de personagem **não** conta como fato.

- **Versão:** 1.1.1 (= 1.1.0 com o DOI da 1.1.0 nos metadados; grafo = checkpoint v20; Gênesis congelado: daqui em diante, só correção de fato errado; mudanças desde a 1.0.1 no [CHANGELOG](CHANGELOG.md); sha256 em `SHA256SUMS`)
- **Autor:** Gustavo Guimarães Zardo
- **Repositório:** <https://github.com/Gustavo-Zardo/vulgata-genesis-grafo>
- **DOI (todas as versões):** [10.5281/zenodo.24563581](https://doi.org/10.5281/zenodo.24563581); versão 1.0.0: [10.5281/zenodo.24563582](https://doi.org/10.5281/zenodo.24563582); versão 1.1.0: [10.5281/zenodo.25702219](https://doi.org/10.5281/zenodo.25702219)

## Por que este projeto

Este projeto nasceu do desejo de construir uma ferramenta de ajuda ao estudo da Bíblia **focada na verdade**: que responda a perguntas sobre a Escritura mostrando sempre de onde vem cada afirmação, sem inventar, sem parafrasear livremente e sem atribuir ao texto o que ele não diz.

Assistentes de IA falam da Bíblia com fluência, mas muitas vezes misturam fontes ou afirmam com segurança o que o texto não sustenta. Aqui o caminho é o oposto: **nenhuma afirmação sem o trecho que a sustenta**, e o que o texto não diz é declarado como tal. As relações são extraídas por regras determinísticas e revisadas por uma pessoa. A IA não é o juiz.

### Para onde vai

Gênesis, na Vulgata Clementina, é a primeira etapa de um caminho mais longo:

1. **A Vulgata inteira**, livro por livro, com o mesmo método.
2. **Os textos nas línguas originais** (hebraico, aramaico e grego) e uma **comparação entre a Vulgata e os originais**.
3. **A doutrina da Igreja Católica.**
4. **Os comentários dos Padres da Igreja.**

A ferramenta estará completa quando reunir todo esse material, para **responder a perguntas** e para **apoiar a meditação** sobre passagens e livros da Bíblia.

Cada camada será uma **fonte separada e identificada**. A resposta dirá sempre se uma afirmação vem do texto bíblico, dos originais, do ensino da Igreja ou de um Padre, sem misturar uns com os outros.

Não há prazo: a prioridade é a exatidão, não a velocidade. Cada etapa será publicada como uma nova versão, com o seu DOI, quando estiver revisada.

**Para quem:** quem estuda a Bíblia (estudantes, catequistas, seminaristas, pesquisadores) e quem deseja meditar a Escritura com fidelidade ao texto e à Tradição.

**O que este projeto não é:** não é uma tradução nem um novo comentário, e não substitui o Magistério nem a orientação de um sacerdote. É uma ferramenta de consulta que mostra o que cada fonte diz.

## Números

| | |
|---|---|
| Entidades | 389 (314 pessoas, 27 lugares, 15 povos, 33 de tipo indeterminado) |
| Relações | 503, todas produzidas por detectores determinísticos com evidência literal (26 tipos: filiação, geração, parto, casamento, criação, realeza, nomeação, sepultamento, residência…) |
| Ocorrências | 562 (uma por versículo que atesta cada relação); 15 em fala de personagem |
| Atributos | 63 (morte, duração da vida, papel, nome de lugar, nome dado, gentílico, outro nome) |
| Citações | 710 ligações de entidade a versículo na carga do Neo4j (`CITADA_EM`, a partir das pontas de cada ocorrência) |
| Texto | os 1530 versículos de Gênesis e os 211 trechos usados na extração |

## O que há no pacote

| Pasta | Conteúdo |
|---|---|
| `dados/grafo/` | o grafo em JSON (como foi gerado) e em CSV: `nos.csv`, `arestas.csv`, `ocorrencias.csv`, `atributos.csv` |
| `dados/neo4j/` | `carga_v20.cypher`, a carga do mesmo grafo para o Neo4j 5 |
| `dados/texto/` | os versículos de Gênesis, os trechos e as correções de extração do PDF |
| `dados/consulta/` | camada de consulta em português (nomes exibidos, glosas, formas latinas) |
| `dados/lexico/` | léxico das formas de nome próprio da edição |
| `codigo/` | ingestão, detectores, montagem do grafo, carga no Neo4j, consulta e a Pipe do Open WebUI |
| `docs/` | esquema, metodologia, regras e decisões, limitações e cobertura, instalação da Pipe, revisões por tipo |
| `avaliacao/` | perguntas reais com a resposta esperada, incluindo os casos em que o texto não diz |

O esquema completo, com o glossário dos tipos de relação em português e inglês, está em
[docs/esquema.md](docs/esquema.md).

## Uso rápido

**CSV** (qualquer ferramenta):

```python
import csv
arestas = list(csv.DictReader(open("dados/grafo/arestas.csv", encoding="utf-8")))
print([a for a in arestas if a["relacao"] == "ANCILLA_DE"][0])
```

**Consulta em português, por código** (testado com Python 3.14; `pip install -r requirements.txt` instala `ollama`,
`neo4j` e `pydantic`, que o pipeline importa; a consulta por código não chama nenhum serviço):

```bash
cd codigo
python -c "
from consulta.grafo import GrafoMemoria
from consulta.llm import LLMFalso
from consulta.recuperacao import RecuperadorLexico
from consulta.responder import Consulta
q = Consulta(GrafoMemoria(), RecuperadorLexico(), LLMFalso(lambda m: ''))
print(q.perguntar('Quem foi Zelfa?').texto)"
```

O código acha os dados em `../dados/` sozinho. A variável `VULGATA_DADOS` aponta outra pasta com a mesma estrutura.
Perfis, parentesco, nomeação, verificação de afirmações («É verdade que…?») e leitura de versículos («abra Gênesis
35:26») são respondidos por código, sem modelo de linguagem, sempre com a citação latina.

**Neo4j 5:** `dados/neo4j/carga_v20.cypher` é Cypher puro, com os comandos separados por «;», para um banco vazio. O
carregador do projeto executa e valida a carga:
`python codigo/tools/carregar_neo4j.py --checkpoint dados/grafo/checkpoint_GEN_1_50_v20.json --gravar --env <arquivo
com NEO4J_PASSWORD=…>` e, depois, `--validar` (só leitura).

**Open WebUI:** veja [docs/instalar_pipe.md](docs/instalar_pipe.md).

## Como foi feito (resumo)

1. Texto extraído do PDF da edição (sha256 em [FONTE.md](FONTE.md)). Só se corrigiram artefatos da extração: trema,
   letra separada e hífen de quebra de linha.
2. Detectores determinísticos e moldes explícitos por versículo: listas por dicionário, sem regras genéricas de
   declinação. Cada tripla guarda a evidência literal, e cada ponta é atestada por um trecho literal.
3. Uma relação proposta só por um modelo de linguagem nunca entra no grafo: as 503 relações são todas de detector.
4. A modalidade é decidida pelo texto (1ª e 2ª pessoa, «dixit», fala divina performativa). Fala de personagem é
   registrada como fala.

Detalhes em [docs/metodologia.md](docs/metodologia.md) e [docs/regras_e_decisoes.md](docs/regras_e_decisoes.md).
Os comentários do código citam documentos internos de trabalho (decisões datadas, revisões, pendências) que não fazem
parte do pacote; o que eles decidiram está resumido em `docs/regras_e_decisoes.md`, e as tabelas de revisão por tipo
estão em `docs/revisoes/`. O que
o grafo **não** cobre está em [docs/limitacoes_e_cobertura.md](docs/limitacoes_e_cobertura.md).

## Fonte, licenças e citação

- **Texto latino:** *Biblia Sacra juxta Vulgatam Clementinam*, ed. Michael Tweedale, do Clementine Text Project, em
  **domínio público**. Como pede o projeto, este pacote reconhece a fonte, declara as modificações e encaminha erros
  tipográficos ao mantenedor. Detalhes e citação literal dos termos em [FONTE.md](FONTE.md).
- **Citações literais:** os trechos latinos do grafo são citações literais da edição, sem alteração de palavras.
- **Obra derivada:** o grafo, os CSVs, a carga, as glosas, os nomes em português e o conjunto de avaliação são obra
  derivada separada, sob **CC BY 4.0** ([LICENSE-DATA.md](LICENSE-DATA.md)). A licença vale só para essa obra.
- **Código:** **MIT** ([LICENSE](LICENSE)), Copyright (c) 2026 Gustavo Guimarães Zardo.
- **Como citar:** [CITATION.cff](CITATION.cff) e a citação sugerida abaixo. Cite também a edição-fonte.

## Citação sugerida

> Gustavo Guimarães Zardo (2026). *Grafo de conhecimento de Gênesis 1–50 (Vulgata Clementina, ed. Tweedale)*
> (versão 1.1.1) [conjunto de dados e código]. Zenodo. <https://doi.org/10.5281/zenodo.24563581>

O DOI acima é o do conceito: aponta sempre para a versão mais recente. Para citar exatamente uma versão, use o DOI dela: 1.0.0
<https://doi.org/10.5281/zenodo.24563582>; 1.1.0 <https://doi.org/10.5281/zenodo.25702219>. Cite também a fonte: *Biblia Sacra juxta Vulgatam Clementinam*, editio electronica, ed. Michael
Tweedale (Londres, 2005), Clementine Text Project (domínio público).

## Contato

Correções e sugestões: pelas *issues* do repositório (<https://github.com/Gustavo-Zardo/vulgata-genesis-grafo/issues>). Erros tipográficos **da
edição latina** vão ao mantenedor do Clementine Text Project (ver [FONTE.md](FONTE.md)).
