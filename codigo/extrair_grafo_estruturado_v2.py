import argparse
import inspect
import hashlib
import json
import os
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import ollama
from neo4j import GraphDatabase
from pydantic import BaseModel, Field, PrivateAttr, ValidationError

from tools.named_deterministic import (
    derive_relationships,
    extract_namings,
)
from tools.created_deterministic import (
    derive_relationships as derive_created_relationships,
    extract_creations,
)
from tools.fecit_created_deterministic import (
    derive_relationships as derive_fecit_created_relationships,
    extract_fecit_creations,
)
from tools.commands_existence_deterministic import (
    derive_relationships as derive_commands_existence_relationships,
    extract_commands_existence,
)
from tools.causes_appearance_deterministic import (
    derive_relationships as derive_causes_appearance_relationships,
    extract_causes_appearance,
)
from tools.genuit_deterministic import (
    derive_relationships as derive_genuit_relationships,
    derive_evento_coordenado,
    extract_eventos_coordenados,
    extract_genuit,
)
from tools.nomen_deterministic import extract_nomen_loci, extract_nominavit
from tools.renamed_deterministic import extract_renamed
from tools.peperit_deterministic import extract_nominavit_parto, extract_peperit_so
from tools.evidencia_pontas import pontas_da_relacao
from tools.sepultus_deterministic import extract_sepultus
from tools.uxor_deterministic import extract_uxor
from tools.moldes_explicitos import extract_atributos as atributos_explicitos, extrator as extrator_explicito
from tools.moldes_explicitos import extract_eventos_coordenados as eventos_coordenados_explicitos
from tools.papel_deterministic import extract_papel
from tools.nome_dado_deterministic import extract_nome_dado
from tools.parentesco_deterministic import (
    extract_filia,
    extract_frater,
    extract_pater,
    extract_soror,
)
from tools.residencia_deterministic import (
    extract_habitavit as extract_habitavit_residencia,
    extract_migravit_ad,
    extract_migravit_de,
)
from tools.filius_deterministic import (
    derive_relationships as derive_filius_relationships,
    extract_filius,
)
from tools.eventos_deterministic import (
    extract_aedificavit,
    extract_habitavit,
    extract_mortuus,
)
from tools.vita_deterministic import (
    derive_atributos as derive_atributos_pessoa,
    extract_atributos as extract_atributos_pessoa,
)
from tools.pessoas import nome_exibicao, tipo_registrado
from tools.nomes_latinos import sem_diacriticos
from tools.produces_deterministic import (
    derive_relationships as derive_production_relationships,
    extract_productions,
)
from tools.validation_consistency import (
    julgamento_inconsistente,
)

# -----------------------------------------------------------------------------
# CONFIGURACAO
# -----------------------------------------------------------------------------
MODELO_EXTRATOR = os.getenv("MODELO_EXTRATOR", "qwen3.8:27b")
MODELO_VALIDADOR = os.getenv("MODELO_VALIDADOR", "qwen3.8:27b")
ARQUIVO_INDICE = Path(os.getenv("ARQUIVO_INDICE", "indice_chunks.json"))
PASTA_SAIDA = Path(os.getenv("PASTA_PIPELINE_V2", "pipeline_grafo_v2"))
ARQUIVO_CHECKPOINT = PASTA_SAIDA / "checkpoint_extracao_validacao.json"
ARQUIVO_SUPPORTED = PASTA_SAIDA / "relacoes_supported.json"
ARQUIVO_UNCERTAIN = PASTA_SAIDA / "relacoes_uncertain.json"
ARQUIVO_REJEITADAS = PASTA_SAIDA / "relacoes_rejeitadas.json"
ARQUIVO_NODES = PASTA_SAIDA / "nodes_normalizados.json"
ARQUIVO_CANDIDATAS = PASTA_SAIDA / "relacoes_candidatas.json"
ARQUIVO_RESUMO = PASTA_SAIDA / "resumo_pipeline.json"
ARQUIVO_EVENTOS_COORDENADOS = PASTA_SAIDA / "eventos_coordenados.json"
ARQUIVO_BACKUP_NEO4J = PASTA_SAIDA / "backup_neo4j_antes_v2.json"

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://127.0.0.1:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

# GENUIT (2026-11-09): relação SÓ determinística — fora do schema do LLM
# (RelacaoExtraida.relationship não muda), aceita na normalização e no Neo4j.
RELACOES_SOMENTE_DETERMINISTICAS = {"GENUIT"}

# Tipos só determinísticos adicionais (2026-11-09): registro genérico.
# (origem, tipo, função texto -> [dict de relação], método de validação)
DETECTORES_EXTRAS = [
    ("deterministic_mortuus_in", "MORTUUS_IN", extract_mortuus,
     "deterministic_explicit_mortuus_in"),
    # HABITAVIT_IN ampliado (2026-11-10): tools/residencia_deterministic.py (superconjunto do
    # molde antigo de eventos_deterministic) + deslocamento MIGRAVIT_AD / MIGRAVIT_DE.
    ("deterministic_habitavit_in", "HABITAVIT_IN", extract_habitavit_residencia,
     "deterministic_explicit_habitavit_in"),
    ("deterministic_migravit_ad", "MIGRAVIT_AD", extract_migravit_ad,
     "deterministic_explicit_migravit_ad"),
    ("deterministic_migravit_de", "MIGRAVIT_DE", extract_migravit_de,
     "deterministic_explicit_migravit_de"),
    ("deterministic_aedificavit", "AEDIFICAVIT", extract_aedificavit,
     "deterministic_explicit_aedificavit"),
    # Parentesco explícito (2026-11-10): filha, irmão, irmã, pai (tools/parentesco_deterministic.py).
    ("deterministic_filia_de", "FILIA_DE", extract_filia, "deterministic_explicit_filia_de"),
    ("deterministic_frater_de", "FRATER_DE", extract_frater, "deterministic_explicit_frater_de"),
    ("deterministic_soror_de", "SOROR_DE", extract_soror, "deterministic_explicit_soror_de"),
    ("deterministic_pater_de", "PATER_DE", extract_pater, "deterministic_explicit_pater_de"),
    # Renomeação por fala divina performativa (2026-11-10): 17:5 Abram->Abraham, 32:28/35:10 Jacob->Israel.
    ("deterministic_renamed", "RENAMED", extract_renamed, "deterministic_explicit_renamed"),
    # Nomeação de filho (2026-11-10): agente explícito no versículo, passado.
    ("deterministic_nominavit", "NOMINAVIT", extract_nominavit, "deterministic_explicit_nominavit"),
    # PEPERIT (2026-11-10): mãe -> filho, com nomeação pela mãe/nomeador explícito (tools/peperit_deterministic.py).
    ("deterministic_peperit", "PEPERIT", extract_peperit_so, "deterministic_explicit_peperit"),
    ("deterministic_nominavit_parto", "NOMINAVIT", extract_nominavit_parto, "deterministic_explicit_nominavit"),
    # SEPULTUS_IN (2026-11-11): pessoa sepultada -> lugar (tools/sepultus_deterministic.py).
    ("deterministic_sepultus_in", "SEPULTUS_IN", extract_sepultus, "deterministic_explicit_sepultus_in"),
    # UXOR_DE (2026-11-11): casamento explícito, esposa -> marido (tools/uxor_deterministic.py).
    ("deterministic_uxor_de", "UXOR_DE", extract_uxor, "deterministic_explicit_uxor_de"),
    # FILIUS_DE (2026-11-10): listas "Filii X: A, et B…"; relação própria (não
    # fundida com GENUIT). Recebe metadata para resolver homônimos.
    ("deterministic_filius_de", "FILIUS_DE",
     lambda texto, metadata=None: derive_filius_relationships(extract_filius(texto, metadata)),
     "deterministic_explicit_filius_de"),
    # Gn 36/38 (decisões do usuário, 2026-11-17): moldes EXPLÍCITOS por versículo (tools/moldes_explicitos.py) —
    # filiações, casamento e concubinato (CONCUBINA_DE: tipo novo, forma literal «concubina»).
    ("deterministic_explicito_filius_de", "FILIUS_DE", extrator_explicito("FILIUS_DE"),
     "deterministic_explicit_filius_de"),
    ("deterministic_explicito_filia_de", "FILIA_DE", extrator_explicito("FILIA_DE"), "deterministic_explicit_filia_de"),
    ("deterministic_explicito_soror_de", "SOROR_DE", extrator_explicito("SOROR_DE"), "deterministic_explicit_soror_de"),
    ("deterministic_explicito_frater_de", "FRATER_DE", extrator_explicito("FRATER_DE"),
     "deterministic_explicit_frater_de"),   # patriarcas (2026-11-17): 28:5 Laban, 36:6 Esau
    ("deterministic_explicito_uxor_de", "UXOR_DE", extrator_explicito("UXOR_DE"), "deterministic_explicit_uxor_de"),
    ("deterministic_explicito_concubina_de", "CONCUBINA_DE", extrator_explicito("CONCUBINA_DE"),
     "deterministic_explicit_concubina_de"),
    # 46:12 Her e Onan «mortui sunt … in terra Chanaan» (2026-11-17)
    ("deterministic_explicito_mortuus_in", "MORTUUS_IN", extrator_explicito("MORTUUS_IN"),
     "deterministic_explicit_mortuus_in"),
    # sepultamentos dos patriarcas (2026-11-17); falas de Jacó (49:31, 48:7) em fala_humana
    ("deterministic_explicito_sepultus_in", "SEPULTUS_IN", extrator_explicito("SEPULTUS_IN"),
     "deterministic_explicit_sepultus_in"),
    # REX_DE (tipo novo): Abimelech (20:2, 26:1) e reis de Edom (36:31-39), forma latina na aresta.
    ("deterministic_explicito_rex_de", "REX_DE", extrator_explicito("REX_DE"), "deterministic_explicit_rex_de"),
    # ANCILLA_DE (tipo novo, patriarcas 2026-11-17): serva -> senhora, forma literal (ancillam, famula, servam, ancillæ)
    ("deterministic_explicito_ancilla_de", "ANCILLA_DE", extrator_explicito("ANCILLA_DE"),
     "deterministic_explicit_ancilla_de"),
    # 14:19 (decisão do usuário, 2026-11-19): fala de Melquisedec «Deo excelso, qui creavit cælum et terram» ->
    # Deus CREATED Cælum/Terra em fala_humana (falante Melchisedech; nunca fato). CREATED segue no schema do LLM.
    ("deterministic_explicito_created", "CREATED", extrator_explicito("CREATED"), "deterministic_explicit_created"),
    # Genealogias restantes (decisões do usuário, 2026-11-20, REVISAO_GENEALOGIAS.md): GENUIT por molde explícito (lista
    # que atravessa versículos, verbo antes do sujeito, mãe que gera com o pai em dativo).
    ("deterministic_explicito_genuit", "GENUIT", extrator_explicito("GENUIT"), "deterministic_explicit_genuit"),
    # 4:25 Heva PEPERIT/NOMINAVIT Seth (âncora 4:1); 4:26 Seth NOMINAVIT Enos; 5:29 Lamech NOMINAVIT Noe
    ("deterministic_explicito_peperit", "PEPERIT", extrator_explicito("PEPERIT"), "deterministic_explicit_peperit"),
    ("deterministic_explicito_nominavit", "NOMINAVIT", extrator_explicito("NOMINAVIT"), "deterministic_explicit_nominavit"),
    # PATER_GENTIS (tipo novo, 2026-11-20, dúvida 4 opção B): antepassado -> povo (gens), verbo literal em `verbos`
    # (10:15-18 gentílicos de Chanaan; 19:37-38 Moab/Ammon; 22:21 Camuel «patrem Syrorum»)
    ("deterministic_explicito_pater_gentis", "PATER_GENTIS", extrator_explicito("PATER_GENTIS"),
     "deterministic_explicit_pater_gentis"),
    # Gn 14 (2026-11-26, REVISAO_GN14.md dúvida 9): residência em oração relativa (14:12, 14:13), só como ocorrência
    # nova de relações já narradas (13:12, 13:18)
    ("deterministic_explicito_habitavit_in", "HABITAVIT_IN", extrator_explicito("HABITAVIT_IN"),
     "deterministic_explicit_habitavit_in"),
]
RELACOES_SOMENTE_DETERMINISTICAS |= {tipo for _, tipo, _, _ in DETECTORES_EXTRAS}
METODOS_EXTRAS = {origem: metodo for origem, _, _, metodo in DETECTORES_EXTRAS}

