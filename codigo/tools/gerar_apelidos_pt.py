#!/usr/bin/env python3
"""Gera o RASCUNHO de consulta/apelidos_pt.json (decisão do usuário, 2026-11-10, item (a)).

Nomes em português -> ids do grafo, SÓ para a camada de consulta (reconhecer nomes na pergunta); NUNCA entram no
grafo. A lista abaixo é um rascunho escrito à mão (grafias portuguesas usuais) para o usuário revisar: cada
entrada sai com "revisado": false. Só entram ids que existem no grafo do checkpoint oficial; um nome latino com
homônimos (Henoch, Lamech, Thamna…) aponta para TODOS os nós (a consulta os mostra separados).

Uso: python tools/gerar_apelidos_pt.py   (sobrescreve o rascunho; perde marcas "revisado": true — revisar depois)
"""
import json
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SAIDA = ROOT / "consulta" / "apelidos_pt.json"

# português -> base latina do id (id sem '@'); várias bases quando o nome português é ambíguo.
RASCUNHO = {
    "Deus": ["Deus"], "Senhor": ["Deus"], "Adão": ["Adam"], "Eva": ["Heva"], "Caim": ["Cain"], "Abel": ["Abel"],
    "Sete": ["Seth"], "Set": ["Seth"], "Enos": ["Enos"], "Cainã": ["Cainan"], "Malaleel": ["Malaleel"],
    "Jarede": ["Jared"], "Enoque": ["Henoch"], "Matusalém": ["Mathusala"], "Matusael": ["Mathusael"],
    "Lameque": ["Lamech"], "Noé": ["Noe"], "Sem": ["Sem"], "Cam": ["Cham"], "Jafé": ["Japheth"],
    "Canaã": ["Chanaan", "TerraChanaan"], "Terra de Canaã": ["TerraChanaan"], "Ninrode": ["Nemrod"],
    "Éber": ["Heber"], "Héber": ["Heber"], "Pelegue": ["Phaleg"], "Terá": ["Thare"], "Tera": ["Thare"],
    "Naor": ["Nachor"], "Harã": ["Aran", "Haran"], "Abrão": ["Abram", "Abraham"], "Abraão": ["Abraham", "Abram"],
    "Sarai": ["Sarai", "Sara"], "Sara": ["Sara", "Sarai"], "Ló": ["Lot"], "Agar": ["Agar"], "Hagar": ["Agar"],
    "Ismael": ["Ismael"], "Isaque": ["Isaac"], "Isaac": ["Isaac"], "Rebeca": ["Rebecca"], "Betuel": ["Bathuel"],
    "Labão": ["Laban"], "Milca": ["Melcha"], "Quetura": ["Cetura"], "Jacó": ["Jacob"], "Israel": ["Israel", "@Israel@Gen32:32"],
    "Lia": ["Lia"], "Léia": ["Lia"], "Raquel": ["Rachel"], "Bila": ["Bala"], "Zilpa": ["Zelpha"],
    "Rúben": ["Ruben"], "Simeão": ["Simeon"], "Levi": ["Levi"], "Judá": ["Juda"], "Dã": ["Dan"],
    "Naftali": ["Nephthali"], "Gade": ["Gad"], "Gad": ["Gad"], "Aser": ["Aser"], "Issacar": ["Issachar"],
    "Zebulom": ["Zabulon"], "Diná": ["Dina"], "José": ["Joseph"], "Benjamim": ["Benjamin"],
    "Asenate": ["Aseneth"], "Potífera": ["Putiphare"], "Ada": ["Ada"], "Basemate": ["Basemath"],
    "Oolibama": ["Oolibama"], "Elifaz": ["Eliphaz"], "Timna": ["Thamna"], "Amaleque": ["Amalech"],
    "Débora": ["Debora"], "Er": ["Her"], "Onã": ["Onan"], "Selá": ["Sela"], "Perez": ["Phares"],
    "Zerá": ["Zara"], "Egito": ["Ægyptus"], "Ur dos Caldeus": ["UrChaldaeorum"], "Manre": ["ConvallisMambre"],
    "Babel": ["Babel"], "Berseba": ["Bersabee"], "Zoar": ["Segor"], "Sodoma": ["Sodoma"], "Gerar": ["Gerara"],
    "Sidom": ["Sidon"], "Poço do Juramento": ["PuteusJuramenti"], "Paraíso": ["Paradisus"], "Éden": ["Paradisus", "Eden"],
    "Altar": ["Altare"], "Homem": ["Homo"], "Mulher": ["Mulier"], "Luz": ["Lux"], "Trevas": ["Tenebræ"],
    "Firmamento": ["Firmamentum"], "Céu": ["Cælum"], "Terra": ["Terra"], "Tubalcaim": ["Tubalcain"],
    "Naamá": ["Noema"], "Jó": ["Job"], "Uz": ["Us", "Hus"],   # Hus: 22:21 (v17) e 36:28
    # nomes do texto SEM nó no grafo (nenhuma relação SUPPORTED): servem só para recuperar trechos (formas_lexico)
    "Putifar": ["Putiphar", "Putiphare"],   # 2026-11-27: os dois são «Putifar» na edição (epíteto distingue)
    "Esaú": ["Esau"], "Faraó": ["Pharao", "Pharaonis"], "Belém": ["Bethlehem"],
    "Efrata": ["Ephrata"], "Hebrom": ["Hebron"],
}


# Substantivos comuns: casam sem exigir maiúscula ("Quem criou o céu e a terra?"). Os demais (nomes próprios)
# só casam escritos com maiúscula na pergunta: evita "sem", "da" (Dã), "lo" (Ló), "sete", "lia" (verbo).
# Revisão do usuário (2026-11-10): "homem"/"mulher" NÃO exigem maiúscula; "Senhor" exige.
COMUNS = {"Homem", "Mulher", "Luz", "Trevas", "Firmamento", "Céu", "Terra", "Altar", "Paraíso",  # revisão 2026-11-10
          "Caverna dupla", "Gruta dupla"}   # 2026-11-17: nome comum, sem maiúscula obrigatória


