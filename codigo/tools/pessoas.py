"""Homônimos: nós distintos por primeira aparição (decisão do usuário, 2026-11-09).

Id = "<Nome>@Gen<cap>:<vers>" da primeira aparição; nome de exibição separado.
Homônimos repetidos no MESMO versículo (decisão do usuário, 2026-11-10):
"<Nome>@Gen<cap>:<vers>#<ordem>" (ordem de aparição no versículo), só nesse caso.
Cada menção é resolvida pela cadeia genealógica da passagem em que ocorre (lista
explícita de passagens por pessoa); fora delas -> None (pendência, sem tripla).
"""

import re

try:
    from tools.vulgata_ref import parse_ref
except ImportError:
    from vulgata_ref import parse_ref


HOMONIMOS = {
    # tipo (2026-11-10): persona / locus / gens da entidade com esse id.
    "Henoch": [
        {"id": "Henoch@Gen4:17", "primeira": "Genesis 4:17", "passagens": ["Genesis 4:17-24"], "tipo": "persona",
         "cadeia": "linhagem de Caim: Cain -> Henoch -> Irad"},
        {"id": "Henoch@Gen5:18", "primeira": "Genesis 5:18", "passagens": ["Genesis 5:18-24"], "tipo": "persona",
         "cadeia": "linhagem de Set: Jared -> Henoch -> Mathusala"},
        {"id": "Henoch@Gen25:4", "primeira": "Genesis 25:4", "passagens": ["Genesis 25:4"], "tipo": "persona",
         "cadeia": "Abraham + Cetura -> Madian -> Henoch"},
        {"id": "Henoch@Gen46:9", "primeira": "Genesis 46:9", "passagens": ["Genesis 46:9"], "tipo": "persona",
         "cadeia": "Jacob -> Ruben -> Henoch ('Filii Ruben: Henoch…')"},
    ],
    "Lamech": [
        {"id": "Lamech@Gen4:18", "primeira": "Genesis 4:18", "passagens": ["Genesis 4:18-24"], "tipo": "persona",
         "cadeia": "linhagem de Caim: Mathusael -> Lamech (Ada, Sella)"},
        {"id": "Lamech@Gen5:25", "primeira": "Genesis 5:25", "passagens": ["Genesis 5:25-31"], "tipo": "persona",
         "cadeia": "linhagem de Set: Mathusala -> Lamech -> Noe"},
    ],
    "Hevila": [
        {"id": "Hevila@Gen10:7", "primeira": "Genesis 10:7", "passagens": ["Genesis 10:7"], "tipo": "persona",
         "cadeia": "Cham -> Chus -> Hevila (Filii Chus)"},
        {"id": "Hevila@Gen10:29", "primeira": "Genesis 10:29", "passagens": ["Genesis 10:26-29"], "tipo": "persona",
         "cadeia": "Heber -> Jectan -> Hevila (lista de Jectan)"},
        {"id": "Hevila@Gen25:18", "primeira": "Genesis 25:18", "passagens": ["Genesis 25:18"], "tipo": "locus",
         "cadeia": "lugar: 'Habitavit autem ab Hevila usque Sur'"},
    ],
    "Saba": [
        {"id": "Saba@Gen10:7#1", "primeira": "Genesis 10:7", "ordem": 1, "passagens": ["Genesis 10:7"], "tipo": "persona",
         "cadeia": "Cham -> Chus -> Saba ('Filii Chus: Saba, …')"},
        {"id": "Saba@Gen10:7#2", "primeira": "Genesis 10:7", "ordem": 2, "passagens": ["Genesis 10:7"], "tipo": "persona",
         "cadeia": "Chus -> Regma -> Saba ('Filii Regma: Saba et Dadan')"},
        {"id": "Saba@Gen10:28", "primeira": "Genesis 10:28", "passagens": ["Genesis 10:26-29"], "tipo": "persona",
         "cadeia": "Heber -> Jectan -> Saba (lista de Jectan)"},
        {"id": "Saba@Gen25:3", "primeira": "Genesis 25:3", "passagens": ["Genesis 25:3"], "tipo": "persona",
         "cadeia": "Abraham + Cetura -> Jecsan -> Saba"},
    ],
    "Nachor": [
        {"id": "Nachor@Gen11:22", "primeira": "Genesis 11:22", "passagens": ["Genesis 11:22-25"], "tipo": "persona",
         "cadeia": "Sarug -> Nachor -> Thare (avô de Abram)"},
        {"id": "Nachor@Gen11:26", "primeira": "Genesis 11:26",
         "passagens": ["Genesis 11:26-29", "Genesis 22:20-24", "Genesis 24:10-24", "Genesis 24:47", "Genesis 29:5",
                       "Genesis 31:53"], "tipo": "persona",
         "cadeia": "Thare -> Nachor (irmão de Abram; esposa Melcha; avô de Laban)"},
    ],
    # Regra completa (decisão do usuário, 2026-11-10): todas as pessoas homônimas com "@".
    "Ada": [
        {"id": "Ada@Gen4:19", "primeira": "Genesis 4:19", "passagens": ["Genesis 4:19-23"], "tipo": "persona",
         "cadeia": "uxor de Lamech@Gen4:18 ('nomen uni Ada')"},
        {"id": "Ada@Gen36:2", "primeira": "Genesis 36:2", "passagens": ["Genesis 36:2-16"], "tipo": "persona",
         "cadeia": "uxor de Esaú ('Ada filiam Elon'), mãe de Eliphaz"},
    ],
    # Thamna (decisão do usuário, 2026-11-10): dois nós, sem fusão; "possível identidade" em PENDENCIAS.md.
    # 36:40 ("dux Thamna") fica fora das passagens (resolver -> None).
    "Thamna": [
        {"id": "Thamna@Gen36:12", "primeira": "Genesis 36:12", "passagens": ["Genesis 36:12"], "tipo": "persona",
         "cadeia": "concubina de Eliphaz filii Esau, mãe de Amalech"},
        {"id": "Thamna@Gen36:22", "primeira": "Genesis 36:22", "passagens": ["Genesis 36:22"], "tipo": "persona",
         "cadeia": "soror Lotan ('Erat autem soror Lotan, Thamna')"},
        {"id": "Thamna@Gen38:12", "primeira": "Genesis 38:12", "passagens": ["Genesis 38:12-14"], "tipo": "locus",
         "cadeia": "lugar: 'in Thamnas' (38:12-13), 'quod ducit Thamnam' (38:14)"},
    ],
    # Faraó: homônimos por TÍTULO (decisão do usuário, 2026-11-11) — o texto chama de "Pharao" o rei do Egito do tempo
    # de Abraão (12:15-20) e o do tempo de José (37:36; 39–50). Tipo persona, nota "título".
    "Pharao": [
        {"id": "Pharao@Gen12:15", "primeira": "Genesis 12:15", "passagens": ["Genesis 12:15-20"], "tipo": "persona",
         "cadeia": "título: faraó do tempo de Abraão (12:15-20)"},
        {"id": "Pharao@Gen37:36", "primeira": "Genesis 37:36", "passagens": ["Genesis 37:36", "Genesis 39:1-99", "Genesis 40:1-99", "Genesis 41:1-99", "Genesis 42:1-99", "Genesis 43:1-99", "Genesis 44:1-99", "Genesis 45:1-99", "Genesis 46:1-99", "Genesis 47:1-99", "Genesis 48:1-99", "Genesis 49:1-99", "Genesis 50:1-99"],
         "tipo": "persona", "cadeia": "título: faraó do tempo de José (37:36; 39–50)"},
    ],
    "Bela": [
        {"id": "Bela@Gen36:32", "primeira": "Genesis 36:32", "passagens": ["Genesis 36:32-33"], "tipo": "persona",
         "cadeia": "rei de Edom: 'Bela filius Beor' (morte em 36:33)"},
        {"id": "Bela@Gen46:21", "primeira": "Genesis 46:21", "passagens": ["Genesis 46:21"], "tipo": "persona",
         "cadeia": "Jacob -> Benjamin -> Bela ('Filii Benjamin: Bela…')"},
    ],
    "Dadan": [
        {"id": "Dadan@Gen10:7", "primeira": "Genesis 10:7", "passagens": ["Genesis 10:7"], "tipo": "persona",
         "cadeia": "Chus -> Regma -> Dadan"},
        {"id": "Dadan@Gen25:3", "primeira": "Genesis 25:3", "passagens": ["Genesis 25:3"], "tipo": "persona",
         "cadeia": "Abraham + Cetura -> Jecsan -> Dadan"},
    ],
    "Heber": [
        {"id": "Heber@Gen10:21", "primeira": "Genesis 10:21", "passagens": ["Genesis 10:21-25", "Genesis 11:14-17"],
         "tipo": "persona", "cadeia": "Sem -> Arphaxad -> Sale -> Heber"},
        {"id": "Heber@Gen46:17", "primeira": "Genesis 46:17", "passagens": ["Genesis 46:17"], "tipo": "persona",
         "cadeia": "Jacob -> Aser -> Beria -> Heber"},
    ],
    "Hesron": [
        {"id": "Hesron@Gen46:9", "primeira": "Genesis 46:9", "passagens": ["Genesis 46:9"], "tipo": "persona",
         "cadeia": "Jacob -> Ruben -> Hesron"},
        {"id": "Hesron@Gen46:12", "primeira": "Genesis 46:12", "passagens": ["Genesis 46:12"], "tipo": "persona",
         "cadeia": "Juda -> Phares -> Hesron"},
    ],
    "Zara": [
        {"id": "Zara@Gen36:13", "primeira": "Genesis 36:13", "passagens": ["Genesis 36:13", "Genesis 36:17"],
         "tipo": "persona", "cadeia": "Esau -> Rahuel -> Zara"},
        {"id": "Zara@Gen38:30", "primeira": "Genesis 38:30", "passagens": ["Genesis 38:30", "Genesis 46:12"],
         "tipo": "persona", "cadeia": "Juda + Thamar -> Zara (gêmeo de Phares)"},
        {"id": "Zara@Gen36:33", "primeira": "Genesis 36:33", "passagens": ["Genesis 36:33"], "tipo": "persona",
         "cadeia": "pai de Jobab@Gen36:33 ('Jobab filius Zaræ de Bosra'); sem base para identificar com os outros"},
    ],
    # Gn 36 e Gn 38 (decisões do usuário, 2026-11-17, sobre REVISAO_GEN_36_38.md): nós EXISTENTES ficam com o id sem
    # "@" (não se renomeia), com TODAS as passagens em que já são usados; cada referente novo ganha o id da 1a aparição.
    "Ana": [
        {"id": "Ana", "primeira": "Genesis 36:2",
         "passagens": ["Genesis 36:2", "Genesis 36:14", "Genesis 36:18", "Genesis 36:24-25"], "tipo": "persona",
         "cadeia": "Sebeon -> Ana -> Oolibama, Dison@Gen36:25 (36:24-25). Nota: em 36:2 «Anæ filiæ Sebeon» está no "
                   "feminino, e 36:24-25 («filii Sebeon: Aja et Ana»; «habuitque filium») no masculino; sem atributo de "
                   "sexo e sem FILIA_DE Sebeon (dúvida 2)"},
        {"id": "Ana@Gen36:20", "primeira": "Genesis 36:20", "passagens": ["Genesis 36:20", "Genesis 36:29"],
         "tipo": "persona", "cadeia": "Seir -> Ana, irmão de Sebeon ('filii Seir … Sebeon, et Ana'; 'dux Ana' 36:29)"},
    ],
    "Seir": [
        {"id": "Seir@Gen14:6", "primeira": "Genesis 14:6",
         "passagens": ["Genesis 14:6", "Genesis 32:3", "Genesis 33:14", "Genesis 33:16", "Genesis 36:8-9",
                       "Genesis 36:30"], "tipo": "locus",
         "cadeia": "monte/terra ('in montibus Seir', 'in terram Seir', 'in monte Seir', 'in terra Seir')"},
        {"id": "Seir@Gen36:20", "primeira": "Genesis 36:20", "passagens": ["Genesis 36:20-21"], "tipo": "persona",
         "cadeia": "pessoa: 'filii Seir Horræi' (pai de Lotan, Sobal, Sebeon, Ana, Dison, Eser, Disan)"},
    ],
    "Elon": [
        {"id": "Elon@Gen26:34", "primeira": "Genesis 26:34", "passagens": ["Genesis 26:34", "Genesis 36:2"],
         "tipo": "persona", "cadeia": "o heteu, pai de Basemath (26:34) e de Ada (36:2 'Ada filiam Elon Hethæi')"},
        {"id": "Elon", "primeira": "Genesis 46:14", "passagens": ["Genesis 46:14"], "tipo": "persona",
         "cadeia": "Jacob -> Zabulon -> Elon (id sem '@' do v12: não renomeado)"},
    ],
    "Sue": [
        {"id": "Sue", "primeira": "Genesis 25:2", "passagens": ["Genesis 25:2"], "tipo": "persona",
         "cadeia": "Abraham + Cetura -> Sue"},
        {"id": "Sue@Gen38:2", "primeira": "Genesis 38:2", "passagens": ["Genesis 38:2", "Genesis 38:12"],
         "tipo": "persona", "cadeia": "o cananeu, pai da mulher de Judá ('filia Sue uxor Judæ', 38:12)"},
    ],
    "Jobab": [
        {"id": "Jobab", "primeira": "Genesis 10:29", "passagens": ["Genesis 10:29"], "tipo": "persona",
         "cadeia": "Heber -> Jectan -> Jobab (lista de Jectan)"},
        {"id": "Jobab@Gen36:33", "primeira": "Genesis 36:33", "passagens": ["Genesis 36:33-34"], "tipo": "persona",
         "cadeia": "rei de Edom, 'filius Zaræ de Bosra'"},
    ],
    "Aram": [
        {"id": "Aram", "primeira": "Genesis 10:22", "passagens": ["Genesis 10:22-23"], "tipo": "persona",
         "cadeia": "Sem -> Aram -> Us, Hul, Gether, Mes"},
        {"id": "Aram@Gen36:28", "primeira": "Genesis 36:28", "passagens": ["Genesis 36:28"], "tipo": "persona",
         "cadeia": "Seir -> Disan -> Aram"},
    ],
    "Hus": [
        {"id": "Hus@Gen22:21", "primeira": "Genesis 22:21", "passagens": ["Genesis 22:21"], "tipo": "persona",
         "cadeia": "Nachor + Melcha -> Hus ('Hus primogenitum')"},
        {"id": "Hus@Gen36:28", "primeira": "Genesis 36:28", "passagens": ["Genesis 36:28"], "tipo": "persona",
         "cadeia": "Seir -> Disan -> Hus"},
    ],
    "Dison": [
        {"id": "Dison", "primeira": "Genesis 36:21", "passagens": ["Genesis 36:21", "Genesis 36:26", "Genesis 36:30"],
         "tipo": "persona", "cadeia": "Seir -> Dison -> Hamdan, Eseban, Jethram, Charan (ordem da lista de Seir)"},
        {"id": "Dison@Gen36:25", "primeira": "Genesis 36:25", "passagens": ["Genesis 36:25"], "tipo": "persona",
         "cadeia": "Sebeon -> Ana -> Dison ('habuitque filium Dison')"},
    ],
    "Sepho": [
        {"id": "Sepho", "primeira": "Genesis 36:23", "passagens": ["Genesis 36:23"], "tipo": "persona",
         "cadeia": "Seir -> Sobal -> Sepho"},
        {"id": "Sepho@Gen36:11", "primeira": "Genesis 36:11", "passagens": ["Genesis 36:11", "Genesis 36:15"],
         "tipo": "persona", "cadeia": "Esau -> Eliphaz -> Sepho"},
    ],
    "Saul": [
        {"id": "Saul", "primeira": "Genesis 46:10", "passagens": ["Genesis 46:10", "Exodus 6:15"], "tipo": "persona",
         "cadeia": "Jacob -> Simeon -> Saul ('Saul filius Chanaanitidis')"},
        {"id": "Saul@Gen36:37", "primeira": "Genesis 36:37", "passagens": ["Genesis 36:37"], "tipo": "persona",
         "cadeia": "rei de Edom, 'de fluvio Rohoboth'"},
    ],
    # Hiram, o odolamita: 38:1 «nomine Hiram» e 38:12 «Hiras opilio gregis Odollamites» (o léxico separa Hiram e
    # Hira, NAO_AGRUPAR; a ligação vale só em 38:12, dúvida 18). 36:43 «dux Hiram» fica fora (duques fora).
    # Genealogias restantes (decisões do usuário, 2026-11-20, sobre REVISAO_GENEALOGIAS.md, dúvida 18): o nó «Ebal»
    # (36:23, filho de Sobal) fica sem «@» com a passagem em que já é usado; o filho de Jectan ganha o id da 1a aparição.
    "Ebal": [
        {"id": "Ebal", "primeira": "Genesis 36:23", "passagens": ["Genesis 36:23"], "tipo": "persona",
         "cadeia": "Seir -> Sobal -> Ebal (id sem '@' do v13: não renomeado)"},
        {"id": "Ebal@Gen10:28", "primeira": "Genesis 10:28", "passagens": ["Genesis 10:26-29"], "tipo": "persona",
         "cadeia": "Heber -> Jectan -> Ebal (lista de Jectan)"},
    ],
    "Hiram": [
        {"id": "Hiram@Gen38:1", "primeira": "Genesis 38:1", "passagens": ["Genesis 38:1"], "tipo": "persona",
         "cadeia": "o odolamita, amigo de Judá"},
    ],
    "Hira": [
        {"id": "Hiram@Gen38:1", "primeira": "Genesis 38:1", "passagens": ["Genesis 38:12"], "tipo": "persona",
         "cadeia": "'Hiras opilio gregis Odollamites' (38:12) = Hiram de 38:1"},
    ],
    "Sichem": [
        {"id": "Sichem@Gen12:6", "primeira": "Genesis 12:6", "passagens": ["Genesis 12:6", "Genesis 35:4",
                                                                           "Genesis 37:12-14"],
         "tipo": "locus", "cadeia": "cidade/lugar ('locum Sichem', 'urbem Sichem', 'in Sichem')"},
        {"id": "Sichem@Gen33:19", "primeira": "Genesis 33:19", "passagens": ["Genesis 33:19", "Genesis 34:2-26"],
         "tipo": "persona", "cadeia": "Hemor -> Sichem ('Hemor patris Sichem')"},
    ],
    # Israel (decisão do usuário, 2026-11-10): como pessoa resolve para o nó de Jacob; como povo, nó
    # Israel@Gen32:32 (exibição "Israel (gens)"); na dúvida, nó "Israel" com tipo indeterminado.
    # 32:28 e 35:10 (o nome dado) ficam com o detector RENAMED.
    "Israel": [
        {"id": "Jacob", "primeira": "Genesis 32:28", "tipo": "persona",
         "passagens": ["Genesis 37:3", "Genesis 37:13", "Genesis 43:6", "Genesis 43:11", "Genesis 45:21",
                       "Genesis 46:1", "Genesis 46:8", "Genesis 47:31", "Genesis 48:10", "Genesis 48:13",
                       "Genesis 49:2"],
         "cadeia": "Jacob renomeado Israel (32:28, 35:10): 'Israël pater eorum', 'filii Israël' = filhos de Jacó"},
        {"id": "Israel@Gen32:32", "primeira": "Genesis 32:32", "tipo": "gens", "exibicao": "Israel (gens)",
         "passagens": ["Genesis 32:32", "Genesis 34:7", "Genesis 36:31", "Genesis 49:7", "Genesis 49:16",
                       "Genesis 49:28"],
         "cadeia": "povo: 'filii Israël … usque in præsentem diem', 'in Israël', 'tribubus Israël'"},
        {"id": "Israel", "primeira": "Genesis 33:20", "tipo": "indeterminado",
         "passagens": ["Genesis 33:20", "Genesis 47:27", "Genesis 48:20", "Genesis 49:24"],
         "cadeia": "dúvida pessoa x povo ('Habitavit ergo Israël in Ægypto', 'Deum Israël', 'lapis Israël')"},
    ],
    "Edom": [
        # Edom como PESSOA resolve para o nó Esau, como Israel -> Jacob (decisão do usuário, 2026-11-17, dúvida 23 de
        # REVISAO_GEN_36_38.md; antes: id próprio Edom@Gen25:30, sem nó no v12). Terra e povo continuam com ids próprios.
        {"id": "Esau", "primeira": "Genesis 25:30",
         "passagens": ["Genesis 25:30", "Genesis 36:1", "Genesis 36:8", "Genesis 36:19"], "tipo": "persona",
         "cadeia": "Esau = Edom ('ipse est Edom', 36:1, 36:8, 36:19; 'ipse est Esau pater Idumæorum', 36:43)"},
        {"id": "Edom@Gen32:3", "primeira": "Genesis 32:3",
         "passagens": ["Genesis 32:3", "Genesis 36:16-17", "Genesis 36:21", "Genesis 36:31"], "tipo": "locus",
         "cadeia": "terra/região ('in regionem Edom', 'in terra Edom')"},
        {"id": "Edom@Gen36:9", "primeira": "Genesis 36:9", "passagens": ["Genesis 36:9", "Genesis 36:43"],
         "tipo": "gens", "cadeia": "povo ('Esau patris Edom', 'duces Edom')"},
    ],
    # Gn 14 (decisões do usuário, 2026-11-26, sobre REVISAO_GN14.md, dúvida 4). Mambre: PESSOA só em 14:13 («Mambre
    # Amorrhæi, fratris Escol») e 14:24 («Aner, Escol et Mambre»); o lugar Mambre (23:17, 23:19, 25:9, 35:27, 49:30,
    # 50:13) não tem nó (resolver -> None) e «convallis Mambre» continua o lugar composto ConvallisMambre, sem fusão.
    "Mambre": [
        {"id": "Mambre@Gen14:13", "primeira": "Genesis 14:13", "passagens": ["Genesis 14:13", "Genesis 14:24"],
         "tipo": "persona", "cadeia": "o amorreu, irmão de Escol e de Aner ('Mambre Amorrhæi, fratris Escol, et "
                                      "fratris Aner')"},
    ],
    # Salem: só 14:18 («Melchisedech rex Salem»). 33:18 («Transivitque in Salem urbem Sichimorum») fica NÃO RESOLVIDO
    # (fora das passagens -> None): nenhum detector funde os dois sem decisão.
    "Salem": [
        {"id": "Salem", "primeira": "Genesis 14:18", "passagens": ["Genesis 14:18"], "tipo": "locus",
         "cadeia": "cidade de Melquisedeque ('rex Salem'); 33:18 'Salem urbem Sichimorum' não resolvido"},
    ],
}

