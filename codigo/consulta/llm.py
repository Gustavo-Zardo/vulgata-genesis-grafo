"""Interfaces de LLM e de embedding. As implementações Ollama só rodam com liberação (PLANO_FASE_CONSULTA.md, E4/E7);
os testes usam LLMFalso / embedding falso."""

import json
import logging
import urllib.request

log = logging.getLogger("vulgata.llm")
# Decisões da E7 (usuário, 2026-11-11): qwen3:8b sem raciocínio; num_ctx 8192 OBRIGATÓRIO (abaixo disso o Ollama corta
# o prompt em silêncio — sonda da P02); aviso no log se o prompt passar de 90% do limite; embeddinggemma só na CPU.
NUM_CTX_MINIMO = 8192
LIMIAR_AVISO_PROMPT = 0.9


class LLM:
    def gerar(self, mensagens):
        raise NotImplementedError


class LLMFalso(LLM):
    """LLM de teste: devolve resposta_fn(mensagens) e guarda as mensagens recebidas."""

    def __init__(self, resposta_fn):
        self.resposta_fn = resposta_fn
        self.chamadas = []

    def gerar(self, mensagens):
        self.chamadas.append(mensagens)
        return self.resposta_fn(mensagens)


def _post(url, corpo, timeout):
    req = urllib.request.Request(url, data=json.dumps(corpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class LLMOllama(LLM):
    """think: False (qwen3 sem raciocínio), True (com raciocínio) ou None (não envia o campo; ex.: qwen2.5).
    Guarda em self.chamadas os metadados de cada chamada (done_reason, tokens, tempos)."""

    def __init__(self, url="http://localhost:11434", modelo="qwen3:8b", num_ctx=NUM_CTX_MINIMO, temperatura=0.0,
                 timeout=600, think=False, num_predict=None, permitir_num_ctx_menor=False):
        if num_ctx < NUM_CTX_MINIMO and not permitir_num_ctx_menor:
            raise ValueError(f"num_ctx {num_ctx} < {NUM_CTX_MINIMO}: obrigatório num_ctx >= {NUM_CTX_MINIMO} "
                             "(abaixo disso o Ollama corta o prompt em silêncio)")
        self.url, self.modelo, self.num_ctx, self.temperatura, self.timeout = url.rstrip("/"), modelo, num_ctx, \
            temperatura, timeout
        self.think, self.num_predict = think, num_predict
        self.chamadas = []

    def gerar(self, mensagens):
        opcoes = {"num_ctx": self.num_ctx, "temperature": self.temperatura}
        if self.num_predict is not None:
            opcoes["num_predict"] = self.num_predict
        corpo = {"model": self.modelo, "messages": mensagens, "stream": False, "options": opcoes}
        if self.think is not None:
            corpo["think"] = self.think
        r = _post(f"{self.url}/api/chat", corpo, self.timeout)
        msg = r.get("message", {})
        self.chamadas.append({k: r.get(k) for k in ("done_reason", "prompt_eval_count", "eval_count",
                                                    "total_duration", "load_duration", "eval_duration")}
                             | {"chars_raciocinio": len(msg.get("thinking") or "")})
        tokens = r.get("prompt_eval_count") or 0
        if tokens >= LIMIAR_AVISO_PROMPT * self.num_ctx:
            log.warning("prompt com %s tokens = %.0f%% do num_ctx %s (limite de aviso %.0f%%): risco de corte do "
                        "contexto pelo Ollama", tokens, 100 * tokens / self.num_ctx, self.num_ctx,
                        100 * LIMIAR_AVISO_PROMPT)
            self.chamadas[-1]["aviso_prompt_grande"] = True
        # qwen3 pode devolver o bloco de raciocínio no conteúdo: remove
        return (msg.get("content") or "").split("</think>")[-1].strip()


class EmbedOllama:
    """Embedding da pergunta. só_cpu=True (decisão do usuário, 2026-11-11): options.num_gpu = 0, para o embeddinggemma
    não disputar a VRAM com o qwen3:8b."""

    def __init__(self, url="http://localhost:11434", modelo="embeddinggemma", timeout=120, so_cpu=True):
        self.url, self.modelo, self.timeout, self.so_cpu = url.rstrip("/"), modelo, timeout, so_cpu

    def corpo(self, texto):
        corpo = {"model": self.modelo, "input": texto}
        if self.so_cpu:
            corpo["options"] = {"num_gpu": 0}
        return corpo

    def __call__(self, texto):
        return _post(f"{self.url}/api/embed", self.corpo(texto), self.timeout)["embeddings"][0]
