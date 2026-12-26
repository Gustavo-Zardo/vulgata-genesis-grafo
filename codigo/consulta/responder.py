"""Orquestração da consulta: pergunta -> nomes -> grafo (+ equivalências) -> trechos -> contexto -> LLM ->
verificação de citações -> resposta com rodapé de fontes (PLANO_FASE_CONSULTA.md 2)."""

import logging
import re
from dataclasses import dataclass, field

from consulta import contexto as ctx
from consulta.conclusoes import (AJUDA, calcular as calcular_conclusoes, com_inferencias, com_trechos,
                                 completar_oracoes, explicar_e_ordenar_nomeacoes, tem_nomeacao,
                                 eh_pergunta_de_criacao, resposta_criacao, resposta_inferencia, resposta_reserva,
                                 tem_inferencia, tem_morte, tem_parentesco,
                                 tem_sepultamento)
from consulta import guarda as guarda_mod
from consulta import leitura
from consulta import perfil as perfil_mod
from consulta import perfil_coisa as perfil_coisa_mod
from consulta import ocorrencias as ocorrencias_mod
from consulta import falas_texto
from consulta import pos_modelo
from consulta.conclusoes import nome as nome_legivel
from consulta.conclusoes import sem_sufixo_de_homonimo
from consulta.conclusoes import REL_FEMININAS, marca_genero
from consulta import verificacao as verificacao_mod
from consulta.equivalencias import (expandir_renomeacoes, filhos_de, genitores_da_pergunta, intencoes, relevantes,
                                    vinculo_parental)
from consulta.nomes import (Mencao, carregar_apelidos, carregar_glosas, indice_apelidos, nao_reconhecidas, normalizar,
                            reconhecer, sugestoes)
from consulta.prompt import NOVA_TENTATIVA, montar_mensagens
from consulta.verificador import verificar

# Registro de cada consulta (2026-11-19, PROPOSTA_USO_REAL.md item 5): pergunta, menções, intenções, modo e motivos da
# guarda de cada tentativa, no log do contêiner do Open WebUI. Nunca senha nem conteúdo do Neo4j.
log = logging.getLogger("vulgata.consulta")


@dataclass
class Resposta:
    texto: str
    bruta: str
    contexto: object
    mencoes: list
    verificacao: object
    fontes: dict = field(default_factory=dict)
    modo: str = "modelo"                                  # modelo | modelo_2a_tentativa | conclusoes | criacao_codigo
    tentativas: list = field(default_factory=list)       # [(resposta bruta, [motivos da guarda])]
    veredito: object = None                               # verificacao.Resultado (modo "verificacao_codigo")


# Pronomes que retomam a pessoa da pergunta anterior do mesmo chat (D3, 2026-11-19)
PRONOME = re.compile(r"\b(?:dele|dela|deles|delas|ele|ela|eles|elas|seus?|suas?)\b", re.I)
_POSSESSIVO = re.compile(r"\b(?:(?:o|a|os|as)\s+)?(seu|sua|seus|suas)\s+([A-Za-zÀ-ÿ]+)", re.I)
_ARTIGO = {"seu": "o", "sua": "a", "seus": "os", "suas": "as"}


def _formas_latinas_do_repositorio():
    """forma latina -> nome base (openwebui/dados/formas_latinas.json, gerado do léxico); sem o arquivo: {}."""
    import json
    from consulta.caminhos import dado
    p = dado("openwebui/dados/formas_latinas.json", "consulta/formas_latinas.json")
    try:
        return json.loads(p.read_text(encoding="utf-8"))["formas"]
    except (OSError, ValueError, KeyError):
        return {}


# Nome português de cada forma de pessoa renomeada (lista explícita; os apelidos «Abrão» e «Abraão» apontam para Abram
# e Abraham juntos, e a regra geral só usa o português quando o apelido aponta para um único nó)
RENOMEADOS_PT = {"Abram": "Abrão", "Abraham": "Abraão",
                 # (teste real do v17, 2026-11-20) «Canaã» aponta para a pessoa e a terra; a pessoa se escreve Canaã
                 "Chanaan": "Canaã"}


def sem_marca_de_homonimo(forma):
    """«Henoc (de Gn 5:18)» -> «Henoc» (sugestão e pronome falam do nome, não de um dos homônimos)."""
    return re.sub(r" \(de Gn [^)]*\)$", "", forma)


