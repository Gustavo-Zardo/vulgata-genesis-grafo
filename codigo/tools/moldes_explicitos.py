#!/usr/bin/env python3
"""Moldes EXPLÍCITOS por versículo para a ampliação de Gn 36 e Gn 38 (decisões do usuário, 2026-11-17, sobre
REVISAO_GEN_36_38.md).

Mesma técnica de filius_deterministic.NASCIMENTOS_RELATIVA (41:50-52): cada molde é o texto LITERAL de um versículo da
edição (tolerante só a espaços), com os nós FIXOS da decisão — não é regra genérica de latim. Nada casa fora desses
versículos. A evidência de cada relação é o trecho literal do início do molde (ou do grupo `ini`) até o fim do grupo
do item, e precisa conter as duas pontas.

Passo 2 (filiações, casamento, concubinato):
  26:34  Judith FILIA_DE Beeri; Basemath FILIA_DE Elon@Gen26:34 («filiam Elon ejusdem loci»)
  36:2   Ada@Gen36:2 FILIA_DE Elon@Gen26:34; Oolibama FILIA_DE Ana («filiam Anæ»; também 36:14, 36:18)
  36:3   Basemath FILIA_DE Ismael; Basemath SOROR_DE Nabaioth — Basemath tem DUAS filiações no texto (dúvida 3)
  36:10  Eliphaz FILIUS_DE Ada@Gen36:2, Rahuel FILIUS_DE Basemath (genitor "mãe")
  36:11  Theman, Omar, Sepho@Gen36:11, Gatham, Cenez FILIUS_DE Eliphaz («Fueruntque Eliphaz filii:»)
  36:12  Eliphaz FILIUS_DE Esau (genitor "pai"); Thamna@Gen36:12 CONCUBINA_DE Eliphaz; Amalech FILIUS_DE Eliphaz
         («quæ peperit ei»: «ei» = Eliphaz, a única pessoa masculina antes no versículo; genitor "pai")
  36:17  Rahuel FILIUS_DE Esau («filii Rahuel filii Esau»). 36:15 («filii Eliphaz primogeniti Esau») fica sem molde: está
         no mesmo chunk de 36:12, e o pipeline guarda UMA evidência por tripla por chunk (só une os atributos), então o
         «primogeniti» de 36:15 iria parar na evidência de 36:12
  36:20-21  Lotan, Sobal, Sebeon, Ana@Gen36:20, Dison, Eser, Disan FILIUS_DE Seir@Gen36:20 (lista que atravessa 36:21)
  36:25  Dison@Gen36:25 FILIUS_DE Ana; Oolibama FILIA_DE Ana («habuitque»: sujeito elíptico = Ana de 36:24)
  36:28  Hus@Gen36:28, Aram@Gen36:28 FILIUS_DE Disan («Habuit autem filios Disan:»)
  36:32, 36:33, 36:35, 36:38  Bela@Gen36:32 FILIUS_DE Beor; Jobab@Gen36:33 FILIUS_DE Zara@Gen36:33; Adad FILIUS_DE
         Badad; Balanan FILIUS_DE Achobor (aposto «X filius Y»)
  36:39  Meetabel UXOR_DE Adar («uxor ejus»: «ejus» = Adar, a única pessoa antes no versículo); Meetabel FILIA_DE Matred;
         Matred FILIA_DE Mezaab («filia Matred filiæ Mezaab»)
  34:2   Sichem@Gen33:19 FILIUS_DE Hemor (genitor "pai": «Hemor patris Sichem», 33:19)
`genitor` só onde o texto o determina (36:10 mães; Esaú, Eliphaz e Hemor pais); nas listas, como nas demais, vazio.
Fora (decisões): duques («dux X»), resumos anafóricos («Hi filii Esau»), Ana FILIA_DE Sebeon (36:2, dúvida 2),
FILIUS_DE Thamar (Phares/Zara, dúvida 17).
"""

import re

AE = "(?:æ|ae)"


def _rx(*partes):
    return re.compile(r"\s+".join(partes))


# (molde, [(tipo, origem, destino, grupo_ini | None, grupo_fim, atributos)])
MOLDES = [
    # 26:34
    (_rx("Esau", "vero", "quadragenarius", "duxit", "uxores,", r"(?P<j>Judith)", "filiam", r"(?P<be>Beeri)",
         rf"Heth{AE}i,", "et", r"(?P<b>Basemath)", "filiam", r"(?P<e>Elon)\b"),
     [("FILIA_DE", "Judith", "Beeri", "j", "be", {}),
      ("FILIA_DE", "Basemath", "Elon@Gen26:34", "b", "e", {})]),
    # 36:2
    (_rx("Esau", "accepit", "uxores", "de", "filiabus", "Chanaan:", r"(?P<a>Ada)", "filiam", r"(?P<e>Elon)",
         rf"Heth{AE}i,", "et", r"(?P<o>Oolibama)", "filiam", rf"(?P<an>An{AE})(?=\s)"),
     [("FILIA_DE", "Ada@Gen36:2", "Elon@Gen26:34", "a", "e", {}),
      ("FILIA_DE", "Oolibama", "Ana", "o", "an", {})]),
    # 36:3
    (_rx(r"(?P<b>Basemath)", "quoque", "filiam", r"(?P<i>Isma[eë]l)", r"sororem", r"(?P<n>Nabaioth)\b"),
     [("FILIA_DE", "Basemath", "Ismael", None, "i", {}),
      ("SOROR_DE", "Basemath", "Nabaioth", None, "n", {"forma": "sororem"})]),
    # 36:10
    (_rx(r"(?P<el>Eliphaz)", "filius", r"(?P<a>Ada)", "uxoris", "Esau:", r"(?P<r>Rahuel)", "quoque", "filius",
         r"(?P<b>Basemath)\b"),
     [("FILIUS_DE", "Eliphaz", "Ada@Gen36:2", "el", "a", {"genitor": "mãe"}),
      ("FILIUS_DE", "Rahuel", "Basemath", "r", "b", {"genitor": "mãe"})]),
    # 36:11
    (_rx("Fueruntque", r"(?P<p>Eliphaz)", "filii:", r"(?P<f1>Theman),", r"(?P<f2>Omar),", r"(?P<f3>Sepho),", "et",
         r"(?P<f4>Gatham),", "et", r"(?P<f5>Cenez)\b"),
     [("FILIUS_DE", filho, "Eliphaz", None, g, {})
      for g, filho in (("f1", "Theman"), ("f2", "Omar"), ("f3", "Sepho@Gen36:11"), ("f4", "Gatham"), ("f5", "Cenez"))]),
    # 36:12
    (_rx("Erat", "autem", r"(?P<t>Thamna)", "concubina", r"(?P<el>Eliphaz)", "filii", r"(?P<es>Esau):", rf"qu{AE}",
         "peperit", "ei", r"(?P<am>Amalech)\b"),
     [("CONCUBINA_DE", "Thamna@Gen36:12", "Eliphaz", "t", "el", {"forma": "concubina"}),
      ("FILIUS_DE", "Eliphaz", "Esau", "el", "es", {"genitor": "pai"}),
      ("FILIUS_DE", "Amalech", "Eliphaz", None, "am", {"genitor": "pai"})]),
    # 36:14
    (_rx("filii", r"(?P<o>Oolibama)", rf"fili{AE}", rf"(?P<an>An{AE})", rf"fili{AE}", "Sebeon,", "uxoris", "Esau"),
     [("FILIA_DE", "Oolibama", "Ana", "o", "an", {})]),
    # 36:17
    (_rx("filii", r"(?P<r>Rahuel)", "filii", r"(?P<es>Esau):", "dux", "Nahath"),
     [("FILIUS_DE", "Rahuel", "Esau", "r", "es", {"genitor": "pai"})]),
    # 36:18
    (_rx("hi", "duces", r"(?P<o>Oolibama)", rf"fili{AE}", rf"(?P<an>An{AE})", "uxoris", "Esau"),
     [("FILIA_DE", "Oolibama", "Ana", "o", "an", {})]),
    # 36:20-21 (atravessa o marcador do versículo 21)
    (_rx("Isti", "sunt", "filii", r"(?P<p>Seir)", rf"Horr{AE}i,", "habitatores", rf"terr{AE}:", r"(?P<f1>Lotan),",
         "et", r"(?P<f2>Sobal),", "et", r"(?P<f3>Sebeon),", "et", r"(?P<f4>Ana),", "21", "et", r"(?P<f5>Dison),", "et",
         r"(?P<f6>Eser),", "et", r"(?P<f7>Disan)\b"),
     [("FILIUS_DE", filho, "Seir@Gen36:20", None, g, {})
      for g, filho in (("f1", "Lotan"), ("f2", "Sobal"), ("f3", "Sebeon"), ("f4", "Ana@Gen36:20"), ("f5", "Dison"),
                       ("f6", "Eser"), ("f7", "Disan"))]),
    # 36:25
    (_rx("habuitque", "filium", r"(?P<d>Dison),", "et", "filiam", r"(?P<o>Oolibama)\b"),
     [("FILIUS_DE", "Dison@Gen36:25", "Ana", None, "d", {"sujeito_eliptico": "Ana (36:24 «Iste est Ana»)"}),
      ("FILIA_DE", "Oolibama", "Ana", None, "o", {"sujeito_eliptico": "Ana (36:24 «Iste est Ana»)"})]),
    # 36:28
    (_rx("Habuit", "autem", "filios", r"(?P<p>Disan):", r"(?P<f1>Hus)", "et", r"(?P<f2>Aram)\b"),
     [("FILIUS_DE", "Hus@Gen36:28", "Disan", None, "f1", {}),
      ("FILIUS_DE", "Aram@Gen36:28", "Disan", None, "f2", {})]),
    # 36:32, 36:33, 36:35, 36:38 (aposto «X filius Y»)
    (_rx(r"(?P<f>Bela)", "filius", r"(?P<p>Beor),", "nomenque", "urbis"),
     [("FILIUS_DE", "Bela@Gen36:32", "Beor", "f", "p", {})]),
    (_rx("regnavit", "pro", "eo", r"(?P<f>Jobab)", "filius", rf"(?P<p>Zar{AE})", "de", "Bosra"),
     [("FILIUS_DE", "Jobab@Gen36:33", "Zara@Gen36:33", "f", "p", {})]),
    (_rx("regnavit", "pro", "eo", r"(?P<f>Adad)", "filius", r"(?P<p>Badad),"),
     [("FILIUS_DE", "Adad", "Badad", "f", "p", {})]),
    (_rx("successit", "in", "regnum", r"(?P<f>Balanan)", "filius", r"(?P<p>Achobor)\b"),
     [("FILIUS_DE", "Balanan", "Achobor", "f", "p", {})]),
    # 36:39
    (_rx("regnavit", "pro", "eo", r"(?P<ad>Adar),", "nomenque", "urbis", "ejus", "Phau:", "et", "appellabatur",
         "uxor", "ejus", r"(?P<m>Meetabel),", "filia", r"(?P<mt>Matred)", rf"fili{AE}", r"(?P<mz>Mezaab)\b"),
     [("UXOR_DE", "Meetabel", "Adar", "ad", "m", {"forma": "uxor ejus", "verbo": "appellabatur"}),
      ("FILIA_DE", "Meetabel", "Matred", "m", "mt", {}),
      ("FILIA_DE", "Matred", "Mezaab", "mt", "mz", {})]),
    # 34:2
    (_rx(r"(?P<s>Sichem)", "filius", r"(?P<h>Hemor)", rf"Hev{AE}i"),
     [("FILIUS_DE", "Sichem@Gen33:19", "Hemor", "s", "h", {"genitor": "pai"})]),
]

# Passo 3 (mortes): 46:12 «mortui sunt autem Her et Onan in terra Chanaan» — os dois sujeitos coordenados, plural, fora
# da fórmula fixa do detector de eventos (dúvida 20); 38:7 «occisus est» e 38:10 (pronome) ficam fora.
MOLDES += [
    (_rx("mortui", "sunt", "autem", r"(?P<h>Her)", "et", r"(?P<o>Onan)", "in", r"(?P<t>terra\s+Chanaan)\b"),
     [("MORTUUS_IN", "Her", "TerraChanaan", None, "t", {"verbo": "mortui sunt"}),
      ("MORTUUS_IN", "Onan", "TerraChanaan", None, "t", {"verbo": "mortui sunt"})]),
]

