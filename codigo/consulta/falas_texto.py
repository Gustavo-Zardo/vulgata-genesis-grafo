"""Fala × narração nos trechos dos perfis de pessoa, POR CÓDIGO (pedido do usuário, 2026-12-04, revisão da Pipe
0.1.119265: «os trechos onde X aparece (busca)» vinham sem marca; 45:3 «Ego sum Joseph» é fala de José, 48:21 «En ego
morior…» é fala de Jacob depois da introdução narrada «Et ait ad Joseph filium suum»).

Cada versículo vira uma lista de partes [(tipo, texto, falante)] — tipo "narração" ou "fala" — que, juntas, reproduzem
o versículo literal (nada é reescrito; só cortado):
- INTRODUÇÃO DE FALA no versículo (verbo de fala, também com «-que», até o «:»): a parte até o «:» é narração; o resto
  é fala até o fim do versículo. A volta da narração no mesmo versículo NÃO é adivinhada (o texto não marca o fim da
  fala): só por RETOMADAS, tabela explícita conferida no texto (45:3, 48:20, 30:11…).
- sem introdução, com marca de 1ª/2ª pessoa (a lista de tools/modalidade_texto.MARCADORES): o versículo inteiro é fala.
- dentro de um DISCURSO da tabela explícita (bênçãos e poemas sem marca no versículo: 49:2-27 Jacob, 4:23-24 Lamec…):
  fala do falante da tabela.
- senão: narração.
FALANTE: o nome logo junto do verbo de fala na introdução («locutus est Joseph», «Dixitque Rachel»), resolvido para um
nó de pessoa pelo chamador; senão FALANTES (tabela explícita por versículo, com a âncora literal que diz quem fala:
30:11 Lia, 30:9); senão «falante não identificado pelo código». Nunca o personagem «mais próximo».
"""

import re

VERBOS_FALA = (r"dixit|dixerunt|dixitque|dixeruntque|ait|aitque|aiunt|inquit|respondit|responditque|responderunt|"
               r"responderuntque|dicens|dicentes|dicentem|dicerent|dicito|locutus|locutusque|locuti|clamavit|clamavitque|"
               # (2026-12-10, pedido do usuário) interrogare e flexões de 3ª pessoa (32:29 «Interrogavit eum Jacob:»);
               # 1ª/2ª pessoa (interrogavi, interrogasti) só ocorrem dentro de fala (44:19 Judá, 24:47): fora
               r"interrogavit|interrogavitque|interrogaverunt|interrogaveruntque|interrogans|interrogantes|"
               r"interrogabat|interrogabant|interrogare|"
               # (2026-12-20, pedido do usuário) «Addiditque Abram:» (15:3; única ocorrência com «:» em Gn 1–50)
               r"addiditque")
INTRO_FALA = re.compile(r"\b(?:" + VERBOS_FALA + r")\b[^:.;?!]*:", re.I)
MARCADORES = re.compile(
    r"\b(?:ego|mihi|me|meus|mea|meum|mei|meo|meam|meos|meas|meis|nos|nobis|noster|nostra|nostrum|"
    r"nostri|nostro|nostram|tu|tibi|te|tuus|tua|tuum|tui|tuo|tuam|tuos|tuas|tuis|vos|vobis|vester|"
    r"vestra|vestrum|vestri|vestro|mecum|tecum|nobiscum|vobiscum|"
    # (2026-12-25, pedido do usuário) possessivos que faltavam: 18:4 «lavate pedes vestros» saía como narração
    r"nostros|nostras|nostris|vestram|vestros|vestras|vestris)\b", re.I)
_CONECTIVOS = r"(?:autem|vero|ergo|igitur|enim|quoque|itaque)"
_NOME = r"([A-ZÆŒ][a-zæœëïü]+)"
# maiúsculas que não são nome (início de frase): não contam como falante
NAO_NOME = {"Et", "At", "Ad", "Sed", "Tunc", "Cui", "Qui", "Quæ", "Quod", "Quam", "Quibus", "Ille", "Illa", "Illi",
            "Hic", "Hæc", "Cumque", "Cum", "Ecce", "Igitur", "Itaque", "Rursum", "Porro"}