class Consulta:
    def __init__(self, grafo, recuperador, llm, apelidos=None, k_trechos=4, resolver_latim=None, sem_raciocinio=True,
                 guarda=True, glosas=None, formas_latinas=None):
        # (v20, 2026-12-17) Dina FILIA_DE Jacob (34:7) vem do grafo: sai a tabela só da consulta (filiacoes_texto)
        self.grafo, self.recuperador, self.llm, self.k = grafo, recuperador, llm, k_trechos
        self.sem_raciocinio, self.guarda = sem_raciocinio, guarda
        self.apelidos = carregar_apelidos() if apelidos is None else apelidos
        self.glosas = carregar_glosas() if glosas is None else glosas   # só nós que não são pessoa/lugar
        self.resolver_latim = resolver_latim
        self._ids = grafo.ids()
        # nomes com nó sem «@» e também homônimos com «@» (Ana, Aram…): o nome solto conta como outra pessoa
        self._bases_sem_sufixo = {i.split("@")[0] for i in self._ids if "@" in i} & set(self._ids)
        self.nomes_pt, self.nomes_pt_lexico = self._mapas_pt()
        # (2026-11-27) com o nome exibido em português, o nó sem «@» aparece pelo nome português (Sepho -> «Sefo»)
        self._bases_sem_sufixo |= {self.nomes_pt[b] for b in self._bases_sem_sufixo if b in self.nomes_pt}
        # cônjuge/pai/mãe/filhos respondidos por código (2026-11-17); False só nos testes que exercitam a guarda com essas
        # perguntas (a guarda continua valendo para as demais respostas do modelo)
        self.respostas_por_codigo = True
        self.formas_latinas = formas_latinas   # forma latina -> base (sugestão de nome); None = do repositório
        self._cand = None

    def _mapas_pt(self):
        """Nomes em português dos LUGARES (apelidos da consulta; tipo locus no grafo), das PESSOAS e povos (pedido do
        usuário, 2026-11-14: «Manassés», «Efraim» na resposta) e dos nomes do texto sem nó. Entrada com um único id ganha
        da que tem vários; depois a revisada; depois a mais curta. Pessoa só recebe o português de uma entrada que
        aponta SÓ para ela (ids == [id]): «Abrão» (Abram e Abraham) ou «Enoque» (homônimos) não apagam a distinção.
        Nós com glosa (não pessoa nem lugar) seguem pela glosa."""
        ids = {i for a in self.apelidos.values() for i in a.get("ids", []) if i in self._ids}
        tipos = {e.id: e.tipo for e in self.grafo.entidades(ids)}
        lugares = {i for i, tp in tipos.items() if tp == "locus"}
        melhor, melhor_lx = {}, {}
        for a in self.apelidos.values():
            # (2026-11-26) a forma católica marcada «exibir» ganha das demais entradas do mesmo nó (Segor, não Zoar)
            chave = (not a.get("exibir"), len(a.get("ids", [])) + len(a.get("formas_lexico", [])), not a.get("revisado"),
                     len(a["forma"]))
            for i in a.get("ids", []):
                pessoa = (i not in lugares and i not in self.glosas and a.get("ids") == [i]
                          and a.get("exige_maiuscula", True))
                if (i in lugares or pessoa) and (i not in melhor or chave < melhor[i][0]):
                    melhor[i] = (chave, a["forma"])
            for lx in a.get("formas_lexico", []):
                if lx not in melhor_lx or chave < melhor_lx[lx][0]:
                    melhor_lx[lx] = (chave, a["forma"])
        nomes = {i: f for i, (_, f) in melhor.items()}
        # Gn 14 (2026-11-26): apelido sem ids cuja forma latina já tem UM nó no grafo carregado (Melquisedeque, Mambre
        # no v19, antes de os apelidos serem regerados contra a referência nova): o português vale para esse nó
        por_base = {}
        for i in self._ids:
            por_base.setdefault(i.split("@")[0], []).append(i)
        for a in sorted(self.apelidos.values(), key=lambda a: (not a.get("revisado"), len(a["forma"]))):
            if not a.get("ids"):
                alvo = sorted({i for lx in a.get("formas_lexico", []) for i in por_base.get(lx, [])})
                if len(alvo) == 1 and alvo[0] not in self.glosas:   # as formas apontam juntas para UM nó
                    nomes.setdefault(alvo[0], a["forma"])
        # pessoas renomeadas com apelidos que apontam para os dois nós (2026-11-17): cada forma latina com a sua
        for i, f in RENOMEADOS_PT.items():
            if i in self._ids:
                nomes.setdefault(i, f)
        # lugar com glosa (exceção explícita, 2026-11-17: SpeluncaDuplex «caverna dupla»): a glosa prevalece sobre o
        # apelido mais curto («Macpela»)
        for i in lugares:
            if i in self.glosas:
                g = self.glosas[i]
                nomes[i] = g["glosa"] if isinstance(g, dict) else g
        # nome exibido por id aprovado pelo usuário (2026-11-27, REVISAO_NOMES_FORMA_LATINA.md): vale também para
        # homônimos (a marca «(de Gn C:V)» continua: «Henoc (de Gn 5:18)», tirada depois quando é o único no trecho) e
        # para os povos, em todas as respostas
        for a in self.apelidos.values():
            for i in a.get("exibir_em", []):
                if i in self._ids:
                    nomes[i] = a["forma"] + nome_legivel(i)[len(nome_legivel(i.split("@")[0])):] if "@" in i \
                        else a["forma"]
                    if i in a.get("marcas", {}):   # nós diferentes com o mesmo nome exibido («Sela (de Gn 4:19)»)
                        nomes[i] = f"{a['forma']} (de {a['marcas'][i]})"
                    if i in a.get("epitetos", {}):   # epíteto do texto, sempre (Putifar, 2026-11-27)
                        nomes[i] = f"{a['forma']}, {a['epitetos'][i]}"
        return nomes, {lx: f for lx, (_, f) in melhor_lx.items()}

    def _chunks(self):
        r = self.recuperador
        return getattr(r, "chunks", None) or getattr(getattr(r, "lexico", None), "chunks", None) or \
            getattr(r, "indice", None) or []

    def buscar_verso(self, base):
        """(ref, trecho literal) do 1º versículo de Gênesis com uma forma do nome (nomes sem nó no grafo, ex.:
        Putiphar -> Gn 39:1 «emitque eum Putiphar eunuchus Pharaonis»)."""
        from consulta.recuperacao import regex_forma
        formas_fn = getattr(getattr(self.recuperador, "lexico", self.recuperador), "formas_fn", None)
        try:
            formas = list(formas_fn(base)) if formas_fn else [base]
        except Exception:  # noqa: BLE001 (formas do repositório indisponíveis na Pipe)
            formas = [base]
        # a forma exata do nome primeiro (39:1 «Putiphar eunuchus»), só depois as flexões (37:36 «Putiphari»)
        formas = sorted(set(formas), key=lambda f: (f != base, f))
        chunks = sorted(self._chunks(), key=lambda c: (c["metadata"]["chapter"], c["metadata"]["verse_start"]))
        for forma in formas:
            rx = re.compile(regex_forma(forma))
            for c in chunks:
                m = c["metadata"]
                for n, texto in _versos(c["text"], m["verse_start"], m["verse_end"]):
                    achou = rx.search(texto)
                    if achou:
                        a = max([0] + [x.end() for x in re.finditer(r"[,.;:]", texto[:achou.start()])])
                        b = re.search(r"[,.;:]", texto[achou.end():])
                        trecho = texto[a:achou.end() + (b.start() if b else len(texto))].strip()
                        return f"{m['book']} {m['chapter']}:{n}", trecho
        return None

    def recuperar(self, pergunta):
        """Só a parte determinística (sem LLM): menções, fatos, entidades, trechos e o contexto montado."""
        mencoes = reconhecer(pergunta, self._ids, self.apelidos, self.resolver_latim)
        ids = {i for m in mencoes for i in m.ids}
        ids, _ = expandir_renomeacoes(self.grafo, ids)
        intents = intencoes(pergunta)
        if "criacao" in intents and any(i != "Deus" for i in ids) and not re.search(
                r"\bcri(?:ou|ação|acao|ad[oa]s?)\b|\bproduziu\b|\bformou\b", pergunta, re.I):
            intents.discard("criacao")   # «o que Isaac fez?»: com uma pessoa, «fez» não é criação (2026-11-19)
        fatos = self.grafo.relacoes(ids)
        # renomeações dos outros nós dos fatos (cônjuges: Sarai -> Sara), para unir os nomes da mesma pessoa
        nos_fatos = {i for f in fatos for i in (f.origem, f.destino)} - set(ids)
        fatos += [f for f in self.grafo.relacoes(nos_fatos) if f.relacao == "RENAMED" and f not in fatos]
        # (2026-11-20) o nome perguntado é o destino de HAS_NAME («Quem deu o nome a Eva?», 3:20 Mulier HAS_NAME Heva):
        # traz o NAMED do portador do nome (Adam NAMED Mulier), para a conclusão por código
        portadores = {f.origem for f in fatos if f.relacao == "HAS_NAME" and f.destino in ids}
        fatos += [f for f in self.grafo.relacoes(portadores) if f.relacao == "NAMED" and f not in fatos]
        if "parentesco" in intents and any(c in pergunta.lower() for c in ("neto", "descend")):
            fatos += [f for f in self.grafo.relacoes(set(filhos_de(fatos, ids))) if f not in fatos]
        elif genitores_da_pergunta(pergunta, mencoes) or ("parentesco" in intents and "filhos" in pergunta.lower()):
            # filhos (2026-11-19): o outro genitor (mãe/pai) e a nomeação de cada filho, para a lista por código
            filhos = set(filhos_de(fatos, ids))
            fatos += [f for f in self.grafo.relacoes(filhos) if f not in fatos and (
                ((v := vinculo_parental(f)) and v.filho in filhos) or (f.relacao == "NOMINAVIT" and f.destino in filhos))]
        # entidades: as mencionadas e as dos fatos (papel de Putiphare, para a distinção de nomes parecidos)
        entidades = self.grafo.entidades(ids | {i for f in fatos for i in (f.origem, f.destino)})
        lexico = {f for m in mencoes for f in m.formas_lexico}
        trechos = self.recuperador.buscar(pergunta, ids | lexico, self.k)
        conclusoes = calcular_conclusoes(pergunta, mencoes, fatos, entidades, ids, self.nomes_pt,
                                         self.nomes_pt_lexico, self.buscar_verso, glosas=self.glosas,
                                         formas_de=self.formas_de, versiculos_fn=self.grafo.versiculos)
        completar_oracoes(conclusoes, self.grafo.versiculos)   # citação mínima = a oração (2026-11-20)
        explicar_e_ordenar_nomeacoes(conclusoes, self.grafo.versiculos)   # ordem do texto e «id est» (2026-11-20)
        # relevância (2026-11-11): só fatos das entidades da pergunta, no papel pedido; e as entidades que aparecem
        fatos = relevantes(fatos, pergunta, mencoes, intents, conclusoes)
        nos = {i for f in fatos for i in (f.origem, f.destino)}
        principal = next((i for m in mencoes for i in m.ids if i != "Deus"), None)
        entidades = [e for e in entidades if e.id in nos or e.id == principal]
        c = ctx.montar(pergunta, mencoes, entidades, fatos, trechos, self.grafo.versiculos, intents,
                       conclusoes=conclusoes, nomes_pt=self.nomes_pt, glosas=self.glosas,
                       nomes_pt_lexico=self.nomes_pt_lexico)
        # (2026-11-24, achado da PROPOSTA_VERIFICACAO.md seção 6) os versículos citados pelas conclusões entram sempre
        # no contexto: «Quantos filhos Jacó teve?» citava 29:33 sem o versículo e o verificador o removia
        faltam = [x for cc in conclusoes for r, _ in cc.citacoes for x in ctx._expandir(r) if x not in c.versiculos]
        if faltam:
            c.versiculos.update(self.grafo.versiculos(list(dict.fromkeys(faltam))))
        return mencoes, c

    def _direta(self, pergunta, texto, modo, versiculos=None, mencoes=()):
        """Resposta por código que não passa pelo grafo nem pelo LLM (ajuda, leitura)."""
        versiculos = versiculos or {}
        ver = verificar(texto, versiculos)
        self._registrar(pergunta, mencoes, modo, [])
        return Resposta(texto=ver.texto, bruta=texto, contexto=ctx.Contexto(texto="", versiculos=versiculos),
                        mencoes=list(mencoes), verificacao=ver, modo=modo)

    def formas_de(self, ident):
        """Formas latinas de um nó (formas_latinas: forma -> nome-base, do léxico), para achar o trecho com os dois nomes
        nas linhas de pai/mãe (2026-11-26)."""
        if getattr(self, "_formas_por_base", None) is None:
            formas = self.formas_latinas if self.formas_latinas is not None else _formas_latinas_do_repositorio()
            self._formas_por_base = {}
            for forma, base in formas.items():
                self._formas_por_base.setdefault(base, set()).add(forma)
        return self._formas_por_base.get(str(ident).split("@")[0], set())

    def _registrar(self, pergunta, mencoes, modo, tentativas):
        log.info("consulta: pergunta=%r mencoes=%s intencoes=%s modo=%s motivos=%s", pergunta,
                 [(m.forma, m.ids) for m in mencoes], sorted(intencoes(pergunta or "")), modo,
                 [motivos for _, motivos in tentativas])

    def versos_dos_trechos(self, c, mencoes, por_trecho=2, exigir_nome=False, excluir=(), total=None, ordem_texto=False):
        """[(ref, texto latino)] dos trechos da busca para a reserva: os versículos de cada trecho que têm uma forma
        de nome da pergunta (até por_trecho); sem nome, os primeiros versículos do trecho. Texto dos nós Versiculo."""
        from consulta.recuperacao import regex_forma
        formas_fn = getattr(getattr(self.recuperador, "lexico", self.recuperador), "formas_fn", None)
        formas = set()
        for m in mencoes:
            for ident in list(m.ids) + list(m.formas_lexico):
                if ident == "Deus":
                    continue
                try:
                    formas.update(formas_fn(ident) if formas_fn else [str(ident).split("@")[0]])
                except Exception:  # noqa: BLE001 (formas indisponíveis)
                    formas.add(str(ident).split("@")[0])
        rxs = [re.compile(regex_forma(f)) for f in formas if f[:1].isupper()]
        out = []
        for t in (getattr(c, "trechos_busca", None) or c.trechos):
            refs = ctx._expandir(t.ref)
            textos = self.grafo.versiculos(refs)
            refs = [r for r in refs if r in textos]
            com_nome = [r for r in refs if any(rx.search(textos[r]) for rx in rxs) and r not in excluir]
            n = 0
            for r in (com_nome if exigir_nome else (com_nome or refs)):
                if n >= por_trecho or (total is not None and len(out) >= total):
                    break
                if all(r != x for x, _ in out):
                    out.append((r, textos[r]))
                    c.versiculos.setdefault(r, textos[r])
                    n += 1
        if ordem_texto:   # (2026-12-19, D2) a lista final na ordem do texto, não na da busca
            out.sort(key=lambda p: tuple(int(x) for x in re.findall(r"\d+", p[0])[:2]))
        return out

    def candidatos_de_nome(self):
        """{forma exibida: [chaves normalizadas]} para a sugestão de nome: apelidos (com as variantes; inclui os nomes
        do texto sem nó) e formas latinas do léxico com nó no grafo (exibidas em português quando o nó tem nome
        português)."""
        if self._cand is None:
            cand = {}
            for ap in self.apelidos.values():
                if ap.get("ids") or ap.get("formas_lexico"):
                    chaves = [normalizar(ap["forma"])] + [normalizar(v) for v in ap.get("variantes", [])]
                    cand.setdefault(ap["forma"], []).extend(chaves)
            formas = self.formas_latinas if self.formas_latinas is not None else _formas_latinas_do_repositorio()
            por_base = {}
            for i in self._ids:
                por_base.setdefault(i.split("@")[0], []).append(i)
            for forma, base in formas.items():
                ids = por_base.get(base, [])
                if not ids:   # o léxico cobre o AT inteiro: só nomes com nó no grafo de Gênesis 1–50
                    continue
                exibida = next((sem_marca_de_homonimo(self.nomes_pt[i]) for i in ids if i in self.nomes_pt), base)
                cand.setdefault(exibida, []).append(normalizar(forma))
            self._cand = cand
        return self._cand

    def _sugestao(self, pergunta, mencoes):
        """Texto por código para nome não reconhecido (D2/D6, 2026-11-19): «Não encontrei ‘Issac’ em Gênesis 1–50.
        Você quis dizer Isaac?» — só pergunta, nunca resolve sozinho. Sem candidato, só diz que não encontrou, e só
        quando a palavra tem maiúscula no meio da frase e a pergunta não reconheceu nome nenhum. None: segue."""
        palavras = nao_reconhecidas(pergunta, mencoes, self.apelidos)
        linhas = []
        for w in palavras:
            s = sugestoes(w, self.candidatos_de_nome())
            if s:
                opcoes = s[0] if len(s) == 1 else ", ".join(s[:-1]) + " ou " + s[-1]
                linhas.append(f"Não encontrei ‘{w}’ em Gênesis 1–50. Você quis dizer {opcoes}?")
        if not linhas and not mencoes:
            meio = [w for w in palavras if w[:1].isupper() and normalizar(w) not in indice_apelidos(self.apelidos)
                    and pergunta.find(w) > 0 and pergunta[:pergunta.find(w)].rstrip()[-1:] not in ".!?:;"]
            linhas = [f"Não encontrei ‘{w}’ em Gênesis 1–50 (Vulgata Clementina)." for w in meio]
        return "\n\n".join(linhas) if linhas else None

    def _perfil(self, pergunta, mencoes, m, c):
        """Perfil da pessoa por código (consulta/perfil.py): uma parte por pessoa (homônimos separados; Abram/Abraham
        juntos pela RENAMED), com os fatos dela, os dos filhos (mãe, nomeação) e as renomeações dos nós ligados."""
        partes, refs = [], []
        expandir = (lambda s: expandir_renomeacoes(self.grafo, s))
        for grupo in perfil_mod.grupos_de_pessoa(m.ids, expandir):
            ids, _ = expandir(set(grupo))
            fatos = self.grafo.relacoes(ids)
            nos = {i for f in fatos for i in (f.origem, f.destino)} - set(ids)
            fatos += [f for f in self.grafo.relacoes(nos) if f.relacao == "RENAMED" and f not in fatos]
            filhos = set(filhos_de(fatos, ids))
            fatos += [f for f in self.grafo.relacoes(filhos) if f not in fatos and (
                ((v := vinculo_parental(f)) and v.filho in filhos) or (f.relacao == "NOMINAVIT" and f.destino in filhos))]
            entidades = self.grafo.entidades(set(ids) | {i for f in fatos for i in (f.origem, f.destino)})
            # filiações dos pais (2026-11-24): irmãos pela mesma lista de filhos (11:26), só na seção de irmãos
            pais = {v.genitor for f in fatos if (v := vinculo_parental(f)) and v.filho in ids}
            dos_pais = [f for f in self.grafo.relacoes(pais) if vinculo_parental(f)]
            # (2026-11-26) filiações dos outros filhos dos mesmos pais: a mãe de cada irmão (meios-irmãos)
            irmaos = {v.filho for f in dos_pais if (v := vinculo_parental(f)) and v.genitor in pais} - set(ids)
            dos_pais += [f for f in self.grafo.relacoes(irmaos) if vinculo_parental(f) and f not in dos_pais]
            # (2026-11-27) o gênero dos irmãos pelo grafo: relações em que o irmão é a origem e que só uma mulher tem
            # (UXOR_DE, CONCUBINA_DE, ANCILLA_DE, FILIA_DE, SOROR_DE, PEPERIT); nunca pela terminação latina
            # (2026-11-29) também as que só um homem tem (conclusoes.marca_genero): gênero conhecido × desconhecido
            dos_pais += [f for f in self.grafo.relacoes(irmaos) if f not in dos_pais
                         and any(marca_genero(f, x) for x in irmaos)]
            # falas da própria pessoa (teste real do v19, 2026-11-26: 14:19 de Melquisedeque)
            falas = self.grafo.falas_de(ids)
            verso_falas = self.grafo.versiculos({r for f in falas for r in f.referencias})
            sec = perfil_mod.secoes_do_perfil(m, sorted(ids), fatos, entidades, self.nomes_pt, self.nomes_pt_lexico,
                                              self.buscar_verso, self.glosas, fatos_dos_pais=dos_pais,
                                              falas=falas, versiculos=verso_falas, formas_de=self.formas_de,
                                              versiculos_fn=self.grafo.versiculos,
                                              mortes_como_agente=self.mortes_como_agente(ids))
            for cs in sec.values():
                completar_oracoes(cs, self.grafo.versiculos)
                explicar_e_ordenar_nomeacoes(cs, self.grafo.versiculos)
            ordem = [i for i in perfil_mod.ordem_renomeacao(sorted(ids), fatos)]
            pt = list(dict.fromkeys(nome_legivel(i, self.nomes_pt) for i in ordem))
            lat = list(dict.fromkeys(nome_legivel(i) for i in ordem))
            # (2026-11-27) homônimo com nome português: a marca fica uma vez só, no nome português
            # («Henoc (de Gn 4:17) (latim: Henoch)»)
            lat_tit = [sem_marca_de_homonimo(l) if any(p != l and p.endswith(l[len(sem_marca_de_homonimo(l)):])
                                                        and l != sem_marca_de_homonimo(l) for p in pt) else l
                       for l in lat]
            # (2026-11-27) nós diferentes com o mesmo nome (Sela × Sella): a marca acrescentada ao português não faz o
            # nome «diferente» do latino («Sela (de Gn 38:5)», sem «(latim: Sela)»)
            so_marca = all(sem_marca_de_homonimo(nome_legivel(i, self.nomes_pt)) == sem_marca_de_homonimo(nome_legivel(i))
                           for i in ordem)   # também «Seir» × «Seir (de Gn 14:6)»: sem «(latim: Seir (de Gn 14:6))»
            titulo = " / ".join(pt) + ("" if pt == lat or so_marca else f" (latim: {' / '.join(lat_tit)})")
            partes.append((titulo, " / ".join(pt), sec))
            # (2026-12-04, regra do usuário) rodapé = versículos citados no texto de cada linha + as âncoras desses
            # versículos (pelo fato da linha) + apoios explícitos (43:29); as demais ocorrências não vão ao rodapé
            por_chave = {tuple(f.chave): f for f in fatos + dos_pais}
            refs += [r for cs in sec.values() for cc in cs for r in refs_do_rodape_da_linha(cc, por_chave)]
        # (teste real do v19, 2026-11-26) só versículos com uma forma do nome da pessoa: a busca semântica trazia
        # 37:25, 24:9-10 e 44:9-10 para Melquisedeque
        # (decisão do usuário, 2026-12-19, D2) «O que o grafo não cobre»: sem versículo já citado no corpo do perfil; até 3
        # por trecho da busca, 12 no total; fala e narração indistintas; a lista final na ordem do texto
        citados_no_corpo = {r for _, _, sec in partes for cs in sec.values() for cc in cs
                            for r in refs_citadas_no_corpo(cc.frase)}
        versos = self.versos_dos_trechos(c, mencoes, por_trecho=3, exigir_nome=True, excluir=citados_no_corpo,
                                         total=12, ordem_texto=True)
        # (decisão do usuário, 2026-12-19, C3) menos de 12: completa por código com versículos de Gn 1–50 que têm uma forma
        # do nome da pessoa (homônimos pelo id: consulta/homonimos.resolver), sem os citados no corpo, na ordem do texto
        if len(versos) < 12:
            ja = {r for r, _ in versos}
            for r, t in self.versos_com_o_nome(m.ids, excluir=citados_no_corpo | ja):
                if len(versos) >= 12:
                    break
                versos.append((r, t))
                c.versiculos.setdefault(r, t)
            versos.sort(key=lambda p: tuple(int(x) for x in re.findall(r"\d+", p[0])[:2]))
        tipos_partes = [next((e.tipo for e in self.grafo.entidades(set(g))), None)
                        for g in perfil_mod.grupos_de_pessoa(m.ids, expandir)]
        # (2026-12-25, pedido do usuário) sem trecho novo: «já estão citados acima» se há versículo com o nome (todos
        # citados no corpo); «a busca não encontrou trechos» só quando não há nenhum
        ja_citados = not versos and bool(self.versos_com_o_nome(m.ids))
        texto = perfil_mod.texto_do_perfil(partes, versos, tipos=tipos_partes, falante_de_nome=self.falante_de_nome,
                                           trechos_ja_citados=ja_citados)
        # âncora do falante de cada trecho (30:9 Lia em 30:11; 49:1 Jacob nas bênçãos): rodapé
        refs += [a[0] for r, t in versos for a in falas_texto.ancoras(falas_texto.partes(r, t, self.falante_de_nome))
                 if a[0] != r]
        versiculos = self.grafo.versiculos([x for r in dict.fromkeys(refs) for x in ctx._expandir(r)])
        versiculos.update(dict(versos))
        resp = self._direta(pergunta, texto, "perfil_codigo", versiculos, mencoes)
        # rodapé de fontes (2026-11-19): as citações que ficaram fora do texto (âncoras e demais) também aparecem aqui;
        # versículo já mostrado inteiro (trechos da busca) não se repete
        ordem = sorted(dict.fromkeys(refs + refs_citadas_no_corpo(texto)),
                       key=lambda r: tuple(int(n) for n in re.findall(r"\d+", r)[:2]))
        # (2026-12-19, pedido do usuário: o rodapé trazia 4:23, âncora do falante do trecho 4:24, sem o 4:24) regra do
        # rodapé de 2026-12-10 — versículos citados no corpo + âncoras de cada linha do corpo: o trecho da busca é uma
        # linha do corpo que cita o versículo, então ele entra no rodapé junto com a âncora dele
        ordem = sorted(dict.fromkeys(ordem + [r for r, _ in versos]),
                       key=lambda r: tuple(int(n) for n in re.findall(r"\d+", r)[:2]))
        fontes = fontes_do_rodape(ordem, versiculos, texto, incluir={r for r, _ in versos})
        if fontes:
            resp.texto += "\n\n---\nFontes (Vulgata Clementina):\n" + "\n".join(
                f"- {ctx.ref_curta(r)}: {t}" for r, t in fontes.items())
        resp.fontes = fontes
        return resp

    def _por_chave(self, c):
        """{chave: Fato} dos fatos das conclusões do contexto (para as âncoras de cada linha, 2026-12-10): os do contexto
        e, pelos ids das relações das conclusões, os do grafo (o contexto lista só uma parte)."""
        por_chave = {tuple(f.chave): f for f in (c.fatos or [])}
        ids = {x for cc in c.conclusoes for k in (cc.relacoes or []) for x in (k[0], k[2])}
        if ids:
            por_chave.update({tuple(f.chave): f for f in self.grafo.relacoes(ids) if tuple(f.chave) not in por_chave})
        return por_chave

    def versos_com_o_nome(self, ids, excluir=()):
        """[(ref, texto)] dos versículos de Gn 1–50 com uma forma latina do nome de um dos ids, na ordem do texto; o
        versículo só conta para o id que consulta/homonimos.resolver dá para o nome-base nele (homônimos não se
        misturam; fora das passagens registradas, nenhum)."""
        from consulta.homonimos import resolver
        from consulta.recuperacao import regex_forma
        if getattr(self, "_todos_versos", None) is None:
            refs = [f"Genesis {c}:{v}" for c in range(1, 51) for v in range(1, 90)]
            todos = self.grafo.versiculos(refs)
            self._todos_versos = sorted(todos.items(), key=lambda p: tuple(int(x) for x in re.findall(r"\d+", p[0])[:2]))
        formas_fn = getattr(getattr(self.recuperador, "lexico", self.recuperador), "formas_fn", None)
        rxs = []   # (base, id, regex)
        for i in ids:
            base = str(i).split("@")[0]
            if base == "Deus":
                continue
            try:
                formas = set(formas_fn(i)) if formas_fn else {base}
            except Exception:  # noqa: BLE001 (formas indisponíveis)
                formas = {base}
            for f in formas | {base}:
                if f[:1].isupper():
                    rxs.append((base, i, re.compile(regex_forma(f))))
        out = []
        for r, t in self._todos_versos:
            if r in excluir:
                continue
            if any(rx.search(t) and resolver(base, r) == i for base, i, rx in rxs):
                out.append((r, t))
        return out

    def mortes_como_agente(self, ids):
        """[(vítima, atributo morte)] em que um dos ids é agente (detalhes.agentes do atributo `morte` no grafo; 2026-12-19,
        pedido do usuário). Índice agente -> eventos montado uma vez por consulta (os atributos vêm do grafo)."""
        if getattr(self, "_mortes_por_agente", None) is None:
            from consulta.conclusoes import agentes_da_morte
            idx = {}
            for e in self.grafo.entidades(set(self._ids)):
                for a in e.atributos:
                    if a.nome == "morte" and a.fato is not False:
                        for ag in agentes_da_morte(a):
                            idx.setdefault(ag, []).append((e.id, a))
            self._mortes_por_agente = idx
        vistos, out = set(), []
        for i in sorted(ids):
            for vitima, a in self._mortes_por_agente.get(i, []):
                juntos = tuple(sorted(s.strip() for s in str((a.detalhes or {}).get("mortos_juntos") or vitima).split(";")))
                if (juntos, tuple(a.referencias)) not in vistos:   # Hemor e Siquém: um evento, uma linha
                    vistos.add((juntos, tuple(a.referencias)))
                    out.append((vitima, a))
        return out

    def falante_de_nome(self, forma):
        """(2026-12-04) nome exibido da PESSOA de uma forma latina colada ao verbo de fala («locutus est Joseph»); Deus
        pelas formas divinas; None se não for pessoa do grafo ou se houver mais de uma (homônimos)."""
        if forma in ("Dominus", "Deus"):
            return "Deus"
        if getattr(self, "_forma_base", None) is None:
            formas = self.formas_latinas if self.formas_latinas is not None else _formas_latinas_do_repositorio()
            self._forma_base = dict(formas)
        base = self._forma_base.get(forma, forma)
        tipos = self.tipos_dos_nos()
        pessoas = [i for i in self._ids if i.split("@")[0] == base and tipos.get(i) == "persona"]
        if len(pessoas) != 1:
            return None
        return self.nome_exibido(pessoas[0]) or pessoas[0]

    def _perfil_coisa(self, pergunta, mencoes, m, c):
        """Perfil por código de um nó que não é pessoa (consulta/perfil_coisa.py, 2026-12-03): o que o grafo registra
        (com o verbo latino), as falas que o mencionam (marcadas), o que o grafo não cobre (menções e trechos da busca)."""
        partes, refs, todos_trechos = [], [], []
        gn = self.versiculos_genesis()
        versos_busca = []
        for t in (getattr(c, "trechos_busca", None) or c.trechos):
            textos = self.grafo.versiculos(ctx._expandir(t.ref))
            versos_busca += [(r, textos[r]) for r in ctx._expandir(t.ref) if r in textos]
        for i in m.ids:
            fatos = self.grafo.relacoes({i})
            N = (lambda x: nome_legivel(x, self.nomes_pt))
            nome_i = perfil_coisa_mod.glosa(i, self.glosas, N)
            sep = []
            if any(f.relacao == "SEPULTUS_IN" and f.destino == i for f in fatos):
                entidades = self.grafo.entidades({i} | {x for f in fatos for x in (f.origem, f.destino)})
                mi = Mencao(m.forma, [i], m.origem, m.revisado, [])
                sep = calcular_conclusoes(f"Quem foi sepultado em {m.forma}?", [mi], fatos, entidades, {i}, self.nomes_pt,
                               self.nomes_pt_lexico, self.buscar_verso, self.glosas, formas_de=self.formas_de)
            sec = perfil_coisa_mod.secoes_da_coisa(i, fatos, N, self.glosas, sep)
            for cs in sec.values():
                completar_oracoes(cs, self.grafo.versiculos)
            trechos = perfil_coisa_mod.nao_cobre(i, fatos, sec, gn, versos_busca)
            titulo = perfil_coisa_mod.titulo_da_coisa(i, nome_i, fatos)
            partes.append(perfil_coisa_mod.texto_da_coisa(titulo, nome_i, sec, trechos))
            # (2026-12-10) regra dos perfis: só os citados de cada linha e as âncoras dela (fato, falante, apoio)
            por_chave = {tuple(f.chave): f for f in fatos}
            refs += [r for cs in sec.values() for cc in cs for r in refs_do_rodape_da_linha(cc, por_chave)]
            todos_trechos += trechos
        texto = "\n".join(partes)
        versiculos = self.grafo.versiculos([x for r in dict.fromkeys(refs) for x in ctx._expandir(r)])
        versiculos.update(dict(todos_trechos))
        resp = self._direta(pergunta, texto, "perfil_coisa_codigo", versiculos, mencoes)
        ordem = sorted(dict.fromkeys(refs + refs_citadas_no_corpo(texto)),
                       key=lambda r: tuple(int(n) for n in re.findall(r"\d+", r)[:2]))
        fontes = fontes_do_rodape(ordem, versiculos, texto)
        if fontes:
            resp.texto += "\n\n---\nFontes (Vulgata Clementina):\n" + "\n".join(
                f"- {ctx.ref_curta(r)}: {t}" for r, t in fontes.items())
        resp.fontes = fontes
        return resp

    def tipos_dos_nos(self):
        """{id: tipo} de todos os nós do grafo (para a guarda, 2026-12-03)."""
        if getattr(self, "_tipos_nos", None) is None:
            self._tipos_nos = {e.id: e.tipo for e in self.grafo.entidades(set(self._ids))}
        return self._tipos_nos

    def nome_exibido(self, ident):
        """Nome exibido de um nó: o português (nomes_pt) ou, para os nós de glosa, a glosa; None sem nenhum."""
        if ident in self.nomes_pt:
            return sem_marca_de_homonimo(self.nomes_pt[ident])
        g = (self.glosas or {}).get(ident)
        return (g.get("glosa") if isinstance(g, dict) else g) or None

    def _termo_da_pergunta(self, pergunta, mencoes, tipos):
        """(termo, menção da pessoa) quando a pergunta é sobre um objeto de ocorrencias.TERMOS com UMA pessoa mencionada
        (e nenhuma outra menção): «fale sobre a túnica de josé», «tunica Joseph». Sem pessoa, None (2026-12-04, pedido
        do usuário: a palavra sozinha juntaria objetos de pessoas diferentes — 3:21 Adão e Eva × 37:3 José)."""
        termos = ocorrencias_mod.termos_da_pergunta(pergunta)
        if len(termos) != 1:
            return None
        pessoas = [m for m in mencoes if any(tipos.get(i) == "persona" for i in m.ids)]
        if len(pessoas) == 1 and len(mencoes) == 1:
            return termos[0], pessoas[0]
        return None

    def _ocorrencias(self, pergunta, mencoes, alvo):
        termo, m = alvo
        versos = self.versiculos_genesis()
        formas, nome_p = set(), None
        if m:
            for i in m.ids:
                formas |= set(self.formas_de(i)) | {i.split("@")[0]}
            nome_p = " / ".join(dict.fromkeys(nome_legivel(i, self.nomes_pt) for i in m.ids))
        corpo, refs = ocorrencias_mod.resposta_ocorrencias(termo, versos, m, formas, nome_p)
        fontes = {r: versos[r] for r in refs}
        rodape = ""
        if fontes:
            rodape = "\n\n---\nFontes (Vulgata Clementina):\n" + "\n".join(
                f"- {ctx.ref_curta(r)}: {t}" for r, t in fontes.items())
        ver = verificar(corpo, fontes)
        self._registrar(pergunta, mencoes, "ocorrencias_codigo", [])
        return Resposta(texto=ver.texto + rodape, bruta=corpo, contexto=ctx.Contexto(texto="", versiculos=fontes),
                        mencoes=list(mencoes), verificacao=ver, fontes=fontes, modo="ocorrencias_codigo")

    def versiculos_genesis(self):
        """{ref: texto} de todos os versículos de Gn 1–50 (nós Versiculo), para a verificação de menção e «único»."""
        if not hasattr(self, "_versiculos_gn"):
            refs = [f"Genesis {c}:{v}" for c in range(1, 51) for v in range(1, 81)]
            todos = self.grafo.versiculos(refs)
            self._versiculos_gn = {r: todos[r] for r in refs if r in todos}
        return self._versiculos_gn

    def _verificar(self, pergunta, afirmacao, mencoes, c):
        """Verificação de afirmação por código (consulta/verificacao.py): veredito, o que o texto diz, falas, parte 3
        e, sem cobertura, os trechos da busca. Sem LLM; citações conferidas pelo verificador."""
        from consulta.verificador import _refs_em

        def falante(x):
            return (self.nomes_pt or {}).get(x) or (self.nomes_pt_lexico or {}).get(x) or nome_legivel(x)

        def conclusoes_de(q):
            return self.recuperar(q)[1].conclusoes

        vctx = verificacao_mod._Ctx(self.grafo, lambda i: nome_legivel(i, self.nomes_pt), self.glosas, mencoes,
                                    falante, conclusoes_de, self.versiculos_genesis)
        r = verificacao_mod.verificar(afirmacao, vctx)
        trechos = self.versos_dos_trechos(c, mencoes, por_trecho=2) if r.trechos else []
        texto = verificacao_mod.texto_da_resposta(afirmacao, r, trechos)
        refs = list(dict.fromkeys(x for grupo in _refs_em(texto) for x in grupo))
        versiculos = self.grafo.versiculos(refs)
        versiculos.update(dict(trechos))
        resp = self._direta(pergunta, texto, "verificacao_codigo", versiculos, mencoes)
        fontes = fontes_do_rodape(refs, versiculos, texto)
        if fontes:
            resp.texto += "\n\n---\nFontes (Vulgata Clementina):\n" + "\n".join(
                f"- {ctx.ref_curta(x)}: {t}" for x, t in fontes.items())
        resp.fontes, resp.veredito = fontes, r
        return resp

    def _resolver_pronome(self, pergunta, anteriores):
        """(pergunta reescrita, aviso) se a pergunta não tem nome e tem pronome (D3, 2026-11-19): usa o nome da
        pergunta anterior mais recente do chat que tinha nome. (None, texto) se não há a quem se referir ou se a
        anterior cita mais de uma pessoa. (pergunta, None) se não se aplica."""
        p = PRONOME.search(pergunta)
        if not p or reconhecer(pergunta, self._ids, self.apelidos, self.resolver_latim):
            return pergunta, None
        for anterior in reversed(list(anteriores or [])):
            mencoes = [m for m in reconhecer(anterior, self._ids, self.apelidos, self.resolver_latim)
                       if m.ids or m.formas_lexico]
            if not mencoes:
                continue
            pessoas = [m for m in mencoes if m.ids != ["Deus"]] or mencoes
            exibidos = [next((sem_marca_de_homonimo(self.nomes_pt[i]) for i in m.ids if i in self.nomes_pt), m.forma)
                        for m in pessoas]
            if len(pessoas) > 1:
                return None, (f"A pergunta usa ‘{p.group(0)}’, e a pergunta anterior cita "
                              f"{', '.join(exibidos[:-1])} e {exibidos[-1]}. Escreva o nome de quem você quer saber.")
            m, nome_pt = pessoas[0], exibidos[0]
            nome = m.forma[:1].upper() + m.forma[1:]
            q = _POSSESSIVO.sub(lambda x: f"{_ARTIGO[x.group(1).lower()]} {x.group(2)} de {nome}", pergunta)
            q = re.sub(r"\bde(?:le|la|les|las)\b", f"de {nome}", q, flags=re.I)
            q = re.sub(r"\b(?:ele|ela|eles|elas)\b", nome, q, flags=re.I)
            return q, f"(Entendi ‘{p.group(0)}’ como {nome_pt}, da pergunta anterior.)"
        return None, (f"A pergunta usa ‘{p.group(0)}’, mas não encontrei a quem se refere: nenhuma pergunta anterior "
                      "deste chat tem um nome. Escreva o nome (ex.: ‘e a mulher de Isaac?’).")

    def perguntar(self, pergunta, anteriores=()):
        """anteriores: perguntas anteriores do usuário no mesmo chat, da mais antiga para a mais recente (só para
        resolver pronomes, D3). Homônimo único no trecho sai sem «(de Gn C:V)» (2026-11-20)."""
        resp = self._perguntar_com_pronome(pergunta, anteriores)
        resp.texto = sem_linhas_repetidas(sem_sufixo_de_homonimo(resp.texto, self._bases_sem_sufixo))
        corpo, sep, rodape = resp.texto.partition("\n---\n")
        resp.texto = corpo + sep + ordenar_rodape(rodape)
        if resp.fontes:   # (2026-12-04) também as fontes, na ordem do livro
            resp.fontes = dict(sorted(resp.fontes.items(), key=lambda kv: _chave_ref(kv[0])))
        return resp

    def _perguntar_com_pronome(self, pergunta, anteriores=()):
        if not re.search(r"[A-Za-zÀ-ÿ0-9]", pergunta or ""):
            # pergunta vazia ou só pontuação («?», teste real de 2026-11-19): ajuda por código, sem LLM
            return self._direta(pergunta, AJUDA, "ajuda")
        lido = leitura.ler(pergunta, self.grafo.versiculos)
        if lido:   # «abra Gênesis 21:3» (2026-11-19): versículos literais por código, sem relações nem LLM
            return self._direta(pergunta, lido[0], "leitura", lido[1])
        original, aviso = pergunta, None
        reescrita, aviso = self._resolver_pronome(pergunta, anteriores)
        if reescrita is None:   # pronome sem a quem se referir: pede o nome, por código
            return self._direta(original, aviso, "pronome_sem_nome")
        pergunta = reescrita
        resp = self._perguntar(pergunta)
        if aviso:
            resp.texto = aviso + "\n\n" + resp.texto
            resp.bruta = aviso + "\n\n" + resp.bruta
        return resp

    def _perguntar(self, pergunta):
        mencoes, c = self.recuperar(pergunta)
        sugestao = self._sugestao(pergunta, mencoes)
        if sugestao:   # nome não reconhecido: pergunta por código, sem LLM (2026-11-19)
            return self._direta(pergunta, sugestao, "sugestao", mencoes=mencoes)
        afirmacao = verificacao_mod.detectar(pergunta)
        if afirmacao and self.respostas_por_codigo:
            # «É correto dizer que…», «…, certo?», pergunta polar (PROPOSTA_VERIFICACAO.md, 2026-11-24): veredito por
            # código, antes do perfil e da criação (o caso real «Deus criou tudo o que existe?» caía na lista)
            return self._verificar(pergunta, afirmacao, mencoes, c)
        tipos = {e.id: e.tipo for e in self.grafo.entidades({i for m in mencoes for i in m.ids})}
        alvo_perfil = perfil_mod.pessoa_do_perfil(pergunta, mencoes, tipos)
        if alvo_perfil:   # «o que Isaac fez?», «quem foi Isaac?» (D4, 2026-11-19): perfil inteiro por código, sem LLM
            return self._perfil(pergunta, mencoes, alvo_perfil, c)
        alvo_coisa = perfil_coisa_mod.coisa_do_perfil(pergunta, mencoes, tipos, self.glosas)
        if alvo_coisa:   # «O que é a árvore da ciência do bem e do mal?» (2026-12-03): perfil de coisa, sem LLM
            return self._perfil_coisa(pergunta, mencoes, alvo_coisa, c)
        alvo_termo = self._termo_da_pergunta(pergunta, mencoes, tipos)
        tentativas, modo = [], "modelo"
        if eh_pergunta_de_criacao(c.conclusoes):
            # «O que Deus criou?» (2026-11-14): corpo montado por código a partir das conclusões, SEM LLM — todos os
            # verbos, a frase das ordens e o aviso sempre presentes (o modelo copiava só o primeiro grupo)
            bruta, modo = resposta_criacao(c.conclusoes), "criacao_codigo"
        elif tem_inferencia(c.conclusoes):
            # relação que o grafo não tem + nota de inferência (2026-11-17): corpo inteiro por código, SEM LLM — o que
            # o texto registra, o que não diz e a nota marcada (o modelo inventava fala e parto em «mãe de Perez»)
            bruta, modo = resposta_inferencia(c.conclusoes), "inferencia_codigo"
        elif self.respostas_por_codigo and tem_nomeacao(c.conclusoes):
            # nomeação (teste real do v17, 2026-11-20: «Quem deu o nome a Benjamin?» ia ao modelo e caía na reserva):
            # corpo inteiro por código, inclusive com mais de um nomeador ou nome dado
            bruta, modo = resposta_inferencia(c.conclusoes), "nomeacao_codigo"
        elif self.respostas_por_codigo and tem_parentesco(c.conclusoes):
            # cônjuge/pai/mãe/filhos (teste real do v14, 2026-11-17: o modelo omitiu Agar e Cetura, usou 49:31 — fala de
            # Jacó — como fato e inventou que 23:1-2 diz «esposa»): corpo inteiro por código, SEM LLM
            bruta, modo = resposta_inferencia(c.conclusoes), "parentesco_codigo"
        elif self.respostas_por_codigo and tem_sepultamento(c.conclusoes):
            # sepultados num lugar (2026-12-03) e, desde 2026-12-10, «Onde foi sepultada Sara?»: por código, com o nome
            # exibido do lugar; depois do parentesco, para a pergunta composta (Q064) continuar como parentesco
            bruta, modo = resposta_inferencia(c.conclusoes), "sepultamento_codigo"
        elif self.respostas_por_codigo and tem_morte(c.conclusoes):
            # «Onde morreu X?» (2026-12-17, pedido do usuário; «Onde morreu Raquel?» ia ao modelo, 24 s): por código,
            # narração, fala com o falante e a negativa só quando o texto não situa a morte
            bruta, modo = resposta_inferencia(c.conclusoes), "morte_codigo"
        elif self.respostas_por_codigo and alvo_termo:
            # objeto sem nó (2026-12-04: «fale sobre a túnica de josé» -> o modelo negou a menção): ocorrências por
            # código no texto latino, no relato da pessoa; a negativa só com zero ocorrências
            return self._ocorrencias(pergunta, mencoes, alvo_termo)
        else:
            mensagens = montar_mensagens(c.texto, pergunta, self.sem_raciocinio)
            bruta = self.llm.gerar(mensagens)
        if self.guarda and modo == "modelo":
            motivos = guarda_mod.avaliar(bruta, c, self._ids, self.apelidos, self.resolver_latim,
                                         tipos=self.tipos_dos_nos(), formas_fn=self.formas_de,
                                         versiculos_texto=self.versiculos_genesis())
            tentativas.append((bruta, motivos))
            if motivos:   # uma nova tentativa, com os motivos
                mensagens = mensagens + [{"role": "assistant", "content": bruta},
                                         {"role": "user", "content": NOVA_TENTATIVA.format(motivos="; ".join(motivos))}]
                bruta = self.llm.gerar(mensagens)
                motivos = guarda_mod.avaliar(bruta, c, self._ids, self.apelidos, self.resolver_latim,
                                         tipos=self.tipos_dos_nos(), formas_fn=self.formas_de,
                                         versiculos_texto=self.versiculos_genesis())
                tentativas.append((bruta, motivos))
                modo = "modelo_2a_tentativa"
                if motivos:   # falhou de novo: reserva por código (conclusões ou fatos, e os trechos da busca)
                    bruta = resposta_reserva(c, self.versos_dos_trechos(c, mencoes))
                    modo = "conclusoes"
        if modo in ("modelo", "modelo_2a_tentativa"):
            # (2026-12-03) nome exibido no lugar da forma da pergunta, «a serpente», citação repetida uma vez só
            bruta = pos_modelo.corrigir(bruta, mencoes, self.nome_exibido)
        if modo in ("modelo", "modelo_2a_tentativa"):   # referência sem trecho: o código insere o literal (2026-11-16)
            bruta, _ = com_trechos(bruta, c)
        if modo not in ("criacao_codigo", "inferencia_codigo", "parentesco_codigo", "nomeacao_codigo",
                        "sepultamento_codigo", "morte_codigo"):   # nota sempre no corpo, por código (2026-11-14)
            bruta, _ = com_inferencias(bruta, c.conclusoes)
        if modo == "conclusoes":
            # (2026-12-04) a reserva é texto do CÓDIGO: as frases dos fatos citam versículos que o contexto do modelo
            # não carrega (35:23, 25:5, 25:7 em «Por que Isaac abençoou Jacó?»); o texto deles vem do grafo, para o
            # verificador conferir em vez de apagar trechos verdadeiros
            citados = {f"Genesis {m.group(1)}:{m.group(2)}" for m in re.finditer(r"\bGn (\d+):(\d+)\b", bruta)}
            faltam = citados - set(c.versiculos)
            if faltam:
                c.versiculos = {**c.versiculos, **(self.grafo.versiculos(faltam) or {})}
        ver = verificar(bruta, c.versiculos)
        # (2026-12-10, regra dos perfis em todas as respostas) rodapé = versículos citados no corpo + âncoras de cada
        # linha do corpo (fato da linha, âncoras declaradas, apoios) + trecho sem os nomes rebaixado de uma principal
        # citada (30:24 -> 30:23); as demais ocorrências das conclusões não vão mais ao rodapé
        refs = refs_do_rodape(ver.texto, c.conclusoes, self._por_chave(c), getattr(c, "rebaixados", {}))
        textos = dict(c.versiculos)
        faltam = [r for r in refs if r not in textos]
        if faltam:   # âncora fora do contexto do modelo: texto pelo grafo
            textos.update(self.grafo.versiculos(faltam) or {})
        fontes = {r: textos[r] for r in refs if r in textos}
        # versículo já mostrado inteiro no corpo (trechos da reserva) não se repete no rodapé
        corpo_fontes = fontes_do_rodape(list(fontes), fontes, ver.texto)
        rodape = ""
        if corpo_fontes:
            rodape = "\n\n---\nFontes (Vulgata Clementina):\n" + "\n".join(
                f"- {ctx.ref_curta(r)}: {t}" for r, t in corpo_fontes.items())
        if ver.removidas:
            rodape += f"\n\n[{len(ver.removidas)} citação(ões) removida(s) por não constar(em) no texto]"
        if ver.refs_fora_do_contexto:
            rodape += "\n[Aviso: versículos citados fora do contexto recuperado: " + \
                ", ".join(ctx.ref_curta(r) for r in ver.refs_fora_do_contexto) + "]"
        self._registrar(pergunta, mencoes, modo, tentativas)
        return Resposta(texto=ver.texto + rodape, bruta=bruta, contexto=c, mencoes=mencoes, verificacao=ver,
                        fontes=fontes, modo=modo, tentativas=tentativas)


