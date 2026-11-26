# Instalar a consulta no Open WebUI (Pipe)

A Pipe `codigo/openwebui/vulgata_pipe.py` é um arquivo único. Ela embute o código de `codigo/consulta/` e cria o
modelo «Vulgata (Gênesis 1–50)» no Open WebUI. A versão está no cabeçalho (`version:`).

## Pré-requisitos

- **Neo4j 5** com o grafo carregado: execute `dados/neo4j/carga_v19.cypher` num banco vazio.
- **Ollama** com `qwen3:8b`, para as perguntas que a camada por código não cobre. Opcionalmente, `embeddinggemma` e
  um índice de embeddings para a busca de trechos.
- **Open WebUI** com acesso aos dois serviços.

## Passos

1. **Dados:** copie `dados/consulta/apelidos_pt.json`, `glosas_pt.json` e `formas_latinas.json` para uma pasta que o
   Open WebUI leia (padrão da valve `DADOS_DIR`: `/app/backend/data/vulgata`). Para a busca por embeddings, gere o
   índice com `codigo/ingestao/gerar_embeddings_gen_1_50.py` e copie-o para a mesma pasta. Sem o índice, a Pipe usa
   só o grafo.
2. **Pipe:** em *Admin → Functions*, crie uma função nova e cole o conteúdo de `codigo/openwebui/vulgata_pipe.py`.
3. **Valves:**

| Valve | Padrão | Observação |
|---|---|---|
| `NEO4J_URI` | `bolt://localhost:7687` | endereço do Neo4j visto de dentro do Open WebUI |
| `NEO4J_USER`, `NEO4J_DATABASE` | `neo4j` | |
| `NEO4J_PASSWORD` | vazio | **digite aqui**; nunca no código |
| `OLLAMA_URL` | `http://localhost:11434` | |
| `MODELO` | `qwen3:8b` | usado sem raciocínio (think = false) |
| `NUM_CTX` | `8192` | não use menos: o Ollama cortaria o contexto em silêncio |
| `TEMPERATURA` | `0` | |
| `DADOS_DIR` | `/app/backend/data/vulgata` | pasta do passo 1 |

4. Salve e recarregue a página (F5).

## Teste

| Pergunta | A resposta deve |
|---|---|
| Quem foi Zelfa? | perfil por código; «Zelfa é serva de Lia (Gn 35:26: «Zelphæ ancillæ Liæ»)» |
| Quem deu o nome a Gad? | «o texto não registra», com a inferência marcada (provavelmente Lia) |
| Quem é a mãe de Isaac? | «Sara é a mãe de Isaac (Gn 21:3: «… quem genuit ei Sara, Isaac»)» |
| É verdade que Sara era irmã de Abraão? | veredito «algo próximo (só em fala)»: 12:13, 20:2, 20:12 |
| abra Gênesis 1:1 | o versículo em latim |

A Pipe roda a consulta fora do laço de eventos do Open WebUI (`async def pipe` + `asyncio.to_thread`) e responde na
hora às tarefas de fundo (título, tags). Depois de reiniciar o Open WebUI, recarregue a página.