# discursos sem marca de fala em todos os versículos: (capítulo, primeiro, último) -> (falante exibido, ref da âncora,
# âncora literal). Lista explícita; conferida no texto por teste.
DISCURSOS = {
    (4, 23, 24): ("Lamec", "Genesis 4:23", "Dixitque Lamech uxoribus suis"),
    (9, 25, 27): ("Noé", "Genesis 9:24", "Evigilans autem Noë ex vino"),
    (49, 2, 27): ("Jacob", "Genesis 49:1", "Vocavit autem Jacob filios suos, et ait eis"),
    (49, 29, 31): ("Jacob", "Genesis 49:1", "Vocavit autem Jacob filios suos"),
}
# falante de cada ato de fala quando o nome não está colado ao verbo: ref -> (falante exibido, ref da âncora, âncora
# literal) para todos os atos do versículo, ou [por ato, na ordem; None = pelo verbo / não identificado]. (2026-12-17,
# pedido do usuário) a âncora contém o NOME do falante (ou o epíteto exibido, «o homem (vir)»): o versículo mais próximo
# ANTES da fala que o nomeia na narração (28:6 -> 28:5, 37:33 -> 37:13, 48:19-21 -> 48:15, 48:3-7 -> 48:10 (desde 2026-12-19, do mesmo diálogo), 49:29-31
# -> 49:1; 49:28 «in tribubus Israël» nomeia as tribos, não a pessoa); conferido por teste. Só onde o
# texto diz quem fala (a âncora é o trecho que o diz); conferida por teste. Sem entrada: «falante não identificado».
# (2026-12-10, pedido do usuário) entram 41:51-52 (José, âncora 41:50), 24:24 (Rebeca, 24:15), 32:27-28 (o homem
# que lutava com Jacob, 32:24 «vir»; sem identificar com Deus nem com anjo), 19:9 (os homens de Sodoma, 19:4 «viri
# civitatis»), 18:9 (os três homens, 18:2) e 18:10 (o Senhor POR DEDUÇÃO, só nomeado em 18:13; a modalidade não muda).
# Fica de fora 38:29 («mulier»: o texto não diz quem deu o nome). Depois (2026-12-10, 2º pedido): 41:51-52 «por
# dedução»; 18:9 «Ille respondit» = Abraão (18:6), 32:27 «Respondit: Jacob» = Jacob (ele se nomeia), 32:29
# «Interrogavit eum Jacob» = Jacob (a resposta do homem, 2º ato, segue sem falante: não foi pedida).
FALANTES = {
    "Genesis 3:9": ("Deus", "Genesis 3:9", "Vocavitque Dominus Deus Adam, et dixit ei"),
    "Genesis 3:22": ("Deus", "Genesis 3:21", "Fecit quoque Dominus Deus"),
    # (decisão do usuário, 2026-12-19, item a: pronome escrito com um só antecedente nomeado = fato) 4:9 «Qui respondit»
    # = Caim («ad Cain» no mesmo versículo); 30:31 «At ille ait» = Jacob, o interlocutor de Labão nomeado em 30:25
    "Genesis 4:9": [None, ("Caim", "Genesis 4:9", "Et ait Dominus ad Cain")],
    "Genesis 30:29": ("Jacob", "Genesis 30:25", "dixit Jacob socero suo"),   # (2026-12-19) «At ille respondit», regra (a)
    # (2026-12-19, pedido do usuário, C2) regra (a3) no MESMO versículo: a narração logo depois da fala nomeia quem a
    # pediu, «Quo jurante, adoravit Israël Deum»
    "Genesis 47:31": ("Jacob", "Genesis 47:31", "adoravit Israël Deum"),
    "Genesis 30:31": [None, ("Jacob", "Genesis 30:25", "dixit Jacob socero suo")],
    "Genesis 4:1": ("Eva", "Genesis 4:1", "uxorem suam Hevam, quæ concepit et peperit Cain, dicens"),
    # (decisão do usuário, 2026-12-19: descrição + um só nome no contexto = fato, com a âncora do nome; reverte o «por
    # dedução» do pedido de 2026-12-17) 4:25 «uxorem suam» = Eva, nomeada em 4:1
    "Genesis 4:25": ("Eva", "Genesis 4:1", "Adam vero cognovit uxorem suam Hevam"),
    "Genesis 5:29": ("Lamec", "Genesis 5:28", "Vixit autem Lamech centum octoginta duobus annis, et genuit filium"),
    "Genesis 6:7": ("Deus", "Genesis 6:5", "Videns autem Deus"),
    "Genesis 6:13": ("Deus", "Genesis 6:12", "Cumque vidisset Deus terram esse corruptam"),
    "Genesis 14:22": ("Abrão", "Genesis 14:21", "Dixit autem rex Sodomorum ad Abram"),
    "Genesis 14:23": ("Abrão", "Genesis 14:21", "Dixit autem rex Sodomorum ad Abram"),
    "Genesis 14:24": ("Abrão", "Genesis 14:21", "Dixit autem rex Sodomorum ad Abram"),
    "Genesis 15:1": ("Deus", "Genesis 15:1", "factus est sermo Domini ad Abram per visionem dicens"),
    "Genesis 16:10": ("o anjo do Senhor", "Genesis 16:9", "Dixitque ei angelus Domini"),
    "Genesis 16:11": ("o anjo do Senhor", "Genesis 16:9", "Dixitque ei angelus Domini"),
    "Genesis 17:18": ("Abraão", "Genesis 17:17", "Cecidit Abraham in faciem suam, et risit"),
    "Genesis 17:20": ("Deus", "Genesis 17:19", "Et ait Deus ad Abraham"),
    "Genesis 20:2": ("Abraão", "Genesis 20:1", "Profectus inde Abraham in terram australem"),
    "Genesis 20:3": ("Deus", "Genesis 20:3", "Venit autem Deus ad Abimelech per somnium nocte, et ait illi"),
    "Genesis 20:9": ("Abimelec", "Genesis 20:9", "Vocavit autem Abimelech etiam Abraham, et dixit ei"),
    "Genesis 21:10": ("Sara", "Genesis 21:9", "Cumque vidisset Sara filium Agar Ægyptiæ ludentem cum Isaac filio suo, "
                      "dixit ad Abraham"),
    "Genesis 21:17": ("o anjo de Deus", "Genesis 21:17", "vocavitque angelus Dei Agar de cælo, dicens"),
    "Genesis 22:2": ("Deus", "Genesis 22:1", "tentavit Deus Abraham, et dixit ad eum"),
    "Genesis 23:8": ("Abraão", "Genesis 23:7", "Surrexit Abraham"),
    "Genesis 23:13": ("Abraão", "Genesis 23:12", "Adoravit Abraham coram populo terræ"),
    "Genesis 24:51": ("Labão e Batuel", "Genesis 24:50", "Responderuntque Laban et Bathuel"),
    "Genesis 27:42": ("Rebeca", "Genesis 27:42", "Nuntiata sunt hæc Rebeccæ: quæ mittens et vocans Jacob filium suum, "
                      "dixit ad eum"),
    "Genesis 28:1": ("Isaac", "Genesis 28:1", "Vocavit itaque Isaac Jacob, et benedixit eum, præcepitque ei dicens"),
    "Genesis 28:2": ("Isaac", "Genesis 28:1", "Vocavit itaque Isaac Jacob, et benedixit eum, præcepitque ei dicens"),
    "Genesis 28:6": ("Isaac", "Genesis 28:5", "Cumque dimisisset eum Isaac"),
    "Genesis 29:18": ("Jacob", "Genesis 29:18", "Quam diligens Jacob, ait"),
    "Genesis 29:21": ("Jacob", "Genesis 29:20", "Servivit ergo Jacob pro Rachel septem annis"),
    "Genesis 29:32": ("Lia", "Genesis 29:31", "Videns autem Dominus quod despiceret Liam"),
    "Genesis 29:33": ("Lia", "Genesis 29:31", "Videns autem Dominus quod despiceret Liam"),
    "Genesis 29:34": ("Lia", "Genesis 29:31", "Videns autem Dominus quod despiceret Liam"),
    "Genesis 30:1": ("Raquel", "Genesis 30:1", "Cernens autem Rachel quod infecunda esset, invidit sorori suæ, et ait "
                     "marito suo"),
    "Genesis 30:3": ("Raquel", "Genesis 30:1", "Cernens autem Rachel quod infecunda esset"),
    # (decisão do usuário, 2026-12-19, refinamento da regra de identificação, item b) troca de sujeito sem sujeito escrito:
    # «por dedução», coerente com a nomeação «provavelmente Lia» de Gad
    "Genesis 30:11": ("Lia (por dedução: o sujeito de «dixit» não está escrito; Zelfa está no ablativo absoluto de "
                      "30:10)", "Genesis 30:9", "Sentiens Lia quod parere desiisset"),
    "Genesis 30:16": ("Lia", "Genesis 30:16", "egressa est in occursum ejus Lia, et Ad me, inquit"),
    "Genesis 30:18": ("Lia", "Genesis 30:16", "egressa est in occursum ejus Lia"),
    "Genesis 30:20": ("Lia", "Genesis 30:19", "Rursum Lia concipiens"),
    "Genesis 33:14": ("Jacob", "Genesis 33:13", "Dixitque Jacob"),
    "Genesis 34:4": ("Siquém", "Genesis 34:2", "Quam cum vidisset Sichem filius Hemor"),
    "Genesis 34:11": ("Siquém", "Genesis 34:11", "Sed et Sichem ad patrem et ad fratres ejus ait"),
    "Genesis 35:10": ("Deus", "Genesis 35:9", "Apparuit autem iterum Deus Jacob"),
    "Genesis 37:33": ("Jacob", "Genesis 37:13", "dixit ad eum Israël"),
    "Genesis 38:18": [None, ("Tamar", "Genesis 38:13", "Nuntiatumque est Thamar quod socer illius ascenderet")],
    "Genesis 38:26": ("Judá", "Genesis 38:24", "Dixitque Judas"),
    "Genesis 43:14": ("Jacob", "Genesis 43:11", "Igitur Israël pater eorum dixit ad eos"),
    "Genesis 45:3": ("José", "Genesis 45:1", "Non se poterat ultra cohibere Joseph"),
    # (decisão do usuário, 2026-12-19, item a3: falante nomeado pela narração no versículo seguinte do MESMO diálogo =
    # fato, com âncora nesse versículo; diferente de 18:10) quem chama = Deus (46:3); «Cui respondit» = Jacob, âncora
    # 46:1 «Profectusque Israël» (o sujeito da oração principal), não o vocativo dentro da fala
    "Genesis 46:2": [("Deus", "Genesis 46:3", "Ait illi Deus"), ("Jacob", "Genesis 46:1", "Profectusque Israël")],
    "Genesis 48:18": ("José", "Genesis 48:17", "Videns autem Joseph quod posuisset pater suus"),
    "Genesis 48:19": ("Jacob", "Genesis 48:15", "Benedixitque Jacob filiis Joseph"),
    "Genesis 48:20": ("Jacob", "Genesis 48:15", "Benedixitque Jacob filiis Joseph"),
    "Genesis 48:21": ("Jacob", "Genesis 48:15", "Benedixitque Jacob filiis Joseph"),
    "Genesis 49:1": ("Jacob", "Genesis 49:1", "Vocavit autem Jacob filios suos, et ait eis"),
    # (2026-12-10, pedido do usuário)
    "Genesis 18:9": [("os três homens", "Genesis 18:2", "apparuerunt ei tres viri"),
                     ("Abraão", "Genesis 18:6", "Festinavit Abraham in tabernaculum")],
    "Genesis 18:10": ("o Senhor (por dedução: o texto só o nomeia em Gn 18:13)", "Genesis 18:13",
                      "Dixit autem Dominus ad Abraham"),
    "Genesis 19:9": ("os homens de Sodoma", "Genesis 19:4", "viri civitatis vallaverunt domum"),
    "Genesis 24:24": ("Rebeca", "Genesis 24:15", "et ecce Rebecca egrediebatur"),
    "Genesis 32:27": [("o homem (vir)", "Genesis 32:24", "et ecce vir luctabatur cum eo"),
                      ("Jacob", "Genesis 32:27", "Quod nomen est tibi? Respondit: Jacob")],
    # (2026-12-20) a resposta (2º ato) é do homem a quem Jacob pergunta, o mesmo do diálogo de 32:24-28
    "Genesis 32:29": [("Jacob", "Genesis 32:29", "Interrogavit eum Jacob"),
                      ("o homem (vir)", "Genesis 32:24", "et ecce vir luctabatur cum eo")],
    "Genesis 32:28": ("o homem (vir)", "Genesis 32:24", "et ecce vir luctabatur cum eo"),
    # (2026-12-10) «por dedução», como 18:10, para concordar com a nomeação inferida (decisão de 2026-11-14)
    "Genesis 41:51": ("José (por dedução: 41:51 não traz o sujeito; 41:50 nomeia José)", "Genesis 41:50",
                      "Nati sunt autem Joseph filii duo"),
    "Genesis 41:52": ("José (por dedução: 41:52 não traz o sujeito; 41:50 nomeia José)", "Genesis 41:50",
                      "Nati sunt autem Joseph filii duo"),
    # (2026-12-20, pedido do usuário, itens 2, 4 e 5) falantes que a regra de identificação resolve sem dúvida:
    # (a) pronome/descrição com um só antecedente nomeado; (a2) o mesmo sujeito nomeado continua; nome escrito longe do
    # verbo. Âncora = o trecho que nomeia o falante (ou o epíteto exibido), conferido por teste.
    "Genesis 43:16": ("José", "Genesis 43:15", "steterunt coram Joseph"),                       # (a) «Quos cum ille»
    "Genesis 41:55": ("o faraó", "Genesis 41:55", "clamavit populus ad Pharaonem"),              # (a) «Quibus ille»
    "Genesis 43:23": ("o despenseiro (dispensator)", "Genesis 43:19", "accedentes ad dispensatorem domus"),   # (a)
    "Genesis 12:7": ("Deus", "Genesis 12:7", "Apparuit autem Dominus Abram, et dixit ei"),
    "Genesis 16:6": ("Abrão", "Genesis 16:6", "Cui respondens Abram"),
    "Genesis 16:8": [("o anjo do Senhor", "Genesis 16:7", "Cumque invenisset eam angelus Domini"), None],   # (a2)
    "Genesis 17:9": ("Deus", "Genesis 17:9", "Dixit iterum Deus ad Abraham"),
    "Genesis 17:17": ("Abraão", "Genesis 17:17", "Cecidit Abraham in faciem suam, et risit"),
    "Genesis 17:21": ("Deus", "Genesis 17:19", "Et ait Deus ad Abraham"),                       # continuação
    "Genesis 18:6": ("Abraão", "Genesis 18:6", "Festinavit Abraham in tabernaculum ad Saram"),
    "Genesis 19:12": ("os homens (viri)", "Genesis 19:10", "miserunt manum viri"),             # (a2)
    "Genesis 21:7": ("Sara", "Genesis 21:6", "Dixitque Sara"),                                 # (a2)
    "Genesis 26:32": ("os servos de Isaac", "Genesis 26:32", "venerunt in ipso die servi Isaac"),
    "Genesis 27:6": ("Rebeca", "Genesis 27:5", "Quod cum audisset Rebecca"),                    # (a2)
    "Genesis 29:25": ("Jacob", "Genesis 29:24", "cum ex more Jacob fuisset ingressus"),          # (a2)
    "Genesis 32:30": ("Jacob", "Genesis 32:30", "Vocavitque Jacob nomen loci illius Phanuel"),
    "Genesis 38:22": ("o pastor odolamita", "Genesis 38:20", "per pastorem suum Odollamitem"),   # (a2)
    "Genesis 42:22": ("Ruben", "Genesis 42:22", "E quibus unus Ruben"),
}
# discursos de vários versículos sem introdução em cada um (continuação da fala)
DISCURSOS.update({
    (45, 4, 13): ("José", "Genesis 45:3", "Ego sum Joseph"),
    # (2026-12-19, pedido do usuário) 48:1 abre cena nova («His ita transactis»): a âncora é do MESMO diálogo, 48:10
    # «Oculi enim Israël caligabant» (regra a3), não mais 47:31
    (48, 3, 7): ("Jacob", "Genesis 48:10", "Oculi enim Israël caligabant"),
    # (2026-12-20, pedido do usuário) continuações sem introdução em cada versículo
    (13, 15, 17): ("Deus", "Genesis 13:14", "Dixitque Dominus ad Abram"),
    (27, 43, 45): ("Rebeca", "Genesis 27:42", "Nuntiata sunt hæc Rebeccæ: quæ mittens et vocans Jacob filium suum, "
                   "dixit ad eum"),
    (31, 49, 53): ("Labão", "Genesis 31:48", "Dixitque Laban"),
    # (2026-12-20, pedido do usuário, item 3) o discurso do servo de Abraão (24:34-49): ele se nomeia em 24:34 (como
    # Jacob em 32:27); a edição traz «Servus, inquit, Abraham sum»
    (24, 34, 49): ("o servo de Abraão", "Genesis 24:34", "Servus, inquit, Abraham sum"),
})
# (2026-12-20) versículos INTEIROS dentro de um discurso que reconta o que aconteceu (24:35-49): tudo é fala do falante do
# discurso, inclusive o «dixi»/«Quæ respondit» que ele narra (citação dentro da fala)
DISCURSOS_INTEIROS = {(24, 35, 49)}
# volta da narração no mesmo versículo, depois da fala: ref -> o trecho final que é narração (literal, fim do versículo)
RETOMADAS = {
    # (2026-12-19, pedido do usuário) verbo narrativo com sujeito explícito em 3ª pessoa no começo da oração, depois do fim
    # da fala (o padrão de 4:15); varredura de Gn 1–50, os duvidosos em PENDENCIAS.md
    "Genesis 4:15": "Posuitque Dominus Cain signum, ut non interficeret eum omnis qui invenisset eum.",
    "Genesis 25:33": "Juravit ei Esau et vendidit primogenita.",
    "Genesis 31:53": "Juravit ergo Jacob per timorem patris sui Isaac:",
    "Genesis 37:17": "Perrexit ergo Joseph post fratres suos, et invenit eos in Dothain.",
    "Genesis 37:27": "Acquieverunt fratres sermonibus illius.",
    "Genesis 43:23": "Eduxitque ad eos Simeon.",
    # (decisão do usuário, 2026-12-19, C3) os duvidosos com sujeito escrito: a retomada é narração
    "Genesis 4:8": "Cumque essent in agro, consurrexit Cain adversus fratrem suum Abel, et interfecit eum.",
    "Genesis 45:26": "Quo audito Jacob, quasi de gravi somno evigilans, tamen non credebat eis.",
    "Genesis 47:31": "Quo jurante, adoravit Israël Deum, conversus ad lectuli caput.",
    "Genesis 50:17": "Quibus auditis flevit Joseph.",
    # (decisão do usuário, 2026-12-19, D1) os cortes sem sujeito escrito, aprovados como propostos
    "Genesis 11:3": "Habueruntque lateres pro saxis, et bitumen pro cæmento:",
    "Genesis 12:7": "Qui ædificavit ibi altare Domino, qui apparuerat ei.",
    "Genesis 24:65": "At illa tollens cito pallium, operuit se.",
    "Genesis 25:22": "perrexitque ut consuleret Dominum.",
    "Genesis 31:32": "Hæc dicens, ignorabat quod Rachel furata esset idola.",
    "Genesis 31:46": "Qui congregantes fecerunt tumulum, comederuntque super eum:",
    "Genesis 32:29": "Et benedixit ei in eodem loco.",
    "Genesis 37:8": "Hæc ergo causa somniorum atque sermonum, invidiæ et odii fomitem ministravit.",
    "Genesis 42:20": "Fecerunt ut dixerat,",
    "Genesis 43:28": "Et incurvati, adoraverunt eum.",
    # (decisão do usuário, 2026-12-20, fechamento de Gênesis) palavras do narrador que saíam dentro da fala de Abrão
    "Genesis 16:6": "Affligente igitur eam Sarai, fugam iniit.",
    "Genesis 18:10": "Quo audito, Sara risit post ostium tabernaculi.",
    "Genesis 19:9": "Vimque faciebant Lot vehementissime: jamque prope erat ut effringerent fores.",
    "Genesis 20:2": "Misit ergo Abimelech rex Geraræ, et tulit eam.",
    "Genesis 29:33": "vocavitque nomen ejus Simeon.",
    "Genesis 29:34": "et idcirco appellavit nomen ejus Levi.",
    "Genesis 30:11": "et idcirco vocavit nomen ejus Gad.",
    "Genesis 30:16": "Dormivitque cum ea nocte illa.",
    "Genesis 30:18": "appellavitque nomen ejus Issachar.",
    "Genesis 30:20": "et idcirco appellavit nomen ejus Zabulon.",
    "Genesis 35:10": "Et appellavit eum Israël,",
    "Genesis 38:11": "timebat enim ne et ipse moreretur, sicut fratres ejus. Quæ abiit, et habitavit in domo patris sui.",
    "Genesis 38:18": "Ad unum igitur coitum mulier concepit,",
    "Genesis 38:26": "Attamen ultra non cognovit eam.",
    "Genesis 38:29": "et ob hanc causam, vocavit nomen ejus Phares.",
    "Genesis 45:3": "Non poterant respondere fratres nimio terrore perterriti.",
    "Genesis 48:20": "Constituitque Ephraim ante Manassen.",
}
# glosa do narrador sobre um nome («id est, Filius populi mei», 19:38; 35:18): não é fala, mesmo com «mei»
# (decisão do usuário, 2026-12-19, D1) segunda introdução de fala sem verbo de fala da lista, dentro da fala: ref ->
# (introdução literal, falante exibido, ref da âncora, âncora literal). 38:21 «Respondentibus cunctis:» = os homens do
# lugar (grupo, sem nome).
SEGUNDAS_INTRODUCOES = {
    "Genesis 38:21": ("Respondentibus cunctis:", "os homens do lugar", "Genesis 38:21", "interrogavit homines loci illius"),
}