# Passo 4 (REX_DE, decisão do usuário, 2026-11-17, dúvida 10 com ajuste): SÓ Abimelech e os reis de Edom; o molde
# genérico «X rex Y» e os reis de Gn 14 ficam para rodada própria (PENDENCIAS.md). A forma latina vai na aresta
# (atributo `forma`). 26:8 «Abimelech rex Palæstinorum» é a mesma tripla de 26:1 no MESMO chunk (26:1-8): o pipeline
# guarda uma evidência por tripla por chunk, então fica a de 26:1.
# Reis de Edom (36:31-39): cabeçalho 36:31 «Reges autem qui regnaverunt in terra Edom … fuerunt hi:» + cadeia. O
# cabeçalho está em outro chunk para 36:33-39: vai nos atributos evidencia_cabecalho/referencia_cabecalho (ponta de
# Edom); `predecessor` vem da cadeia ancorada no cabeçalho (não de pronome solto); `urbs` e `origem_literal` literais.
_CABECALHO_EDOM = "Reges autem qui regnaverunt in terra Edom"


def _rei(ordem, forma, predecessor=None, **extras):
    attrs = {"forma": forma, "ordem": ordem, "evidencia_cabecalho": _CABECALHO_EDOM,
             "referencia_cabecalho": "Genesis 36:31"}
    if predecessor:
        attrs["predecessor"] = predecessor
    attrs.update(extras)
    return attrs


MOLDES += [
    (_rx(r"(?P<a>Abimelech)", "rex", rf"(?P<g>Gerar{AE})"),
     [("REX_DE", "Abimelech", "Gerara", None, "g", {"forma": "rex Geraræ"})]),
    (_rx("ad", r"(?P<a>Abimelech)", "regem", r"(?P<p>Pal(?:æ|ae)stinorum)", "in", "Gerara"),
     [("REX_DE", "Abimelech", "Palaestini", "a", "p", {"forma": "regem Palæstinorum", "lugar_literal": "in Gerara"})]),
    (_rx(r"(?P<c>Reges)", "autem", "qui", "regnaverunt", "in", "terra", "Edom", "antequam", "haberent", "regem", "filii",
         r"Isra[eë]l,", "fuerunt", "hi:", "32", r"(?P<b>Bela)", "filius", "Beor,", "nomenque", "urbis", "ejus", "Denaba"),
     [("REX_DE", "Bela@Gen36:32", "Edom@Gen32:3", None, "b", _rei(1, "regnaverunt in terra Edom", urbs="Denaba"))]),
    (_rx("Mortuus", "est", "autem", "Bela,", "et", "regnavit", "pro", "eo", r"(?P<r>Jobab)", "filius", rf"Zar{AE}", "de",
         "Bosra"),
     [("REX_DE", "Jobab@Gen36:33", "Edom@Gen32:3", None, "r",
       _rei(2, "regnavit pro eo", "Bela@Gen36:32", origem_literal="de Bosra"))]),
    (_rx("Cumque", "mortuus", "esset", "Jobab,", "regnavit", "pro", "eo", r"(?P<r>Husam)", "de", "terra", "Themanorum"),
     [("REX_DE", "Husam", "Edom@Gen32:3", None, "r",
       _rei(3, "regnavit pro eo", "Jobab@Gen36:33", origem_literal="de terra Themanorum"))]),
    (_rx("Hoc", "quoque", "mortuo,", "regnavit", "pro", "eo", r"(?P<r>Adad)", "filius", "Badad,"),
     [("REX_DE", "Adad", "Edom@Gen32:3", None, "r", _rei(4, "regnavit pro eo", "Husam", urbs="Avith"))]),
    (_rx("Cumque", "mortuus", "esset", "Adad,", "regnavit", "pro", "eo", r"(?P<r>Semla)", "de", "Masreca"),
     [("REX_DE", "Semla", "Edom@Gen32:3", None, "r", _rei(5, "regnavit pro eo", "Adad", origem_literal="de Masreca"))]),
    (_rx("Hoc", "quoque", "mortuo", "regnavit", "pro", "eo", r"(?P<r>Saul)", "de", "fluvio", "Rohoboth"),
     [("REX_DE", "Saul@Gen36:37", "Edom@Gen32:3", None, "r",
       _rei(6, "regnavit pro eo", "Semla", origem_literal="de fluvio Rohoboth"))]),
    (_rx("Cumque", "et", "hic", "obiisset,", "successit", "in", "regnum", r"(?P<r>Balanan)", "filius", "Achobor"),
     [("REX_DE", "Balanan", "Edom@Gen32:3", None, "r", _rei(7, "successit in regnum", "Saul@Gen36:37"))]),
    (_rx("Isto", "quoque", "mortuo", "regnavit", "pro", "eo", r"(?P<r>Adar),", "nomenque", "urbis", "ejus", "Phau"),
     [("REX_DE", "Adar", "Edom@Gen32:3", None, "r", _rei(8, "regnavit pro eo", "Balanan", urbs="Phau"))]),
]

# ---------------------------------------------------------------------------------------------------------------
# Patriarcas (decisões do usuário, 2026-11-17, sobre REVISAO_PATRIARCAS.md). Passo 2: casamentos (UXOR_DE), concubinato
# (CONCUBINA_DE) e servidão (ANCILLA_DE, tipo novo: serva -> senhora, forma literal). A aresta usa a forma do versículo
# (dúvida 1): Sarai -> Abram antes de 17:5/17:15, Sara -> Abraham depois; a consulta junta pelas RENAMED. Sujeito
# elíptico/pronome: âncora literal (evidencia_ancora/referencia_ancora) só onde a ponta não sai do versículo vizinho.
# Ocorrência repetida da mesma tripla no MESMO chunk não entra (o pipeline guarda uma evidência por tripla por chunk):
# 11:31 (com 11:29), 16:3 «ancillam suam» (com 16:1), 25:20 (com 25:21).
# Lia × Jacob (dúvida 4, decisão do usuário): casamento narrado por 29:22-23 «fecit nuptias … Liam filiam suam
# introduxit ad eum»; 29:30 («potitus optatis nuptiis, amorem sequentis priori prætulit») NÃO entra: não nomeia Lia
# nem Jacob, e a ponta exigiria interpretar «priori».
OE = "(?:œ|oe)"
_FALA_JACO = {"_modalidade": "fala_humana", "falante": "Jacob"}   # 49:31: fala de Jacó (49:29 «præcepit eis, dicens»)


def _anc(ref, ev):
    return {"referencia_ancora": ref, "evidencia_ancora": ev}


MOLDES += [
    # --- casamentos ---
    (_rx("Duxerunt", "autem", "Abram", "et", "Nachor", "uxores:", "nomen", "uxoris", "Abram,", r"(?P<s>Sarai):", "et",
         r"(?P<n>nomen\s+uxoris\s+Nachor),", r"(?P<m>Melcha)\b"),
     [("UXOR_DE", "Sarai", "Abram", None, "s", {"forma": "nomen uxoris"}),
      ("UXOR_DE", "Melcha", "Nachor@Gen11:26", "n", "m", {"forma": "nomen uxoris"})]),
    (_rx("propter", r"(?P<s>Sarai)", "uxorem", r"(?P<a>Abram)\b"),
     [("UXOR_DE", "Sarai", "Abram", "s", "a", {"forma": "uxorem"})]),
    (_rx("Igitur", r"(?P<s>Sarai),", "uxor", r"(?P<a>Abram),", "non", "genuerat", "liberos:", "sed", "habens", "ancillam",
         rf"{AE}gyptiam", "nomine", r"(?P<g>Agar)\b"),
     [("UXOR_DE", "Sarai", "Abram", "s", "a", {"forma": "uxor"}),
      ("ANCILLA_DE", "Agar", "Sarai", "s", "g", {"forma": "ancillam"})]),
    (_rx("tulit", r"(?P<g>Agar)", rf"{AE}gyptiam", "ancillam", "suam", "post", "annos", "decem", "quam", "habitare",
         rf"c{OE}perant", "in", "terra", "Chanaan:", "et", "dedit", "eam", "viro", "suo", r"(?P<u>uxorem)"),
     [("UXOR_DE", "Agar", "Abram", "g", "u", {"forma": "dedit eam viro suo uxorem"})]),
    (_rx("et", "dedit", r"(?P<a>Abraham):", "reddiditque", "illi", r"(?P<s>Saram)", "uxorem", r"(?P<u>suam)"),
     [("UXOR_DE", "Sara", "Abraham", "a", "u", {"forma": "uxorem suam"})]),
    (_rx("propter", r"(?P<s>Saram)", "uxorem", rf"(?P<a>Abrah{AE})"),
     [("UXOR_DE", "Sara", "Abraham", "s", "a", {"forma": "uxorem"})]),
    (_rx("Atque", "ita", "sepelivit", "Abraham", "Saram", "uxorem", r"(?P<u>suam)"),
     [("UXOR_DE", "Sara", "Abraham", None, "u", {"forma": "uxorem suam"})]),
    (_rx("ibi", "sepultus", "est", "ipse,", "et", r"(?P<s>Sara)", "uxor", r"(?P<e>ejus)"),
     [("UXOR_DE", "Sara", "Abraham", "s", "e",
       dict({"forma": "uxor ejus"}, **_anc("Genesis 25:7", "Fuerunt autem dies vitæ Abrahæ")))]),
    (_rx(r"(?P<m>Melch{AE})".replace("{AE}", AE), "uxoris", r"(?P<n>Nachor)\b"),
     [("UXOR_DE", "Melcha", "Nachor@Gen11:26", "m", "n", {"forma": "uxoris"})]),
    (_rx("Qui", "introduxit", "eam", "in", "tabernaculum", rf"Sar{AE}", "matris", rf"su{AE},", "et", "accepit", "eam",
         r"(?P<u>uxorem)"),
     [("UXOR_DE", "Rebecca", "Isaac", None, "u",
       dict({"forma": "accepit eam uxorem"}, **_anc("Genesis 24:64", "Rebecca quoque, conspecto Isaac")))]),
    (_rx("Deprecatusque", "est", r"(?P<i>Isaac)", "Dominum", "pro", "uxore", "sua,", "eo", "quod", "esset", "sterilis:",
         "qui", "exaudivit", "eum,", "et", "dedit", "conceptum", rf"(?P<r>Rebecc{AE})"),
     [("UXOR_DE", "Rebecca", "Isaac", "i", "r", {"forma": "uxore sua"})]),
    (_rx("vidit", "eum", "jocantem", "cum", r"(?P<r>Rebecca)", "uxore", r"(?P<u>sua)"),
     [("UXOR_DE", "Rebecca", "Isaac", None, "u",
       dict({"forma": "uxore sua"}, **_anc("Genesis 26:6", "Mansit itaque Isaac in Geraris")))]),
    (_rx("Acquievit", "placito:", "et", "hebdomada", "transacta,", r"(?P<r>Rachel)", "duxit", r"(?P<u>uxorem)"),
     [("UXOR_DE", "Rachel", "Jacob", "r", "u",
       dict({"forma": "duxit uxorem"}, **_anc("Genesis 29:20", "Servivit ergo Jacob pro Rachel septem annis")))]),
    (_rx("Filii", r"(?P<r>Rachel)", "uxoris", r"(?P<j>Jacob):"),
     [("UXOR_DE", "Rachel", "Jacob", "r", "j", {"forma": "uxoris"})]),
    (_rx("fecit", r"(?P<n>nuptias)\.", "23", "Et", "vespere", r"(?P<l>Liam)", "filiam", "suam", "introduxit", "ad",
         r"(?P<e>eum)"),
     [("UXOR_DE", "Lia", "Jacob", None, "e",
       dict({"forma": "fecit nuptias … Liam filiam suam introduxit ad eum"},
            **_anc("Genesis 29:20", "Servivit ergo Jacob pro Rachel septem annis")))]),
    (_rx("Deditque", "illi", r"(?P<b>Balam)", "in", r"(?P<c>conjugium)"),
     [("UXOR_DE", "Bala", "Jacob", None, "c",
       dict({"forma": "in conjugium"}, **_anc("Genesis 30:2", "Cui iratus respondit Jacob")))]),
    (_rx("cum", "filiis", rf"(?P<b>Bal{AE})", "et", rf"(?P<z>Zelph{AE})", "uxorum", "patris", r"(?P<p>sui)"),
     [("UXOR_DE", "Bala", "Jacob", "b", "p",
       dict({"forma": "uxorum patris sui"}, **_anc("Genesis 37:1", "Habitavit autem Jacob in terra Chanaan"))),
      ("UXOR_DE", "Zelpha", "Jacob", "z", "p",
       dict({"forma": "uxorum patris sui"}, **_anc("Genesis 37:1", "Habitavit autem Jacob in terra Chanaan")))]),
    (_rx("dormivit", "cum", r"(?P<b>Bala)", "concubina", "patris", "sui:", "quod", "illum", "minime", "latuit.", "Erant",
         "autem", "filii", r"(?P<j>Jacob)"),
     [("CONCUBINA_DE", "Bala", "Jacob", "b", "j", {"forma": "concubina"})]),
    (_rx("Adam", "vero", "cognovit", "uxorem", "suam", r"(?P<h>Hevam)"),
     [("UXOR_DE", "Heva", "Adam", None, "h", {"forma": "uxorem suam"})]),
    (_rx("Qui", "accepit", "duas", "uxores,", "nomen", "uni", r"(?P<a>Ada),", "et", "nomen", "alteri", r"(?P<s>Sella)"),
     [("UXOR_DE", "Ada@Gen4:19", "Lamech@Gen4:18", None, "a", {"forma": "accepit duas uxores"}),
      ("UXOR_DE", "Sella", "Lamech@Gen4:18", None, "s", {"forma": "accepit duas uxores"})]),
    (_rx("duxit", "uxorem", "absque", "iis,", "quas", "prius", "habebat,", r"(?P<m>Maheleth)"),
     [("UXOR_DE", "Maheleth", "Esau", None, "m",
       dict({"forma": "duxit uxorem"}, **_anc("Genesis 28:6", "Videns autem Esau")))]),
    # 49:31: fala de Jacó (fala_humana) — os sepultamentos da mesma fala vêm no passo 5
    (_rx("Ibi", "sepelierunt", "eum,", "et", r"(?P<s>Saram)", "uxorem", r"(?P<e>ejus):", "ibi", "sepultus", "est",
         r"(?P<i>Isaac)", "cum", r"(?P<r>Rebecca)", "conjuge", r"(?P<c>sua)"),
     [("UXOR_DE", "Sara", "Abraham", None, "e", dict({"forma": "uxorem ejus"}, **_FALA_JACO)),
      ("UXOR_DE", "Rebecca", "Isaac", "i", "c", dict({"forma": "conjuge sua"}, **_FALA_JACO))]),
    # --- servidão (ANCILLA_DE) ---
    (_rx(r"(?P<g>Agar)", r"(?:Æ|Ae)gyptia,", "famula", rf"(?P<s>Sar{AE})"),
     [("ANCILLA_DE", "Agar", "Sara", "g", "s", {"forma": "famula"})]),
    (_rx("Et", "vespere", r"(?P<l>Liam)", "filiam", "suam", "introduxit", "ad", "eum,", "24", "dans", "ancillam",
         rf"fili{AE},", r"(?P<z>Zelpham)", "nomine"),
     [("ANCILLA_DE", "Zelpha", "Lia", "l", "z", {"forma": "ancillam"})]),
    (_rx(r"(?P<c>cui)", "pater", "servam", r"(?P<b>Balam)", "tradiderat"),
     [("ANCILLA_DE", "Bala", "Rachel", None, "b",
       dict({"forma": "servam"}, **_anc("Genesis 29:28", "Rachel duxit uxorem")))]),
    (_rx("Sentiens", r"(?P<l>Lia)", "quod", "parere", "desiisset,", r"(?P<z>Zelpham)", "ancillam", "suam"),
     [("ANCILLA_DE", "Zelpha", "Lia", None, "z", {"forma": "ancillam suam"})]),
    (_rx("Filii", rf"(?P<b>Bal{AE})", rf"ancill{AE}", r"(?P<r>Rachelis)"),
     [("ANCILLA_DE", "Bala", "Rachel", "b", "r", {"forma": "ancillæ"})]),
    (_rx("Filii", rf"(?P<z>Zelph{AE})", rf"ancill{AE}", rf"(?P<l>Li{AE})"),
     [("ANCILLA_DE", "Zelpha", "Lia", "z", "l", {"forma": "ancillæ"})]),
]