# Entradas NOVAS (2026-11-10, pedido do usuário): nomes de Gênesis com 3+ menções no léxico sem entrada, mais Efraim,
# Manassés, Tamar, Siquém, Betel, Gomorra, Melquisedeque, Abimeleque, Cus, Edom. Saem com "revisado": false.
# Formas flexionadas que o léxico não agrupou entram com a própria forma latina como chave e nota.
NOVOS = {
    "Efraim": ["Ephraim"], "Manassés": ["Manasses", "Manassen"], "Tamar": ["Thamar"], "Siquém": ["Sichem"],
    "Betel": ["Bethel"], "Gomorra": ["Gomorrha", "Gomorrhæorum"], "Melquisedeque": ["Melchisedech"], "Abimeleque": ["Abimelech"],
    "Cus": ["Chus"], "Edom": ["Edom"], "Efrom": ["Ephron"], "Mamre": ["Mambre"], "Mesopotâmia": ["Mesopotamia"],
    "Seir": ["Seir"], "Hete": ["Heth"], "Síria": ["Syriæ"], "Gósen": ["Gessen"], "Hamor": ["Hemor"],
    "Heteu": ["Hethæi", "Hethæas", "Hethæis"], "Amorreu": ["Amorrhæi"],
    "Cananeu": ["Chananæum", "Chananæis", "Chananæumque"], "Arfaxade": ["Arphaxad"],
    "Zibeão": ["Sebeon"], "Egípcio": ["Ægyptii", "Ægyptiis"], "Quedorlaomer": ["Chodorlahomor"], "Salá": ["Sale"],
    "Reú": ["Reu"], "Serugue": ["Sarug"], "Filisteus": ["Palaestini", "Palæstinorum", "Palæstini", "Palæstinos", "Palæstinarum", "Philisthiim"], "Reuel": ["Rahuel"], "Corá": ["Core"],
    "Aná": ["Ana", "Anæ"], "Disom": ["Dison"], "Dedã": ["Dadan"], "Havilá": ["Hevila"], "Heveu": ["Hevæum", "Hevæis", "Hevæumque", "Hevæos", "Hevæi"],
    "Admá": ["Adama"], "Zeboim": ["Seboim"], "Aram": ["Aram"], "Joctã": ["Jectan"], "Jobabe": ["Jobab"],
    "Ur": ["Ur"], "Cades": ["Cades"], "Sur": ["Sur"], "Ficol": ["Phicol"], "Sírio": ["Syri"], "Midiã": ["Madian"],
    "Suá": ["Sue"], "Nebaiote": ["Nabaioth"], "Elom": ["Elon"], "Luza": ["Luza"], "Jeús": ["Jehus"],
    "Jalão": ["Ihelon"], "Quenaz": ["Cenez"], "Zefô": ["Sepho"], "Sobal": ["Sobal"], "Disã": ["Disan"],
    "Ezer": ["Eser"], "Lotã": ["Lotan"], "Heliópolis": ["Heliopoleos"],
    # (f) variantes portuguesas pedidas na revisão do usuário (2026-11-14)
    "Arfaxad": ["Arphaxad"], "Coré": ["Core"], "Cuxe": ["Chus"], "Raguel": ["Rahuel"], "Gessen": ["Gessen"],
    "Mambre": ["Mambre"], "Jalam": ["Ihelon"],
    # pedido do usuário (2026-11-17, teste real do v13): formas que ele usa nas perguntas
    "Farés": ["Phares"], "Zara": ["Zara"], "Tamna": ["Thamna"],
    # caverna de 23:19, 25:9, 49:29-31, 50:13 (pedido do usuário, 2026-11-17; só camada de consulta)
    "Caverna dupla": ["SpeluncaDuplex"], "Gruta dupla": ["SpeluncaDuplex"], "Macpela": ["SpeluncaDuplex"],
}
# Genealogias restantes (troca para o v17, pedido do usuário em 2026-11-20): nomes em português dos nós novos e dos nós
# antigos que as relações novas ligaram sem nome português. RASCUNHO: saem com "revisado": false até a revisão do usuário.
# Obal = só o filho de Jectã (10:28; «Ebal» de 36:23 é outro nó, sem entrada). Gentílicos no singular, plural em VARIANTES,
# sem maiúscula obrigatória (em português gentílico se escreve em minúscula: «os moabitas»).
GENEALOGIAS_V17 = {
    # filhos de Ismael (25:13-15)
    "Quedar": ["Cedar"], "Adbeel": ["Adbeel"], "Mibsão": ["Mabsam"], "Misma": ["Masma"], "Dumá": ["Duma"],
    "Massá": ["Massa"], "Hadade": ["Hadar"], "Temá": ["Thema"], "Jetur": ["Jethur"], "Nafis": ["Naphis"],
    "Quedemá": ["Cedma"],
    # filhos de Naor e Milca, Reumá (22:20-24)
    "Buz": ["Buz"], "Quemuel": ["Camuel"], "Quésede": ["Cased"], "Hazo": ["Azau"], "Pildas": ["Pheldas"],
    "Jidlafe": ["Jedlaph"], "Reumá": ["Roma"],
    # filhos de Joctã (10:26-29)
    # «Obal» (2026-11-26, revisão do usuário): exibido «Ebal» (Matos Soares); a busca traz os dois homônimos Ebal
    "Obal": ["Ebal"], "Sabá": ["Saba"], "Ofir": ["Ophir"], "Abimael": ["Abimael"], "Adorão": ["Aduram"],
    "Uzal": ["Uzal"], "Dicla": ["Decla"],
    # netos de Quetura (25:3-4)
    "Assurim": ["Assurim"], "Letusim": ["Latusim"], "Leumim": ["Loomin"], "Efá": ["Epha"], "Éfer": ["Opher"],
    "Abida": ["Abida"], "Elda": ["Eldaa"],
    # Gn 4, 10:13-14, 19:37-38
    "Jabal": ["Jabel"], "Jubal": ["Jubal"], "Mizraim": ["Mesraim"], "Patrusim": ["Phetrusim"], "Casluim": ["Chasluim"],
    "Moabe": ["Moab"], "Amom": ["Ammon"],
    # povos (PATER_GENTIS)
    "Jebuseu": ["Jebusæi"], "Gergeseu": ["Gergesæi"], "Araceu": ["Aracæi"], "Sineu": ["Sinæi"], "Arádio": ["Aradii"],
    "Samareu": ["Samaræi"], "Amateu": ["Amathæi"], "Moabita": ["Moabitae"], "Amonita": ["Ammonitae"],
}
GENTILICOS_V17 = {"Jebuseu", "Gergeseu", "Araceu", "Sineu", "Arádio", "Samareu", "Amateu", "Moabita", "Amonita"}
# Gn 14 (troca para o v19, pedido do usuário em 2026-11-26): nomes em português dos nós novos. RASCUNHO: "revisado":
# false até a revisão do usuário. «Admá» e «Zeboim» já existiam (revisados em 2026-11-14) e só ganham os ids dos nós
# novos (Adama, Seboim); «Melquisedeque», «Quedorlaomer», «Mambre»/«Mamre» e «Gomorra» também. Elamita = gentílico (o
# plural «elamitas» como variante, sem maiúscula obrigatória, como Moabita).
GN14_V19 = {
    "Anrafel": ["Amraphel"], "Arioque": ["Arioch"], "Tidal": ["Thadal"], "Bera": ["Bara"], "Birsa": ["Bersa"],
    "Sinabe": ["Sennaab"], "Semeber": ["Semeber"], "Salém": ["Salem"], "Sinear": ["Sennaar"], "Ponto": ["Pontus"],
    "Elamita": ["Elamitae"], "Escol": ["Escol"], "Aner": ["Aner"],
}
GENTILICOS_GN14 = {"Elamita"}
# os povos de PATER_GENTIS com entrada antiga (já revisada) ganham o mesmo tratamento: plural e minúscula (v17)
GENTILICOS_POVOS = GENTILICOS_V17 | GENTILICOS_GN14 | {"Heteu", "Amorreu", "Heveu", "Sírio"}

