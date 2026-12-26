#!/usr/bin/env python3
"""Gera consulta/glosas_pt.json: glosas em português para os nós que NÃO são pessoas nem lugares (decisão 3 do
usuário, 2026-11-11/14). Só camada de consulta (respostas); NUNCA entram no grafo. Rascunho escrito à mão a partir do
latim do próprio nó. Revisadas pelo usuário em 2026-11-14 (REVISADAS); glosa nova sai com "revisado": false.

Regras: o id precisa existir no checkpoint de referência e ter tipo diferente de persona/locus/gens (o gerador
recusa o contrário); Deus não recebe glosa.

Uso: python tools/gerar_glosas_pt.py [--check]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SAIDA = ROOT / "consulta" / "glosas_pt.json"

# id do nó -> glosa (português). A expressão latina continua sendo o nome do nó e a citação literal.
GLOSAS = {
    "Cælum": "céu", "Terra": "terra", "Lux": "luz", "Tenebræ": "trevas", "Diem": "dia", "Noctem": "noite",
    "Firmamentum": "firmamento", "Arida": "elemento árido", "CongregationesAquarum": "conjunto das águas",
    "Maria": "mares", "Aquæ": "águas", "Herba": "erva", "Lignum": "árvore", "Luminaria": "luzeiros",
    "CeteGrandia": "grandes peixes", "AnimaVivens": "animais que têm vida", "Volatile": "aves",
    "BestiaeTerrae": "animais selváticos", "Jumenta": "animais domésticos", "ReptileTerrae": "répteis da terra",
    "Homo": "homem", "Paradisus": "paraíso", "LignumVitae": "árvore da vida",
    "LignumScientiaeBoniEtMali": "árvore da ciência do bem e do mal", "AnimantiaTerrae": "animais terrestres",
    "VolatiliaCaeli": "aves do céu", "Mulier": "mulher", "TunicaePelliceae": "túnicas de peles", "Altare": "altar",
    # ordens criadoras sem Fiat (2026-11-14): nós novos
    "ReptileAnimaeViventis": "répteis animados e viventes", "AnimaVivens@Gen1:24": "animais viventes",
    "Stellae": "estrelas",   # 1:16 «et stellas» (decisão do usuário, 2026-11-14)
    # Lugar com glosa por decisão do usuário (2026-11-17): a «spelunca duplex» (23:19, 25:9, 49:29-31, 50:13) não tem
    # nome próprio na Vulgata; a resposta diz «caverna dupla» (apelidos: caverna dupla, gruta dupla, Macpela)
    "SpeluncaDuplex": "dupla caverna",
}
# (2026-12-03, usuário, «a edição em tudo»: REVISAO_NOMES_EDICAO_2026.md, seção E) as glosas seguem a edição de
# referência (Matos Soares, ortografia atualizada); a glosa anterior continua como variante de busca
# (tools/gerar_apelidos_pt.EDICAO_2026_12_03).
GLOSAS_ANTERIORES = {
    "AnimaVivens": "seres vivos", "AnimaVivens@Gen1:24": "seres vivos da terra", "AnimantiaTerrae": "animais da terra",
    "Arida": "terra seca", "BestiaeTerrae": "animais selvagens da terra", "CeteGrandia": "grandes animais marinhos",
    "CongregationesAquarum": "ajuntamentos das águas",
    "LignumScientiaeBoniEtMali": "árvore do conhecimento do bem e do mal",
    "ReptileAnimaeViventis": "répteis de alma vivente", "SpeluncaDuplex": "caverna dupla",
    "TunicaePelliceae": "túnicas de pele",
}
# Exceções EXPLÍCITAS à regra «só nós que não são pessoa nem lugar» (decisão do usuário, 2026-11-17)
LUGARES_COM_GLOSA = frozenset({"SpeluncaDuplex"})
# Revisão do usuário (2026-11-14): as 34 glosas (31 de nó + 3 por versículo) aprovadas, e «estrelas» aprovada na
# mesma decisão. Glosa nova entra com revisado: false até nova revisão.
REVISADAS = frozenset({
    "Altare", "AnimaVivens", "AnimaVivens@Gen1:24", "AnimantiaTerrae", "Aquæ", "Arida", "BestiaeTerrae",
    "CeteGrandia", "CongregationesAquarum", "Cælum", "Diem", "Firmamentum", "Herba", "Homo", "Jumenta", "Lignum",
    "LignumScientiaeBoniEtMali", "LignumVitae", "Luminaria", "Lux", "Maria", "Mulier", "Noctem", "Paradisus",
    "ReptileAnimaeViventis", "ReptileTerrae", "Stellae", "Tenebræ", "Terra", "TunicaePelliceae", "Volatile",
    "VolatiliaCaeli",
    "SpeluncaDuplex",   # decisão do usuário, 2026-11-17
})
# Glosa de uma OCORRÊNCIA (versículo), quando a do nó não serve (decisão do usuário, 2026-11-14): 2:9 «omne lignum».
POR_REFERENCIA = {
    "Lignum": {"Genesis 2:9": "toda árvore", "Genesis 1:11": "árvore frutífera"},   # 1:11 «lignum pomiferum»
    "Herba": {"Genesis 1:11": "erva verde"},                                           # 1:11 «herbam virentem»
}


def gerar():
    from consulta.grafo import GrafoMemoria
    g = GrafoMemoria()
    tipos = {e.id: e.tipo for e in g.entidades(g.ids())}
    erros = [i for i in GLOSAS if i not in tipos] + [i for i in GLOSAS if tipos.get(i) in ("persona", "locus", "gens")
                                                      and i not in LUGARES_COM_GLOSA]
    if erros or "Deus" in GLOSAS:
        raise SystemExit(f"glosas inválidas (fora do grafo, pessoa/lugar/povo ou Deus): {erros}")
    faltam = sorted(i for i, t in tipos.items() if t not in ("persona", "locus", "gens") and i != "Deus"
                    and i not in GLOSAS)
    return {"regra": "Só camada de consulta (respostas em português); NUNCA no grafo. Nós que não são pessoas nem "
                     "lugares. O nome do nó e a citação latina continuam valendo; a glosa só traduz para a resposta.",
            "gerado_por": "tools/gerar_glosas_pt.py",
            "status": "revisadas pelo usuário (2026-11-14): 31 de nó + 3 por versículo, e «estrelas» (Stellae); "
                      "«caverna dupla» (SpeluncaDuplex, lugar, exceção explícita, 2026-11-17); 11 glosas pela edição "
                      "de referência (2026-12-03, a anterior em glosa_anterior)",
            "sem_glosa": faltam,
            "glosas": {i: {"glosa": GLOSAS[i], "revisado": i in REVISADAS,
                           **({"glosa_anterior": GLOSAS_ANTERIORES[i]} if i in GLOSAS_ANTERIORES else {}),
                           **({"por_referencia": POR_REFERENCIA[i]} if i in POR_REFERENCIA else {})}
                       for i in sorted(GLOSAS)}}


def main(argv):
    dados = gerar()
    texto = json.dumps(dados, ensure_ascii=False, indent=1) + "\n"
    if "--check" in argv:
        ok = SAIDA.exists() and SAIDA.read_text(encoding="utf-8") == texto
        print("glosas_pt.json", "OK" if ok else "DESATUALIZADO")
        return 0 if ok else 1
    SAIDA.write_text(texto, encoding="utf-8")
    print(f"{SAIDA.relative_to(ROOT)}: {len(dados['glosas'])} glosas; sem glosa: {dados['sem_glosa']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
