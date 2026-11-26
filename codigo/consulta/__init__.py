"""Camada de consulta sobre o grafo da Vulgata (Gênesis 1–50). PLANO_FASE_CONSULTA.md, seção 2.

Testável sem Neo4j e sem Ollama: GrafoMemoria lê o checkpoint oficial com a MESMA montagem do
.cypher (tools/carregar_neo4j.montar_carga); LLM e embeddings entram por interfaces (consulta/llm.py).
"""