# (a) revisão 2026-11-14: Pharaonem/Pharaoni, Sodomam/Sodomorum e Geraræ deixaram de ser entradas próprias — o léxico
# passou a agrupá-las (tools/lexico.py: Pharao, Sodoma, Gerara), então "faraó", "sodoma" e "gerar" já as buscam.
# Revisão do usuário em 2026-11-14: TODAS as entradas novas (NOVOS) ficam "revisado": true.
NOVOS_REVISADOS_EM = "2026-11-14"
NOTAS = {   # "Luz": a cidade tem entrada própria ("Luza"; revisão 2026-11-14) — nota/pendência resolvidas
    "Israel": "inclui o povo (Israel@Gen32:32; ainda sem nó no grafo v7) além da pessoa; a consulta escolhe pelo contexto",
    "Egípcio": "gentílico (povo), não o lugar Ægyptus", "Heteu": "gentílico", "Amorreu": "gentílico",
    "Cananeu": "gentílico; o lugar é TerraChanaan", "Heveu": "gentílico", "Filisteus": "gentílico",
    "Sírio": "gentílico; a região é Síria", "Heliópolis": "lugar (o léxico dá tipo persona)",
    "Moabe": "a pessoa (19:37); o povo é Moabita", "Amom": "a pessoa (19:38); o povo é Amonita",
    "Mizraim": "a pessoa (10:6, 10:13); a terra é Egito",
}
NOTAS.update({pt: "gentílico" for pt in GENTILICOS_V17 | GENTILICOS_GN14})


# Grafias comuns (decisão D6 do usuário, 2026-11-19, sobre PROPOSTA_USO_REAL.md): rascunho aprovado, lista EXPLÍCITA por
# entrada (só camada de consulta; nunca no grafo). «Isaque» é apelido normal (forma protestante), não variante de erro.
# Variante que já coincide com a chave normalizada de uma entrada (Jacô, Léa, Dina, Abraao…) não muda nada; fica na lista
# como aprovada.
VARIANTES = {
    "Isaac": ["Issac", "Isac"], "Ismael": ["Ismail", "Ishmael"], "Sara": ["Sarah"], "Lia": ["Lea", "Léa", "Leah"],
    "Rebeca": ["Rebeka", "Rebekah"], "José": ["Josef", "Joseh"], "Jacó": ["Jacobe", "Jacô"],
    "Melquisedeque": ["Melquisedec", "Melquisedeq"], "Labão": ["Labam"], "Rúben": ["Reuben"], "Simeão": ["Simeon"],
    "Issacar": ["Issachar"], "Zebulom": ["Zabulon", "Zebulon"], "Naftali": ["Neftali"], "Aser": ["Asher"],
    "Diná": ["Dina"], "Tamar": ["Thamar"], "Manassés": ["Manasses"], "Abraão": ["Abraao", "Abrahão"],
}
VARIANTES.update({pt: [pt + "s"] for pt in GENTILICOS_POVOS})   # plural dos povos de PATER_GENTIS (v17)
# (2026-11-27) formas exibidas antes que saem: continuam como variantes de busca (Cineus = 10:17 até haver nó dos
# Cinæi de 15:19; ver PENDENCIAS.md)
VARIANTES.update({   # (2026-12-03) forma exibida antes / glosa anterior / expressão latina
    "Arbea": ["Arbee"], "O Senhor providencia": ["Dominus videt"],
    "Poço do que vive e do que me vê": ["Puteus viventis et videntis me"],
    "Poço do que vive e do que vê": ["Viventis et videntis"],
    "Animais que têm vida": ["Seres vivos"], "Animais viventes": ["Seres vivos da terra"],
    "Animais terrestres": ["Animais da terra"], "Elemento árido": ["Terra seca"],
    "Animais selváticos": ["Animais selvagens da terra"], "Grandes peixes": ["Grandes animais marinhos"],
    "Conjunto das águas": ["Ajuntamentos das águas"],
    "Árvore da ciência do bem e do mal": ["Árvore do conhecimento do bem e do mal", "Lignum scientiæ boni et mali"],
    "Répteis animados e viventes": ["Répteis de alma vivente"], "Dupla caverna": ["Spelunca duplex"],
    "Túnicas de peles": ["Túnicas de pele"], "Árvore da vida": ["Lignum vitæ"],
})
VARIANTES.update({"Sineu": ["Sineus", "Cineu", "Cineus"], "Uzal": ["Usal"], "Aradeu": ["Aradeus"],
                  "Siros": ["Siro"], "Palestinos": ["Palestino"]})

# Nomes principais aceitos em MINÚSCULA (decisão D2 do usuário, 2026-11-19): lista explícita; ficam fora os que são
# palavras do português (PALAVRAS_PT). Os demais nomes continuam exigindo maiúscula.
MINUSCULA_CANDIDATOS = (
    "Adão", "Eva", "Caim", "Abel", "Sete", "Set", "Enoque", "Matusalém", "Lameque", "Noé", "Sem", "Cam", "Jafé",
    "Ninrode", "Tera", "Naor", "Harã", "Abrão", "Abraão", "Sarai", "Sara", "Ló", "Agar", "Hagar", "Ismael",
    "Isaac", "Isaque", "Rebeca", "Betuel", "Labão", "Quetura", "Melquisedeque", "Abimeleque", "Esaú", "Jacó", "Israel",
    "Lia", "Léia", "Raquel", "Bila", "Zilpa", "Rúben", "Simeão", "Levi", "Judá", "Dã", "Naftali", "Gade", "Gad", "Aser",
    "Issacar", "Zebulom", "Diná", "José", "Benjamim", "Efraim", "Manassés", "Tamar", "Asenate", "Potífera", "Putifar",
    "Faraó", "Deus", "Senhor", "Éden", "Babel", "Canaã", "Egito", "Sodoma", "Gomorra", "Berseba", "Betel", "Hebrom",
    "Siquém", "Macpela", "Mambre", "Mamre", "Manre", "Gerar", "Efrata", "Belém", "Mesopotâmia", "Gósen", "Gessen",
    "Seir", "Edom", "Zoar")