_ID = re.compile(r"^(?P<nome>[^@]+)@(?P<livro>[A-Za-z]+)(?P<cap>\d+):(?P<vers>\d+)(?:#(?P<ordem>\d+))?$")


def eh_id_homonimo(valor):
    return bool(_ID.match(valor or ""))


# Tipo fixo de nós que NÃO são homônimos mas cujo tipo o molde não decide sozinho (decisão do usuário, 2026-11-17):
# Palaestini (gens) — destino de Abimelech REX_DE em 26:1 «regem Palæstinorum».
# Genealogias restantes (2026-11-20, REVISAO_GENEALOGIAS.md, dúvidas 4 e 18): pessoas cujo tipo predominante no léxico
# é lugar (Ophir, Opher; Cedar sem predominante) ou que também nomeiam região (Moab, 36:35, sem nó), e os povos
# destino de PATER_GENTIS (10:15-18 gentílicos de Chanaan; 19:37-38 Moabitae, Ammonitae; 22:21 Syri). Ids dos povos
# no nominativo plural (Hethæi, Jebusæi e Amorrhæi como no léxico; os demais com a forma do texto nas pontas, por
# tools/evidencia_pontas.FORMAS_EXPLICITAS).
POVOS_GENEALOGIAS = ("Hethæi", "Jebusæi", "Amorrhæi", "Gergesæi", "Hevæi", "Aracæi", "Sinæi", "Aradii", "Samaræi",
                     "Amathæi", "Moabitae", "Ammonitae", "Syri")
