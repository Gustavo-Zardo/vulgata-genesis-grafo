# Conjunto de avaliação

| Arquivo | Conteúdo |
|---|---|
| `perguntas.jsonl` | 223 perguntas reais, de testes no Open WebUI e das rodadas de revisão, com a **resposta esperada da consulta por código** (sem modelo de linguagem) |
| `perguntas_curadas.json` | 10 perguntas com resposta escrita à mão, versículos obrigatórios, fatos e atributos esperados e o que é proibido na resposta; servem para avaliar respostas de um modelo de linguagem |
| `AVALIACAO_OFFLINE.md` | resultado das 10 perguntas curadas sobre o contexto montado para o modelo (10/10) |

## `perguntas.jsonl`

Campos por linha:
- `id`;
- `pergunta`, como foi feita, inclusive com erros de digitação reais («Issac», «noma»);
- `modo`: perfil, parentesco, nomeação, inferência, verificação, leitura ou criação;
- `categorias`;
- `versiculos_citados`;
- `resposta_esperada`: o corpo da resposta, sem o rodapé de fontes.

Categorias:
- **`o_texto_nao_diz`** (94): em algum item, a resposta diz que nem o texto nem o grafo registram, que o texto não
  afirma, ou que o nome não aparece em Gênesis. Ex.: «Quem deu o nome a Abel?», «Abraão teve dois filhos?».
- **`fala_de_personagem`** (40): a resposta separa a fala da narração. Ex.: 48:7 e 49:31, fala de Jacob; 14:19,
  Melquisedec.
- **`inferencia_marcada`** (10) e **`deducao_marcada`** (41): a resposta acrescenta algo que o texto não diz, marcado
  como inferência ou dedução e nunca como fato.
- **`veredito: …`**: os quatro vereditos da verificação de afirmações (literal, próximo, não afirma, não cobre).

Para reproduzir as respostas: `cd codigo && python -m unittest tests.test_pacote`. O teste também confere o
`SHA256SUMS`.