# Palavras do português (chave normalizada, sem acento -> sentido). Checagem: conhecimento da língua, conferido com as
# palavras minúsculas dos documentos em português do repositório (fora das citações «…»), que confirmaram sem, lo, da,
# faraó, deus, senhor, gerar e leia. Substantivo comum figurado conta como palavra (exclusão conservadora).
PALAVRAS_PT = {
    "lia": "verbo ler (ele lia)", "leia": "verbo ler (leia)", "sara": "verbo sarar (a ferida sara)",
    "sarai": "verbo sarar (sarai)", "lo": "pronome (fazê-lo); «ló» em pão de ló", "da": "preposição (de + a); «dã»",
    "sem": "preposição", "sete": "numeral", "set": "substantivo (set de tênis, de filmagem)", "tera": "verbo ter (terá)",
    "agar": "substantivo (ágar, gelatina de algas)", "gerar": "verbo gerar", "zoar": "verbo zoar",
    "farao": "substantivo comum (o faraó, título)", "deus": "substantivo comum (um deus)",
    "senhor": "substantivo e tratamento (o senhor)", "eden": "substantivo comum figurado (um éden, paraíso)",
    "babel": "substantivo comum figurado (uma babel, confusão)", "sodoma": "substantivo comum figurado (lugar de devassidão)",
    "matusalem": "substantivo comum figurado (um matusalém, pessoa muito velha)",
}


