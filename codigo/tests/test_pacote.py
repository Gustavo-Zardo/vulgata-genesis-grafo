"""Autoverificação do pacote público: somas SHA-256 e as respostas por código do conjunto de avaliação.

Uso (na pasta codigo/): python -m unittest tests.test_pacote
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

CODIGO = Path(__file__).resolve().parent.parent
PACOTE = CODIGO.parent
sys.path.insert(0, str(CODIGO))


class TestPacote(unittest.TestCase):
    def test_somas_sha256(self):
        for linha in (PACOTE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
            sha, rel = linha.split("  ", 1)
            self.assertEqual(hashlib.sha256((PACOTE / rel).read_bytes()).hexdigest(), sha, rel)

    def test_respostas_por_codigo(self):
        from consulta.grafo import GrafoMemoria
        from consulta.llm import LLMFalso
        from consulta.recuperacao import RecuperadorLexico
        from consulta.responder import Consulta
        q = Consulta(GrafoMemoria(), RecuperadorLexico(), LLMFalso(lambda m: "NÃO DEVIA CHAMAR O MODELO"))
        casos = [json.loads(l) for l in (PACOTE / "avaliacao" / "perguntas.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(casos), 184)
        for c in casos:
            r = q.perguntar(c["pergunta"])
            self.assertEqual(r.modo, c["modo"], c["id"])
            self.assertEqual(r.texto.split("\n---\n")[0].rstrip(), c["resposta_esperada"], c["id"])


if __name__ == "__main__":
    unittest.main()