# Patriarcas, passo 3: filiações por aposto (REVISAO_PATRIARCAS.md 4.1 e 4.2). genitor «pai»/«mãe» só onde o texto
# determina (Abraham, Isaac, Thare e Aran pais; Melcha e Rebecca mães); demais sem genitor, como nas listas.
_PAI, _MAE = {"genitor": "pai"}, {"genitor": "mãe"}
MOLDES += [
    # 4.1
    (_rx(r"(?P<b>Bathuel),", "filii", rf"(?P<m>Melch{AE})", "uxoris", "Nachor"),
     [("FILIUS_DE", "Bathuel", "Melcha", "b", "m", dict(_MAE))]),
    (_rx("in", "agro", r"(?P<e>Ephron)", "filii", r"(?P<s>Seor)\b"),
     [("FILIUS_DE", "Ephron", "Seor", "e", "s", {})]),
    (_rx(r"(?P<m>Maheleth)", "filiam", r"(?P<i>Isma[eë]l)", "filii", r"(?P<a>Abraham),", "sororem", r"(?P<n>Nabaioth)\b"),
     [("FILIA_DE", "Maheleth", "Ismael", "m", "i", {}),
      ("SOROR_DE", "Maheleth", "Nabaioth", "m", "n", {"forma": "sororem"}),
      ("FILIUS_DE", "Ismael", "Abraham", "i", "a", dict(_PAI))]),
    (_rx("generationes", r"(?P<i>Isma[eë]l)", "filii", rf"(?P<a>Abrah{AE})"),
     [("FILIUS_DE", "Ismael", "Abraham", "i", "a", dict(_PAI))]),
    (_rx("Filii", "quoque", r"(?P<m>Machir)", "filii", r"(?P<n>Manasse)\b"),
     [("FILIUS_DE", "Machir", "Manasses", "m", "n", {})]),
    (_rx("ad", r"(?P<l>Laban)", "filium", r"(?P<b>Bathuel)", "Syri,", "fratrem", rf"(?P<r>Rebecc{AE})"),
     [("FILIUS_DE", "Laban", "Bathuel", "l", "b", {}),
      ("FRATER_DE", "Laban", "Rebecca", "l", "r", {"forma": "fratrem"})]),
    (_rx(r"(?P<r>Rebeccam)", "filiam", r"(?P<b>Bathuelis)", "Syri", "de", "Mesopotamia,", "sororem", r"(?P<l>Laban)\b"),
     [("FILIA_DE", "Rebecca", "Bathuel", "r", "b", {}),
      ("SOROR_DE", "Rebecca", "Laban", "r", "l", {"forma": "sororem"})]),
    (_rx("Tulit", "itaque", r"(?P<t>Thare)", r"(?P<a>Abram)", "filium", r"(?P<s>suum),", "et", r"(?P<l>Lot)", "filium",
         r"(?P<r>Aran)\b"),
     [("FILIUS_DE", "Abram", "Thare", "t", "s", dict(_PAI, forma="filium suum")),
      ("FILIUS_DE", "Lot", "Aran", "l", "r", dict(_PAI))]),
    # 4.2 filiação dos patriarcas
    (_rx("Igitur", r"(?P<a>Abraham)", "de", "nocte", "consurgens,", "stravit", "asinum", "suum,", "ducens", "secum", "duos",
         "juvenes,", "et", r"(?P<i>Isaac)", "filium", r"(?P<s>suum)"),
     [("FILIUS_DE", "Isaac", "Abraham", None, "s", dict(_PAI, forma="filium suum"))]),
    (_rx("cumque", "alligasset", r"(?P<i>Isaac)", "filium", r"(?P<s>suum)"),
     [("FILIUS_DE", "Isaac", "Abraham", "i", "s", dict(_PAI, forma="filium suum"))]),
    (_rx("separavit", "eos", "ab", r"(?P<i>Isaac)", "filio", r"(?P<s>suo)"),
     [("FILIUS_DE", "Isaac", "Abraham", "i", "s", dict(_PAI, forma="filio suo"))]),
    (_rx("Et", "sepelierunt", "eum", r"(?P<i>Isaac)", "et", r"Isma[eë]l", "filii", r"(?P<s>sui)"),
     [("FILIUS_DE", "Isaac", "Abraham", "i", "s", dict(_PAI, forma="filii sui"))]),
    (_rx("Senuit", "autem", r"(?P<i>Isaac)[^.]*?", "vocavitque", r"(?P<e>Esau)", "filium", "suum", r"(?P<m>majorem)"),
     [("FILIUS_DE", "Esau", "Isaac", None, "m", dict(_PAI, forma="filium suum majorem"))]),
    (_rx("et", "sepelierunt", "eum", r"(?P<e>Esau)", "et", r"(?P<j>Jacob)", "filii", r"(?P<s>sui)"),
     [("FILIUS_DE", "Esau", "Isaac", "e", "s", dict(_PAI, forma="filii sui")),
      ("FILIUS_DE", "Jacob", "Isaac", "e", "s", dict(_PAI, forma="filii sui"))]),
    (_rx("dixit", "filio", "suo", r"(?P<j>Jacob)"),
     [("FILIUS_DE", "Jacob", "Rebecca", None, "j",
       dict(_MAE, forma="filio suo", **_anc("Genesis 27:5", "Quod cum audisset Rebecca")))]),
    (_rx("Nuntiata", "sunt", "hæc", rf"(?P<r>Rebecc{AE}):", rf"qu{AE}", "mittens", "et", "vocans", r"(?P<j>Jacob)",
         "filium", r"(?P<s>suum)"),
     [("FILIUS_DE", "Jacob", "Rebecca", None, "s", dict(_MAE, forma="filium suum"))]),
    (_rx("Qui", "prior", "egressus", "est,", r"[^.]*?", "vocatumque", "est", "nomen", "ejus", r"(?P<e>Esau)"),
     [("FILIUS_DE", "Esau", "Rebecca", None, "e",
       dict(_MAE, evidencia_mae="dedit conceptum Rebeccæ", referencia_mae="Genesis 25:21"))]),
    (_rx("Tulit", "autem", r"(?P<e>Esau)", r"[^.]*?", "recessitque", "a", "fratre", "suo", r"(?P<j>Jacob)"),
     [("FRATER_DE", "Esau", "Jacob", "e", "j", {"forma": "fratre suo"})]),
]