# Nome EXIBIDO (critério do usuário, 2026-11-26, depois do teste real do v19: «Zoar» -> «Segor»): forma das Bíblias
# católicas traduzidas da Vulgata (Pe. Matos Soares, Ave-Maria); na dúvida, a mais próxima do latim; formas
# hebraicas/protestantes só como variantes de busca. Forma antiga (hebraica/protestante) -> forma exibida; a antiga fica só como VARIANTE
# de busca (a pergunta com «Zoar» continua funcionando). Entradas do mesmo nó que passam a ter a mesma forma se juntam
# (Mambre/Mamre -> Mambré; Corá/Coré -> Coré).
EXIBICAO_DO_USUARIO = {   # formas aprovadas pelo usuário (revisado: true)
    # dadas pelo usuário no pedido de 2026-11-26 (Gn 14)
    "Zoar": "Segor", "Bera": "Bara", "Birsa": "Bersa", "Sinabe": "Senaab", "Admá": "Adama", "Zeboim": "Seboim",
    "Sinear": "Senaar", "Tidal": "Tadal", "Anrafel": "Amrafel", "Arioque": "Arioc", "Quedorlaomer": "Codorlaomor",
    # revisão dos nomes já exibidos (REVISAO_NOMES_EXIBIDOS.md, grupos B, C e D): aprovadas pelo usuário em 2026-11-26
    # patriarcas, mulheres e genealogias
    "Bila": "Bala", "Zilpa": "Zelfa", "Quetura": "Cetura", "Betuel": "Batuel", "Milca": "Melca", "Tera": "Taré",
    "Terá": "Taré", "Ninrode": "Nemrod", "Abimeleque": "Abimelec", "Amaleque": "Amalec", "Er": "Her",
    "Pelegue": "Faleg", "Serugue": "Sarug", "Salá": "Salé", "Joctã": "Jectã", "Jarede": "Jared", "Naamá": "Noema",
    "Reuel": "Rahuel", "Basemate": "Basemat", "Zibeão": "Sebeon", "Ezer": "Eser", "Hamor": "Hemor",
    "Asenate": "Asenet", "Zebulom": "Zabulon", "Naftali": "Neftali", "Nebaiote": "Nabaiot", "Midiã": "Madiã",
    "Quenaz": "Cenez", "Corá": "Coré", "Sidom": "Sidon", "Efrom": "Efron", "Selá": "Sela", "Diná": "Dina", "Reú": "Reu",
    "Melquisedeque": "Melquisedec", "Mambre": "Mambré", "Mamre": "Mambré",
    # lugares
    "Berseba": "Bersabeia",   # 2026-12-03: edição de referência (21:31 «Bersabeia»)
    "Gerar": "Gerara", "Manre": "Vale de Mambré",
    # rascunho das genealogias do v17 (forma da Vulgata)
    "Quedar": "Cedar", "Mibsão": "Mabsam", "Misma": "Masma", "Dumá": "Duma", "Massá": "Massa", "Hadade": "Hadar",
    "Quedemá": "Cedma", "Quemuel": "Camuel", "Quésede": "Cased", "Hazo": "Azau", "Pildas": "Feldas",
    "Jidlafe": "Jedlaf", "Reumá": "Roma", "Adorão": "Aduram", "Dicla": "Decla", "Letusim": "Latusim",
    "Leumim": "Loomim", "Efá": "Efa", "Éfer": "Ofer", "Elda": "Eldaa", "Mizraim": "Mesraim", "Patrusim": "Fetrusim",
    "Moabe": "Moab", "Amom": "Amon", "Jabal": "Jabel", "Sabá": "Saba",
    # revisão dos 25 rascunhos (v17 e Gn 14) conferida pelo usuário com a Bíblia do Pe. Manuel de Matos Soares (2026-11-26)
    # (2026-11-27, edição de referência com ortografia atualizada) Sinæi = «Sineu» e Uzal = «Uzal» (não mais «Cineus» e
    # «Usal», que ficam como variantes de busca); Aradii = «Aradeu»
    "Arádio": "Aradeu", "Obal": "Ebal", "Temá": "Tema",
    # nomes exibidos ainda em forma latina (REVISAO_NOMES_FORMA_LATINA.md), aprovados pelo usuário em 2026-11-27:
    # entradas existentes que mudam de forma (a antiga fica como variante de busca)
    "Enoque": "Henoc", "Lameque": "Lamec", "Naor": "Nacor", "Zefô": "Sefo",
    "Elamita": "Elamitas", "Moabita": "Moabitas", "Amonita": "Amonitas", "Sírio": "Siros",
    # segunda leva (2026-11-27): a edição de referência vale em TUDO, inclusive nomes conhecidos (revoga a ressalva
    # «Jacó, Rúben… não mudam»); entradas cuja chave coincide com a forma nova mudam de forma
    "Rúben": "Ruben", "Salém": "Salem", "Filisteus": "Palestinos",
    # (2026-12-10, pedido do usuário: uma só grafia de Hebron, pela edição de referência — Matos Soares 2026, 23:2,
    # 23:19, 35:27, 37:14 «Hebron»); nome sem nó (formas_lexico), «Hebrom» fica como variante de busca
    "Hebrom": "Hebron",
}
# Nomes exibidos ainda em forma latina (REVISAO_NOMES_FORMA_LATINA.md, grupos A e B), aprovados pelo usuário em
# 2026-11-27 pela Bíblia do Pe. Matos Soares na edição com ortografia atualizada. Entradas NOVAS (forma -> bases
# latinas), já revisadas; as formas latinas continuam reconhecidas pelo léxico.
FORMA_LATINA_2026_11_27 = {
    "Maviael": ["Maviael"], "Mosoc": ["Mosoch"], "Tiras": ["Thiras"], "Tubal": ["Thubal"], "Rifat": ["Riphath"],
    "Togorma": ["Thogorma"], "Cetim": ["Cetthim"], "Tarsis": ["Tharsis"], "Fut": ["Phuth"], "Sabataca": ["Sabatacha"],
    "Sabata": ["Sabatha"], "Neftuim": ["Nephthuim"], "Elam": ["Ælam"], "Geter": ["Gether"], "Us": ["Us"],
    "Asarmot": ["Asarmoth"], "Salef": ["Saleph"], "Jesca": ["Jescha"], "Hus": ["Hus"], "Gaham": ["Gaham"],
    "Maaca": ["Maacha"], "Tahas": ["Thahas"], "Judit": ["Judith"], "Maelet": ["Maheleth"], "Socot": ["Socoth"],
    "Gatam": ["Gatham"], "Teman": ["Theman"], "Naat": ["Nahath"], "Manahat": ["Manahat"], "Charão": ["Charan"],
    "Jetrão": ["Jethram"], "Acobor": ["Achobor"], "Carmi": ["Charmi"], "Falu": ["Phallu"], "Aod": ["Ahod"],
    "Jaquin": ["Jachin"], "Soar": ["Sohar"], "Caat": ["Caath"], "Fua": ["Phua"], "Tola": ["Thola"],
    "Jahelel": ["Jahelel"], "Sefion": ["Sephion"], "Melquiel": ["Melchiel"], "Becor": ["Bechor"], "Equi": ["Echi"],
    "Mofim": ["Mophim"], "Ofim": ["Ophim"], "Maquir": ["Machir"],
}
# Nome EXIBIDO por id (os 75 da mesma revisão): vale também para homônimos (Henoc, Lamec, Nacor, Sefo, Tamna, Hus — a
# marca «(de Gn C:V)» continua) e para os povos (gentílicos), que antes só saíam em português nas frases de povos.
# O gerador confere que cada forma é a de uma entrada que aponta para o id (campo exibir_em da entrada).
EXIBICAO_FORMA_LATINA = {
    "Henoch@Gen4:17": "Henoc", "Lamech@Gen4:18": "Lamec", "Maviael": "Maviael", "Henoch@Gen5:18": "Henoc",
    "Lamech@Gen5:25": "Lamec", "Mosoch": "Mosoc", "Thiras": "Tiras", "Thubal": "Tubal", "Riphath": "Rifat",
    "Thogorma": "Togorma", "Cetthim": "Cetim", "Tharsis": "Tarsis", "Phuth": "Fut", "Sabatacha": "Sabataca",
    "Sabatha": "Sabata", "Nephthuim": "Neftuim", "Hethæi": "Heteu", "Amorrhæi": "Amorreu", "Gergesæi": "Gergeseu",
    "Jebusæi": "Jebuseu", "Aracæi": "Araceu", "Hevæi": "Heveu", "Sinæi": "Sineu", "Amathæi": "Amateu",
    "Aradii": "Aradeu", "Samaræi": "Samareu", "Ælam": "Elam", "Gether": "Geter", "Us": "Us", "Asarmoth": "Asarmot",
    "Saleph": "Salef", "Nachor@Gen11:22": "Nacor", "Nachor@Gen11:26": "Nacor", "Jescha": "Jesca",
    "Elamitae": "Elamitas", "Moabitae": "Moabitas", "Ammonitae": "Amonitas", "Hus@Gen22:21": "Hus", "Syri": "Siros",
    "Gaham": "Gaham", "Maacha": "Maaca", "Thahas": "Tahas", "Henoch@Gen25:4": "Henoc", "Judith": "Judit",
    "Maheleth": "Maelet", "Socoth": "Socot", "Gatham": "Gatam", "Sepho@Gen36:11": "Sefo", "Theman": "Teman",
    "Thamna@Gen36:12": "Tamna", "Nahath": "Naat", "Thamna@Gen36:22": "Tamna", "Manahat": "Manahat", "Sepho": "Sefo",
    "Charan": "Charão", "Jethram": "Jetrão", "Hus@Gen36:28": "Hus", "Achobor": "Acobor", "Charmi": "Carmi",
    "Henoch@Gen46:9": "Henoc", "Phallu": "Falu", "Ahod": "Aod", "Jachin": "Jaquin", "Sohar": "Soar", "Caath": "Caat",
    "Phua": "Fua", "Thola": "Tola", "Jahelel": "Jahelel", "Sephion": "Sefion", "Melchiel": "Melquiel",
    "Bechor": "Becor", "Echi": "Equi", "Mophim": "Mofim", "Ophim": "Ofim", "Machir": "Maquir",
}
# Segunda leva (usuário, 2026-11-27): ids cuja exibição real ainda difere da edição de referência (Matos Soares, ortografia
# atualizada). Entradas NOVAS (forma -> bases); as entradas antigas (Jacó, Ló, Cam, Jafé, Dã, Harã, Madiã, Onã…) ficam
# como estão e continuam na busca. «Sela» e «Salem» juntam-se às entradas existentes de mesma chave (Sela de 38:5; a
# cidade de 14:18): nomes iguais de nós diferentes, distinguidos pela marca de MARCA_DE_EXIBICAO.
# Putiphare = «Putifar» (decisão do usuário, 2026-11-27, opção b): os dois são «Putifar», cada um com o epíteto do texto
# (EPITETO_DE_EXIBICAO); «Potífera» leva ao sacerdote e «Potifar» ao eunuco.
SEGUNDA_LEVA_2026_11_27 = {
    "Tubalcain": ["Tubalcain"], "Arão": ["Aram"], "Més": ["Mes"], "Jaré": ["Jare"], "Adurão": ["Aduram"],
    "Sennaab": ["Sennaab"], "Sué": ["Sue"], "Nabajot": ["Nabaioth"], "Jelon": ["Ihelon"], "Cenes": ["Cenez"],
    "Sama": ["Samma"], "Aia": ["Aja"], "Balaão": ["Balaan"], "Husão": ["Husam"], "Jamme": ["Jamne"], "Rôs": ["Ros"],
    "Cainan": ["Cainan"], "Cham": ["Cham"], "Jafet": ["Japheth"], "Chus": ["Chus"], "Jectan": ["Jectan"],
    "Lot": ["Lot"], "Haran": ["Haran"], "Madian": ["Madian"], "Jacob": ["Jacob"], "Dan": ["Dan"], "Disan": ["Disan"],
    "Lotan": ["Lotan"], "Onan": ["Onan"], "Sela": ["Sella"], "Salem": ["Sallem"],
    "Potifar": ["Putiphar"],
}
EXIBICAO_SEGUNDA_LEVA = {
    "Sella": "Sela", "Sela": "Sela", "Tubalcain": "Tubalcain", "Aram": "Arão", "Mes": "Més", "Jare": "Jaré",
    "Aduram": "Adurão", "Sennaab": "Sennaab", "Sue": "Sué", "Nabaioth": "Nabajot", "Ihelon": "Jelon", "Cenez": "Cenes",
    "Samma": "Sama", "Aja": "Aia", "Balaan": "Balaão", "Aram@Gen36:28": "Arão", "Husam": "Husão", "Jamne": "Jamme",
    "Ros": "Rôs", "Sallem": "Salem", "Salem": "Salem", "Cainan": "Cainan", "Cham": "Cham", "Japheth": "Jafet",
    "Chus": "Chus", "Jectan": "Jectan", "Lot": "Lot", "Haran": "Haran", "Madian": "Madian", "Palaestini": "Palestinos",
    "Jacob": "Jacob", "Ruben": "Ruben", "Dan": "Dan", "Disan": "Disan", "Lotan": "Lotan", "Onan": "Onan",
}
EXIBICAO_SEGUNDA_LEVA.update({"Putiphar": "Putifar", "Putiphare": "Putifar"})
# (2026-12-03, usuário, «a edição em tudo»: os itens restantes de REVISAO_NOMES_EDICAO_2026.md) lugares exibidos pela
# edição de referência (Matos Soares, ortografia atualizada) e apelidos de BUSCA para as glosas novas
# (tools/gerar_glosas_pt.GLOSAS: a glosa continua decidindo a exibição desses nós). A forma exibida antes, a glosa
# anterior e, nos lugares e na árvore, a expressão latina ficam como variantes de busca. Nahath («Naat») e Sidon ficam
# como estão (exceções decididas pelo usuário). "@id" = só aquele nó (AnimaVivens × AnimaVivens@Gen1:24).
EDICAO_2026_12_03 = {
    "Arbea": ["Arbee"], "O Senhor providencia": ["DominusVidet"],
    "Poço do que vive e do que me vê": ["PuteusViventisEtVidentisMe"],
    "Poço do que vive e do que vê": ["ViventisEtVidentis"],
    # glosas (só busca; nome comum, sem maiúscula obrigatória)
    "Animais que têm vida": ["@AnimaVivens"], "Animais viventes": ["@AnimaVivens@Gen1:24"],
    "Animais terrestres": ["AnimantiaTerrae"], "Elemento árido": ["Arida"], "Animais selváticos": ["BestiaeTerrae"],
    "Grandes peixes": ["CeteGrandia"], "Conjunto das águas": ["CongregationesAquarum"],
    "Árvore da ciência do bem e do mal": ["LignumScientiaeBoniEtMali"],
    "Répteis animados e viventes": ["ReptileAnimaeViventis"], "Dupla caverna": ["SpeluncaDuplex"],
    "Túnicas de peles": ["TunicaePelliceae"],
}
# (2026-12-03, perfil de coisa) apelidos de BUSCA para as glosas de mais de uma palavra que não tinham entrada (as de
# uma palavra — dia, erva, aves… — ficam de fora: são palavras comuns do português)
EDICAO_2026_12_03.update({"Árvore da vida": ["LignumVitae"], "Animais domésticos": ["Jumenta"],
                          "Répteis da terra": ["ReptileTerrae"], "Aves do céu": ["VolatiliaCaeli"]})