# Atributos de ENTIDADE (decisão do usuário, 2026-11-09): duracao_vida e morte
# são atributos do nó da pessoa (substituem a relação VIXIT_ANNOS). Só
# determinísticos, com evidência literal e versículo; nunca vão ao LLM.
# (origem, função (texto, metadata) -> [dict], {atributo: método de validação})
DETECTORES_ATRIBUTOS = [
    ("deterministic_atributos_pessoa",
     lambda texto, metadata: derive_atributos_pessoa(extract_atributos_pessoa(texto, metadata)),
     {"duracao_vida": "deterministic_explicit_duracao_vida",
      "morte": "deterministic_explicit_morte"}),
    # Nomeação de lugar (2026-11-10): atributo do nó do lugar (referente demonstrativo, D2).
    ("deterministic_nomen_loci", extract_nomen_loci,
     {"nomen_loci": "deterministic_explicit_nomen_loci"}),
    # Papel literal por aposição (2026-11-11): Putiphar «eunuchus Pharaonis» × Putiphare «sacerdotis Heliopoleos».
    ("deterministic_papel", extract_papel, {"papel": "deterministic_explicit_papel"}),
    # Nome dado por agente humano em outra língua, só o sentido traduzido (2026-11-11): 41:45 Joseph, «Salvatorem mundi».
    ("deterministic_nome_dado", extract_nome_dado, {"nome_dado": "deterministic_explicit_nome_dado"}),
    # Morte por molde explícito (Gn 36/38, 2026-11-17): 36:34 Jobab, 36:36 Adad, 46:12 Her e Onan.
    ("deterministic_explicito_morte", atributos_explicitos, {"morte": "deterministic_explicit_morte",
                                                              "duracao_vida": "deterministic_explicit_duracao_vida",
                                                              # 35:18 «Benomi» (genealogias, 2026-11-20)
                                                              "nome_dado": "deterministic_explicit_nome_dado",
                                                              # Gn 14 (2026-11-26): Segor «Bala» (14:2, 14:8)
                                                              "outro_nome": "deterministic_explicit_outro_nome",
                                                              # Gn 14:13 Abram «Hebræo», Mambre «Amorrhæi»
                                                              "gentilico": "deterministic_explicit_gentilico"}),
]

RELACOES_PERMITIDAS = {
    "ABOVE",
    "CAUSES_APPEARANCE_OF",
    "COMMANDS_EXISTENCE_OF",
    "CREATED",
    "DIVIDES",
    "GATHERED_INTO",
    "GOVERNS",
    "HAS_NAME",
    "ILLUMINATES",
    "MOVED_OVER",
    "NAMED",
    "PART_OF",
    "PRODUCES",
    "SEPARATED",
}
# Tipos do schema do LLM com detector no registro DETECTORES_EXTRAS (CREATED, 14:19) não são "só determinísticos".
RELACOES_SOMENTE_DETERMINISTICAS -= RELACOES_PERMITIDAS

MAX_TENTATIVAS = 3

# -----------------------------------------------------------------------------
# SCHEMAS
# -----------------------------------------------------------------------------
class NodeExtraido(BaseModel):
    id: str = Field(min_length=1, max_length=120)
    label: str = Field(default="Entity", min_length=1, max_length=60)
    aliases: list[str] = Field(default_factory=list)


class RelacaoExtraida(BaseModel):
    source: str = Field(min_length=1, max_length=120)
    relationship: Literal[
        "ABOVE",
        "CAUSES_APPEARANCE_OF",
        "COMMANDS_EXISTENCE_OF",
        "CREATED",
        "DIVIDES",
        "GATHERED_INTO",
        "GOVERNS",
        "HAS_NAME",
        "ILLUMINATES",
        "MOVED_OVER",
        "NAMED",
        "PART_OF",
        "PRODUCES",
        "SEPARATED",
    ]
    target: str = Field(min_length=1, max_length=120)
    verse_start: int | None = Field(default=None, ge=1)
    verse_end: int | None = Field(default=None, ge=1)
    evidence: str = Field(min_length=1, max_length=900)
    # Modalidade (camada determinística). Atributo PRIVADO: não entra no schema
    # JSON enviado ao LLM (o prompt/schema do LLM não muda).
    _modalidade: str | None = PrivateAttr(default=None)
    # Atributos de detector (ex.: CREATED.verbos, decisão 3 de 2026-11-14). PRIVADO, fora do schema do LLM.
    _atributos: dict = PrivateAttr(default_factory=dict)


class RelacaoDeterministica(BaseModel):
    """Candidata de detector para tipos fora do schema do LLM (ex.: GENUIT).
    Mesmos campos de RelacaoExtraida, com relationship livre (validado contra
    RELACOES_SOMENTE_DETERMINISTICAS na normalização). Nunca é enviada ao LLM."""
    source: str = Field(min_length=1, max_length=120)
    relationship: str = Field(min_length=1, max_length=60)
    target: str = Field(min_length=1, max_length=120)
    verse_start: int | None = Field(default=None, ge=1)
    verse_end: int | None = Field(default=None, ge=1)
    evidence: str = Field(min_length=1, max_length=900)
    _modalidade: str | None = PrivateAttr(default=None)
    _atributos: dict = PrivateAttr(default_factory=dict)


class GrafoExtraido(BaseModel):
    nodes: list[NodeExtraido] = Field(default_factory=list)
    relationships: list[RelacaoExtraida] = Field(default_factory=list)


class JulgamentoRelacao(BaseModel):
    classificacao: Literal["SUPPORTED", "UNSUPPORTED", "UNCERTAIN"]
    confianca: float = Field(ge=0.0, le=1.0)
    justificativa: str = Field(min_length=1, max_length=700)
    evidencia_decisiva: str = Field(default="", max_length=600)


# -----------------------------------------------------------------------------
# PROMPTS
# -----------------------------------------------------------------------------
PROMPT_EXTRATOR = """
Voce extrai um knowledge graph estritamente fundamentado no CHUNK fornecido.

Retorne somente nodes e relationships explicitamente sustentados pelo texto.

RELACOES PERMITIDAS E DIRECAO:
- CREATED: source cria/faz/forma/produz diretamente target.
- COMMANDS_EXISTENCE_OF: source ordena explicitamente que target
  passe a existir.
  Exemplo: "Dixitque Deus: Fiat lux" sustenta:
  Deus --COMMANDS_EXISTENCE_OF--> Lux.
  Nao converta automaticamente COMMANDS_EXISTENCE_OF em CREATED.
- CAUSES_APPEARANCE_OF: source ordena ou causa explicitamente
  o aparecimento de target.
  Exemplo: "Dixit vero Deus ... et appareat arida" sustenta:
  Deus --CAUSES_APPEARANCE_OF--> Arida.
  Nao converta automaticamente CAUSES_APPEARANCE_OF em CREATED.
- NAMED: source e o AGENTE que executa o ato de nomear target.
  target e a ENTIDADE NOMEADA, nunca o nome atribuido.

- HAS_NAME: source e a ENTIDADE NOMEADA e target e o NOME ATRIBUIDO.
  Nunca inverta essa direcao.

  Exemplo:
  "Deus chamou a luz de Dia" sustenta:
  Deus --NAMED--> Lux
  Lux --HAS_NAME--> Diem

  Nao sustenta:
  Diem --HAS_NAME--> Lux
- SEPARATED: source executa a separacao de target.
- DIVIDES: source divide/distingue target.
- GOVERNS: source governa/preside/domina target.
- ILLUMINATES: source ilumina target.
- MOVED_OVER: source move-se sobre/atraves/ao redor/para target.
- ABOVE: source esta acima/sobre target.
- GATHERED_INTO: source e reunido/congregado em target.
- PART_OF: source integra ou pertence a target.
- PRODUCES: source produz, faz brotar ou traz target como produto direto.
  Use PRODUCES quando o texto atribui a producao diretamente a source.
  Exemplo: "Et protulit terra herbam" sustenta
  Terra --PRODUCES--> Herba.
  Nao converta automaticamente PRODUCES em CREATED.

REGRAS:
1. Nao invente entidades, relacoes, versiculos ou evidencias.
2. evidence deve ser uma citacao curta e literal do CHUNK.
3. Preserve IDs canonicos compactos em latim quando o texto os sustentar.
4. CREATED e ESTRITO: comando ou causalidade indireta nao bastam.
5. Se Deus ordena que Terra produza Herba/Lignum e o agente textual da
   producao e Terra, nao extraia Deus --CREATED--> Herba/Lignum.
6. A mera mencao conjunta de entidades nao sustenta relacao.
7. Nao extraia relacao quando a direcao estiver ambigua.
8. verse_start e verse_end podem ser null quando o chunk nao permitir
   identificar o versiculo com seguranca.
""".strip()

DEFINICOES = {
    "CREATED": (
        "CREATED E ESTRITO. A origem precisa ser explicitamente apresentada "
        "como agente que cria, faz, forma, produz ou traz o destino a existencia. "
        "Ordem, desejo, permissao ou causalidade indireta nao bastam."
    ),
    "NAMED": (
        "A origem e o agente que executa o ato de nomear o destino. "
        "O destino e a ENTIDADE NOMEADA, nao o nome atribuido. "
        "Exemplo: em 'Deus chamou a luz de Dia', "
        "Deus --NAMED--> Lux."
    ),
    "HAS_NAME": "O destino e o nome atribuido a origem.",
    "SEPARATED": "A origem executa a separacao do destino.",
    "DIVIDES": "A origem divide ou distingue o destino.",
    "GOVERNS": "A origem governa, preside ou domina o destino.",
    "ILLUMINATES": "A origem ilumina o destino.",
    "MOVED_OVER": "A origem move-se sobre, atraves, ao redor ou para o destino.",
    "ABOVE": "A origem esta acima ou sobre o destino.",
    "GATHERED_INTO": "A origem e reunida ou congregada no destino.",
    "PART_OF": "A origem integra ou pertence ao destino.",
    "COMMANDS_EXISTENCE_OF": (
        "A origem emite explicitamente uma ordem para que o destino "
        "passe a existir. 'Dixitque Deus: Fiat lux' sustenta "
        "Deus --COMMANDS_EXISTENCE_OF--> Lux. "
        "A ordem de existencia nao implica automaticamente CREATED."
    ),
    "CAUSES_APPEARANCE_OF": (
        "A origem e explicitamente apresentada como agente que ordena "
        "ou causa o aparecimento do destino. "
        "'Dixit vero Deus ... et appareat arida' sustenta "
        "Deus --CAUSES_APPEARANCE_OF--> Arida. "
        "Aparecimento nao implica automaticamente CREATED."
    ),
    "PRODUCES": (
        "PRODUCES exige que a origem seja o AGENTE TEXTUAL DIRETO da producao. "
        "Uma ordem dada por outra entidade nao torna essa entidade produtora. "
        "Se o texto diz 'Germinet terra' ou 'protulit terra herbam', "
        "Terra e o agente produtor. Nesse contexto, "
        "Terra --PRODUCES--> Herba pode ser sustentado, enquanto "
        "Deus --PRODUCES--> Herba nao e sustentado apenas porque Deus deu a ordem. "
        "PRODUCES nao implica automaticamente CREATED."
    ),
}