def sem_linhas_repetidas(texto):
    """Nunca repetir linhas idênticas na resposta (teste real da Pipe 0.1.974a0d, 2026-11-26: «Quem é a mãe de Seir?»
    dava a mesma linha duas vezes): item de lista («- …») igual a outro já mostrado sai, no corpo e no rodapé (cada um
    à parte). Títulos, linhas em branco e o resto ficam (os títulos de seção se repetem entre as partes do perfil)."""
    def limpar(parte):
        vistas, out = set(), []
        for l in parte.split("\n"):
            if l.startswith("- ") and l in vistas:
                continue
            vistas.add(l)
            out.append(l)
        return "\n".join(out)
    corpo, sep, rodape = texto.partition("\n---\n")
    return limpar(corpo) + sep + limpar(rodape)


# linha de trecho da busca: «- Gn C:V: «…»» e, desde 2026-12-04, com o rótulo de fala × narração («- Gn C:V (narração):
# «…»», «- Gn C:V: (narração) «…» · (fala de X, não é narração) «…»»)
_LINHA_TRECHO = re.compile(r"^- Gn \d+:\d+(?:-\d+)?(?: \([^«\n]*?\))?: .*?«.*»\.?$", re.M)


def refs_citadas_no_corpo(texto):
    """Versículos CITADOS no corpo (nas frases), sem as linhas de trechos da busca («- Gn C:V: «texto inteiro»»)."""
    from consulta.verificador import _refs_em
    return list(dict.fromkeys(r for g in _refs_em(_LINHA_TRECHO.sub("", texto)) for r in g))