COMUNS_EDICAO_2026_12_03 = set(EDICAO_2026_12_03) - {"Arbea"}
EXIBICAO_EDICAO_2026_12_03 = {
    "Arbee": "Arbea", "DominusVidet": "O Senhor providencia",
    "PuteusViventisEtVidentisMe": "Poço do que vive e do que me vê", "ViventisEtVidentis": "Poço do que vive e do que vê",
}
EXIBICAO_POR_ID = {**EXIBICAO_FORMA_LATINA, **EXIBICAO_SEGUNDA_LEVA, **EXIBICAO_EDICAO_2026_12_03}
# Epíteto do próprio texto, sempre junto do nome exibido, para pessoas diferentes com o mesmo nome português (2026-11-27):
# id -> (epíteto, versículo, trecho latino conferido no versículo)
EPITETO_DE_EXIBICAO = {"Putiphar": ("eunuco do faraó", "Genesis 39:1", "Putiphar eunuchus Pharaonis"),
                       "Putiphare": ("sacerdote de Heliópolis", "Genesis 41:45", "Putiphare sacerdotis Heliopoleos")}
# Nós DIFERENTES (bases latinas diferentes) com o mesmo nome exibido: marca do versículo da primeira aparição no texto,
# como nos homônimos («Sela (de Gn 4:19)»; tirada quando só um deles está no trecho). Conferido no versículo.
MARCA_DE_EXIBICAO = {"Sella": "Genesis 4:19", "Sela": "Genesis 38:5", "Salem": "Genesis 14:18", "Sallem": "Genesis 46:24"}
# os 25 rascunhos do v17 e de Gn 14 aprovados pelo usuário em 2026-11-26 (22 como propostos; 3 com a forma acima)
RASCUNHOS_APROVADOS = {"Jubal", "Casluim", "Gergeseu", "Jebuseu", "Araceu", "Sineu", "Amateu", "Arádio", "Samareu", "Uzal",
                       "Abimael", "Obal", "Ofir", "Elamita", "Aner", "Escol", "Moabita", "Amonita", "Buz", "Assurim",
                       "Abida", "Adbeel", "Jetur", "Nafis", "Temá"}