# (2026-12-25, pedido do usuário) fala direta dentro de trecho marcado narração: versículo começa no meio da fala e só
# depois vem um verbo de fala (18:5, 31:29…), verbo de fala fora da lista (dixerat, loquebantur, sciscitati sunt,
# subjunxit, interrogatus, inquiunt…) ou discurso que reconta falas (como 24:35-49: tudo é fala do falante do discurso).
# Só os casos sem dúvida; corte literal por versículo (as partes, juntas, reproduzem o versículo: conferido por teste).
# Falante: None = «não identificado pelo código» (como os vizinhos do mesmo diálogo); com nome só pela regra de
# identificação (2026-12-19), com a âncora literal. Ficam fora, de propósito: 16:13 (nome dado em forma de fala) e
# 22:14 («dicitur»: provérbio, não fala de personagem).
_ABRAAO_18 = ("Abraão", "Genesis 18:27", "Respondensque Abraham, ait")
CORTES_EXPLICITOS = {
    "Genesis 18:5": [("fala", "Ponamque buccellam panis, et confortate cor vestrum: postea transibitis: idcirco enim "
                              "declinastis ad servum vestrum.", None),
                     ("narração", "Qui dixerunt:", None), ("fala", "Fac ut locutus es.", None)],
    "Genesis 18:18": [("fala", "cum futurus sit in gentem magnam, ac robustissimam, et benedicendæ sint in illo omnes "
                               "nationes terræ?", ("Deus", "Genesis 18:17", "Dixitque Dominus"))],
    "Genesis 18:24": [("fala", "si fuerint quinquaginta justi in civitate, peribunt simul? et non parces loco illi propter "
                               "quinquaginta justos, si fuerint in eo?", None)],
    "Genesis 18:27": [("narração", "Respondensque Abraham, ait:", None),
                      ("fala", "Quia semel cœpi, loquar ad Dominum meum, cum sim pulvis et cinis.", _ABRAAO_18)],
    "Genesis 18:28": [("fala", "Quid si minus quinquaginta justis quinque fuerint? delebis, propter quadraginta quinque, "
                               "universam urbem?", _ABRAAO_18),
                      ("narração", "Et ait:", None), ("fala", "Non delebo, si invenero ibi quadraginta quinque.", None)],
    "Genesis 20:5": [("fala", "nonne ipse dixit mihi: Soror mea est: et ipsa ait: Frater meus est? In simplicitate cordis "
                              "mei, et munditia manuum mearum feci hoc.",
                      ("Abimelec", "Genesis 20:4", "Abimelech vero non tetigerat eam, et ait"))],
    "Genesis 24:7": [("fala", "Dominus Deus cæli, qui tulit me de domo patris mei, et de terra nativitatis meæ, qui locutus "
                              "est mihi, et juravit mihi, dicens: Semini tuo dabo terram hanc: ipse mittet angelum suum "
                              "coram te, et accipies inde uxorem filio meo:", ("Abraão", "Genesis 24:6", "Dixitque Abraham"))],
    "Genesis 24:30": [("narração", "Cumque vidisset inaures et armillas in manibus sororis suæ, et audisset cuncta verba "
                                   "referentis:", None),
                      ("fala", "Hæc locutus est mihi homo:",
                       ("Rebeca", "Genesis 24:29", "Habebat autem Rebecca fratrem nomine Laban")),
                      ("narração", "venit ad virum qui stabat juxta camelos, et prope fontem aquæ:", None)],
    "Genesis 24:58": [("narração", "Cumque vocata venisset, sciscitati sunt:", None),
                      ("fala", "Vis ire cum homine isto?", None), ("narração", "Quæ ait:", None), ("fala", "Vadam.", None)],
    "Genesis 27:36": [("narração", "At ille subjunxit:", None),
                      ("fala", "Juste vocatum est nomen ejus Jacob: supplantavit enim me en altera vice: primogenita mea "
                               "ante tulit, et nunc secundo surripuit benedictionem meam.", None),
                      ("narração", "Rursumque ad patrem:", None), ("fala", "Numquid non reservasti,", None),
                      ("narração", "ait,", None), ("fala", "et mihi benedictionem?", None)],
    "Genesis 29:6": [("fala", "Sanusne est?", None), ("narração", "inquit.", None), ("fala", "Valet,", None),
                     ("narração", "inquiunt:", None), ("fala", "et ecce Rachel filia ejus venit cum grege suo.", None)],
    "Genesis 31:11": [("fala", "Dixitque angelus Dei ad me in somnis: Jacob? Et ego respondi: Adsum.", None)],
    "Genesis 31:29": [("fala", "valet manus mea reddere tibi malum: sed Deus patris vestri heri dixit mihi: Cave ne loquaris "
                               "contra Jacob quidquam durius.", None)],
    "Genesis 32:20": [("fala", "Et addetis: Ipse quoque servus tuus Jacob iter nostrum insequitur. Dixit enim: Placabo illum "
                               "muneribus quæ præcedunt, et postea videbo illum: forsitan propitiabitur mihi.", None)],
    "Genesis 37:13": [("narração", "dixit ad eum Israël:", None),
                      ("fala", "Fratres tui pascunt oves in Sichimis: veni, mittam te ad eos.", None),
                      ("narração", "Quo respondente,", None)],
    "Genesis 37:14": [("fala", "Præsto sum,", None), ("narração", "ait ei:", None),
                      ("fala", "Vade, et vide si cuncta prospera sint erga fratres tuos, et pecora: et renuntia mihi quid "
                               "agatur.", None),
                      ("narração", "Missus de valle Hebron, venit in Sichem:", None)],
    "Genesis 37:19": [("narração", "et mutuo loquebantur:", None), ("fala", "Ecce somniator venit:", None)],
    "Genesis 37:20": [("fala", "venite, occidamus eum, et mittamus in cisternam veterem: dicemusque: Fera pessima devoravit "
                               "eum: et tunc apparebit quid illi prosint somnia sua.", None)],
    "Genesis 42:4": [("narração", "Benjamin domi retento a Jacob, qui dixerat fratribus ejus:", None),
                     ("fala", "Ne forte in itinere quidquam patiatur mali:",
                      ("Jacob", "Genesis 42:4", "a Jacob, qui dixerat fratribus ejus"))],
    "Genesis 42:31": [("fala", "Cui respondimus: Pacifici sumus, nec ullas molimur insidias.", None)],
    "Genesis 42:33": [("fala", "Qui ait nobis: Sic probabo quod pacifici sitis: fratrem vestrum unum dimittite apud me, et "
                               "cibaria domibus vestris necessaria sumite, et abite,", None)],
    "Genesis 43:5": [("fala", "sin autem non vis, non ibimus: vir enim, ut sæpe diximus, denuntiavit nobis, dicens: Non "
                              "videbitis faciem meam absque fratre vestro minimo.", None)],
    "Genesis 44:25": [("fala", "Et dixit pater noster: Revertimini, et emite nobis parum tritici.", None)],
    "Genesis 44:28": [("fala", "Egressus est unus, et dixistis: Bestia devoravit eum: et hucusque non comparet.", None)],
    "Genesis 44:32": [("fala", "Ego proprie servus tuus sim qui in meam hunc recepi fidem, et spopondi dicens: Nisi reduxero "
                               "eum, peccati reus ero in patrem meum omni tempore.", None)],
    "Genesis 47:8": [("narração", "et interrogatus ab eo:", None),
                     ("fala", "Quot sunt dies annorum vitæ tuæ?", None)],
    "Genesis 47:30": [("fala", "sed dormiam cum patribus meis, et auferas me de terra hac, condasque in sepulchro majorum "
                               "meorum.", None),
                      ("narração", "Cui respondit Joseph:", None), ("fala", "Ego faciam quod jussisti.", "José")],
    "Genesis 50:5": [("fala", "eo quod pater meus adjuraverit me dicens: En morior: in sepulchro meo, quod fodi mihi in terra "
                              "Chanaan, sepelies me. Ascendam igitur, et sepeliam patrem meum, ac revertar.",
                      ("José", "Genesis 50:4", "locutus est Joseph ad familiam Pharaonis"))],
}