# Patriarcas, passo 5: sepultamentos (SEPULTUS_IN) e lugar de morte de Sara (MORTUUS_IN). A fala de Jacó (49:29-32:
# «præcepit eis, dicens» … «Finitisque mandatis») e 48:7 entram como fala_humana (falante Jacob), nunca como narração.
# Isaac, Rebecca e Lia só têm sepultamento na fala de 49:31. Fora: pedidos e ordens (47:29-30, 49:29 «sepelite me»,
# 50:5-6), 35:29 (Isaac, sem lugar), 50:25 (Joseph «repositus est in loculo»). 25:10 «ibi sepultus est ipse» (Abraham)
# está no mesmo chunk de 25:9 e não vira ocorrência própria.
_SEPULTURA_FALA = dict(_FALA_JACO, verbo="sepelierunt / sepultus est / condita jacet", local_literal="ibi")
MOLDES += [
    (_rx("Et", "sepelierunt", "eum", "Isaac", "et", r"Isma[eë]l", "filii", "sui", "in", r"(?P<l>spelunca\s+duplici)"),
     [("SEPULTUS_IN", "Abraham", "SpeluncaDuplex", None, "l",
       dict({"verbo": "sepelierunt", "sepultores": ["Isaac", "Ismael"], "local_literal": "in spelunca duplici"},
            **_anc("Genesis 25:7", "Fuerunt autem dies vitæ Abrahæ")))]),
    (_rx("ibi", "sepultus", "est", "ipse,", "et", r"(?P<s>Sara)\b"),
     [("SEPULTUS_IN", "Sara", "SpeluncaDuplex", None, "s", {"verbo": "sepultus est", "local_literal": "ibi"})]),
    (_rx("sepelierunt", "eum", "in", r"(?P<l>spelunca\s+duplici),", "quam", "emerat"),
     [("SEPULTUS_IN", "Jacob", "SpeluncaDuplex", None, "l",
       dict({"verbo": "sepelierunt", "local_literal": "in spelunca duplici"},
            **_anc("Genesis 50:12", "Fecerunt ergo filii Jacob sicut præceperat eis")))]),
    (_rx("Ibi", "sepelierunt", r"(?P<e>eum),", "et", r"(?P<s>Saram)", "uxorem", "ejus:", "ibi", "sepultus", "est",
         r"(?P<i>Isaac)", "cum", r"(?P<r>Rebecca)", "conjuge", "sua:", "ibi", "et", r"(?P<l>Lia)", "condita", r"(?P<j>jacet)"),
     [("SEPULTUS_IN", "Abraham", "SpeluncaDuplex", None, "e", dict(_SEPULTURA_FALA)),
      ("SEPULTUS_IN", "Sara", "SpeluncaDuplex", None, "s", dict(_SEPULTURA_FALA)),
      ("SEPULTUS_IN", "Isaac", "SpeluncaDuplex", None, "i", dict(_SEPULTURA_FALA)),
      ("SEPULTUS_IN", "Rebecca", "SpeluncaDuplex", None, "r", dict(_SEPULTURA_FALA)),
      ("SEPULTUS_IN", "Lia", "SpeluncaDuplex", None, "j", dict(_SEPULTURA_FALA))]),
    (_rx("mortua", "est", r"(?P<r>Rachel)", r"[^.]*?", "et", "sepelivi", "eam", "juxta", "viam", rf"(?P<l>Ephrat{AE})"),
     [("SEPULTUS_IN", "Rachel", "Ephrata", None, "l",
       dict(_FALA_JACO, verbo="sepelivi", local_literal="juxta viam Ephratæ"))]),
    (_rx("Vixit", "autem", r"(?P<s>Sara)", "centum", "viginti", "septem", "annis.", "2", "Et", "mortua", "est", "in",
         "civitate", r"(?P<a>Arbee)"),
     [("MORTUUS_IN", "Sara", "Arbee", None, "a", {"local_literal": "in civitate Arbee", "identificacao": "quæ est Hebron"})]),
]

# 14:19 (decisão do usuário, 2026-11-19, sobre AUDITORIA_OCORRENCIAS_LLM.md): bênção de Melquisedec (14:18-19 «erat
# enim sacerdos Dei altissimi, benedixit ei, et ait») — «Deo excelso, qui creavit cælum et terram» -> Deus CREATED
# Cælum e Terra em fala_humana (falante Melchisedech), forma «qui creavit»; NUNCA fato. Só este versículo: a recusa
# geral das relativas «qui/quem creavit» continua valendo.
_FALA_MELQUISEDEC = {"_modalidade": "fala_humana", "falante": "Melchisedech", "verbos": ["qui creavit"]}
MOLDES += [
    (_rx("Benedictus", "Abram", r"(?P<d>Deo\s+excelso),", "qui", "creavit", r"(?P<c>cælum)", "et", r"(?P<t>terram)"),
     [("CREATED", "Deus", "Cælum", "d", "c", dict(_FALA_MELQUISEDEC)),
      ("CREATED", "Deus", "Terra", "d", "t", dict(_FALA_MELQUISEDEC))]),
]

# 25:2 (decisão D1 do usuário, 2026-11-19, sobre PROPOSTA_USO_REAL.md): «quæ peperit ei Zamran et Jecsan, et Madan, et
# Madian, et Jesboc, et Sue» — «ei» = Abraham, de 25:1 «Abraham vero aliam duxit uxorem nomine Ceturam» (âncora
# literal). Os seis filhos de Cetura FILIUS_DE Abraham, genitor "pai" (precedente: 36:12 «quæ peperit ei», ei = Eliphaz).
# Cetura PEPERIT X (25:2) continua como estava; ids dos filhos = os do PEPERIT.
_ANCORA_25_1 = _anc("Genesis 25:1", "Abraham vero aliam duxit uxorem nomine Ceturam")
MOLDES += [
    (_rx(rf"qu{AE}", "peperit", "ei", r"(?P<f1>Zamran)", "et", r"(?P<f2>Jecsan),", "et", r"(?P<f3>Madan),", "et",
         r"(?P<f4>Madian),", "et", r"(?P<f5>Jesboc),", "et", r"(?P<f6>Sue)\b"),
     [("FILIUS_DE", filho, "Abraham", None, g, dict({"genitor": "pai", "forma": "peperit ei"}, **_ANCORA_25_1))
      for g, filho in (("f1", "Zamran"), ("f2", "Jecsan"), ("f3", "Madan"), ("f4", "Madian"), ("f5", "Jesboc"),
                       ("f6", "Sue"))]),
]

TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Atributo `morte` por molde explícito (dúvidas 20 e 21): (molde, [(entidade, grupo_ini | None, grupo_fim)]).
# 36:34 e 36:36 «Cumque mortuus esset X» (oração com «cum», fora das fórmulas fixas de tools/vita_deterministic.py);
# as mortes por pronome dos outros reis («Hoc quoque mortuo», «hic obiisset») ficam fora.
MORTES = [
    (_rx("Cumque", "mortuus", "esset", r"(?P<j>Jobab),", "regnavit", "pro", "eo", "Husam"),
     [("Jobab@Gen36:33", None, "j")]),
    (_rx("Cumque", "mortuus", "esset", r"(?P<a>Adad),", "regnavit", "pro", "eo", "Semla"),
     [("Adad", None, "a")]),
    (_rx("mortui", "sunt", "autem", r"(?P<h>Her)", "et", r"(?P<o>Onan)", "in", "terra", "Chanaan"),
     [("Her", None, "h"), ("Onan", None, "o")]),
]


# Atributos com valor (morte com detalhes, duracao_vida) por molde explícito (patriarcas, 2026-11-17):
# (molde, [(entidade, atributo, valor, grupo_ini | None, grupo_fim, extras)]); extras: numeral_latino, detalhes.
ATRIBUTOS = []

# Patriarcas, passo 4 (decisões do usuário, 2026-11-17; dúvidas 9, 12, 13): morte e duração da vida. Valores literais
# (numeral latino em `numeral_latino`). Sujeito elíptico: âncora literal em `detalhes` (evidencia_ancora/referencia_ancora).
# Isaac: sepultores em detalhes (35:29, sem lugar -> sem SEPULTUS_IN). Joseph: «repositus est in loculo in Ægypto»
# como local_literal (não é sepultamento). Numeração da edição: morte de Jacó 49:32; de José 50:25.
def _dur(anos, numeral, **det):
    extras = {"numeral_latino": numeral}
    if det:
        extras["detalhes"] = det
    return extras


ATRIBUTOS += [
    (_rx("Vixit", "autem", r"(?P<n>Noë)", "post", "diluvium", "trecentis", "quinquaginta", "annis.", "29", "Et",
         "impleti", "sunt", "omnes", "dies", "ejus", "nongentorum", "quinquaginta", r"(?P<a>annorum):", "et",
         r"(?P<m>mortuus\s+est)"),
     [("Noe", "duracao_vida", 950, None, "a", _dur(950, "nongentorum quinquaginta")),
      ("Noe", "morte", True, None, "m", {})]),
    (_rx("Vixit", "autem", r"(?P<s>Sara)", "centum", "viginti", "septem", r"(?P<a>annis)\.", "2", "Et",
         r"(?P<m>mortua\s+est)"),
     [("Sara", "duracao_vida", 127, None, "a", _dur(127, "centum viginti septem")),
      ("Sara", "morte", True, None, "m", {})]),
    (_rx("Fuerunt", "autem", "dies", rf"vit{AE}", rf"Abrah{AE},", "centum", "septuaginta", "quinque", r"(?P<a>anni)\.",
         "8", "Et", "deficiens", r"(?P<m>mortuus\s+est)"),
     [("Abraham", "duracao_vida", 175, None, "a", _dur(175, "centum septuaginta quinque")),
      ("Abraham", "morte", True, None, "m", {})]),
    (_rx("Et", "facti", "sunt", "anni", rf"vit{AE}", r"Isma[eë]lis", "centum", "triginta", r"(?P<a>septem),",
         "deficiensque", r"(?P<m>mortuus\s+est)"),
     [("Ismael", "duracao_vida", 137, None, "a", _dur(137, "centum triginta septem")),
      ("Ismael", "morte", True, None, "m", {})]),
    (_rx("Et", "completi", "sunt", "dies", "Isaac", "centum", "octoginta", r"(?P<a>annorum)\.", "29", "Consumptusque",
         rf"{AE}tate", r"(?P<m>mortuus\s+est)"),
     [("Isaac", "duracao_vida", 180, None, "a", _dur(180, "centum octoginta")),
      ("Isaac", "morte", True, None, "m",
       {"detalhes": {"sepultores": ["Esau", "Jacob"], "sepultores_literal": "sepelierunt eum Esau et Jacob filii sui",
                     "referencia_sepultores": "Genesis 35:29"}})]),
    (_rx("factique", "sunt", "omnes", "dies", rf"vit{AE}", "illius,", "centum", "quadraginta", "septem", r"(?P<a>annorum)"),
     [("Jacob", "duracao_vida", 147, None, "a",
       _dur(147, "centum quadraginta septem", evidencia_ancora="adoravit Israël Deum", referencia_ancora="Genesis 47:31"))]),
    (_rx("collegit", "pedes", "suos", "super", "lectulum,", "et", r"(?P<m>obiit)"),
     [("Jacob", "morte", True, None, "m",
       {"detalhes": {"evidencia_ancora": "Vocavit autem Jacob filios suos", "referencia_ancora": "Genesis 49:1"}})]),
    (_rx("vixitque", "centum", "decem", r"(?P<a>annis)"),
     [("Joseph", "duracao_vida", 110, None, "a",
       _dur(110, "centum decem", evidencia_ancora="nati sunt in genibus Joseph", referencia_ancora="Genesis 50:22"))]),
    (_rx(r"(?P<m>mortuus\s+est),", "expletis", "centum", "decem", rf"vit{AE}", rf"su{AE}", r"(?P<a>annis)\.", "Et",
         "conditus", "aromatibus,", "repositus", "est", "in", "loculo", "in", rf"(?:Æ|Ae)gypto"),
     [("Joseph", "morte", True, None, "m",
       {"detalhes": {"evidencia_ancora": "nati sunt in genibus Joseph", "referencia_ancora": "Genesis 50:22",
                     "local_literal": "repositus est in loculo in Ægypto"}}),
      ("Joseph", "duracao_vida", 110, None, "a",
       _dur(110, "centum decem", evidencia_ancora="nati sunt in genibus Joseph", referencia_ancora="Genesis 50:22"))]),
]


def extract_atributos(texto, metadata=None):
    """Atributos de entidade dos moldes explícitos: `morte` (MORTES, valor True) e os de ATRIBUTOS, com a evidência
    literal do início do molde (ou do grupo inicial) até o fim do grupo do item."""
    saida, vistas = [], set()
    for molde, itens in ATRIBUTOS:
        for m in molde.finditer(texto or ""):
            for entidade, atributo, valor, g_ini, g_fim, extras in itens:
                evidencia = texto[m.start(g_ini) if g_ini else m.start():m.end(g_fim)].strip()
                if (entidade, atributo, evidencia) in vistas:
                    continue
                vistas.add((entidade, atributo, evidencia))
                item = {"entidade": entidade, "atributo": atributo, "valor": valor, "evidence": evidencia,
                        "modalidade": "narrada"}
                item.update(extras)
                saida.append(item)
    for molde, itens in MORTES:
        for m in molde.finditer(texto or ""):
            for entidade, g_ini, g_fim in itens:
                evidencia = texto[m.start(g_ini) if g_ini else m.start():m.end(g_fim)].strip()
                if (entidade, evidencia) in vistas:
                    continue
                vistas.add((entidade, evidencia))
                saida.append({"entidade": entidade, "atributo": "morte", "valor": True, "evidence": evidencia,
                              "modalidade": "narrada"})
    return saida