_LIVROS = {"Gn": 1, "Genesis": 1, "Ex": 2, "Exodus": 2}


def _chave_ref(ref):
    """(livro, capítulo, versículo) de «Gn 30:9», «Genesis 30:9», «Gn 41:50-52» (o 1º versículo)."""
    m = re.match(r"\s*([A-Za-zê]+)\.?\s*(\d+):(\d+)", ref or "")
    return (_LIVROS.get(m.group(1), 99), int(m.group(2)), int(m.group(3))) if m else (99, 0, 0)


_LINHA_FONTE = re.compile(r"^- ([A-Za-zê]+ \d+:\d+)")


def ordenar_rodape(rodape):
    """(pedido do usuário, 2026-12-04: «rodapé em ordem de livro, capítulo e versículo em todas as respostas» — a taça
    vinha 44:2, 44:1, 44:5, 44:4…) cada sequência de linhas «- Gn C:V: …» do rodapé, na ordem do livro; cabeçalhos e
    demais linhas no lugar. Ordenação estável (o mesmo versículo mantém a ordem)."""
    linhas, out, bloco = rodape.split("\n"), [], []
    for ln in linhas + [None]:
        if ln is not None and _LINHA_FONTE.match(ln):
            bloco.append(ln)
            continue
        out += sorted(bloco, key=lambda x: _chave_ref(_LINHA_FONTE.match(x).group(1)))
        bloco = []
        if ln is not None:
            out.append(ln)
    return "\n".join(out)