GLOSA = re.compile(r"\bid est,[^.:;]*", re.I)
# «inquit» entre vírgulas, no meio da fala («Delebo, inquit, hominem», 6:7; «Habeo, inquit, famulam», 30:3)
INCISO = re.compile(r"(?<=,)\s*(?:inquit|inquiunt|ait|aiunt)\s*,", re.I)


def _cv(ref):
    m = re.search(r"(\d+):(\d+)$", ref)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def discurso(ref):
    c, v = _cv(ref)
    return next((d for (cap, a, b), d in DISCURSOS.items() if cap == c and a <= v <= b), None)


def nome_junto_do_verbo(intro):
    """O nome próprio colado ao verbo de fala na introdução: «locutus est Joseph», «Respondit Joseph», «Dixitque
    Rachel», «Lia … dixit» não (só adjacente). None se não houver."""
    v = r"\b(?i:" + VERBOS_FALA + r")\b(?:\s+est)?"
    # entre o verbo e o nome: conectivo ou pronome dativo («locutus est eis Isaac», 26:27)
    for rx in (v + r"\s+(?:(?:" + _CONECTIVOS + r"|ei|eis|illi)\s+)?" + _NOME, _NOME + r"\s+(?:" + _CONECTIVOS + r"\s+)?" + v):
        m = re.search(rx, intro)
        if m and m.group(1) not in NAO_NOME:
            return m.group(1)
    # (2026-12-19, pedido do usuário) aposto singular de parentesco entre o verbo e o nome: «dixit pater Jacob» (42:36)
    # = Jacob. Só com o nome no nominativo (o genitivo, «pater Abrahæ», é outra pessoa) e nunca com grupo («Responderunt
    # filii Heth», 23:5: falam os filhos)
    m = re.search(v + r"\s+(?:(?:" + _CONECTIVOS + r"|ei|eis|illi)\s+)?" + APOSTO_FALANTE + r"\s+" + _NOME, intro)
    if m and m.group(1) not in NAO_NOME and not re.search(r"(?:æ|ae|is|orum|arum)$", m.group(1)):
        return m.group(1)
    return None