CONFIRMADAS_PELO_USUARIO = {"Semeber", "Salém", "Ponto"}   # já na forma católica (pedido de 2026-11-26)
EXIBICAO_REVISAO = {}   # propostas futuras pelo mesmo critério (revisado: false até a aprovação)
EXIBICAO = {**EXIBICAO_REVISAO, **EXIBICAO_DO_USUARIO}
# formas novas que são palavras do português: não entram em minúscula mesmo que a antiga entrasse (D2)
PALAVRAS_PT_EXIBICAO = {"bala": "substantivo (bala)"}


def aceita_minuscula(pt):
    return pt in MINUSCULA_CANDIDATOS and normalizar(pt) not in PALAVRAS_PT


def excluidos_minuscula():
    """[(nome, sentido)] dos candidatos de D2 que ficam fora por serem palavras do português."""
    return [(pt, PALAVRAS_PT[normalizar(pt)]) for pt in MINUSCULA_CANDIDATOS if normalizar(pt) in PALAVRAS_PT]


def normalizar(texto):
    """minúsculas, sem acentos, espaços simples (chave de comparação da pergunta)."""
    s = unicodedata.normalize("NFKD", texto)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().split())


@lru_cache(maxsize=1)
def _palavras_do_texto():
    """Palavras com maiúscula do AT na edição (para aceitar em formas_lexico uma flexão literal fora do léxico,
    ex.: Hevæos, Gomorrhæorum — a busca procura a própria forma)."""
    dados = json.loads((ROOT / "ingestao" / "versiculos_biblia.json").read_text(encoding="utf-8"))
    return {w for v in dados["versiculos"] for w in re.findall(r"\b[A-ZÆŒ]\w+", v["texto"])}


# Gn 14 (2026-11-26): o léxico passou a dar Gomorrhæ -> Gomorrha e Adamæ -> Adama (lexico.GRUPOS_HISTORICOS); as
# bases acima seguem o id novo (a entrada «Admá» e a forma de «Gomorra» continuam iguais no arquivo).