RELACOES_CONJUGE = ("UXOR_DE", "CONCUBINA_DE")


def resto_da_ocorrencia(f, ref):
    """Os outros versículos da ocorrência de f em intervalo que contém `ref` («Genesis 29:22-23», ref 29:23 ->
    [29:22]); vazio se `ref` não está numa ocorrência em intervalo de f."""
    from consulta.conclusoes import _versos_ref
    for r in f.referencias or []:
        vs = sorted(_versos_ref(r), key=_chave_ref)
        if len(vs) > 1 and ref in vs:
            return [v for v in vs if v != ref]
    return []


def ocorrencia_substituida(f, ref):
    """A ocorrência de f que `ref` substitui como citação principal: `ref` é versículo de uma ponta de f (o nome que
    falta no trecho da ocorrência) e NÃO é ocorrência de f; devolve a última ocorrência de f antes dele no mesmo
    capítulo (30:8 -> 30:7 do parto de Neftali; 30:24 -> 30:23 do parto de José)."""
    from consulta.conclusoes import _ocorrencias_cv, _ref_cv
    cv = _ref_cv(ref)
    occ = _ocorrencias_cv(f)
    if not cv or cv in occ or ref not in {p.referencia for p in f.pontas_origem + f.pontas_destino}:
        return None
    antes = [o for o in occ if o[:2] == cv[:2] and o[2] < cv[2]]
    return f"{antes[-1][0]} {antes[-1][1]}:{antes[-1][2]}" if antes else None