APOSTO_FALANTE = r"(?:pater|mater|frater|soror|uxor|vir|socer|socrus)"

# (2026-12-19, pedido do usuário, C1) o sujeito nomeado da MESMA oração coordenada, longe do verbo: «Attollens autem
# Joseph oculos, vidit Benjamin fratrem suum uterinum, et ait:» (43:29) = José. O nome abre a frase (depois de «Et/At/
# Tunc», de um particípio e/ou de um conectivo), no nominativo, sozinho (sem «et Nome»); a introdução fecha a mesma frase
# com «et ait|dixit|inquit … :», sem outra oração com verbo de fala no meio.
_SUJEITO_LONGE = re.compile(
    r"^\s*(?:(?:Et|At|Tunc)\s+)?(?:[a-zæœ]+n[st]\s+|[A-ZÆŒ][a-zæœ]+n[st]\s+)?(?:" + _CONECTIVOS + r"\s+)?" + _NOME +
    r"(?!\s+et\s+[A-ZÆŒ])\b[^:;.?!]*,\s*et\s+(?:ait|dixit|inquit)\b[^:;.?!]*:\s*$")


def nome_sujeito_da_oracao(frase):
    """O nome próprio sujeito da frase que termina na introdução «…, et ait:» (C1, 2026-12-19). None se não houver."""
    m = _SUJEITO_LONGE.match(frase)
    if not m or m.group(1) in NAO_NOME or re.search(r"(?:æ|ae|is|orum|arum|em|um)$", m.group(1)):
        return None
    # a palavra que abre a frase é verbo, não nome («Vocavitque Pharao Abram, et dixit ei:»: sujeito depois do verbo, fora)
    if re.search(r"(?:que|vit|it|at|et|unt|ant|ent|est|ens|ns|nt|sus|tus|xit|sit)$", m.group(1)) or \
            m.group(1) in {"Post", "Primo", "Secundo", "Tertio", "Quarto", "Mane", "Rursum", "Deinde", "Postea"}:
        return None
    return m.group(1)