def extract(texto, tipo):
    """Relações (dicts de detector) do tipo pedido, só dos moldes explícitos que casam no texto."""
    saida, vistas = [], set()
    for molde, itens in MOLDES:
        for m in molde.finditer(texto or ""):
            for t, origem, destino, g_ini, g_fim, attrs in itens:
                if t != tipo:
                    continue
                ini = m.start(g_ini) if g_ini else m.start()
                evidencia = texto[ini:m.end(g_fim)].strip()
                if (origem, destino, evidencia) in vistas:
                    continue
                vistas.add((origem, destino, evidencia))
                attrs = dict(attrs)
                modalidade = attrs.pop("_modalidade", "narrada")   # fala_humana nas falas de Jacó (49:31, 48:7)
                rel = {"source": origem, "relationship": t, "target": destino, "evidence": evidencia,
                       "modalidade": modalidade}
                if attrs:
                    rel["atributos"] = attrs
                saida.append(rel)
    return saida


def extrator(tipo):
    return lambda texto, metadata=None: extract(texto, tipo)

# ---------------------------------------------------------------------------------------------------------------
# Genealogias restantes (decisões do usuário, 2026-11-20, sobre REVISAO_GENEALOGIAS.md; ordem da seção 11).
# Listas que atravessam versículos: UM molde com o texto literal da lista inteira; a evidência de cada item começa no
# primeiro item DO SEU versículo (citação por versículo, sem intervalo) e o genitor fora do versículo vai como âncora
# literal (evidencia_ancora/referencia_ancora, aceita pelas pontas). O fecho da lista («Isti sunt filii X») fica como
# evidência de fecho na aresta (dúvida 6), sem relações repetidas.
def _fecho(ref, ev):
    return {"referencia_fecho": ref, "evidencia_fecho": ev}


def _lista(tipo, genitor, itens, comuns=None, por_item=None):
    """[(tipo, filho, genitor, grupo_ini, grupo_item, atributos)] de uma lista: itens = [(grupo, id, grupo_ini)]."""
    saida = []
    for grupo, ident, g_ini in itens:
        attrs = dict(comuns or {})
        attrs.update((por_item or {}).get(ident, {}))
        saida.append((tipo, ident, genitor, g_ini, grupo, attrs))
    return saida