def refs_do_rodape_da_linha(c, por_chave, no_corpo=None):
    """(2026-12-04, regra do usuário: o rodapé só traz versículos citados no corpo ou âncoras de uma linha do corpo)
    versículos de uma linha do perfil para o rodapé: os citados no texto dela; das citações que ficaram fora do texto,
    só as âncoras dos versículos citados (conclusoes._ancoras pelo fato da linha), as âncoras declaradas na linha
    (Conclusao.ancoras: falante de uma fala) e os apoios explícitos (perfil.APOIOS_NO_RODAPE / APOIOS).
    no_corpo (2026-12-10, regra estendida às demais respostas): versículos citados no corpo da resposta; a linha só
    conta pelos versículos dela que o corpo cita (sem nenhum, ela não está no corpo e não leva nada ao rodapé)."""
    from consulta.conclusoes import _ancoras
    from consulta.perfil import APOIOS_NO_RODAPE
    from consulta.verificador import _refs_em
    citados = [r for g in _refs_em(c.frase) for r in g]
    if no_corpo is not None:
        # também as citações da linha que o corpo cita por outra frase (texto do modelo: «Raquel deu à luz José (Gn
        # 30:24 …)» leva as âncoras de 30:24 pela conclusão que tem 30:24 entre as citações)
        citados = [r for r in dict.fromkeys(citados + [r for r, _ in c.citacoes]) if r in no_corpo]
        if not citados:
            return []
    apoios = {a for v in APOIOS_NO_RODAPE.values() for a in v}
    out = list(dict.fromkeys(citados))
    out += [r for r in (getattr(c, "ancoras", None) or []) if r not in out]
    fs = [f for k in (c.relacoes or []) if (f := por_chave.get(tuple(k)))]
    for r2 in citados:   # âncoras dos versículos citados, pelo fato da linha (30:19 «Rursum Lia» de 30:21)
        out += [a for f in fs for a, _ in _ancoras(f, r2) if a not in out]
        # (2026-12-10) citação principal que SUBSTITUI a ocorrência sem o nome: o versículo citado é ponta da relação
        # e não ocorrência dela (30:8 «vocavitque eum Nephthali» no lugar do parto de 30:7) -> a ocorrência substituída
        # (a última de f antes dele, no capítulo) e as âncoras dela vão ao rodapé
        # (2026-12-10, decisão do usuário de 2026-11-27, CLAUDE.md «Redação dos perfis»: «Lia foi esposa de Jacob (Gn
        # 29:23)», 29:22 no rodapé) o resto da MESMA ocorrência em intervalo citada em parte (29:22-23 -> 29:22)
        # só na linha de cônjuge, o alcance da decisão (41:50-52 de Efraim/Manassés não: o meio 41:51 sai de propósito,
        # conclusoes.por_versiculo, 2026-11-14)
        out += [v for f in fs if f.relacao in RELACOES_CONJUGE for v in resto_da_ocorrencia(f, r2) if v not in out]
        for f in fs:
            if (o := ocorrencia_substituida(f, r2)) and o not in out:
                out += [o] + [a for a, _ in _ancoras(f, o) if a not in out and a != o]
    out += [r for r, e in c.citacoes if (r, e) in apoios and r not in out]
    # apoios ligados à linha pela relação (perfil.APOIOS): 24:67, 29:23, 30:23; só em linha de narração (a fala de
    # Jacob em 49:31 também traz Rebeca UXOR_DE Isaac, e 24:67 não é âncora dela)
    from consulta.perfil import APOIOS
    rels = set() if "não é narração" in c.frase else {tuple(k) for k in (c.relacoes or [])}
    for a in APOIOS:
        rel, o, d = a["linha"]
        if (o, rel, d) in rels and a["ref"] not in out and (not a.get("se_citar") or a["se_citar"] in citados):
            out.append(a["ref"])
    return out


