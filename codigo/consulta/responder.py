"""Orquestração da consulta: pergunta -> nomes -> grafo (+ equivalências) -> trechos -> contexto -> LLM ->
verificação de citações -> resposta com rodapé de fontes (PLANO_FASE_CONSULTA.md 2)."""

import logging
import re
from dataclasses import dataclass, field

from consulta import contexto as ctx
from consulta.conclusoes import (AJUDA, calcular as calcular_conclusoes, com_inferencias, com_trechos,
                                 completar_oracoes, explicar_e_ordenar_nomeacoes, tem_nomeacao,
                                 eh_pergunta_de_criacao, resposta_criacao, resposta_inferencia, resposta_reserva,
                                 tem_inferencia, tem_parentesco)
from consulta import guarda as guarda_mod
from consulta import leitura
from consulta import perfil as perfil_mod
from consulta.conclusoes import nome as nome_legivel
from consulta.conclusoes import sem_sufixo_de_homonimo
from consulta import verificacao as verificacao_mod
from consulta.equivalencias import (expandir_renomeacoes, filhos_de, genitores_da_pergunta, intencoes, relevantes,
                                    vinculo_parental)
from consulta.nomes import (carregar_apelidos, carregar_glosas, indice_apelidos, nao_reconhecidas, normalizar,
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


class Consulta:
    def __init__(self, grafo, recuperador, llm, apelidos=None, k_trechos=4, resolver_latim=None, sem_raciocinio=True,
                 guarda=True, glosas=None, formas_latinas=None):
        self.grafo, self.recuperador, self.llm, self.k = grafo, recuperador, llm, k_trechos
        self.sem_raciocinio, self.guarda = sem_raciocinio, guarda
        self.apelidos = carregar_apelidos() if apelidos is None else apelidos
        self.glosas = carregar_glosas() if glosas is None else glosas   # só nós que não são pessoa/lugar
        self.resolver_latim = resolver_latim
        self._ids = grafo.ids()
        # nomes com nó sem «@» e também homônimos com «@» (Ana, Aram…): o nome solto conta como outra pessoa
        self._bases_sem_sufixo = {i.split("@")[0] for i in self._ids if "@" in i} & set(self._ids)
        self.nomes_pt, self.nomes_pt_lexico = self._mapas_pt()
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
                                         self.nomes_pt_lexico, self.buscar_verso, glosas=self.glosas)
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

    def _registrar(self, pergunta, mencoes, modo, tentativas):
        log.info("consulta: pergunta=%r mencoes=%s intencoes=%s modo=%s motivos=%s", pergunta,
                 [(m.forma, m.ids) for m in mencoes], sorted(intencoes(pergunta or "")), modo,
                 [motivos for _, motivos in tentativas])

    def versos_dos_trechos(self, c, mencoes, por_trecho=2, exigir_nome=False):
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
            com_nome = [r for r in refs if any(rx.search(textos[r]) for rx in rxs)]
            for r in (com_nome if exigir_nome else (com_nome or refs))[:por_trecho]:
                if all(r != x for x, _ in out):
                    out.append((r, textos[r]))
                    c.versiculos.setdefault(r, textos[r])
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
                exibida = next((self.nomes_pt[i] for i in ids if i in self.nomes_pt), base)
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
            # falas da própria pessoa (teste real do v19, 2026-11-26: 14:19 de Melquisedeque)
            falas = self.grafo.falas_de(ids)
            verso_falas = self.grafo.versiculos({r for f in falas for r in f.referencias})
            sec = perfil_mod.secoes_do_perfil(m, sorted(ids), fatos, entidades, self.nomes_pt, self.nomes_pt_lexico,
                                              self.buscar_verso, self.glosas, fatos_dos_pais=dos_pais,
                                              falas=falas, versiculos=verso_falas)
            for cs in sec.values():
                completar_oracoes(cs, self.grafo.versiculos)
                explicar_e_ordenar_nomeacoes(cs, self.grafo.versiculos)
            ordem = [i for i in perfil_mod.ordem_renomeacao(sorted(ids), fatos)]
            pt = list(dict.fromkeys(nome_legivel(i, self.nomes_pt) for i in ordem))
            lat = list(dict.fromkeys(nome_legivel(i) for i in ordem))
            titulo = " / ".join(pt) + ("" if pt == lat else f" (latim: {' / '.join(lat)})")
            partes.append((titulo, " / ".join(pt), sec))
            refs += [r for cs in sec.values() for cc in cs for r, _ in cc.citacoes]
        # (teste real do v19, 2026-11-26) só versículos com uma forma do nome da pessoa: a busca semântica trazia
        # 37:25, 24:9-10 e 44:9-10 para Melquisedeque
        versos = self.versos_dos_trechos(c, mencoes, por_trecho=2, exigir_nome=True)
        texto = perfil_mod.texto_do_perfil(partes, versos)
        versiculos = self.grafo.versiculos([x for r in dict.fromkeys(refs) for x in ctx._expandir(r)])
        versiculos.update(dict(versos))
        resp = self._direta(pergunta, texto, "perfil_codigo", versiculos, mencoes)
        # rodapé de fontes (2026-11-19): as citações que ficaram fora do texto (âncoras e demais) também aparecem aqui;
        # versículo já mostrado inteiro (trechos da busca) não se repete
        ordem = sorted(dict.fromkeys(refs + refs_citadas_no_corpo(texto)),
                       key=lambda r: tuple(int(n) for n in re.findall(r"\d+", r)[:2]))
        fontes = fontes_do_rodape(ordem, versiculos, texto)
        if fontes:
            resp.texto += "\n\n---\nFontes (Vulgata Clementina):\n" + "\n".join(
                f"- {ctx.ref_curta(r)}: {t}" for r, t in fontes.items())
        resp.fontes = fontes
        return resp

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
            exibidos = [next((self.nomes_pt[i] for i in m.ids if i in self.nomes_pt), m.forma) for m in pessoas]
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
        else:
            mensagens = montar_mensagens(c.texto, pergunta, self.sem_raciocinio)
            bruta = self.llm.gerar(mensagens)
        if self.guarda and modo == "modelo":
            motivos = guarda_mod.avaliar(bruta, c, self._ids, self.apelidos, self.resolver_latim)
            tentativas.append((bruta, motivos))
            if motivos:   # uma nova tentativa, com os motivos
                mensagens = mensagens + [{"role": "assistant", "content": bruta},
                                         {"role": "user", "content": NOVA_TENTATIVA.format(motivos="; ".join(motivos))}]
                bruta = self.llm.gerar(mensagens)
                motivos = guarda_mod.avaliar(bruta, c, self._ids, self.apelidos, self.resolver_latim)
                tentativas.append((bruta, motivos))
                modo = "modelo_2a_tentativa"
                if motivos:   # falhou de novo: reserva por código (conclusões ou fatos, e os trechos da busca)
                    bruta = resposta_reserva(c, self.versos_dos_trechos(c, mencoes))
                    modo = "conclusoes"
        if modo in ("modelo", "modelo_2a_tentativa"):   # referência sem trecho: o código insere o literal (2026-11-16)
            bruta, _ = com_trechos(bruta, c)
        if modo not in ("criacao_codigo", "inferencia_codigo", "parentesco_codigo", "nomeacao_codigo"):   # nota sempre no corpo, por código (2026-11-14)
            bruta, _ = com_inferencias(bruta, c.conclusoes)
        ver = verificar(bruta, c.versiculos)
        # fontes = versículos citados na resposta + os das conclusões (nomeação, nomes parecidos…), sem repetir
        refs = list(dict.fromkeys(ver.refs_citadas + [r for cc in c.conclusoes for r, _ in cc.citacoes]))
        fontes = {r: c.versiculos[r] for r in refs if r in c.versiculos}
        # versículo já mostrado inteiro no corpo (trechos da reserva) não se repete no rodapé
        corpo_fontes = fontes_do_rodape(list(fontes), fontes, bruta)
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