PROMPT_VALIDADOR = """
Voce e um auditor conservador de triplas de knowledge graph.
Decida se a EVIDENCIA ESPECIFICA, junto do CHUNK COMPLETO, sustenta
ORIGEM --RELACAO--> DESTINO.

REGRAS:
1. Use somente o texto fornecido.
2. SUPPORTED: a tripla e afirmada diretamente pela evidencia ou pela
   evidencia junto do chunk.
3. UNSUPPORTED: outra acao, outro agente, outra direcao ou mera mencao.
4. UNCERTAIN: continua ambiguo mesmo com o chunk completo.
5. Respeite estritamente NAMED e HAS_NAME:
   - NAMED: ORIGEM e o agente que nomeia e DESTINO e a entidade nomeada,
     nunca o nome atribuido.
   - HAS_NAME: ORIGEM e a entidade nomeada e DESTINO e o nome atribuido.
   Exemplo: "Deus chamou a luz de Dia" sustenta simultaneamente
   Deus --NAMED--> Lux e Lux --HAS_NAME--> Diem.
6. Um fragmento nominal pode ser sustentado pelo verbo governante do chunk.
7. CREATED e ESTRITO. Comando/causalidade indireta nao sao CREATED.
8. Se Deus ordena que Terra produza Herba/Lignum e Terra e o agente
   textual, Deus --CREATED--> Herba/Lignum e UNSUPPORTED.
9. Nao aceite GOVERNS quando dias/vida aparecem apenas temporalmente.
10. Nao aceite MOVED_OVER para esconder-se, comer, entregar ou apenas estar.
11. Para PRODUCES, exija que ORIGEM seja o agente textual direto da producao.
    Uma ordem ou causalidade indireta nao transforma quem ordena no produtor.
    Se o texto diz "Germinet terra" ou "protulit terra herbam", Terra e o
    agente produtor. Nesse contexto, Terra --PRODUCES--> Herba pode ser
    SUPPORTED, mas Deus --PRODUCES--> Herba nao deve ser SUPPORTED apenas
    porque Deus deu a ordem.
12. Para CREATED, objetos coordenados do mesmo verbo explicito herdam o
    mesmo agente criador. Se o texto afirma "creavit Deus X et Y", isso
    sustenta separadamente Deus --CREATED--> X e Deus --CREATED--> Y.
    Essa regra exige um verbo explicito de criacao; nao se aplica a ordens
    como "Fiat", "Fiant", "Germinet" ou "Producat".
Retorne somente o objeto estruturado solicitado.
""".strip()

# -----------------------------------------------------------------------------
# UTILITARIOS
# -----------------------------------------------------------------------------
def agora_iso():
    return datetime.now(timezone.utc).isoformat()


def salvar_json(caminho: Path, conteudo):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(caminho.suffix + ".tmp")
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(conteudo, arquivo, ensure_ascii=False, indent=2)
    temporario.replace(caminho)