# Gn 14 (2026-11-26, REVISAO_GN14.md seção 1): destinos de REX_DE com tipo errado ou indeterminado no léxico.
LUGARES_GN14 = ("Sennaar", "Pontus", "Gomorrha", "Adama", "Seboim")
TIPOS_FIXOS = {"Palaestini": "gens", "Ophir": "persona", "Opher": "persona", "Cedar": "persona", "Moab": "persona",
               **{povo: "gens" for povo in POVOS_GENEALOGIAS},
               **{lugar: "locus" for lugar in LUGARES_GN14}, "Elamitae": "gens"}


def tipo_registrado(id_no):
    """Tipo registrado para um id de homônimo (persona/locus/gens) ou None."""
    if id_no in TIPOS_FIXOS:
        return TIPOS_FIXOS[id_no]
    for entradas in HOMONIMOS.values():
        for e in entradas:
            if e["id"] == id_no:
                return e.get("tipo")
    return None


def nome_exibicao(valor):
    for entradas in HOMONIMOS.values():
        for e in entradas:
            if e["id"] == valor and e.get("exibicao"):
                return e["exibicao"]
    m = _ID.match(valor or "")
    return m.group("nome") if m else valor


def _contem(passagem, livro, cap, vers):
    l, c, ini, fim = parse_ref(passagem)
    return l == livro and c == cap and ini <= vers <= fim


def resolver(nome, ref, ordem=None):
    """Nome canônico + referência ('Genesis 5:21') -> id do nó.
    Não homônimo: o próprio nome. Homônimo fora das passagens: None.
    `ordem`: posição da menção entre as do mesmo nome no versículo (1, 2, …);
    só desempata homônimos repetidos no mesmo versículo (ids com '#ordem')."""
    if nome not in HOMONIMOS:
        return nome
    if not ref:
        return None
    livro, cap, vers, _ = parse_ref(ref)
    achados = [p for p in HOMONIMOS[nome]
               if any(_contem(passagem, livro, cap, vers) for passagem in p["passagens"])]
    if len(achados) > 1:
        achados = [p for p in achados if ordem is not None and p.get("ordem") == ordem]
    return achados[0]["id"] if len(achados) == 1 else None