_LINHA_TRECHO = re.compile(r"^- Gn \d+:\d+(?:-\d+)?: «.*»\.?$", re.M)


def refs_citadas_no_corpo(texto):
    """Versículos CITADOS no corpo (nas frases), sem as linhas de trechos da busca («- Gn C:V: «texto inteiro»»)."""
    from consulta.verificador import _refs_em
    return list(dict.fromkeys(r for g in _refs_em(_LINHA_TRECHO.sub("", texto)) for r in g))


def fontes_do_rodape(refs, versiculos, texto):
    """{ref: texto} do rodapé (acabamento do usuário, 2026-11-26: «todo versículo citado no corpo tem de constar do
    rodapé de fontes, mesmo que também apareça nos trechos da busca» — faltavam 35:26 em Zelfa e 11:26 em Abraão).
    Os citados no corpo entram sempre; os demais (âncoras, ocorrências só no rodapé) não se repetem se o versículo já
    está inteiro no corpo. Ordem: a dada em refs, com os citados que faltarem no fim."""
    citados = refs_citadas_no_corpo(texto)
    ordem = list(dict.fromkeys(list(refs) + citados))
    return {r: versiculos[r] for r in ordem if r in versiculos and (r in citados or f"«{versiculos[r]}»" not in texto)}


def _versos(texto, ini, fim):
    """[(número, texto)] dos versículos de um chunk ('1 In principio … 2 Terra autem …'), na sequência ini..fim."""
    marcas, esperado = [], ini
    for m in re.finditer(r"(?:^|(?<=\s))(\d{1,3})\s", texto):
        if int(m.group(1)) == esperado and esperado <= fim:
            marcas.append((esperado, m.start(), m.end()))
            esperado += 1
    return [(n, texto[a:(marcas[k + 1][1] if k + 1 < len(marcas) else len(texto))].strip())
            for k, (n, _, a) in enumerate(marcas)]