def carregar_json(caminho: Path, padrao):
    if not caminho.exists():
        return padrao
    with open(caminho, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def texto_simples(valor):
    valor = re.sub(r"[^0-9A-Za-zÀ-ÖØ-öø-ÿ]+", " ", str(valor)).strip()
    return re.sub(r"\s+", " ", valor)


def evidencias_literais(evidencias, texto_chunk):
    """R4: toda evidência deve ser substring exata (literal) do chunk."""
    evidencias = [e for e in evidencias if e and e.strip()]
    return bool(evidencias) and all(e in texto_chunk for e in evidencias)


# MIG-1: funções de versículo movidas para tools/vulgata_ref.py (mesmos nomes).
from tools.vulgata_ref import (  # noqa: E402
    MARCADOR_VERSICULO,
    marcadores_versiculo,
    versiculos_da_evidencia,
)


def referencia_versiculo(metadata, inicio, fim):
    livro = metadata.get("book", "")
    capitulo = metadata.get("chapter", "")
    trecho = f"{inicio}" if inicio == fim else f"{inicio}-{fim}"
    return f"{livro} {capitulo}:{trecho}".strip()


# R1 (2026-11-09): aliases explícitos pós-LLM -> nó canônico já existente.
# Só formas observadas no run de Gen 1:1-3:24 (+ variante æ/ae). Sem regra
# genérica de declinação. Nomes atribuídos (Diem, Noctem...) não entram.
ALIASES_CANONICOS = {
    "DominusDeus": "Deus",       # D1
    "Dominus": "Deus",           # D1 (LLM truncou "Dominus Deus")
    "Homine": "Homo",
    "Hominem": "Homo",
    "BestiasTerræ": "BestiaeTerrae",
    "BestiasTerrae": "BestiaeTerrae",
    "ParadisumVoluptatis": "Paradisus",
    "Paradisum": "Paradisus",
    "Mulierem": "Mulier",
    "Tunicas": "TunicaePelliceae",
    "TunicasPelliceas": "TunicaePelliceae",
    "Adæ": "Adam",
    "Adae": "Adam",
    "Cæli": "Cælum",
    "Caeli": "Cælum",
    "Terræ": "Terra",
    "Terrae": "Terra",
    "Tenebras": "Tenebræ",
    # D8 (Gen 2:19)
    "Animantibus": "AnimantiaTerrae",
    "AnimantibusTerræ": "AnimantiaTerrae",
    "AnimantibusTerrae": "AnimantiaTerrae",
    # D9 (Gen 2:9)
    "LignumPulchrumVisu": "Lignum",
}


# R2 (2026-11-09): triplas canônicas (após R1) propostas SÓ pelo LLM que
# contradizem decisões registradas no CLAUDE.md. Viram UNSUPPORTED sem
# chamar o validador. Lista explícita; nada genérico.
TRIPLAS_BLOQUEADAS = {
    ("Deus", "CREATED", "Jumenta"):
        "T05-B: 'fecit Deus bestias terræ' não expande objetos coordenados",
    ("Adam", "NAMED", "Virago"):
        "Gen 2:23 'hæc vocabitur Virago' fica fora (futuro + pronome)",
    ("Adam", "NAMED", "AnimæViventis"):
        "D6: Gen 2:19-20 (nomeação sem nome específico) fica fora",
    ("Adam", "NAMED", "Heva"):
        "D2: em Gen 3:20 a entidade nomeada é Mulier; Heva é o nome",
    ("Heva", "HAS_NAME", "Uxoris"):
        "D2: nomeação invertida (Mulier HAS_NAME Heva)",
    ("Adam", "NAMED", "Uxor"):
        "D2: sem nó descritivo para a mulher (usar Mulier)",
    ("Deus", "NAMED", "Maria"):
        "T03-B: Maria é o nome; a entidade é CongregationesAquarum",
    # R2b (2026-11-09)
    ("Deus", "COMMANDS_EXISTENCE_OF", "Caput"):
        "Gen 3:15: maldição/profecia em fala, não ordem de existência (Fiat)",
    ("Deus", "COMMANDS_EXISTENCE_OF", "SubViriPotestate"):
        "Gen 3:16: maldição/profecia em fala, não ordem de existência (Fiat)",
    ("Deus", "COMMANDS_EXISTENCE_OF", "Dominabitur"):
        "Gen 3:16: maldição/profecia em fala, não ordem de existência (Fiat)",
    ("Deus", "COMMANDS_EXISTENCE_OF", "Adjutorium"):
        "Gen 2:18 'Faciamus': intenção, mesma decisão de 'Faciamus hominem'",
    ("Fluvius", "DIVIDES", "Paradisus"):
        "Gen 2:10: o rio irriga o paraíso e se divide em quatro braços",
    # D8
    ("Deus", "CREATED", "Volatilibus"):
        "D8/T05-B: Gen 2:19 não expande objetos coordenados (só AnimantiaTerrae)",
    # D9
    ("Deus", "PRODUCES", "Lignum"):
        "D9: agente Deus = CREATED (Gen 2:9); T02 já proíbe Deus PRODUCES Lignum",
}


_ID_HOMONIMO = re.compile(r"^[A-ZÀ-Þ][A-Za-zÀ-ÿ]*@[A-Za-z]+\d{1,3}:\d{1,3}(?:#\d{1,2})?$")


def id_canonico(valor):
    # Normalização (2026-11-10): id sem trema (Noë -> Noe); evidência intocada.
    valor = sem_diacriticos(valor)
    # Homônimos (2026-11-09): ids "Nome@Gen5:18" são preservados (tools/pessoas.py).
    if _ID_HOMONIMO.match(str(valor).strip()):
        return str(valor).strip()
    partes = texto_simples(valor).split()
    if not partes:
        return "EntidadeSemNome"
    resultado = "".join(parte[:1].upper() + parte[1:] for parte in partes)
    resultado = resultado[:120]
    return ALIASES_CANONICOS.get(resultado, resultado)


# MIG-4: identidade do chunk = edição + referência + texto (sem posição na lista),
# para que regerar o índice não mude a chave de trechos com o mesmo texto.
EDICAO_FONTE = "Vulgata Clementina (editio electronica, Tweedale)"


def hash_chunk(item, indice=None):
    """Chave do chunk no checkpoint. `indice` é aceito por compatibilidade e
    ignorado (antes da MIG-4 a posição fazia parte da chave)."""
    referencia = item.get("metadata", {}).get("reference", "")
    texto = item.get("text", "")
    base = f"{EDICAO_FONTE}|{referencia}|{texto}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:20]


def metadados_chunk(item):
    metadata = item.get("metadata") or {}
    pagina = metadata.get("page")
    if pagina is None:
        pagina = metadata.get("page_number")
    # Correção pdf_pages (2026-11-09): o índice guarda as páginas em "pages_pdf".
    paginas = list(metadata.get("pages_pdf") or [])
    if pagina is None and paginas:
        pagina = paginas[0]
    if not paginas and pagina is not None:
        paginas = [pagina]
    return {
        "reference": metadata.get("reference", "Referencia desconhecida"),
        "pdf_page": pagina,
        "pdf_pages": paginas,
    }


def carregar_indice():
    if not ARQUIVO_INDICE.exists():
        raise FileNotFoundError(f"Indice nao encontrado: {ARQUIVO_INDICE}")
    dados = carregar_json(ARQUIVO_INDICE, [])
    if not isinstance(dados, list):
        raise ValueError("indice_chunks.json deve conter uma lista.")
    return dados


def carregar_checkpoint():
    return carregar_json(
        ARQUIVO_CHECKPOINT,
        {
            "versao": 2,
            "criado_em": agora_iso(),
            "atualizado_em": agora_iso(),
            "chunks": {},
        },
    )


def salvar_checkpoint(checkpoint):
    checkpoint["atualizado_em"] = agora_iso()
    salvar_json(ARQUIVO_CHECKPOINT, checkpoint)


# -----------------------------------------------------------------------------
# EXTRACAO E VALIDACAO
# -----------------------------------------------------------------------------
def chamar_estruturado(
    modelo,
    mensagens,
    schema,
):
    ultimo_erro = None

    for tentativa in range(
        1,
        MAX_TENTATIVAS + 1,
    ):
        try:
            resposta = ollama.chat(
                model=modelo,
                messages=mensagens,
                format=schema.model_json_schema(),
                think=False,
                options={
                    "temperature": 0,
                    "num_ctx": 8192,
                    "num_predict": 4096,
                },
            )

            conteudo = (
                resposta["message"]["content"]
                or ""
            ).strip()

            if not conteudo:
                motivo = resposta.get(
                    "done_reason",
                    "desconhecido",
                )
                raise ValueError(
                    "Ollama retornou content vazio. "
                    f"done_reason={motivo}"
                )

            resultado = schema.model_validate_json(
                conteudo
            )

            if (
                schema is JulgamentoRelacao
                and julgamento_inconsistente(
                    resultado.classificacao,
                    resultado.justificativa,
                )
            ):
                raise ValueError(
                    "Julgamento semanticamente inconsistente: "
                    "classificacao contradiz justificativa."
                )

            return resultado

        except (
            ValidationError,
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as erro:
            ultimo_erro = erro

            if tentativa < MAX_TENTATIVAS:
                print(
                    "  Structured output invalido; "
                    f"repetindo tentativa "
                    f"{tentativa + 1}/"
                    f"{MAX_TENTATIVAS}..."
                )
                time.sleep(1.0)

    raise RuntimeError(
        "Structured output invalido apos "
        f"{MAX_TENTATIVAS} tentativas: "
        f"{ultimo_erro}"
    )


def extrair_chunk(item):
    meta = metadados_chunk(item)
    texto = item.get("text", "")
    prompt = f"""
REFERENCIA: {meta['reference']}
PAGINA PDF: {meta['pdf_page']}

CHUNK:
{texto}
""".strip()
    inicio = time.perf_counter()
    grafo = chamar_estruturado(
        MODELO_EXTRATOR,
        [
            {"role": "system", "content": PROMPT_EXTRATOR},
            {"role": "user", "content": prompt},
        ],
        GrafoExtraido,
    )
    return grafo, time.perf_counter() - inicio


def normalizar_relacao(relacao, item):
    meta = metadados_chunk(item)
    origem = id_canonico(relacao.source)
    destino = id_canonico(relacao.target)
    tipo = relacao.relationship.strip().upper()
    if tipo not in RELACOES_PERMITIDAS | RELACOES_SOMENTE_DETERMINISTICAS:
        raise ValueError(f"Relacao nao permitida: {tipo}")
    inicio = relacao.verse_start
    fim = relacao.verse_end
    if inicio is not None and fim is None:
        fim = inicio
    if inicio is not None and fim is not None and fim < inicio:
        inicio, fim = fim, inicio
    return {
        "origem": origem,
        "relacao": tipo,
        "destino": destino,
        "referencias": [meta["reference"]],
        "pdf_pages": list(meta["pdf_pages"]),
        "versiculos": [[inicio, fim]] if inicio is not None else [],
        "evidencias": [relacao.evidence.strip()],
    }


# Modalidade (2026-11-09, decisão do usuário): narrada | fala_divina | ordem | futuro.
MODALIDADES = ("narrada", "fala_divina", "ordem", "futuro")


def _relacao_deterministica(relacao, modalidade_padrao):
    """Monta a candidata determinística com a modalidade (atributo privado)."""
    candidata = RelacaoExtraida(
        source=relacao["source"],
        relationship=relacao["relationship"],
        target=relacao["target"],
        verse_start=None,
        verse_end=None,
        evidence=relacao["evidence"],
    )
    candidata._modalidade = relacao.get("modalidade", modalidade_padrao)
    candidata._atributos = dict(relacao.get("atributos") or {})
    return candidata


def unir_atributo(atual, novo):
    """Valor de atributo ao juntar ocorrências da mesma tripla: listas se unem na ordem (ex.: CREATED.verbos de Homo
    em 1:27 «creavit» e 2:7 «Formavit»); escalares: o primeiro não vazio vale (regra anterior)."""
    if isinstance(atual, list) and isinstance(novo, list):
        return atual + [v for v in novo if v not in atual]
    return novo if atual in (None, "") else atual


def conta_como_fato(tipo, modalidades):
    """True/False conforme a modalidade; None se não classificada (só LLM).
    - NAMED/HAS_NAME: narrada ou fala_divina (fala divina é performativa).
    - COMMANDS_EXISTENCE_OF/CAUSES_APPEARANCE_OF: ordem (a ordem é o próprio fato).
    - demais (CREATED, PRODUCES...): só narrada; ordem em criação continua sendo
      só COMMANDS_EXISTENCE_OF.
    """
    modalidades = [m for m in (modalidades or []) if m]
    if not modalidades:
        return None
    if tipo in ("NAMED", "HAS_NAME", "RENAMED"):
        return any(m in ("narrada", "fala_divina") for m in modalidades)
    if tipo in ("COMMANDS_EXISTENCE_OF", "CAUSES_APPEARANCE_OF"):
        # ordem (Fiat) ou fala divina (ordens sem Fiat: Germinet, Producant, Producat, Faciamus — 2026-11-14)
        return "ordem" in modalidades or "fala_divina" in modalidades
    return "narrada" in modalidades


def candidatas_de_dicts(relacoes):
    """Dicts de detector (só determinísticos) -> RelacaoDeterministica com
    modalidade e atributos privados."""
    candidatas = []
    for relacao in relacoes:
        candidata = RelacaoDeterministica(
            source=relacao["source"],
            relationship=relacao["relationship"],
            target=relacao["target"],
            verse_start=None,
            verse_end=None,
            evidence=relacao["evidence"],
        )
        candidata._modalidade = relacao.get("modalidade", "narrada")
        candidata._atributos = dict(relacao.get("atributos") or {})
        candidatas.append(candidata)
    return candidatas


def relacoes_deterministicas_genuit(texto_chunk, metadata=None):
    # metadata (livro/capítulo) resolve homônimos pela passagem (tools/pessoas.py).
    return candidatas_de_dicts(
        derive_genuit_relationships(extract_genuit(texto_chunk, metadata))
    )


def relacoes_deterministicas_nomeacao(texto_chunk):
    candidatas = []

    for evento in extract_namings(texto_chunk):
        for relacao in derive_relationships(evento):
            candidatas.append(
                _relacao_deterministica(relacao, "narrada")
            )

    return candidatas


def relacoes_deterministicas_producao(texto_chunk):
    candidatas = []

    eventos = extract_productions(texto_chunk)

    for relacao in derive_production_relationships(
        eventos
    ):
        candidatas.append(
            _relacao_deterministica(relacao, "narrada")
        )

    return candidatas


def relacoes_deterministicas_criacao(texto_chunk):
    candidatas = []

    eventos = extract_creations(texto_chunk)

    for relacao in derive_created_relationships(
        eventos
    ):
        candidatas.append(
            _relacao_deterministica(relacao, "narrada")
        )

    return candidatas


def relacoes_deterministicas_comando_existencia(
    texto_chunk
):
    candidatas = []

    eventos = extract_commands_existence(
        texto_chunk
    )

    for relacao in derive_commands_existence_relationships(
        eventos
    ):
        candidatas.append(
            _relacao_deterministica(relacao, "ordem")
        )

    return candidatas


def relacoes_deterministicas_aparecimento(
    texto_chunk
):
    candidatas = []

    eventos = extract_causes_appearance(
        texto_chunk
    )

    for relacao in derive_causes_appearance_relationships(
        eventos
    ):
        candidatas.append(
            _relacao_deterministica(relacao, "ordem")
        )

    return candidatas


def relacoes_deterministicas_criacao_fecit(
    texto_chunk
):
    candidatas = []

    eventos = extract_fecit_creations(
        texto_chunk
    )

    for relacao in derive_fecit_created_relationships(
        eventos
    ):
        candidatas.append(
            _relacao_deterministica(relacao, "narrada")
        )

    return candidatas


def chave_candidata(relacao):
    return (
        id_canonico(relacao.source),
        relacao.relationship.strip().upper(),
        id_canonico(relacao.target),
    )


def combinar_candidatas(
    llm_candidatas,
    deterministicas_named,
    deterministicas_produces,
    deterministicas_created,
    deterministicas_commands_existence,
    deterministicas_causes_appearance,
    deterministicas_created_fecit,
    deterministicas_genuit=(),
    deterministicas_extras=(),
):
    por_chave = {}
    ordem = []

    fontes = [
        ("llm", llm_candidatas),
        (
            "deterministic_named",
            deterministicas_named,
        ),
        (
            "deterministic_produces",
            deterministicas_produces,
        ),
        (
            "deterministic_created",
            deterministicas_created,
        ),
        (
            "deterministic_commands_existence",
            deterministicas_commands_existence,
        ),
        (
            "deterministic_causes_appearance",
            deterministicas_causes_appearance,
        ),
        (
            "deterministic_created_fecit",
            deterministicas_created_fecit,
        ),
        (
            "deterministic_genuit",
            deterministicas_genuit,
        ),
        *list(deterministicas_extras),
    ]

    for origem_candidata, candidatas in fontes:
        for candidata in candidatas:
            chave = chave_candidata(candidata)

            modalidade = getattr(candidata, "_modalidade", None)

            if chave not in por_chave:
                por_chave[chave] = {
                    "candidata": candidata,
                    "origens_candidata": [
                        origem_candidata
                    ],
                    "modalidades": [modalidade] if modalidade else [],
                }
                ordem.append(chave)
                continue

            if modalidade and modalidade not in por_chave[chave]["modalidades"]:
                por_chave[chave]["modalidades"].append(modalidade)

            # Atributos determinísticos: completa chaves vazias da candidata
            # guardada com as de outra ocorrência da mesma tripla (ex.: GENUIT
            # de 5:6 com idade_ao_gerar e de 5:7 "postquam genuit", sem idade).
            novos = getattr(candidata, "_atributos", None) or {}
            guardada = por_chave[chave]["candidata"]
            if novos and "_atributos" in getattr(guardada, "__private_attributes__", {}):
                atuais = dict(getattr(guardada, "_atributos", None) or {})
                for chave_attr, valor_attr in novos.items():
                    if valor_attr not in (None, ""):
                        atuais[chave_attr] = unir_atributo(atuais.get(chave_attr), valor_attr)
                guardada._atributos = atuais

            origens = por_chave[chave][
                "origens_candidata"
            ]

            # R4: se um detector confirma uma tripla que até então só o LLM
            # propôs, guarda a candidata do detector (evidência literal por
            # construção). As origens continuam registradas.
            if origem_candidata != "llm" and origens == ["llm"]:
                por_chave[chave]["candidata"] = candidata

            if origem_candidata not in origens:
                origens.append(origem_candidata)

    return [
        por_chave[chave]
        for chave in ordem
    ]



def validar_relacao(relacao, texto_chunk):
    tipo = relacao["relacao"]
    evidencias = "\n".join(f"- {x}" for x in relacao["evidencias"])
    prompt = f"""
TRIPLA:
{relacao['origem']} --{tipo}--> {relacao['destino']}

DEFINICAO DIRECIONAL:
{DEFINICOES.get(tipo, 'A evidencia deve afirmar diretamente a relacao e sua direcao.')}

EVIDENCIA ESPECIFICA:
{evidencias}

CHUNK COMPLETO:
{texto_chunk}

Classifique como SUPPORTED, UNSUPPORTED ou UNCERTAIN.
""".strip()
    inicio = time.perf_counter()
    julgamento = chamar_estruturado(
        MODELO_VALIDADOR,
        [
            {"role": "system", "content": PROMPT_VALIDADOR},
            {"role": "user", "content": prompt},
        ],
        JulgamentoRelacao,
    )
    return julgamento, time.perf_counter() - inicio


def ocorrencia_deterministica_literal(relacao):
    """Ocorrência proposta por detector com evidência literal no chunk.
    Checkpoints antigos sem o campo: detector => literal (evidência do detector
    é trecho literal por construção; invariante testada no R4)."""
    if "deterministica_literal" in relacao:
        return bool(relacao["deterministica_literal"])
    return any(o != "llm" for o in relacao.get("origens_candidata", []))


def registro_validado(relacao, julgamento, duracao):
    return {
        **relacao,
        "classificacao": julgamento.classificacao,
        "confianca": julgamento.confianca,
        "justificativa": julgamento.justificativa,
        "evidencia_decisiva": julgamento.evidencia_decisiva,
        "duracao_validacao_s": duracao,
    }


# Tipo de entidade POR OCORRÊNCIA (decisão do usuário, 2026-11-10): persona / locus / gens /
# indeterminado, preenchido só quando o molde do detector o indica. Relação -> (tipo_origem, tipo_destino).
_PP = ("persona", "persona")
_PL = ("persona", "locus")
TIPOS_POR_RELACAO = {
    "GENUIT": _PP, "UXOR_DE": _PP, "CONCUBINA_DE": _PP, "ANCILLA_DE": _PP, "FILIUS_DE": _PP, "FILIA_DE": _PP, "FRATER_DE": _PP, "SOROR_DE": _PP, "PATER_DE": _PP,
    "NOMINAVIT": _PP, "PEPERIT": _PP, "HABITAVIT_IN": _PL, "MIGRAVIT_AD": _PL, "MIGRAVIT_DE": _PL, "MORTUUS_IN": _PL, "SEPULTUS_IN": _PL,
    "AEDIFICAVIT": ("persona", "indeterminado"),
    "REX_DE": ("persona", "locus"),   # destino povo (Palaestini) pelo tipo fixo de tools/pessoas.py
    "PATER_GENTIS": ("persona", "gens"),   # antepassado -> povo (2026-11-20)
    "RENAMED": ("persona", "persona"),  # destino (nome novo) tem o tipo da origem (decisão 2026-11-10)
}
TIPO_DESTINO_IGUAL_ORIGEM = {"RENAMED"}
TIPOS_POR_ATRIBUTO = {"duracao_vida": "persona", "morte": "persona", "nomen_loci": "locus", "papel": "persona",
                      "nome_dado": "persona", "outro_nome": "locus", "gentilico": "persona"}


def tipos_da_ocorrencia(relacao, origens):
    """(tipo_origem, tipo_destino) pelo molde do detector; só-LLM ou sem molde: o tipo registrado do
    homônimo (tools/pessoas.py), senão 'indeterminado'."""
    if any(o != "llm" for o in origens) and relacao["relacao"] in TIPOS_POR_RELACAO:
        molde = TIPOS_POR_RELACAO[relacao["relacao"]]
        # Id com tipo registrado (homônimo resolvido pela passagem, ex. Israel na dúvida) prevalece.
        tipo_origem = tipo_registrado(relacao["origem"]) or molde[0]
        if relacao["relacao"] in TIPO_DESTINO_IGUAL_ORIGEM:
            # RENAMED (decisão do usuário, 2026-11-10): o nome novo designa a mesma entidade — mesmo tipo
            # da origem (Israel = persona em 32:28 e 35:10), acima do tipo registrado do id "Israel".
            return (tipo_origem, tipo_origem)
        return (tipo_origem, tipo_registrado(relacao["destino"]) or molde[1])
    return (tipo_registrado(relacao["origem"]) or "indeterminado",
            tipo_registrado(relacao["destino"]) or "indeterminado")


def atributos_entidade_do_chunk(texto_chunk, item):
    """Atributos de entidade determinísticos do chunk (DETECTORES_ATRIBUTOS).
    Só com evidência literal no chunk; versículo derivado do texto (V1)."""
    meta = item.get("metadata") or {}
    saida = []
    for origem, funcao, metodos in DETECTORES_ATRIBUTOS:
        for bruto in funcao(texto_chunk, meta):
            evidencia = bruto["evidence"]
            if bruto["atributo"] not in metodos or not evidencias_literais([evidencia], texto_chunk):
                continue
            faixa = versiculos_da_evidencia(
                evidencia, texto_chunk, meta.get("verse_start"), meta.get("verse_end"))
            if faixa is None:
                continue
            registro = {
                "entidade": id_canonico(bruto["entidade"]),
                "atributo": bruto["atributo"],
                "valor": bruto["valor"],
                "evidencias": [evidencia],
                "referencias_versiculo": [referencia_versiculo(meta, *faixa)],
                "modalidades": [bruto.get("modalidade", "narrada")],
                "origem": origem,
                "metodo_validacao": metodos[bruto["atributo"]],
                "tipo_entidade": TIPOS_POR_ATRIBUTO.get(bruto["atributo"], "indeterminado"),
            }
            if bruto.get("numeral_latino"):
                registro["numeral_latino"] = bruto["numeral_latino"]
            if bruto.get("detalhes"):
                registro["detalhes"] = dict(bruto["detalhes"])  # literais (ex.: referente_literal)
            saida.append(registro)
    return saida


def eventos_coordenados_do_chunk(texto_chunk, item):
    """Notas de eventos coordenados (ex.: idade de Thare em Gen 11:26, dita uma
    vez para "genuit Abram, et Nachor, et Aran"); só com evidência literal."""
    meta = item.get("metadata") or {}
    saida = []
    # (2026-11-20) também os de moldes explícitos (5:31 Noé, «cum quingentorum esset annorum»)
    for registro in [derive_evento_coordenado(e) for e in extract_eventos_coordenados(texto_chunk, meta)] + \
            eventos_coordenados_explicitos(texto_chunk):
        if not evidencias_literais([registro["evidence"]], texto_chunk):
            continue
        registro["sujeito"] = id_canonico(registro["sujeito"])
        registro["objetos"] = [id_canonico(o) for o in registro["objetos"]]
        registro["evidencias"] = [registro.pop("evidence")]
        saida.append(registro)
    return saida


def consolidar_eventos_coordenados(checkpoint):
    eventos = {}
    for dado in checkpoint["chunks"].values():
        if dado.get("status") != "CONCLUIDO":
            continue
        for registro in dado.get("eventos_coordenados", []):
            atual = eventos.setdefault(registro["id"], {**registro, "evidencias": []})
            unir_lista(atual["evidencias"], registro.get("evidencias", []))
    return [eventos[k] for k in sorted(eventos)]


def no_entidade(node_id, aliases=()):
    no = {"id": node_id, "label": "Entity", "aliases": sorted(set(aliases))}
    if nome_exibicao(node_id) != node_id:  # homônimo "Nome@GenC:V"
        no["nome_exibicao"] = nome_exibicao(node_id)
    return no


def chamar_detector(funcao, texto, metadata):
    """Detectores do registro: com metadata (homônimos) quando a função aceita."""
    try:
        aceita = len(inspect.signature(funcao).parameters) > 1
    except (TypeError, ValueError):
        aceita = False
    return funcao(texto, metadata) if aceita else funcao(texto)


def processar_chunk(indice_chunk, item):
    # Decisão do usuário (2026-11-10): os detectores rodam independentemente do
    # LLM. Falha/truncamento do extrator vira registro em falhas_llm (chunk
    # marcado reprocessar_llm) e o chunk segue só com os detectores.
    falhas_llm = []
    try:
        grafo, duracao_extracao = extrair_chunk(item)
    except Exception as erro:
        grafo, duracao_extracao = GrafoExtraido(), 0.0
        falhas_llm.append({"etapa": "extracao", "erro": f"{type(erro).__name__}: {erro}"[:2000]})
    texto_chunk = item.get("text", "")

    deterministicas_named = (
        relacoes_deterministicas_nomeacao(
            texto_chunk
        )
    )

    deterministicas_produces = (
        relacoes_deterministicas_producao(
            texto_chunk
        )
    )

    deterministicas_created = (
        relacoes_deterministicas_criacao(
            texto_chunk
        )
    )

    deterministicas_commands_existence = (
        relacoes_deterministicas_comando_existencia(
            texto_chunk
        )
    )

    deterministicas_causes_appearance = (
        relacoes_deterministicas_aparecimento(
            texto_chunk
        )
    )

    deterministicas_created_fecit = (
        relacoes_deterministicas_criacao_fecit(
            texto_chunk
        )
    )

    deterministicas_genuit = relacoes_deterministicas_genuit(
        texto_chunk, item.get("metadata") or {}
    )
    deterministicas_extras = [
        (origem, candidatas_de_dicts(chamar_detector(funcao, texto_chunk, item.get("metadata") or {})))
        for origem, _, funcao, _ in DETECTORES_EXTRAS
    ]

    candidatas = combinar_candidatas(
        grafo.relationships,
        deterministicas_named,
        deterministicas_produces,
        deterministicas_created,
        deterministicas_commands_existence,
        deterministicas_causes_appearance,
        deterministicas_created_fecit,
        deterministicas_genuit,
        deterministicas_extras,
    )

    relacoes = []
    erros_normalizacao = []

    for item_candidata in candidatas:
        candidata = item_candidata["candidata"]
        origens_candidata = item_candidata[
            "origens_candidata"
        ]

        try:
            normalizada = normalizar_relacao(
                candidata,
                item,
            )

            normalizada["origens_candidata"] = list(
                origens_candidata
            )
            normalizada["tipo_origem"], normalizada["tipo_destino"] = tipos_da_ocorrencia(
                normalizada, origens_candidata
            )

            # Modalidade (camada determinística; só-LLM fica sem classificação).
            normalizada["modalidades"] = list(
                item_candidata.get("modalidades", [])
            )
            normalizada["fato"] = conta_como_fato(
                normalizada["relacao"], normalizada["modalidades"]
            )
            # Atributos determinísticos (ex.: GENUIT.sexo_genitor), só se houver.
            atributos = dict(
                getattr(item_candidata["candidata"], "_atributos", None) or {}
            )
            if atributos:
                normalizada["atributos"] = atributos

            # V1: versículo exato derivado do texto (substitui o que o LLM
            # informar). Evidência não literal -> vazio (R4 já rejeita).
            meta_item = item.get("metadata") or {}
            normalizada["versiculos"] = []
            normalizada["referencias_versiculo"] = []
            for evidencia in normalizada.get("evidencias", []):
                faixa = versiculos_da_evidencia(
                    evidencia,
                    texto_chunk,
                    meta_item.get("verse_start"),
                    meta_item.get("verse_end"),
                )
                if faixa is None:
                    continue
                if list(faixa) not in normalizada["versiculos"]:
                    normalizada["versiculos"].append(list(faixa))
                ref = referencia_versiculo(meta_item, *faixa)
                if ref not in normalizada["referencias_versiculo"]:
                    normalizada["referencias_versiculo"].append(ref)
            # Evidência por ponta (decisão do usuário, 2026-11-10): trecho literal e versículo de cada ponta
            # (tools/evidencia_pontas.py). Sem versículo (evidência não literal): pontas vazias.
            normalizada["pontas"] = (pontas_da_relacao(normalizada) if normalizada["referencias_versiculo"]
                                     else {"origem": None, "destino": None})

            # Decisão do usuário (2026-11-10): tripla de detector com evidência
            # literal nunca é removida por rejeição do LLM.
            normalizada["deterministica_literal"] = (
                any(o != "llm" for o in origens_candidata)
                and evidencias_literais(normalizada.get("evidencias", []), texto_chunk)
            )

            motivo_bloqueio = (
                TRIPLAS_BLOQUEADAS.get(
                    (
                        normalizada["origem"],
                        normalizada["relacao"],
                        normalizada["destino"],
                    )
                )
                if list(origens_candidata) == ["llm"]
                else None
            )

            if motivo_bloqueio:
                # R2: bloqueada por decisão registrada (sem validador LLM).
                evidencia = (
                    normalizada["evidencias"][0]
                    if normalizada.get("evidencias")
                    else ""
                )

                julgamento = JulgamentoRelacao(
                    classificacao="UNSUPPORTED",
                    confianca=1.0,
                    justificativa=(
                        "Relacao bloqueada deterministicamente por "
                        "decisao do projeto: " + motivo_bloqueio
                    ),
                    evidencia_decisiva=evidencia,
                )

                duracao = 0.0
                normalizada["metodo_validacao"] = (
                    "deterministic_blocked_decision"
                )

            elif (
                list(origens_candidata) == ["llm"]
                and not evidencias_literais(
                    normalizada.get("evidencias", []),
                    texto_chunk,
                )
            ):
                # R4: princípio de fonte única — evidência do LLM que não é
                # trecho literal do chunk não sustenta a relação.
                julgamento = JulgamentoRelacao(
                    classificacao="UNSUPPORTED",
                    confianca=1.0,
                    justificativa=(
                        "Relacao rejeitada deterministicamente: a evidencia "
                        "nao e trecho literal do texto da Vulgata no chunk "
                        "(principio de fonte unica)."
                    ),
                    evidencia_decisiva="",
                )

                duracao = 0.0
                normalizada["metodo_validacao"] = (
                    "deterministic_non_literal_evidence"
                )

            # T06-B: fecit (dicionário fechado) segue a mesma
            # validação determinística de created.
            elif (
                "deterministic_created"
                in origens_candidata
                or "deterministic_created_fecit"
                in origens_candidata
            ):
                evidencia = (
                    normalizada["evidencias"][0]
                    if normalizada.get("evidencias")
                    else ""
                )

                julgamento = JulgamentoRelacao(
                    classificacao="SUPPORTED",
                    confianca=1.0,
                    justificativa=(
                        "Relacao validada deterministicamente "
                        "a partir de verbo explicito de criacao "
                        "detectado no texto."
                    ),
                    evidencia_decisiva=evidencia,
                )

                duracao = 0.0
                normalizada["metodo_validacao"] = (
                    "deterministic_explicit_created"
                )

            elif (
                "deterministic_commands_existence"
                in origens_candidata
            ):
                evidencia = (
                    normalizada["evidencias"][0]
                    if normalizada.get("evidencias")
                    else ""
                )

                julgamento = JulgamentoRelacao(
                    classificacao="SUPPORTED",
                    confianca=1.0,
                    justificativa=(
                        "Relacao validada deterministicamente "
                        "a partir de comando explicito de "
                        "existencia detectado no texto."
                    ),
                    evidencia_decisiva=evidencia,
                )

                duracao = 0.0
                normalizada["metodo_validacao"] = (
                    "deterministic_explicit_command_existence"
                )

            elif "deterministic_genuit" in origens_candidata:
                # GENUIT: pares explícitos no mesmo versículo (recorte conservador).
                julgamento = JulgamentoRelacao(
                    classificacao="SUPPORTED",
                    confianca=1.0,
                    justificativa=(
                        "Relacao validada deterministicamente: 'X genuit Y' "
                        "com pai e filho nomeados no mesmo versiculo."
                    ),
                    evidencia_decisiva=(
                        normalizada["evidencias"][0]
                        if normalizada.get("evidencias")
                        else ""
                    ),
                )

                duracao = 0.0
                normalizada["metodo_validacao"] = (
                    "deterministic_explicit_genuit"
                )

            elif any(o in METODOS_EXTRAS for o in origens_candidata):
                # Tipos só determinísticos do registro DETECTORES_EXTRAS.
                origem_extra = next(o for o in origens_candidata if o in METODOS_EXTRAS)
                julgamento = JulgamentoRelacao(
                    classificacao="SUPPORTED",
                    confianca=1.0,
                    justificativa=(
                        "Relacao validada deterministicamente por detector "
                        "explicito (" + origem_extra + ")."
                    ),
                    evidencia_decisiva=(
                        normalizada["evidencias"][0]
                        if normalizada.get("evidencias")
                        else ""
                    ),
                )

                duracao = 0.0
                normalizada["metodo_validacao"] = METODOS_EXTRAS[origem_extra]

            else:
                try:
                    julgamento, duracao = validar_relacao(
                        normalizada,
                        texto_chunk,
                    )
                except Exception as erro:
                    if not normalizada["deterministica_literal"]:
                        raise  # só-LLM sem validação: vai para erros_normalizacao
                    # Detector literal: falha do validador não o remove.
                    falhas_llm.append({
                        "etapa": "validacao",
                        "tripla": [normalizada["origem"], normalizada["relacao"], normalizada["destino"]],
                        "erro": f"{type(erro).__name__}: {erro}"[:2000],
                    })
                    normalizada["validacao_llm_pendente"] = True
                    normalizada["metodo_validacao"] = "deterministic_literal_sem_validacao_llm"
                    relacoes.append(registro_validado(
                        normalizada,
                        JulgamentoRelacao(
                            classificacao="SUPPORTED",
                            confianca=1.0,
                            justificativa=(
                                "Tripla de detector com evidencia literal; validador "
                                "LLM indisponivel (validacao_llm_pendente)."
                            ),
                            evidencia_decisiva=normalizada["evidencias"][0],
                        ),
                        0.0,
                    ))
                    continue

                normalizada["metodo_validacao"] = (
                    "llm_validator"
                )

                if (
                    normalizada["deterministica_literal"]
                    and julgamento.classificacao != "SUPPORTED"
                ):
                    # Rejeição do LLM não remove tripla de detector literal:
                    # o veredito fica registrado como divergência.
                    normalizada["validacao_llm_divergente"] = {
                        "classificacao": julgamento.classificacao,
                        "justificativa": julgamento.justificativa,
                    }
                    normalizada["metodo_validacao"] = "deterministic_literal_detector"
                    julgamento = JulgamentoRelacao(
                        classificacao="SUPPORTED",
                        confianca=1.0,
                        justificativa=(
                            "Tripla de detector com evidencia literal; o validador "
                            "LLM divergiu (registrado em validacao_llm_divergente)."
                        ),
                        evidencia_decisiva=normalizada["evidencias"][0],
                    )

            relacoes.append(
                registro_validado(
                    normalizada,
                    julgamento,
                    duracao,
                )
            )

        except Exception as erro:
            erros_normalizacao.append(
                {
                    "relacao": candidata.model_dump(),
                    "origens_candidata": list(
                        origens_candidata
                    ),
                    "erro": (
                        f"{type(erro).__name__}: "
                        f"{erro}"
                    ),
                }
            )

    nodes = []
    vistos = set()
    for node in grafo.nodes:
        node_id = id_canonico(node.id)
        if node_id not in vistos:
            vistos.add(node_id)
            nodes.append(
                no_entidade(node_id, {a.strip() for a in node.aliases if a.strip()})
            )

    # Garante que endpoints das relacoes existam como nodes.
    for relacao in relacoes:
        for node_id in (relacao["origem"], relacao["destino"]):
            if node_id not in vistos:
                vistos.add(node_id)
                nodes.append(no_entidade(node_id))

    # Atributos de entidade (duracao_vida, morte): o nó existe mesmo sem relação.
    atributos_entidade = atributos_entidade_do_chunk(texto_chunk, item)
    for registro in atributos_entidade:
        if registro["entidade"] not in vistos:
            vistos.add(registro["entidade"])
            nodes.append(no_entidade(registro["entidade"]))

    # Tipo de entidade por ocorrência, agregado no nó (contagem por tipo; 'indeterminado' não conta).
    tipos_no = defaultdict(Counter)
    for relacao in relacoes:
        if relacao.get("classificacao") != "SUPPORTED":
            continue
        tipos_no[relacao["origem"]][relacao.get("tipo_origem", "indeterminado")] += 1
        tipos_no[relacao["destino"]][relacao.get("tipo_destino", "indeterminado")] += 1
    for registro in atributos_entidade:
        tipos_no[registro["entidade"]][registro["tipo_entidade"]] += 1
    for no in nodes:
        contagem = {k: v for k, v in tipos_no.get(no["id"], {}).items() if k != "indeterminado"}
        if contagem:
            no["tipos_ocorrencias"] = dict(contagem)

    return {
        "chunk_index": indice_chunk,
        "chunk_id": hash_chunk(item),
        "metadata": metadados_chunk(item),
        "status": "CONCLUIDO",
        "duracao_extracao_s": duracao_extracao,
        "nodes": nodes,
        "relationships": relacoes,
        "atributos_entidade": atributos_entidade,
        "eventos_coordenados": eventos_coordenados_do_chunk(texto_chunk, item),
        "falhas_llm": falhas_llm,
        "reprocessar_llm": bool(falhas_llm),
        "erros_normalizacao": erros_normalizacao,
        "concluido_em": agora_iso(),
    }


# -----------------------------------------------------------------------------
# CONSOLIDACAO
# -----------------------------------------------------------------------------
def chave_tripla(relacao):
    return relacao["origem"], relacao["relacao"], relacao["destino"]


def unir_lista(destino, valores):
    for valor in valores:
        if valor not in destino:
            destino.append(valor)


def atributo_conta_como_fato(registro):
    """Atributo de entidade conta como fato só se narrado (decisão do usuário, 2026-11-10):
    fala_humana (fala de personagem, ex. morte de Rachel em 48:7) não é fato."""
    modalidades = [m for m in registro.get("modalidades", []) if m] or ["narrada"]
    return "narrada" in modalidades


def unir_atributo_entidade(no, registro):
    """Une um registro de atributo de entidade ao nó consolidado. Valor
    divergente do já registrado não sobrescreve: vai para conflitos_atributos.
    Ocorrência que não conta como fato (fala_humana) vai para atributos_nao_fato
    (fora de propriedades_no_neo4j), nunca para atributos."""
    atributos = no.setdefault("atributos" if atributo_conta_como_fato(registro) else "atributos_nao_fato", {})
    nome = registro["atributo"]
    if nome not in atributos:
        atributos[nome] = {
            "valor": registro["valor"],
            "evidencias": [],
            "referencias_versiculo": [],
            "modalidades": [],
            "origens": [],
            "metodo_validacao": registro.get("metodo_validacao", ""),
        }
        if registro.get("numeral_latino"):
            atributos[nome]["numeral_latino"] = registro["numeral_latino"]
        if registro.get("detalhes"):
            atributos[nome]["detalhes"] = dict(registro["detalhes"])
    atual = atributos[nome]
    if registro["valor"] != atual["valor"]:
        conflito = {k: registro.get(k) for k in ("atributo", "valor", "evidencias",
                                                  "referencias_versiculo")}
        unir_lista(no.setdefault("conflitos_atributos", []), [conflito])
        return
    unir_lista(atual["evidencias"], registro.get("evidencias", []))
    unir_lista(atual["referencias_versiculo"], registro.get("referencias_versiculo", []))
    unir_lista(atual["modalidades"], registro.get("modalidades", []))
    unir_lista(atual["origens"], [registro.get("origem", "")])


def tem_detector(relacao):
    return any(o != "llm" for o in relacao.get("origens_candidata", []))


def aplicar_politica_candidatas(relacoes):
    """Política do usuário (2026-11-10), sobre as triplas já consolidadas:
    - relação só do LLM nunca é SUPPORTED: aceita/incerta pelo validador vira
      CANDIDATA (relacoes_candidatas.json), com classificacao_validador;
    - conflito de tipo com um detector no mesmo par (origem, destino): vale o
      detector; a do LLM vira UNSUPPORTED (metodo_final deterministic_type_conflict).
    Rejeitadas pelo validador/R2/R4 continuam UNSUPPORTED."""
    relacoes = list(relacoes)
    tipos_detector = defaultdict(set)
    for r in relacoes:
        if tem_detector(r):
            tipos_detector[(r["origem"], r["destino"])].add(r["relacao"])
    for r in relacoes:
        if tem_detector(r):
            continue
        r["classificacao_validador"] = r["classificacao"]
        outros = tipos_detector.get((r["origem"], r["destino"]), set()) - {r["relacao"]}
        if outros:
            r["classificacao"] = "UNSUPPORTED"
            r["metodo_final"] = "deterministic_type_conflict"
            r["conflito_tipo_detector"] = sorted(outros)
        elif r["classificacao"] in ("SUPPORTED", "UNCERTAIN"):
            r["classificacao"] = "CANDIDATA"


def _chaves_com_detector(checkpoint):
    """Triplas com ao menos uma ocorrência de detector em algum chunk concluído."""
    chaves = set()
    for dado in checkpoint["chunks"].values():
        if dado.get("status") != "CONCLUIDO":
            continue
        for relacao in dado.get("relationships", []):
            if tem_detector(relacao):
                chaves.add(chave_tripla({**relacao, "origem": sem_diacriticos(relacao["origem"]),
                                         "destino": sem_diacriticos(relacao["destino"])}))
    return chaves


def consolidar(checkpoint):
    nodes = {}
    relacoes = {}
    falhas = []
    # Decisão do usuário (2026-11-19, AUDITORIA_OCORRENCIAS_LLM.md): ocorrência SÓ do LLM de uma tripla que tem
    # detector NÃO se funde na relação (fora de referencias_versiculo, evidencias, pontas, modalidades, origens);
    # fica só no registro de auditoria rejeicoes_llm_ignoradas, com versículo e evidência.
    chaves_detector = _chaves_com_detector(checkpoint)
    ignoradas_so_llm = defaultdict(list)

    for chunk_id, dado in checkpoint["chunks"].items():
        if dado.get("status") != "CONCLUIDO":
            falhas.append({"chunk_id": chunk_id, **dado})
            continue

        for node in dado.get("nodes", []):
            node_id = sem_diacriticos(node["id"])
            atual = nodes.setdefault(
                node_id,
                {"id": node_id, "label": "Entity", "aliases": []},
            )
            if node_id != node["id"]:
                unir_lista(atual["aliases"], [node["id"]])  # forma com trema vira alias
            unir_lista(atual["aliases"], node.get("aliases", []))
            if node.get("nome_exibicao"):
                atual["nome_exibicao"] = node["nome_exibicao"]
            for tipo, n in (node.get("tipos_ocorrencias") or {}).items():
                atual.setdefault("tipos_ocorrencias", {})
                atual["tipos_ocorrencias"][tipo] = atual["tipos_ocorrencias"].get(tipo, 0) + n

        for registro in dado.get("atributos_entidade", []):
            no = nodes.setdefault(
                registro["entidade"],
                {"id": registro["entidade"], "label": "Entity", "aliases": []},
            )
            unir_atributo_entidade(no, registro)

        for relacao in dado.get("relationships", []):
            # Ids gravados antes da normalização (ex.: "Noë" no run de Gen 1–24).
            relacao = {**relacao, "origem": sem_diacriticos(relacao["origem"]),
                       "destino": sem_diacriticos(relacao["destino"])}
            # Checkpoint com a política já aplicada por chunk (oficial v2): agrega
            # pelo veredito bruto, para a consolidação ser idempotente.
            if "classificacao_chunk_original" in relacao:
                relacao["classificacao"] = relacao["classificacao_chunk_original"]
            chave = chave_tripla(relacao)
            if chave in chaves_detector and not tem_detector(relacao):
                unir_lista(ignoradas_so_llm[chave], [{
                    "classificacao": relacao["classificacao"],
                    "metodo_validacao": relacao.get("metodo_validacao", ""),
                    "referencias": relacao.get("referencias", []),
                    "referencias_versiculo": list(relacao.get("referencias_versiculo", [])),
                    "evidencias": list(relacao.get("evidencias", [])),
                }])
                continue
            if chave not in relacoes:
                relacoes[chave] = {
                    **relacao,
                    "referencias": [],
                    "pdf_pages": [],
                    "versiculos": [],
                    "referencias_versiculo": [],
                    "modalidades": [],
                    "evidencias": [],
                    "justificativas": [],
                    "confiancas": [],
                    "deterministica_literal": False,
                    "rejeicoes_llm_ignoradas": [],
                }
            atual = relacoes[chave]
            unir_lista(atual["referencias"], relacao.get("referencias", []))
            unir_lista(atual["pdf_pages"], relacao.get("pdf_pages", []))
            unir_lista(atual["versiculos"], relacao.get("versiculos", []))
            unir_lista(
                atual["referencias_versiculo"],
                relacao.get("referencias_versiculo", []),
            )
            unir_lista(atual["modalidades"], relacao.get("modalidades", []))
            pontas_atual = atual.setdefault("pontas_ocorrencias", {"origem": [], "destino": []})
            for lado in ("origem", "destino"):
                if (relacao.get("pontas") or {}).get(lado):
                    unir_lista(pontas_atual[lado], [relacao["pontas"][lado]])
            # Por ocorrência (decisão do usuário, 2026-11-10): ocorrência que não conta como fato
            # (ex.: fala_humana) fica em ocorrencias_nao_fato e fora de referencias_fato/evidencias_fato.
            fato_ocorrencia = conta_como_fato(relacao["relacao"], relacao.get("modalidades", []))
            if fato_ocorrencia is False:
                unir_lista(atual.setdefault("ocorrencias_nao_fato", []), [{
                    "referencias_versiculo": list(relacao.get("referencias_versiculo", [])),
                    "evidencias": list(relacao.get("evidencias", [])),
                    "modalidades": list(relacao.get("modalidades", []))}])
            elif fato_ocorrencia:
                unir_lista(atual.setdefault("referencias_fato", []), relacao.get("referencias_versiculo", []))
                unir_lista(atual.setdefault("evidencias_fato", []), relacao.get("evidencias", []))
            for chave_attr, valor_attr in (relacao.get("atributos") or {}).items():
                if valor_attr:
                    attrs_atual = atual.setdefault("atributos", {})
                    attrs_atual[chave_attr] = unir_atributo(attrs_atual.get(chave_attr) or None, valor_attr)
            atual["fato"] = conta_como_fato(atual["relacao"], atual["modalidades"])
            unir_lista(atual["evidencias"], relacao.get("evidencias", []))
            unir_lista(
                atual.setdefault(
                    "origens_candidata",
                    [],
                ),
                relacao.get(
                    "origens_candidata",
                    [],
                ),
            )
            unir_lista(atual["justificativas"], [relacao.get("justificativa", "")])
            unir_lista(atual["confiancas"], [relacao.get("confianca", 0.0)])

            # Decisão do usuário (2026-11-10): ocorrência de detector com
            # evidência literal e SUPPORTED fixa a tripla; rejeições vindas do
            # LLM (em qualquer chunk) não a removem — ficam registradas.
            det_literal = (
                ocorrencia_deterministica_literal(relacao)
                and relacao["classificacao"] == "SUPPORTED"
            )
            if det_literal:
                atual["deterministica_literal"] = True
            elif relacao["classificacao"] != "SUPPORTED":
                unir_lista(atual["rejeicoes_llm_ignoradas"], [{
                    "classificacao": relacao["classificacao"],
                    "metodo_validacao": relacao.get("metodo_validacao", ""),
                    "referencias": relacao.get("referencias", []),
                }])

            # Política conservadora entre ocorrências sem detector literal:
            # qualquer rejeição prevalece; uncertain prevalece sobre supported.
            ordem = {"SUPPORTED": 0, "UNCERTAIN": 1, "UNSUPPORTED": 2}
            if atual.get("deterministica_literal"):
                atual["classificacao"] = "SUPPORTED"
            elif ordem[relacao["classificacao"]] > ordem[atual["classificacao"]]:
                atual["classificacao"] = relacao["classificacao"]

    for r in relacoes.values():
        if not r["deterministica_literal"] or not r["rejeicoes_llm_ignoradas"]:
            r.pop("rejeicoes_llm_ignoradas")
    ordem = {"SUPPORTED": 0, "UNCERTAIN": 1, "UNSUPPORTED": 2}
    for chave, ocorrencias in ignoradas_so_llm.items():
        if chave not in relacoes:
            continue
        atual = relacoes[chave]
        unir_lista(atual.setdefault("rejeicoes_llm_ignoradas", []), ocorrencias)
        # sem detector literal, o VEREDITO da ocorrência só-LLM ainda conta (política conservadora: a rejeição
        # prevalece), embora o conteúdo dela não entre na relação
        if not atual["deterministica_literal"]:
            for o in ocorrencias:
                if ordem.get(o["classificacao"], 0) > ordem[atual["classificacao"]]:
                    atual["classificacao"] = o["classificacao"]

    aplicar_politica_candidatas(relacoes.values())

    supported = [r for r in relacoes.values() if r["classificacao"] == "SUPPORTED"]
    uncertain = [r for r in relacoes.values() if r["classificacao"] == "UNCERTAIN"]
    rejeitadas = [r for r in relacoes.values() if r["classificacao"] == "UNSUPPORTED"]
    candidatas = [r for r in relacoes.values() if r["classificacao"] == "CANDIDATA"]

    for grupo in (supported, uncertain, rejeitadas, candidatas):
        grupo.sort(key=lambda r: (r["origem"], r["relacao"], r["destino"]))

    nodes_lista = sorted(nodes.values(), key=lambda n: n["id"])
    return nodes_lista, supported, uncertain, rejeitadas, falhas, candidatas


def salvar_artefatos(checkpoint):
    nodes, supported, uncertain, rejeitadas, falhas, candidatas = consolidar(checkpoint)
    salvar_json(ARQUIVO_NODES, nodes)
    salvar_json(ARQUIVO_SUPPORTED, supported)
    salvar_json(ARQUIVO_CANDIDATAS, candidatas)
    salvar_json(ARQUIVO_UNCERTAIN, uncertain)
    salvar_json(ARQUIVO_REJEITADAS, rejeitadas)
    eventos_coordenados = consolidar_eventos_coordenados(checkpoint)
    salvar_json(ARQUIVO_EVENTOS_COORDENADOS, eventos_coordenados)

    contagem_tipos = Counter(r["relacao"] for r in supported)
    resumo = {
        "gerado_em": agora_iso(),
        "modelo_extrator": MODELO_EXTRATOR,
        "modelo_validador": MODELO_VALIDADOR,
        "chunks_no_checkpoint": len(checkpoint["chunks"]),
        "chunks_concluidos": sum(
            d.get("status") == "CONCLUIDO" for d in checkpoint["chunks"].values()
        ),
        "chunks_com_falha": len(falhas),
        "chunks_reprocessar_llm": sorted(
            d.get("metadata", {}).get("reference", "")
            for d in checkpoint["chunks"].values()
            if d.get("status") == "CONCLUIDO" and d.get("reprocessar_llm")
        ),
        "nodes_normalizados": len(nodes),
        "supported": len(supported),
        "uncertain": len(uncertain),
        "rejeitadas": len(rejeitadas),
        "candidatas_llm": len(candidatas),
        "conflitos_tipo_detector": sum(
            1 for r in rejeitadas if r.get("metodo_final") == "deterministic_type_conflict"
        ),
        "supported_por_tipo": dict(sorted(contagem_tipos.items())),
        "eventos_coordenados": len(eventos_coordenados),
        "arquivos": {
            "nodes": str(ARQUIVO_NODES),
            "supported": str(ARQUIVO_SUPPORTED),
            "uncertain": str(ARQUIVO_UNCERTAIN),
            "rejeitadas": str(ARQUIVO_REJEITADAS),
            "candidatas": str(ARQUIVO_CANDIDATAS),
            "eventos_coordenados": str(ARQUIVO_EVENTOS_COORDENADOS),
            "checkpoint": str(ARQUIVO_CHECKPOINT),
        },
    }
    salvar_json(ARQUIVO_RESUMO, resumo)
    return resumo, nodes, supported, uncertain, rejeitadas


# -----------------------------------------------------------------------------
# NEO4J
# -----------------------------------------------------------------------------
def abrir_driver():
    if not NEO4J_PASSWORD:
        raise RuntimeError("NEO4J_PASSWORD nao definida.")
    driver = GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    )
    driver.verify_connectivity()
    return driver


def backup_neo4j(driver):
    registros, _, _ = driver.execute_query(
        """
        MATCH (a)-[r]->(b)
        RETURN labels(a) AS labels_origem,
               a.id AS origem,
               type(r) AS relacao,
               labels(b) AS labels_destino,
               b.id AS destino,
               properties(r) AS propriedades
        ORDER BY origem, relacao, destino
        """,
        database_=NEO4J_DATABASE,
    )
    nodes, _, _ = driver.execute_query(
        "MATCH (n) RETURN labels(n) AS labels, properties(n) AS propriedades",
        database_=NEO4J_DATABASE,
    )
    salvar_json(
        ARQUIVO_BACKUP_NEO4J,
        {
            "gerado_em": agora_iso(),
            "nodes": [r.data() for r in nodes],
            "relationships": [r.data() for r in registros],
        },
    )


def tipo_relacao_seguro(tipo):
    if tipo not in RELACOES_PERMITIDAS | RELACOES_SOMENTE_DETERMINISTICAS:
        raise ValueError(f"Tipo inseguro: {tipo}")
    return tipo


ATRIBUTOS_COM_DETALHES_NO_NEO4J = {"papel", "nome_dado", "outro_nome", "gentilico"}   # outro_nome: Gn 14 (2026-11-26)
# (v20, 2026-12-17) detalhes por atributo, só as chaves listadas: morte por ação de outro (quem matou e o lugar literal);
# as mortes antigas não têm essas chaves e a carga delas não muda
DETALHES_NO_NEO4J_POR_ATRIBUTO = {"morte": {"agentes", "agentes_literal", "referencia_agentes", "lugar_literal",
                                            "referencia_lugar", "verbo", "mortos_juntos"}}


def propriedades_no_neo4j(no):
    """Propriedades escalares do nó para o Neo4j (sem mapas aninhados):
    nome_exibicao e, por atributo, valor + evidências + versículos."""
    props = {"aliases": no.get("aliases", [])}
    if no.get("nome_exibicao"):
        props["nome_exibicao"] = no["nome_exibicao"]
    for nome, attr in sorted((no.get("atributos") or {}).items()):
        props[nome] = attr["valor"]
        props[f"{nome}_evidencias"] = list(attr.get("evidencias", []))
        props[f"{nome}_referencias"] = list(attr.get("referencias_versiculo", []))
        # detalhes literais escalares dos atributos de 2026-11-11 (papel_literal, nota…) também vão ao Neo4j; os
        # atributos anteriores ficam como estavam (os .cypher já carregados não mudam)
        if nome in ATRIBUTOS_COM_DETALHES_NO_NEO4J:
            for k, v in sorted((attr.get("detalhes") or {}).items()):
                if isinstance(v, (str, int, float, bool)):
                    props[f"{nome}_{k}"] = v
        elif nome in DETALHES_NO_NEO4J_POR_ATRIBUTO:
            for k, v in sorted((attr.get("detalhes") or {}).items()):
                if k in DETALHES_NO_NEO4J_POR_ATRIBUTO[nome] and isinstance(v, (str, int, float, bool)):
                    props[f"{nome}_{k}"] = v
    return props


def persistir_neo4j(nodes, supported, substituir):
    driver = abrir_driver()
    try:
        backup_neo4j(driver)
        if substituir:
            driver.execute_query(
                "MATCH (n) DETACH DELETE n",
                database_=NEO4J_DATABASE,
            )

        driver.execute_query(
            "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS "
            "FOR (n:Entity) REQUIRE n.id IS UNIQUE",
            database_=NEO4J_DATABASE,
        )

        driver.execute_query(
            """
            UNWIND $nodes AS node
            MERGE (n:Entity {id: node.id})
            SET n += node.props
            """,
            nodes=[{"id": no["id"], "props": propriedades_no_neo4j(no)} for no in nodes],
            database_=NEO4J_DATABASE,
        )

        por_tipo = {}
        for relacao in supported:
            por_tipo.setdefault(relacao["relacao"], []).append(relacao)

        for tipo, relacoes in por_tipo.items():
            tipo = tipo_relacao_seguro(tipo)
            consulta = f"""
            UNWIND $rels AS rel
            MATCH (a:Entity {{id: rel.origem}})
            MATCH (b:Entity {{id: rel.destino}})
            MERGE (a)-[r:{tipo}]->(b)
            SET r.references = rel.referencias,
                r.pdf_pages = rel.pdf_pages,
                r.verse_ranges = rel.versiculos,
                r.evidences = rel.evidencias,
                r.semantic_status = 'SUPPORTED',
                r.semantic_confidences = rel.confiancas,
                r.semantic_justifications = rel.justificativas,
                r.pipeline_version = 'v2-created-strict'
            """
            driver.execute_query(
                consulta,
                rels=relacoes,
                database_=NEO4J_DATABASE,
            )

        registros, _, _ = driver.execute_query(
            "MATCH (n:Entity) RETURN count(n) AS nodes",
            database_=NEO4J_DATABASE,
        )
        rels, _, _ = driver.execute_query(
            "MATCH ()-[r]->() RETURN count(r) AS rels",
            database_=NEO4J_DATABASE,
        )
        return registros[0]["nodes"], rels[0]["rels"]
    finally:
        driver.close()


# -----------------------------------------------------------------------------
# MAIN
# -----------------------------------------------------------------------------
def argumentos():
    parser = argparse.ArgumentParser(
        description="Pipeline v2: extracao, validacao semantica e persistencia opcional."
    )
    parser.add_argument(
        "--max-chunks",
        type=int,
        default=int(os.getenv("MAX_CHUNKS", "0")),
        help="0 processa todos os chunks; valor positivo limita o lote.",
    )
    parser.add_argument(
        "--reprocessar-falhas",
        action="store_true",
        help="Tenta novamente chunks anteriormente marcados como ERRO.",
    )
    parser.add_argument(
        "--persistir",
        action="store_true",
        help="Persiste somente SUPPORTED no Neo4j depois de gerar backup.",
    )
    parser.add_argument(
        "--substituir-grafo",
        action="store_true",
        help="Com --persistir, apaga o grafo atual antes de carregar SUPPORTED.",
    )
    return parser.parse_args()


def acao_para_chunk(anterior, reprocessar_falhas):
    """'processar' | 'reutilizar' | 'pular_erro'. Chunk concluído com falha de LLM
    (reprocessar_llm) é reprocessado com --reprocessar-falhas."""
    if not anterior:
        return "processar"
    if anterior.get("status") == "CONCLUIDO":
        if anterior.get("reprocessar_llm") and reprocessar_falhas:
            return "processar"
        return "reutilizar"
    if anterior.get("status") == "ERRO" and not reprocessar_falhas:
        return "pular_erro"
    return "processar"


def main():
    args = argumentos()
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    indice = carregar_indice()
    selecionados = indice if args.max_chunks <= 0 else indice[: args.max_chunks]
    checkpoint = carregar_checkpoint()

    print("=" * 80)
    print("PIPELINE GRAFO ESTRUTURADO V2")
    print("=" * 80)
    print("Indice:", ARQUIVO_INDICE)
    print("Chunks no indice:", len(indice))
    print("Chunks selecionados:", len(selecionados))
    print("Modelo extrator:", MODELO_EXTRATOR)
    print("Modelo validador:", MODELO_VALIDADOR)
    print("CREATED: ESTRITO")
    print("Persistir no Neo4j:", "SIM" if args.persistir else "NAO")
    print("Checkpoint:", ARQUIVO_CHECKPOINT)
    print()

    for posicao, item in enumerate(selecionados, start=1):
        chunk_id = hash_chunk(item)
        anterior = checkpoint["chunks"].get(chunk_id)

        acao = acao_para_chunk(anterior, args.reprocessar_falhas)
        if acao == "reutilizar":
            marca = " (LLM FALHOU: use --reprocessar-falhas)" if anterior.get("reprocessar_llm") else ""
            print(f"[{posicao:03d}/{len(selecionados):03d}] REUTILIZADO {chunk_id}{marca}")
            continue
        if acao == "pular_erro":
            print(f"[{posicao:03d}/{len(selecionados):03d}] ERRO ANTERIOR {chunk_id}")
            continue

        print(f"[{posicao:03d}/{len(selecionados):03d}] PROCESSANDO {chunk_id}")
        try:
            resultado = processar_chunk(posicao - 1, item)
        except Exception as erro:
            resultado = {
                "chunk_index": posicao - 1,
                "chunk_id": chunk_id,
                "metadata": metadados_chunk(item),
                "status": "ERRO",
                "erro": f"{type(erro).__name__}: {erro}",
                "concluido_em": agora_iso(),
            }
        checkpoint["chunks"][chunk_id] = resultado
        salvar_checkpoint(checkpoint)

        if resultado["status"] == "CONCLUIDO":
            c = Counter(
                r["classificacao"] for r in resultado.get("relationships", [])
            )
            print(
                "  SUPPORTED={0} UNCERTAIN={1} REJEITADAS={2}".format(
                    c["SUPPORTED"], c["UNCERTAIN"], c["UNSUPPORTED"]
                )
            )
            for falha in resultado.get("falhas_llm", []):
                print("  FALHA LLM (detectores mantidos):", falha["etapa"], falha["erro"][:200])
        else:
            print("  FALHA:", resultado["erro"])

    resumo, nodes, supported, uncertain, rejeitadas = salvar_artefatos(checkpoint)

    print()
    print("=" * 80)
    print("RESUMO PIPELINE V2")
    print("=" * 80)
    print("Chunks concluidos:", resumo["chunks_concluidos"])
    print("Chunks com falha:", resumo["chunks_com_falha"])
    print("Nodes normalizados:", resumo["nodes_normalizados"])
    print("SUPPORTED:", resumo["supported"])
    print("UNCERTAIN:", resumo["uncertain"])
    print("REJEITADAS:", resumo["rejeitadas"])
    print("Pasta de saida:", PASTA_SAIDA)

    if args.persistir:
        if args.substituir_grafo:
            resposta = input(
                "Digite SUBSTITUIR para confirmar backup + exclusao do grafo atual: "
            ).strip()
            if resposta != "SUBSTITUIR":
                print("Persistencia cancelada.")
                return
        nodes_banco, rels_banco = persistir_neo4j(
            nodes,
            supported,
            substituir=args.substituir_grafo,
        )
        print()
        print("NEO4J")
        print("Nodes:", nodes_banco)
        print("Relationships:", rels_banco)
        print("Backup anterior:", ARQUIVO_BACKUP_NEO4J)
    else:
        print("Neo4j alterado: NAO")
        print("Para persistir depois: use --persistir")
        print("Para substituir o grafo: use --persistir --substituir-grafo")


if __name__ == "__main__":
    main()
