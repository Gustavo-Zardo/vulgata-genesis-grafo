"""Caminho dos arquivos de dados (pacote público, 2026-11-26, PROPOSTA_PUBLICACAO.md D-P13).

No repositório valem os caminhos de sempre (baseline/, ingestao/, lexico/, consulta/, openwebui/dados/). No pacote
público o código fica em codigo/ e os dados em dados/, ao lado: sem o arquivo do repositório, usa-se dados/<caminho no
pacote>. A variável de ambiente VULGATA_DADOS aponta outra pasta com a mesma estrutura de dados/ (e vale sobre os
dois). Nada muda na Pipe instalada: sem a variável e sem dados/ ao lado, fica o caminho do repositório."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def dado(no_repositorio, no_pacote):
    """Path do arquivo: VULGATA_DADOS/<no_pacote> > ROOT/<no_repositorio> (se existe) > ROOT/../dados/<no_pacote>
    (se existe) > ROOT/<no_repositorio>."""
    env = os.environ.get("VULGATA_DADOS")
    if env:
        return Path(env) / no_pacote
    padrao = ROOT / no_repositorio
    pacote = ROOT.parent / "dados" / no_pacote
    return pacote if not padrao.exists() and pacote.exists() else padrao