def gerar():
    from consulta.grafo import GrafoMemoria
    from tools.lexico import no as lexico_no
    ids = GrafoMemoria().ids()
    por_base = {}
    for i in ids:
        por_base.setdefault(i.split("@")[0], []).append(i)
    from tools.pessoas import HOMONIMOS
    apelidos, fora = {}, []
    duplicadas = {normalizar(k) for k in RASCUNHO} & {normalizar(k) for k in NOVOS}
    assert not duplicadas, f"entrada nova repete original: {duplicadas}"
    duplicadas = {normalizar(k) for k in GENEALOGIAS_V17} & {normalizar(k) for k in (*RASCUNHO, *NOVOS)}
    assert not duplicadas, f"entrada do v17 repete entrada existente: {duplicadas}"
    duplicadas = {normalizar(k) for k in GN14_V19} & {normalizar(k) for k in (*RASCUNHO, *NOVOS, *GENEALOGIAS_V17)}
    assert not duplicadas, f"entrada de Gn 14 repete entrada existente: {duplicadas}"
    antigas = {normalizar(EXIBICAO.get(k, k)) for k in (*RASCUNHO, *NOVOS, *GENEALOGIAS_V17, *GN14_V19)}
    duplicadas = {normalizar(k) for k in FORMA_LATINA_2026_11_27} & antigas
    assert not duplicadas, f"entrada da revisão de forma latina repete entrada existente: {duplicadas}"
    antigas |= {normalizar(k) for k in FORMA_LATINA_2026_11_27}
    duplicadas = {normalizar(k) for k in SEGUNDA_LEVA_2026_11_27} & antigas
    assert duplicadas == {"sela", "salem"}, f"segunda leva: junções não previstas: {duplicadas}"
    antigas |= {normalizar(k) for k in SEGUNDA_LEVA_2026_11_27}
    duplicadas = {normalizar(k) for k in EDICAO_2026_12_03} & antigas
    assert not duplicadas, f"edição 2026-12-03: entrada repete existente: {duplicadas}"
    todas = ([(pt, b, False) for pt, b in RASCUNHO.items()] + [(pt, b, True) for pt, b in NOVOS.items()]
             + [(pt, b, True) for pt, b in GENEALOGIAS_V17.items()] + [(pt, b, True) for pt, b in GN14_V19.items()]
             + [(pt, b, True) for pt, b in FORMA_LATINA_2026_11_27.items()]
             + [(pt, b, True) for pt, b in SEGUNDA_LEVA_2026_11_27.items()]
             + [(pt, b, True) for pt, b in EDICAO_2026_12_03.items()])
    faltam = set(EXIBICAO) - {pt for pt, _, _ in todas}
    assert not faltam, f"EXIBICAO com forma antiga inexistente: {faltam}"
    # forma exibida católica (2026-11-26): renomeia e junta as entradas que passam a ter a mesma chave
    juntas, origens_de = {}, {}
    for pt, bases, nova in todas:
        novo = EXIBICAO.get(pt, pt)
        k = normalizar(novo)
        if k in juntas and (novo != pt or k in origens_de and any(o != juntas[k][0] for o in origens_de[k])):
            _, b0, n0 = juntas[k]
            juntas[k] = (novo, b0 + [b for b in bases if b not in b0], n0 or nova)
            origens_de[k].append(pt)
        else:
            juntas[k] = (novo, list(bases), nova)
            origens_de[k] = [pt]
    for pt, bases, nova in sorted(juntas.values(), key=lambda x: normalizar(x[0])):
        origens = origens_de[normalizar(pt)]
        trocada = any(o in EXIBICAO for o in origens)
        # originais: 2026-11-10; novas: revisão do usuário em NOVOS_REVISADOS_EM; GENEALOGIAS_V17: rascunho a revisar
        revisado = all((o not in GENEALOGIAS_V17 and o not in GN14_V19) or o in RASCUNHOS_APROVADOS
                       for o in origens)   # rascunhos v17 e Gn 14 (aprovados em 2026-11-26)
        if trocada:   # forma católica: do usuário = revisada; da revisão de 2026-11-26 = proposta a conferir
            revisado = all(o in EXIBICAO_DO_USUARIO for o in origens if o in EXIBICAO)
        if pt in CONFIRMADAS_PELO_USUARIO:
            revisado = True
        literais = [b[1:] for b in bases if b.startswith("@")]   # id registrado (homônimo) ainda sem nó no grafo
        bases = [b for b in bases if not b.startswith("@")]
        candidatos = {i for b in bases for i in por_base.get(b, [])} | set(literais)
        if nova:   # novas: homônimos registrados entram todos
            candidatos |= {r["id"] for b in bases for r in HOMONIMOS.get(b, [])}
        # (b) revisão 2026-11-14: ids SÓ com nós do checkpoint de referência; homônimo fora do grafo -> o nome-base vai
        # para formas_lexico (recuperação de trechos)
        alvo = sorted(i for i in candidatos if i in ids)
        bases_fora = {i.split("@")[0] for i in candidatos if i not in ids}
        # base que é nome do léxico (ou flexão literal do texto) sem nó no grafo, ou com homônimo fora do grafo
        lexico = sorted(b for b in set(bases) | bases_fora
                        if (b not in por_base or b in bases_fora)
                        and (lexico_no(b) == b or (lexico_no(b) is None and b in _palavras_do_texto())))
        if not alvo and not lexico:
            fora.append(pt)
            continue
        comum = any(o in COMUNS or o in GENTILICOS_POVOS or o in COMUNS_EDICAO_2026_12_03 for o in origens)
        entrada = {"forma": pt, "ids": alvo, "formas_lexico": lexico,
                   "exige_maiuscula": not comum, "revisado": revisado}
        if not comum and any(aceita_minuscula(o) for o in origens + [pt]) \
                and normalizar(pt) not in PALAVRAS_PT and normalizar(pt) not in PALAVRAS_PT_EXIBICAO:   # D2
            entrada["aceita_minuscula"] = True
        variantes = list(VARIANTES.get(pt, []))
        if trocada:   # a forma antiga e as variantes dela ficam como variantes de busca
            variantes = [v for o in [pt] + origens for v in VARIANTES.get(o, [])] + [o for o in origens if o != pt]
            variantes = list(dict.fromkeys(v for v in variantes if normalizar(v) != normalizar(pt)))
        if variantes:   # D6 (2026-11-19); + a forma antiga da troca católica (2026-11-26)
            entrada["variantes"] = variantes
        if trocada:
            entrada["exibir"] = True   # a forma católica ganha a exibição das outras entradas do mesmo nó
        if any(i not in ids for i in alvo):
            entrada["ids_fora_do_grafo"] = sorted(i for i in alvo if i not in ids)
        nota = next((NOTAS[o] for o in [pt] + origens if o in NOTAS), None)
        if nota:
            entrada["nota"] = nota
        apelidos[normalizar(pt)] = entrada
    # nome exibido por id (2026-11-27): a forma tem de ser a de uma entrada que aponta para o id
    for i, f in EXIBICAO_POR_ID.items():
        assert i in ids, f"EXIBICAO_POR_ID: id sem nó no grafo: {i}"
        e = apelidos.get(normalizar(f))
        assert e and e["forma"] == f and i in e["ids"], f"EXIBICAO_POR_ID: {i} = {f} sem entrada que aponte para o id"
        e.setdefault("exibir_em", []).append(i)
    versos = {f"{v['livro']} {v['capitulo']}:{v['versiculo']}": v["texto"] for v in json.loads(
        (ROOT / "ingestao" / "versiculos_biblia.json").read_text(encoding="utf-8"))["versiculos"]
        if v["livro"] == "Genesis"}
    for i, ref in MARCA_DE_EXIBICAO.items():
        assert i in EXIBICAO_POR_ID and re.search(rf"\b{i}\b", versos[ref]), f"MARCA_DE_EXIBICAO: {i} não está em {ref}"
        e = apelidos[normalizar(EXIBICAO_POR_ID[i])]
        e.setdefault("marcas", {})[i] = ref.replace("Genesis ", "Gn ")
    for i, (ep, ref, trecho) in EPITETO_DE_EXIBICAO.items():
        assert i in EXIBICAO_POR_ID and trecho in versos[ref], f"EPITETO_DE_EXIBICAO: {trecho!r} não está em {ref}"
        apelidos[normalizar(EXIBICAO_POR_ID[i])].setdefault("epitetos", {})[i] = ep
    for e in apelidos.values():
        if "exibir_em" in e:
            e["exibir_em"] = sorted(e["exibir_em"])
    assert {EXIBICAO.get(k, k) for k in VARIANTES} <= {e["forma"] for e in apelidos.values()}, \
        "variante de entrada inexistente"
    assert {EXIBICAO.get(k, k) for k in MINUSCULA_CANDIDATOS} <= {e["forma"] for e in apelidos.values()}, \
        "candidato de minúscula sem entrada"
    novas = sorted(e["forma"] for e in apelidos.values() if not e["revisado"])
    return {"status": f"{sum(e['revisado'] for e in apelidos.values())} entradas revisadas pelo usuário (2026-11-10, "
                      f"{NOVOS_REVISADOS_EM}, 2026-11-17, 2026-11-26 e 2026-11-27 — nomes exibidos católicos); {len(novas)} a revisar (revisado: "
                      f"false; genealogias do v17 e Gn 14 do v19)",
            "regra": "Só camada de consulta (reconhecer nomes em português na pergunta); NUNCA no grafo. "
                     "Chave = forma normalizada (minúsculas, sem acento). ids = nós do grafo; formas_lexico = nomes "
                     "do texto sem nó no grafo (só recuperação de trechos). variantes = grafias comuns aprovadas (D6, "
                     "2026-11-19); aceita_minuscula = nome principal reconhecido também em minúscula (D2, 2026-11-19; "
                     "fora os que são palavras do português); exibir_em = ids cujo nome exibido é esta forma, também "
                     "homônimos e povos (2026-11-27); marcas = versículo que distingue nós diferentes com o mesmo nome exibido; epitetos = epíteto do texto sempre junto do "
                     "nome exibido (Putifar).",
            "minuscula_excluidos": {pt: sentido for pt, sentido in excluidos_minuscula()},
            "gerado_por": "tools/gerar_apelidos_pt.py", "total": len(apelidos),
            "sem_no_no_grafo": sorted(fora), "novas_a_revisar": novas, "apelidos": apelidos}


if __name__ == "__main__":
    dados = gerar()
    SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{SAIDA.relative_to(ROOT)}: {dados['total']} apelidos; sem nó no grafo: {dados['sem_no_no_grafo']}")