# Passo 2 — 25:12-16, filhos de Ismael (dúvida 12): «Primogenitus Ismaëlis Nabaioth, deinde Cedar … Cedma. Isti sunt
# filii Ismaëlis». genitor "pai" (25:12 «Ismaël filii Abrahæ»). «duodecim principes tribuum suarum» fica fora.
_ANCORA_ISMAEL = _anc("Genesis 25:13", "Primogenitus Ismaëlis")
_FECHO_ISMAEL = _fecho("Genesis 25:16", "Isti sunt filii Ismaëlis")
MOLDES += [
    (_rx(r"(?P<i13>Primogenitus)", r"Isma[eë]lis", r"(?P<f1>Nabaioth),", "deinde", r"(?P<f2>Cedar),", "et",
         r"(?P<f3>Adbeel),", "et", r"(?P<f4>Mabsam),", "14", r"(?P<f5>Masma)", "quoque,", "et", r"(?P<f6>Duma),", "et",
         r"(?P<f7>Massa),", "15", r"(?P<f8>Hadar),", "et", r"(?P<f9>Thema),", "et", r"(?P<f10>Jethur),", "et",
         r"(?P<f11>Naphis),", "et", r"(?P<f12>Cedma)\.", "16", "Isti", "sunt", "filii", r"Isma[eë]lis"),
     _lista("FILIUS_DE", "Ismael",
            [("f1", "Nabaioth", "i13"), ("f2", "Cedar", "i13"), ("f3", "Adbeel", "i13"), ("f4", "Mabsam", "i13"),
             ("f5", "Masma", "f5"), ("f6", "Duma", "f5"), ("f7", "Massa", "f5"),
             ("f8", "Hadar", "f8"), ("f9", "Thema", "f8"), ("f10", "Jethur", "f8"), ("f11", "Naphis", "f8"),
             ("f12", "Cedma", "f8")],
            comuns=dict({"genitor": "pai"}, **_FECHO_ISMAEL),
            por_item={**{f: dict(_ANCORA_ISMAEL) for f in ("Masma", "Duma", "Massa", "Hadar", "Thema", "Jethur",
                                                         "Naphis", "Cedma")},
                      "Nabaioth": {"qualificador": "primogenitus"}})),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Passo 3 — 22:20-24, Nachor com Melcha e Roma (dúvidas 8 e 9): a mãe gera («genuisset», «genuit»; sexo_genitor
# feminino por 11:29 «nomen uxoris Nachor, Melcha») e o pai vem em dativo («filios Nachor fratri suo»; «Nachor fratri
# Abrahæ»), como em 25:2 «peperit ei». Oito GENUIT Melcha + oito FILIUS_DE Nachor (genitor "pai"); Buz FRATER_DE Hus
# («fratrem ejus»); Roma CONCUBINA_DE Nachor («Concubina vero illius», âncora 22:23). Os filhos de Roma NÃO ganham
# FILIUS_DE Nachor (22:24 sem «ei»). «Camuel patrem Syrorum» -> PATER_GENTIS, no passo 10.
_SEXO_MELCHA = {"sexo_genitor": "feminino", "sexo_genitor_referencia": "Genesis 11:29",
                "sexo_genitor_evidencia": "nomen uxoris Nachor, Melcha"}
_ANCORA_22_20 = _anc("Genesis 22:20", "Melcha quoque genuisset filios Nachor fratri suo")
_FECHO_22_23 = _fecho("Genesis 22:23", "octo istos genuit Melcha, Nachor fratri Abrahæ")
_FILHOS_MELCHA = [("f1", "Hus@Gen22:21", "f1"), ("f2", "Buz", "f1"), ("f3", "Camuel", "f1"), ("f4", "Cased", "f4"),
                  ("f5", "Azau", "f4"), ("f6", "Pheldas", "f4"), ("f7", "Jedlaph", "f4")]
MOLDES += [
    (_rx(r"(?P<m>Melcha)", "quoque", "genuisset", "filios", r"(?P<n>Nachor)", "fratri", "suo:", "21", r"(?P<f1>Hus)",
         "primogenitum,", "et", r"(?P<f2>Buz)", "fratrem", r"(?P<ej>ejus),", "et", r"(?P<f3>Camuel)", "patrem",
         "Syrorum,", "22", "et", r"(?P<f4>Cased),", "et", r"(?P<f5>Azau),", r"(?P<f6>Pheldas)", "quoque", "et",
         r"(?P<f7>Jedlaph),", "23", "ac", r"(?P<f8>Bathuel),", "de", "quo", "nata", "est", "Rebecca:", "octo", "istos",
         "genuit", r"(?P<m2>Melcha),", r"(?P<n2>Nachor)", "fratri", rf"Abrah{AE}"),
     [("GENUIT", "Melcha", filho, g_ini, g, dict(_SEXO_MELCHA, **_ANCORA_22_20, **_FECHO_22_23,
                                                **({"qualificador": "primogenitum"} if filho.startswith("Hus") else {})))
      for g, filho, g_ini in _FILHOS_MELCHA]
     + [("GENUIT", "Melcha", "Bathuel", "f8", "m2", dict(_SEXO_MELCHA, **_FECHO_22_23))]
     + [("FILIUS_DE", filho, "Nachor@Gen11:26", g_ini, g,
         dict({"genitor": "pai", "forma": "filios Nachor fratri suo"}, **_ANCORA_22_20, **_FECHO_22_23,
              **({"qualificador": "primogenitum"} if filho.startswith("Hus") else {})))
        for g, filho, g_ini in _FILHOS_MELCHA]
     + [("FILIUS_DE", "Bathuel", "Nachor@Gen11:26", "f8", "n2",
         dict({"genitor": "pai", "forma": "Nachor fratri Abrahæ"}, **_FECHO_22_23)),
        ("FRATER_DE", "Buz", "Hus@Gen22:21", "f1", "ej", {"forma": "fratrem ejus"})]),
    (_rx(r"(?P<c>Concubina)", "vero", "illius,", "nomine", r"(?P<r>Roma),", "peperit", "Tabee"),
     [("CONCUBINA_DE", "Roma", "Nachor@Gen11:26", "c", "r",
       dict({"forma": "concubina"}, **_anc("Genesis 22:23", "Nachor fratri Abrahæ")))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Passo 4 — 10:25-29, Heber e Jectan (dúvida 6). 10:25 «Natique sunt Heber filii duo: nomen uni Phaleg … et nomen
# fratris ejus Jectan»: Phaleg e Jectan FILIUS_DE Heber@Gen10:21 (genitor "pai"), Jectan FRATER_DE Phaleg. 10:27-29: a
# lista de «Qui Jectan genuit» (10:26, já capturada até Jare) continua por três versículos -> GENUIT, com âncora 10:26
# e fecho 10:29 «omnes isti, filii Jectan» como atributo (sem FILIUS_DE repetidos). sexo_genitor masculino de Jectan
# pela mesma evidência do detector GENUIT (10:25 «et nomen fratris ejus Jectan»).
_SEXO_JECTAN = {"sexo_genitor": "masculino", "sexo_genitor_referencia": "Genesis 10:25",
                "sexo_genitor_evidencia": "et nomen fratris ejus Jectan"}
MOLDES += [
    (_rx("Natique", "sunt", r"(?P<h>Heber)", "filii", "duo:", "nomen", "uni", r"(?P<p>Phaleg),", "eo", "quod", "in",
         "diebus", "ejus", "divisa", "sit", "terra:", "et", "nomen", "fratris", "ejus", r"(?P<j>Jectan)\."),
     [("FILIUS_DE", "Phaleg", "Heber@Gen10:21", None, "p", {"genitor": "pai", "forma": "Heber filii duo"}),
      ("FILIUS_DE", "Jectan", "Heber@Gen10:21", None, "j", {"genitor": "pai", "forma": "Heber filii duo"}),
      ("FRATER_DE", "Jectan", "Phaleg", "p", "j", {"forma": "nomen fratris ejus"})]),
    (_rx("Qui", "Jectan", "genuit", "Elmodad,", "et", "Saleph,", "et", "Asarmoth,", "Jare,", "27", "et",
         r"(?P<f1>Aduram),", "et", r"(?P<f2>Uzal),", "et", r"(?P<f3>Decla),", "28", "et", r"(?P<f4>Ebal),", "et",
         r"(?P<f5>Abima[eë]l),", r"(?P<f6>Saba),", "29", "et", r"(?P<f7>Ophir),", "et", r"(?P<f8>Hevila),", "et",
         r"(?P<f9>Jobab):", "omnes", "isti,", "filii", "Jectan"),
     [("GENUIT", "Jectan", filho, g_ini, g,
       dict(_SEXO_JECTAN, **_anc("Genesis 10:26", "Qui Jectan genuit"),
            **_fecho("Genesis 10:29", "omnes isti, filii Jectan")))
      for g, filho, g_ini in (("f1", "Aduram", "f1"), ("f2", "Uzal", "f1"), ("f3", "Decla", "f1"),
                              ("f4", "Ebal@Gen10:28", "f4"), ("f5", "Abimael", "f4"), ("f6", "Saba@Gen10:28", "f4"),
                              ("f7", "Ophir", "f7"), ("f8", "Hevila@Gen10:29", "f7"), ("f9", "Jobab", "f7"))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Passo 5 — 25:3-4, netos de Cetura (dúvidas 10 e 11): «Filii Dadan fuerunt Assurim, et Latusim, et Loomin» e «ex Madian
# ortus est Epha, et Opher, et Henoch, et Abida, et Eldaa» -> FILIUS_DE, SEM genitor (o texto não diz o sexo de
# Madian; nas listas, como nas demais, vazio). «omnes hi filii Ceturæ» = descendentes (são netos): fica como fecho na
# aresta, sem FILIUS_DE Cetura.
MOLDES += [
    (_rx("Filii", r"(?P<d>Dadan)", "fuerunt", r"(?P<f1>Assurim),", "et", r"(?P<f2>Latusim),", "et", r"(?P<f3>Loomin)\."),
     _lista("FILIUS_DE", "Dadan@Gen25:3", [("f1", "Assurim", None), ("f2", "Latusim", None), ("f3", "Loomin", None)],
            comuns={"forma": "Filii Dadan fuerunt"})),
    (_rx("At", "vero", r"(?P<ex>ex)", r"(?P<m>Madian)", "ortus", "est", r"(?P<f1>Epha),", "et", r"(?P<f2>Opher),", "et",
         r"(?P<f3>Henoch),", "et", r"(?P<f4>Abida),", "et", r"(?P<f5>Eldaa):", "omnes", "hi", "filii", rf"Cetur{AE}"),
     _lista("FILIUS_DE", "Madian", [("f1", "Epha", "ex"), ("f2", "Opher", "ex"), ("f3", "Henoch@Gen25:4", "ex"),
                                    ("f4", "Abida", "ex"), ("f5", "Eldaa", "ex")],
            comuns=dict({"forma": "ex … ortus est"},
                        **_fecho("Genesis 25:4", "omnes hi filii Ceturæ"),
                        nota_fecho="«filii Ceturæ» = descendentes (netos, filhos de Madian); sem FILIUS_DE Cetura"))),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Passo 6 — Caim, Adão, Seth, Lameque e Noé (dúvidas 1, 3, 13, 14 e 15).
#   4:1-2   «Adam vero cognovit uxorem suam Hevam, quæ concepit et peperit Cain» -> Cain FILIUS_DE Adam (pai = sujeito de
#           «cognovit»); 4:2 «Rursumque peperit fratrem ejus Abel» -> Abel FILIUS_DE Adam e Abel FRATER_DE Cain (âncora 4:1)
#   4:17    «Cognovit autem Cain uxorem suam, quæ concepit, et peperit Henoch» -> Henoch@Gen4:17 FILIUS_DE Cain (mãe sem
#           nome: sem PEPERIT, D2)
#   4:20-21 «Genuitque Ada Jabel» -> Ada@Gen4:19 GENUIT Jabel (sexo_genitor feminino, 4:19 «uxores»); «Et nomen fratris
#           ejus Jubal» -> Jubal FRATER_DE Jabel (âncora 4:20). Jubal FILIUS_DE Ada e Lamech pai dos quatro: NÃO (dúvida 1)
#   4:25    Heva PEPERIT Seth e Heva NOMINAVIT Seth: «uxorem suam» de Adam = Heva pela âncora 4:1 «uxorem suam Hevam»
#   4:26    Seth NOMINAVIT Enos («quem vocavit Enos»: o único agente possível no versículo)
#   5:29    Lamech@Gen5:25 NOMINAVIT Noe (sujeito em 5:28, âncora)
#   5:31    Noe GENUIT Sem, Cham, Japheth («Noë vero cum quingentorum esset annorum, genuit …»): lista com idade = evento
#           coordenado (EVENTOS_COORDENADOS, como Thare 11:26), sem idade_ao_gerar nas arestas; 6:10 «Et genuit tres
#           filios, Sem, Cham et Japheth» = 2ª ocorrência, âncora 6:9 «Noë vir justus».
_ANCORA_4_1 = _anc("Genesis 4:1", "Adam vero cognovit uxorem suam Hevam")
_SEXO_NOE = {"sexo_genitor": "masculino", "sexo_genitor_referencia": "Genesis 6:9",
             "sexo_genitor_evidencia": "Noë vir justus"}
_EVENTO_NOE = "GENUIT|Genesis 5:31|Noe"
MOLDES += [
    (_rx("Adam", "vero", "cognovit", "uxorem", "suam", "Hevam,", rf"qu{AE}", "concepit", "et", "peperit",
         r"(?P<c>Cain)\b"),
     [("FILIUS_DE", "Cain", "Adam", None, "c", {"genitor": "pai", "forma": "cognovit uxorem suam … peperit"})]),
    (_rx(r"(?P<r>Rursumque)", "peperit", "fratrem", "ejus", r"(?P<a>Abel)\."),
     [("FILIUS_DE", "Abel", "Adam", "r", "a", dict({"genitor": "pai", "forma": "peperit fratrem ejus"}, **_ANCORA_4_1)),
      ("FRATER_DE", "Abel", "Cain", "r", "a",
       dict({"forma": "fratrem ejus"}, **_anc("Genesis 4:1", "quæ concepit et peperit Cain")))]),
    (_rx("Cognovit", "autem", "Cain", "uxorem", "suam,", rf"qu{AE}", "concepit,", "et", "peperit", r"(?P<h>Henoch):"),
     [("FILIUS_DE", "Henoch@Gen4:17", "Cain", None, "h", {"genitor": "pai", "forma": "cognovit uxorem suam … peperit"})]),
    (_rx(r"(?P<g>Genuitque)", r"(?P<a>Ada)", r"(?P<j>Jabel),", "qui", "fuit", "pater"),
     [("GENUIT", "Ada@Gen4:19", "Jabel", "g", "j",
       {"sexo_genitor": "feminino", "sexo_genitor_referencia": "Genesis 4:19",
        "sexo_genitor_evidencia": "Qui accepit duas uxores, nomen uni Ada"})]),
    (_rx(r"(?P<e>Et)", "nomen", "fratris", "ejus", r"(?P<j>Jubal):"),
     [("FRATER_DE", "Jubal", "Jabel", "e", "j", dict({"forma": "nomen fratris ejus"},
                                                    **_anc("Genesis 4:20", "Genuitque Ada Jabel")))]),
    (_rx(r"(?P<c>Cognovit)", "quoque", "adhuc", "Adam", "uxorem", "suam:", "et", "peperit", "filium,", "vocavitque",
         "nomen", "ejus", r"(?P<s>Seth),"),
     [("PEPERIT", "Heva", "Seth", "c", "s", dict({"forma": "uxorem suam"}, **_ANCORA_4_1)),
      ("NOMINAVIT", "Heva", "Seth", "c", "s", dict({"forma": "vocavitque nomen ejus", "sujeito_eliptico": "Heva (a mãe)"},
                                                  **_ANCORA_4_1))]),
    (_rx("Sed", "et", r"(?P<s>Seth)", "natus", "est", "filius,", "quem", "vocavit", r"(?P<e>Enos):"),
     [("NOMINAVIT", "Seth", "Enos", "s", "e", {"forma": "quem vocavit"})]),
    (_rx("Vixit", "autem", "Lamech", "centum", "octoginta", "duobus", "annis,", "et", "genuit", "filium:", "29",
         r"(?P<v>vocavitque)", "nomen", "ejus", r"(?P<n>No[eë]),"),
     [("NOMINAVIT", "Lamech@Gen5:25", "Noe", "v", "n",
       dict({"forma": "vocavitque nomen ejus"},
            **_anc("Genesis 5:28", "Vixit autem Lamech centum octoginta duobus annis, et genuit filium")))]),
    (_rx(r"(?P<n>No[eë])", "vero", "cum", "quingentorum", "esset", "annorum,", "genuit", r"(?P<s>Sem),", r"(?P<c>Cham)",
         "et", r"(?P<j>Japheth)\."),
     [("GENUIT", "Noe", filho, "n", g, dict(_SEXO_NOE, evento_coordenado=_EVENTO_NOE))
      for g, filho in (("s", "Sem"), ("c", "Cham"), ("j", "Japheth"))]),
    (_rx(r"(?P<e>Et)", "genuit", "tres", "filios,", r"(?P<s>Sem),", r"(?P<c>Cham)", "et", r"(?P<j>Japheth)\."),
     [("GENUIT", "Noe", filho, "e", g, dict(_SEXO_NOE, **_anc("Genesis 6:9", "Noë vir justus")))
      for g, filho in (("s", "Sem"), ("c", "Cham"), ("j", "Japheth"))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Eventos coordenados por molde explícito (mesmo registro de genuit_deterministic.derive_evento_coordenado): a idade
# dita uma vez para a geração coordenada; não vai para as arestas.
EVENTOS_COORDENADOS = [
    (_rx(r"(?P<i>No[eë])", "vero", "cum", "quingentorum", "esset", "annorum,", "genuit", "Sem,", "Cham", "et",
         r"(?P<f>Japheth)\."),
     {"id": _EVENTO_NOE, "tipo": "GENUIT", "sujeito": "Noe", "objetos": ["Sem", "Cham", "Japheth"],
      "nota": {"idade_ao_gerar": 500, "idade_ao_gerar_numeral": "quingentorum"},
      "observacao": "idade dita uma vez para a geração coordenada; não é atribuída a cada aresta",
      "referencia_versiculo": "Genesis 5:31"}),
]


def extract_eventos_coordenados(texto):
    """Registros de evento coordenado dos moldes explícitos, com a evidência literal do molde."""
    saida = []
    for molde, registro in EVENTOS_COORDENADOS:
        for m in molde.finditer(texto or ""):
            saida.append(dict(registro, evidence=texto[m.start("i"):m.end("f")].strip()))
    return saida

# Passo 7 — 19:36-38, Moab e Ammon (dúvida 7): «Conceperunt ergo duæ filiæ Lot de patre suo» (âncora) + «Peperitque major
# filium, et vocavit nomen ejus Moab» / «Minor quoque peperit filium, et vocavit nomen ejus Ammon» -> FILIUS_DE Lot
# (genitor "pai"). As mães (as filhas de Lot) não têm nome nem nó (D2): só o atributo mae_literal na aresta, sem PEPERIT
# e sem NOMINAVIT. «ipse est pater Moabitarum/Ammonitarum» -> PATER_GENTIS, no passo 10.
_ANCORA_19_36 = _anc("Genesis 19:36", "Conceperunt ergo duæ filiæ Lot de patre suo")
MOLDES += [
    (_rx(r"(?P<p>Peperitque)", "major", "filium,", "et", "vocavit", "nomen", "ejus", r"(?P<m>Moab):"),
     [("FILIUS_DE", "Moab", "Lot", "p", "m",
       dict({"genitor": "pai", "mae_literal": "major", "nota_mae": "a filha mais velha de Lot, sem nome no texto"},
            **_ANCORA_19_36))]),
    (_rx(r"(?P<p>Minor)", "quoque", "peperit", "filium,", "et", "vocavit", "nomen", "ejus", r"(?P<a>Ammon),"),
     [("FILIUS_DE", "Ammon", "Lot", "p", "a",
       dict({"genitor": "pai", "mae_literal": "minor", "nota_mae": "a filha mais nova de Lot, sem nome no texto"},
            **_ANCORA_19_36))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Passo 8 — filhos de Jacó e Benjamin (dúvidas 16 e 17, com o ajuste do usuário na 17).
#   35:22-26  cabeçalho «Erant autem filii Jacob duodecim» + listas «Filii Liæ: …», «Filii Rachel: …», «Filii Balæ
#             ancillæ Rachelis: …», «Filii Zelphæ ancillæ Liæ: …» + fecho «hi sunt filii Jacob» -> os 12 FILIUS_DE Jacob
#             (genitor "pai"); a evidência de cada item é a da sua lista (o versículo), Jacob pela âncora/fecho.
#   46:19     «Filii Rachel uxoris Jacob: Joseph et Benjamin» (fecho 46:22 «Hi filii Rachel quos genuit Jacob»).
#             46:18 e 46:25 («hos genuit Jacob»: os nomes estão em versículos de outro chunk e «hos» inclui os netos) não
#             viram ocorrência.
#   35:16-18  Rachel PEPERIT Benjamin («cum parturiret Rachel», âncora 35:16); Jacob NOMINAVIT Benjamin («pater vero
#             appellavit eum Benjamin»: «pater» = Jacob pela lista 35:24 «Filii Rachel: Joseph et Benjamin» com o fecho
#             35:26 «hi sunt filii Jacob», mesmo capítulo — decisão do usuário); atributo nome_dado «Benomi» (agente
#             Rachel, sentido literal «Filius doloris mei»).
_CABECALHO_JACO = _anc("Genesis 35:22", "Erant autem filii Jacob duodecim")
_FECHO_JACO = _fecho("Genesis 35:26", "hi sunt filii Jacob")
MOLDES += [
    (_rx("Erant", "autem", "filii", "Jacob", "duodecim.", "23", r"(?P<l>Filii)", rf"Li{AE}:", "primogenitus",
         r"(?P<f1>Ruben),", "et", r"(?P<f2>Simeon),", "et", r"(?P<f3>Levi),", "et", r"(?P<f4>Judas),", "et",
         r"(?P<f5>Issachar),", "et", r"(?P<f6>Zabulon)\.", "24", r"(?P<r>Filii)", "Rachel:", r"(?P<f7>Joseph)", "et",
         r"(?P<f8>Benjamin)\."),
     _lista("FILIUS_DE", "Jacob",
            [("f1", "Ruben", "l"), ("f2", "Simeon", "l"), ("f3", "Levi", "l"), ("f4", "Juda", "l"),
             ("f5", "Issachar", "l"), ("f6", "Zabulon", "l"), ("f7", "Joseph", "r"), ("f8", "Benjamin", "r")],
            comuns=dict({"genitor": "pai"}, **_CABECALHO_JACO, **_FECHO_JACO),
            por_item={"Ruben": {"qualificador": "primogenitus"}})),
    (_rx(r"(?P<b>Filii)", rf"Bal{AE}", rf"ancill{AE}", "Rachelis:", r"(?P<f1>Dan)", "et", r"(?P<f2>Nephthali)\.", "26",
         r"(?P<z>Filii)", rf"Zelph{AE}", rf"ancill{AE}", rf"Li{AE}:", r"(?P<f3>Gad)", "et", r"(?P<f4>Aser):", "hi", "sunt",
         "filii", r"(?P<j>Jacob)"),
     _lista("FILIUS_DE", "Jacob", [("f1", "Dan", "b"), ("f2", "Nephthali", "b")],
            comuns=dict({"genitor": "pai"}, **_anc("Genesis 35:26", "hi sunt filii Jacob"), **_FECHO_JACO))
     + [("FILIUS_DE", filho, "Jacob", "z", "j", dict({"genitor": "pai"}, **_FECHO_JACO)) for filho in ("Gad", "Aser")]),
    (_rx(r"(?P<r>Filii)", "Rachel", "uxoris", r"(?P<j>Jacob):", r"(?P<f1>Joseph)", "et", r"(?P<f2>Benjamin)\."),
     _lista("FILIUS_DE", "Jacob", [("f1", "Joseph", "r"), ("f2", "Benjamin", "r")],
            comuns=dict({"genitor": "pai", "forma": "Filii Rachel uxoris Jacob"},
                        **_fecho("Genesis 46:22", "Hi filii Rachel quos genuit Jacob")))),
    (_rx(r"(?P<e>Egrediente)", "autem", "anima", rf"pr{AE}", "dolore,", "et", "imminente", "jam", "morte,", "vocavit",
         "nomen", "filii", "sui", "Benomi,", "id", "est,", "Filius", "doloris", "mei:", r"(?P<p>pater)", "vero",
         "appellavit", "eum", r"(?P<b>Benjamin),"),
     [("PEPERIT", "Rachel", "Benjamin", "e", "b",
       dict({"forma": "cum parturiret … vocavit nomen filii sui"}, **_anc("Genesis 35:16", "cum parturiret Rachel"))),
      ("NOMINAVIT", "Jacob", "Benjamin", "p", "b",
       dict({"forma": "pater vero appellavit eum", "referencia_lista": "Genesis 35:24",
             "evidencia_lista": "Filii Rachel: Joseph et Benjamin"},
            **_anc("Genesis 35:26", "hi sunt filii Jacob")))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

ATRIBUTOS += [
    (_rx(r"(?P<v>vocavit)", "nomen", "filii", "sui", "Benomi,", "id", "est,", "Filius", "doloris", r"(?P<f>mei):", "pater",
         "vero", "appellavit", "eum", "Benjamin"),
     [("Benjamin", "nome_dado", "Benomi", "v", "f",
       {"detalhes": {"agente": "Rachel", "sentido_literal": "Filius doloris mei",
                     "nota": "nome dado pela mãe ao morrer; o pai o chamou Benjamin («id est, Filius dextræ»)",
                     "ancora_referencia": "Genesis 35:16", "ancora_evidencia": "cum parturiret Rachel"}})]),
]

# Passo 9 — 10:13-14, Mesraim (dúvida 5): a lista de «At vero Mesraim genuit Ludim, et Anamim et Laabim, Nephthuim» (10:13,
# já capturada) continua em 10:14 «et Phetrusim, et Chasluim» -> GENUIT, âncora 10:13; os plurais em -im seguem persona
# (tipo do molde, como os de 10:13). «de quibus egressi sunt Philisthiim et Caphtorim» fica fora (relativa sem dizer de
# qual dos filhos).
MOLDES += [
    (_rx("At", "vero", "Mesraim", "genuit", "Ludim,", "et", "Anamim", "et", "Laabim,", "Nephthuim,", "14", "et",
         r"(?P<f1>Phetrusim),", "et", r"(?P<f2>Chasluim):"),
     [("GENUIT", "Mesraim", filho, "f1", g,
       dict({"sexo_genitor": "masculino", "sexo_genitor_referencia": "Genesis 10:6",
             "sexo_genitor_evidencia": "Filii autem Cham: Chus, et Mesraim"},
            **_anc("Genesis 10:13", "At vero Mesraim genuit")))
      for g, filho in (("f1", "Phetrusim"), ("f2", "Chasluim"))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Passo 10 — PATER_GENTIS (tipo novo, decisão do usuário, 2026-11-20, dúvida 4, opção B): antepassado (pessoa) -> povo
# (gens), com o verbo literal em `verbos`. GENUIT continua só pessoa -> pessoa.
#   10:15-18  «Chanaan autem genuit Sidonem primogenitum suum. Hethæum, et Jebusæum, …, et Amathæum» — os gentílicos
#             no acusativo, objetos do mesmo «genuit» (Sidon já é GENUIT); 10:17-18 está em outro chunk: âncora 10:15.
#   19:37-38  «ipse est pater Moabitarum / Ammonitarum»
#   22:21     «Camuel patrem Syrorum»
_ANCORA_10_15 = _anc("Genesis 10:15", "Chanaan autem genuit Sidonem primogenitum suum")
_GENUIT_POVO = {"verbos": ["genuit"], "forma": "genuit (acusativo do gentílico)"}
MOLDES += [
    (_rx(r"(?P<c>Chanaan)", "autem", "genuit", "Sidonem", "primogenitum", "suum.", rf"(?P<p1>Heth{AE}um),", "16", "et",
         rf"(?P<p2>Jebus{AE}um),", "et", rf"(?P<p3>Amorrh{AE}um),", rf"(?P<p4>Gerges{AE}um),"),
     [("PATER_GENTIS", "Chanaan", "Hethæi", None, "p1", dict(_GENUIT_POVO))]
     + [("PATER_GENTIS", "Chanaan", povo, "p2", g, dict(_GENUIT_POVO, **_ANCORA_10_15))
        for g, povo in (("p2", "Jebusæi"), ("p3", "Amorrhæi"), ("p4", "Gergesæi"))]),
    (_rx(rf"(?P<p5>Hev{AE}um),", "et", rf"(?P<p6>Arac{AE}um):", rf"(?P<p7>Sin{AE}um),", "18", "et", r"(?P<p8>Aradium),",
         rf"(?P<p9>Samar{AE}um),", "et", rf"(?P<p10>Amath{AE}um):", "et", "post", rf"h{AE}c", "disseminati", "sunt",
         "populi", rf"Chanan{AE}orum"),
     [("PATER_GENTIS", "Chanaan", povo, g_ini, g, dict(_GENUIT_POVO, **_ANCORA_10_15))
      for g, povo, g_ini in (("p5", "Hevæi", "p5"), ("p6", "Aracæi", "p5"), ("p7", "Sinæi", "p5"),
                             ("p8", "Aradii", "p8"), ("p9", "Samaræi", "p8"), ("p10", "Amathæi", "p8"))]),
    (_rx("vocavit", "nomen", "ejus", r"(?P<m>Moab):", "ipse", "est", "pater", r"(?P<p>Moabitarum)"),
     [("PATER_GENTIS", "Moab", "Moabitae", "m", "p", {"verbos": ["pater"], "forma": "ipse est pater"})]),
    (_rx("vocavit", "nomen", "ejus", r"(?P<a>Ammon),", "id", "est,", "Filius", "populi", "mei:", "ipse", "est", "pater",
         r"(?P<p>Ammonitarum)"),
     [("PATER_GENTIS", "Ammon", "Ammonitae", "a", "p", {"verbos": ["pater"], "forma": "ipse est pater"})]),
    (_rx(r"(?P<c>Camuel)", "patrem", r"(?P<s>Syrorum)"),
     [("PATER_GENTIS", "Camuel", "Syri", "c", "s", {"verbos": ["patrem"], "forma": "patrem"})]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# ---------------------------------------------------------------------------------------------------------------
# Irmandade só em FALA (decisão D-V5 do usuário, 2026-11-24, sobre PROPOSTA_VERIFICACAO.md, opção a): SOROR_DE em
# fala_humana, com o falante, como 14:19 (Melquisedeque) e 49:31 (Jacó). NUNCA fato: a narração dá Sara/Rebeca como
# esposas (11:29, 20:2 «de Sara uxore suo», 26:8 «cum Rebecca uxore sua»). Forma do nome pela passagem (Sarai/Abram
# antes de 17:5/17:15). 12:13 é pedido («Dic … quod soror mea sis»); 26:7 é desmentida pela narração em 26:9.
_FALA_ABRAO = {"_modalidade": "fala_humana", "falante": "Abram"}
_FALA_ABRAAO = {"_modalidade": "fala_humana", "falante": "Abraham"}
_FALA_ISAAC = {"_modalidade": "fala_humana", "falante": "Isaac"}
MOLDES += [
    # 12:13 (Abram fala a Sarai em 12:11 «dixit Sarai uxori suæ»; Abram nomeado em 12:10)
    (_rx("Dic", "ergo,", "obsecro", "te,", r"(?P<s>quod\s+soror\s+mea\s+sis)\b"),
     [("SOROR_DE", "Sarai", "Abram", "s", "s",
       dict(_FALA_ABRAO, forma="quod soror mea sis", tipo_fala="pedido (dize que és minha irmã)",
            **_anc("Genesis 12:10", "descenditque Abram in Ægyptum")))]),
    # 20:2 (Abraham nomeado em 20:1 «Profectus inde Abraham»)
    (_rx("Dixitque", "de", r"(?P<s>Sara)", "uxore", "suo:", "Soror", "mea", r"(?P<e>est)\b"),
     [("SOROR_DE", "Sara", "Abraham", "s", "e", dict(_FALA_ABRAAO, forma="Soror mea est"))]),
    # 20:12 (resposta de Abraham, 20:11 «Respondit Abraham»; Sara pela âncora 20:2)
    (_rx("alias", "autem", "et", r"(?P<s>vere\s+soror\s+mea\s+est,)", "filia", "patris", "mei,", "et", "non", "filia",
         "matris", rf"(?P<e>me{AE})"),
     [("SOROR_DE", "Sara", "Abraham", "s", "e",
       dict(_FALA_ABRAAO, forma="vere soror mea est, filia patris mei, et non filia matris meæ",
            **_anc("Genesis 20:2", "Dixitque de Sara uxore suo")))]),
    # 26:7 (Isaac nomeado em 26:6; Rebecca em 26:8); a narração desmente em 26:9
    (_rx("super", "uxore", "sua,", "respondit:", r"(?P<s>Soror\s+mea\s+est)\b"),
     [("SOROR_DE", "Rebecca", "Isaac", "s", "s",
       dict(_FALA_ISAAC, forma="Soror mea est", referencia_contestacao="Genesis 26:9",
            evidencia_contestacao="cur mentitus es eam sororem tuam esse?",
            **_anc("Genesis 26:8", "vidit eum jocantem cum Rebecca uxore sua")))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# ---------------------------------------------------------------------------------------------------------------
# Gn 14 (decisões do usuário, 2026-11-26, sobre REVISAO_GN14.md; ordem da seção 9).
# Passo 2 — REX_DE dos reis de 14:1-2, com a 2ª ocorrência dos quatro reis do leste em 14:9 (outro chunk: 14:9-16).
# Só o nome COLADO ao título: «X rex Y» (14:1, nominativo) e «X regem Y» (14:2 depois de «contra»; 14:9 depois de
# «adversus»). Destinos pelo léxico (Senaar/Sennaar -> Sennaar, Ponti -> Pontus, Elamitarum -> Elamitae, Sodomorum ->
# Sodoma, Gomorrhæ -> Gomorrha, Adamæ -> Adama). Fora: «Thadal rex gentium» (dúvida 2: só o atributo `papel`, em
# tools/papel_deterministic.py), «regem Balæ, ipsa est Segor» (rei sem nome, dúvida 3) e os «rex Sodomorum» sem nome
# de 14:8, 14:10, 14:17 e 14:21 (dúvida 1: não ligar a Bara). A forma latina literal vai na aresta (`forma`).
MOLDES += [
    (_rx("ut", r"(?P<a>Amraphel)", "rex", r"(?P<s>Senaar),", "et", r"(?P<r>Arioch)", "rex", r"(?P<p>Ponti),", "et",
         r"(?P<c>Chodorlahomor)", "rex", r"(?P<e>Elamitarum),", "et", "Thadal", "rex", "gentium"),
     [("REX_DE", "Amraphel", "Sennaar", "a", "s", {"forma": "rex Senaar"}),
      ("REX_DE", "Arioch", "Pontus", "r", "p", {"forma": "rex Ponti"}),
      ("REX_DE", "Chodorlahomor", "Elamitae", "c", "e", {"forma": "rex Elamitarum"})]),
    (_rx("inirent", "bellum", "contra", r"(?P<b>Bara)", "regem", r"(?P<so>Sodomorum),", "et", "contra", r"(?P<be>Bersa)",
         "regem", rf"(?P<g>Gomorrh{AE}),", "et", "contra", r"(?P<sn>Sennaab)", "regem", rf"(?P<ad>Adam{AE}),", "et",
         "contra", r"(?P<sm>Semeber)", "regem", r"(?P<sb>Seboim),"),
     [("REX_DE", "Bara", "Sodoma", "b", "so", {"forma": "regem Sodomorum"}),
      ("REX_DE", "Bersa", "Gomorrha", "be", "g", {"forma": "regem Gomorrhæ"}),
      ("REX_DE", "Sennaab", "Adama", "sn", "ad", {"forma": "regem Adamæ"}),
      ("REX_DE", "Semeber", "Seboim", "sm", "sb", {"forma": "regem Seboim"})]),
    (_rx("scilicet", "adversus", r"(?P<c>Chodorlahomor)", "regem", r"(?P<e>Elamitarum),", "et", "Thadal", "regem",
         "Gentium,", "et", r"(?P<a>Amraphel)", "regem", r"(?P<s>Sennaar),", "et", r"(?P<r>Arioch)", "regem",
         r"(?P<p>Ponti):"),
     [("REX_DE", "Chodorlahomor", "Elamitae", "c", "e", {"forma": "regem Elamitarum"}),
      ("REX_DE", "Amraphel", "Sennaar", "a", "s", {"forma": "regem Sennaar"}),
      ("REX_DE", "Arioch", "Pontus", "r", "p", {"forma": "regem Ponti"})]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Gn 14, passo 3 — 14:18 «At vero Melchisedech rex Salem, proferens panem et vinum, erat enim sacerdos Dei altissimi»:
# Melchisedech REX_DE Salem (Salem só com a passagem 14:18; 33:18 não resolvido, dúvida 4b). O papel «sacerdos Dei
# altissimi» vai por tools/papel_deterministic.PAPEIS. A fala de 14:19 continua com o `falante` em texto (dúvida 10).
MOLDES += [
    (_rx("At", "vero", r"(?P<m>Melchisedech)", "rex", r"(?P<s>Salem),", "proferens", "panem"),
     [("REX_DE", "Melchisedech", "Salem", "m", "s", {"forma": "rex Salem"})]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# Gn 14, passo 4 — identificação de lugar «Bala, ipsa est Segor» (14:2) / «Balæ, quæ est Segor» (14:8): atributo
# `outro_nome` «Bala» no nó Segor (dúvida 3, opção A). Sem nó Bala-lugar (evita o homônimo com a serva de Raquel) e sem
# REX_DE do rei de Bala, que não tem nome (D2). Detalhes literais: a forma do texto e a identificação.
ATRIBUTOS += [
    (_rx("contraque", "regem", rf"(?P<b>Bal{AE}),", "ipsa", "est", r"(?P<s>Segor)\."),
     [("Segor", "outro_nome", "Bala", "b", "s",
       {"detalhes": {"forma_literal": "Balæ", "identificacao_literal": "ipsa est Segor"}})]),
    (_rx("necnon", "et", "rex", rf"(?P<b>Bal{AE}),", "quæ", "est", r"(?P<s>Segor):"),
     [("Segor", "outro_nome", "Bala", "b", "s",
       {"detalhes": {"forma_literal": "Balæ", "identificacao_literal": "quæ est Segor"}})]),
]

# Gn 14, passo 5 — 14:13 «nuntiavit Abram Hebræo, qui habitabat in convalle Mambre Amorrhæi, fratris Escol, et fratris
# Aner»: «fratris» no genitivo concorda com «Mambre Amorrhæi» (Abram está no dativo) -> Mambre@Gen14:13 FRATER_DE Escol
# e FRATER_DE Aner. Escol × Aner NÃO (seria dedução). Lot «fratrem suum» (14:14, 14:16) NÃO: «frater» em sentido amplo
# (14:12 «filium fratris Abram»; dúvida 7). Gentílicos (dúvida 8): atributo `gentilico` com o valor literal, sem
# relação com nó de povo.
MOLDES += [
    (_rx("in", "convalle", r"(?P<m>Mambre)", rf"Amorrh{AE}i,", "fratris", r"(?P<e>Escol),", "et", "fratris",
         r"(?P<a>Aner):"),
     [("FRATER_DE", "Mambre@Gen14:13", "Escol", "m", "e", {"forma": "fratris"}),
      ("FRATER_DE", "Mambre@Gen14:13", "Aner", "m", "a", {"forma": "fratris"})]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})
ATRIBUTOS += [
    (_rx("nuntiavit", r"(?P<a>Abram)", rf"(?P<h>Hebr{AE}o),", "qui", "habitabat"),
     [("Abram", "gentilico", "Hebræo", None, "h", {})]),   # evidência «nuntiavit Abram Hebræo» (3 palavras)
    (_rx("in", "convalle", r"(?P<m>Mambre)", rf"(?P<g>Amorrh{AE}i),", "fratris", "Escol"),
     [("Mambre@Gen14:13", "gentilico", "Amorrhæi", None, "g", {})]),   # «in convalle Mambre Amorrhæi»
]

# Gn 14, passo 6 — residência em oração relativa (dúvida 9), só como OCORRÊNCIA NOVA de relações já narradas (13:12 Lot
# em Sodoma; 13:18 Abram junto ao vale de Mambre). O detector de residência continua recusando relativas em geral.
#   14:13 «Abram Hebræo, qui habitabat in convalle Mambre» (antecedente imediato de «qui»)
#   14:12 «Lot, et substantiam ejus, filium fratris Abram, qui habitabat in Sodomis» (antecedente = Lot, antes do aposto)
# Fora: 14:7 «Amorrhæum, qui habitabat in Asasonthamar» (sujeito é povo; HABITAVIT_IN é pessoa -> lugar).
MOLDES += [
    (_rx("nuntiavit", r"(?P<a>Abram)", rf"Hebr{AE}o,", "qui", "habitabat", "in", r"(?P<c>convalle\s+Mambre)"),
     [("HABITAVIT_IN", "Abram", "ConvallisMambre", "a", "c", {})]),
    (_rx("necnon", "et", r"(?P<l>Lot),", "et", "substantiam", "ejus,", "filium", "fratris", "Abram,", "qui", "habitabat",
         "in", r"(?P<s>Sodomis)\."),
     [("HABITAVIT_IN", "Lot", "Sodoma", "l", "s", {})]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})

# ---------------------------------------------------------------------------------------------------------------
# v20 (mudanças aprovadas pelo usuário, 2026-12-17). Nada mais muda no grafo.
# (a) 34:7 «violata filia Jacob»: Dina FILIA_DE Jacob, narrada; o nome de Dina vem da âncora 34:1 «Dina filia Liæ».
# (b) 10:26 «Qui Jectan genuit Elmodad, et Saleph, et Asarmoth, Jare»: o fecho de 10:29 «omnes isti, filii Jectan» como
#     apoio das 4 arestas GENUIT (mesma evidência do detector GENUIT; o molde só acrescenta o fecho).
# (c) morte por ação de outro, narrada (atributo `morte`, como as mortes do grafo): 4:8 Abel (morto por Cain, «in agro»)
#     e 34:26 Hemor e Siquém (mortos por Simeão e Levi, 34:25, na cidade em que entraram: «ingressi sunt urbem»).
#     Detalhes literais em chaves novas (agentes, agentes_literal, referencia_agentes, lugar_literal, referencia_lugar,
#     verbo, mortos_juntos): vão ao Neo4j (DETALHES_NO_NEO4J_POR_ATRIBUTO do pipeline); as mortes antigas não mudam.
MOLDES += [
    (_rx("violata", "filia", r"(?P<j>Jacob),", "rem", "illicitam"),
     [("FILIA_DE", "Dina", "Jacob", None, "j", _anc("Genesis 34:1", "Dina filia Liæ"))]),
    (_rx("Qui", r"(?P<j>Jectan)", "genuit", r"(?P<f1>Elmodad),", "et", r"(?P<f2>Saleph),", "et", r"(?P<f3>Asarmoth),",
         r"(?P<f4>Jare),"),
     [("GENUIT", "Jectan", filho, "j", g, dict(_SEXO_JECTAN, **_fecho("Genesis 10:29", "omnes isti, filii Jectan")))
      for g, filho in (("f1", "Elmodad"), ("f2", "Saleph"), ("f3", "Asarmoth"), ("f4", "Jare"))]),
]
TIPOS = sorted({item[0] for _, itens in MOLDES for item in itens})
_MORTE_ABEL = {"agentes": "Cain", "agentes_literal": "consurrexit Cain adversus fratrem suum Abel",
               "referencia_agentes": "Genesis 4:8", "lugar_literal": "in agro", "referencia_lugar": "Genesis 4:8",
               "verbo": "interfecit"}
_MORTE_SICHEM = {"agentes": "Simeon; Levi",
                 "agentes_literal": "duo filii Jacob, Simeon et Levi fratres Dinæ, gladiis, ingressi sunt urbem "
                                    "confidenter",
                 "referencia_agentes": "Genesis 34:25", "lugar_literal": "ingressi sunt urbem",
                 "referencia_lugar": "Genesis 34:25", "verbo": "necaverunt",
                 "mortos_juntos": "Hemor; Sichem@Gen33:19"}   # «Hemor et Sichem pariter necaverunt» (34:26)
ATRIBUTOS += [
    (_rx("Cumque", "essent", "in", "agro,", "consurrexit", "Cain", "adversus", "fratrem", "suum", "Abel,", "et",
         r"(?P<m>interfecit\s+eum)\."),
     [("Abel", "morte", True, None, "m", {"detalhes": _MORTE_ABEL})]),
    (_rx(r"(?P<h>Hemor)", "et", r"(?P<s>Sichem)", "pariter", r"(?P<m>necaverunt),"),
     [("Hemor", "morte", True, None, "m", {"detalhes": _MORTE_SICHEM}),
      ("Sichem@Gen33:19", "morte", True, None, "m", {"detalhes": _MORTE_SICHEM})]),
]