def _falante_da_tabela(ref, ato):
    t = FALANTES.get(ref)
    if isinstance(t, list):
        return t[ato] if ato < len(t) else None
    return t


def _cortes(texto):
    """[(tipo, ini, fim, ato)] — narração/fala por posição. Introdução «verbo de fala … :» (a 1ª em qualquer lugar; as
    seguintes só abrindo frase dentro da fala: «Ille respondit:», «Dixitque Judas:»); inciso «, inquit,» (narração no
    meio da fala; antes de qualquer introdução, a fala começa no início da oração dele, depois de «:» ou do início)."""
    eventos = []   # (pos, fim, tipo_evento)
    for m in INTRO_FALA.finditer(texto):
        eventos.append((m.start(), m.end(), "intro"))
    for m in INCISO.finditer(texto):
        eventos.append((m.start(), m.end(), "inciso"))
    eventos.sort()
    out, pos, estado, ato = [], 0, "narração", -1
    for ini, fim, ev in eventos:
        if ini < pos:
            continue
        frase = max(texto.rfind(c, 0, ini) for c in ".?!") + 1
        if ev == "intro":
            if estado == "narração":
                inicio = pos
            elif frase > pos and ":" not in texto[frase:ini] and fim - frase <= 80:
                inicio = frase
            else:
                continue   # verbo de fala dentro da fala (citado): não é introdução
            if inicio > pos:
                out.append(("fala", pos, inicio, ato))
            ato += 1
            out.append(("narração", inicio, fim, ato))
            pos, estado = fim, "fala"
        else:   # inciso
            if estado == "narração":
                # a fala começa depois do último «:» ou «,» antes do inciso; «et» + maiúscula fica na narração
                # («egressa est … Lia, et Ad me, inquit», 30:16)
                inicio = max([texto.rfind(":", pos, ini) + 1, texto.rfind(",", pos, ini - 1) + 1, pos])
                m_et = re.match(r"\s*et\s+(?=[A-ZÆŒ])", texto[inicio:ini])
                if m_et:
                    inicio += m_et.end()
                if inicio > pos:
                    out.append(("narração", pos, inicio, None))
                ato += 1
                out.append(("fala", inicio, ini, ato))
            else:
                dois = texto.rfind(":", max(frase, pos), ini)
                if frase > pos and dois >= frase:   # «Et cum accessissent prope: Ego sum, ait, …» (45:4)
                    out += [("fala", pos, frase, ato), ("narração", frase, dois + 1, None), ("fala", dois + 1, ini, ato)]
                else:
                    out.append(("fala", pos, ini, ato))
            out.append(("narração", ini, fim, None))
            pos, estado = fim, "fala"
    out.append((estado, pos, len(texto), ato if estado == "fala" else None))
    return out