def refs_do_rodape(texto, linhas, por_chave, rebaixados=None):
    """(pedido do usuário, 2026-12-10: a regra do rodapé dos perfis vale para todas as respostas) versículos do rodapé
    em ordem canônica: os citados no corpo (todos) + as âncoras de cada linha do corpo (refs_do_rodape_da_linha com os
    citados do corpo) + o trecho sem os nomes rebaixado de uma principal citada (contexto.principal_com_ponta: 30:23
    de 30:24). Ocorrência que nenhuma linha do corpo cita não entra."""
    no_corpo = refs_citadas_no_corpo(texto)
    s = set(no_corpo)
    out = list(no_corpo)
    for cc in linhas:
        out += [r for r in refs_do_rodape_da_linha(cc, por_chave, no_corpo=s) if r not in out]
    for r in no_corpo:
        out += [x for x in (rebaixados or {}).get(r, []) if x not in out]
    return sorted(dict.fromkeys(out), key=_chave_ref)


def fontes_do_rodape(refs, versiculos, texto, inteiros=(), incluir=()):
    """{ref: texto} do rodapé (acabamento do usuário, 2026-11-26: «todo versículo citado no corpo tem de constar do
    rodapé de fontes, mesmo que também apareça nos trechos da busca» — faltavam 35:26 em Zelfa e 11:26 em Abraão).
    Os citados no corpo entram sempre; os demais (âncoras, ocorrências só no rodapé) não se repetem se o versículo já
    está inteiro no corpo. Ordem: a dada em refs, com os citados que faltarem no fim."""
    citados = refs_citadas_no_corpo(texto)
    ordem = list(dict.fromkeys(list(refs) + citados))
    # incluir (2026-12-19): versículos que entram sempre (trechos da busca dos perfis, com as âncoras deles)
    return {r: versiculos[r] for r in ordem if r in versiculos and (r in citados or r in incluir or (
        f"«{versiculos[r]}»" not in texto and r not in inteiros))}


def _versos(texto, ini, fim):
    """[(número, texto)] dos versículos de um chunk ('1 In principio … 2 Terra autem …'), na sequência ini..fim."""
    marcas, esperado = [], ini
    for m in re.finditer(r"(?:^|(?<=\s))(\d{1,3})\s", texto):
        if int(m.group(1)) == esperado and esperado <= fim:
            marcas.append((esperado, m.start(), m.end()))
            esperado += 1
    return [(n, texto[a:(marcas[k + 1][1] if k + 1 < len(marcas) else len(texto))].strip())
            for k, (n, _, a) in enumerate(marcas)]
