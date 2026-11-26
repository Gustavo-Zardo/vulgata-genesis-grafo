"""Classes de caracteres para nomes próprios latinos nos detectores (2026-11-10).

Decisão do usuário: os padrões de nomes de todos os detectores aceitam letras com
trema (ë, ï, ü) — o texto corrigido da ingestão traz "Noë", "Ismaël" etc. em vez
do artefato do PDF "No ¨e". Mantém o artefato ("¨" separado) para o índice antigo.
"""

import re

MAIUSCULAS = "A-ZËÏÜÆŒ"  # Æ/Œ: "Ælam" (Gen 10:22)
MINUSCULAS = "a-zæœëïü"
# Nome próprio: inicial maiúscula + minúsculas (com ligaduras e trema) e, para o
# índice antigo, o artefato do PDF com o trema solto ("No ¨e", "Mavia ¨el").
NOME = rf"[{MAIUSCULAS}][{MINUSCULAS}]+(?: ?¨[a-z]+)?"
# Fim de nome: não segue letra do nome nem o artefato do trema.
FIM_NOME = rf"(?![{MINUSCULAS}¨])(?! ?¨)"


# Normalização do id canônico (decisão do usuário, 2026-11-10): o id remove os
# diacríticos de trema (ë→e, ï→i, ü→u, também maiúsculas) e o artefato do PDF
# ("No ¨e" → "Noe"); a evidência continua literal. Ligaduras æ/œ NÃO são
# diacríticos e ficam (ids estabilizados: Cælum, Tenebræ, Aquæ).
_TREMA = str.maketrans("ëïüËÏÜ", "eiuEIU")
_ARTEFATO_TREMA = re.compile(r" ?¨")


def sem_diacriticos(texto):
    return _ARTEFATO_TREMA.sub("", str(texto)).translate(_TREMA)