def partes(ref, texto, falante_de_nome=None):
    """[(tipo, trecho, falante | None, ancora | None)] que reproduzem o versículo. falante_de_nome(forma latina) ->
    nome exibido de uma PESSOA (ou None)."""
    if ref in CORTES_EXPLICITOS:   # (2026-12-25) corte literal: só se o texto for o do versículo
        cortes = CORTES_EXPLICITOS[ref]
        if " ".join(" ".join(x for _, x, _ in cortes).split()) == " ".join(texto.split()):
            res = []
            for tipo, x, fal in cortes:
                if tipo == "narração":
                    res.append(("narração", x, None, None))
                elif isinstance(fal, tuple):
                    res.append(("fala", x, fal[0], (fal[1], fal[2])))
                else:
                    res.append(("fala", x, fal, None))
            return res
    d = discurso(ref)
    c_, v_ = _cv(ref)
    if d and any(cap == c_ and a <= v_ <= b for cap, a, b in DISCURSOS_INTEIROS):
        return [("fala", texto.strip(), d[0], (d[1], d[2]))]
    sem_glosa = GLOSA.sub("", texto)
    tem_fala = INTRO_FALA.search(texto) or INCISO.search(texto)
    if not tem_fala:
        if d or MARCADORES.search(sem_glosa) or ref in FALANTES:
            t = _falante_da_tabela(ref, 0)
            falante, anc = (t[0], (t[1], t[2])) if t else ((d[0], (d[1], d[2])) if d else (None, None))
            ret = RETOMADAS.get(ref)
            x = texto.strip()
            if ret and x.endswith(ret) and x[:-len(ret)].strip():   # (2026-12-19) a narração que retoma no fim (31:53)
                return [("fala", x[:-len(ret)].strip(), falante, anc), ("narração", ret, None, None)]
            return [("fala", x, falante, anc)]
        return [("narração", texto.strip(), None, None)]
    cortes = _cortes(texto)
    intros = {c[3]: texto[c[1]:c[2]] for c in cortes if c[0] == "narração" and c[3] is not None}
    frases = {}   # ato -> a frase inteira que termina na introdução (C1)
    for c in cortes:
        if c[0] == "narração" and c[3] is not None:
            ini = max([texto.rfind(x, 0, c[1]) for x in ".?!:;"] + [-1]) + 1
            frases[c[3]] = texto[ini:c[2]]

    def quem(ato):
        t = _falante_da_tabela(ref, ato)
        if t:
            return t[0], (t[1], t[2])
        n = nome_junto_do_verbo(intros.get(ato, "")) if ato in intros else None
        exib = falante_de_nome(n) if (n and falante_de_nome) else None
        if exib:
            return exib, None
        n = nome_sujeito_da_oracao(frases.get(ato, ""))
        exib = falante_de_nome(n) if (n and falante_de_nome) else None
        if exib:
            return exib, None
        if d:   # dentro de um discurso da tabela (9:26 «Dixitque:» = Noé)
            return d[0], (d[1], d[2])
        return None, None

    out = []
    ret = RETOMADAS.get(ref)
    if ret and SEGUNDAS_INTRODUCOES.get(ref):
        ret = None
    for tipo, a, b, ato in cortes:
        x = texto[a:b]
        if tipo == "fala" and ret and b == len(texto) and x.rstrip().endswith(ret):
            k = x.rstrip().rfind(ret)
            out += [("fala", x[:k], ato), ("narração", x[k:], None)]
        else:
            out.append((tipo, x, ato))
    res = []
    for tipo, x, ato in out:
        x = x.strip()
        if not x:
            continue
        if tipo == "fala":
            falante, anc = quem(ato)
            res.append(("fala", x, falante, anc))
        else:
            res.append(("narração", x, None, None))
    si = SEGUNDAS_INTRODUCOES.get(ref)
    if si:
        novo = []
        for p in res:
            k = p[1].find(si[0]) if p[0] == "fala" else -1
            if k < 0:
                novo.append(p)
                continue
            antes, depois = p[1][:k].strip(), p[1][k + len(si[0]):].strip()
            if antes:
                novo.append(("fala", antes, p[2], p[3]))
            novo.append(("narração", si[0], None, None))
            if depois:
                novo.append(("fala", depois, si[1], (si[2], si[3])))
        res = novo
    # partes seguidas do mesmo tipo e falante se juntam
    junta = []
    for p in res:
        if junta and junta[-1][0] == p[0] == "narração":
            junta[-1] = ("narração", junta[-1][1] + " " + p[1], None, None)
        else:
            junta.append(p)
    return junta


def rotulo(tipo, falante):
    if tipo == "narração":
        return "narração"
    if falante and falante.startswith(("os ", "as ")):   # «fala dos três homens» (2026-12-10)
        return f"fala d{falante}, não é narração"
    if falante and falante.startswith(("o ", "a ")):   # «fala do anjo do Senhor»
        falante = ("do " if falante[0] == "o" else "da ") + falante[2:]
        return f"fala {falante}, não é narração"
    return f"fala de {falante}, não é narração" if falante else \
        "fala de personagem (falante não identificado pelo código), não é narração"


def linha(ref_curta_txt, ps):
    """«- Gn 45:3: (narração) «Et dixit fratribus suis:» · (fala de José, não é narração) «Ego sum Joseph: …»»; uma parte
    só: «- Gn 30:9 (narração): «…»»."""
    if len(ps) == 1:
        t, x, f, _ = ps[0]
        return f"- {ref_curta_txt} ({rotulo(t, f)}): «{x}»"
    return f"- {ref_curta_txt}: " + " · ".join(f"({rotulo(t, f)}) «{x}»" for t, x, f, _ in ps)


def ancoras(ps):
    return [a for *_, a in ps if a]
