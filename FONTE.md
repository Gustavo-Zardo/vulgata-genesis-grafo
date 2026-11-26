# Fonte, termos de uso e modificações

## A edição

*Biblia Sacra juxta Vulgatam Clementinam*, editio electronica, ed. Michael Tweedale (Londres, 2005), arquivo PDF de
1522 páginas, sha256 `3661734c42dbb603ff23639021fec1257cb0dbbab4d3146979955ad66fdc5616`. O PDF não está no pacote: é da
fonte, e o pacote dá só o sha256 para conferência.

O PDF **não traz nota de copyright nem de licença**. O que ele diz, literalmente:

> BIBLIA SACRA JUXTA VULGATAM CLEMENTINAM / EDITIO ELECTRONICA / PLURIMIS CONSULTIS EDITIONIBUS DILIGENTER PRÆPARATA /
> A / MICHAELE TVVEEDALE / CUI BENIGNISSIME AUXILIATI SUNT / MILA BOZOVIC, MARGARITA BURGHART, RONALDUS CONTE, MICHAEL
> DUBIAGA, R. P. JOANNES FINNEGAN, ALUNDIS INSENSATE, EDUARDUS KOTSKI, BERTRAND MICHELET, MICHAEL MORBACH, RICARDUS
> URQUHART, ANDREJA VASILJEVIC ET EDGARDUS VREULS / LONDINI · MMV
>
> — página de rosto

> The Bishops’ Conference of England and Wales gives its approval to the publication of Biblia Sacra juxta Vulgatam
> Clementinam. Published with approbation. CBCEW, 9th January 2006.
>
> — p. 2

## Termos do Clementine Text Project

Os termos de uso estão reproduzidos na página da versão na Bible Gateway
(<https://www.biblegateway.com/versions/Biblia-Sacra-Vulgata-VULGATE/>, consultada em 2026-11-26), que cita o
Clementine Text Project. Literalmente:

> The Vulgate version present on Bible Gateway is the Clementine Text Project, derived principally from the Clementine
> text edited by A. Colunga and L. Turrado (La Editorial Católica, Madrid, 1946) and includes consultations with the
> editions of C. Vercellone (Typis S. Congregationis de Propaganda Fide, Rome, 1861) and M. Hetzenauer (Pustet & Co,
> 1914). The text is in the public domain. Those who use it are requested to acknowledge their source, report
> typographical errors to the project maintainer (clementinevulgateproject@mail.com), and make clear any modifications
> they make.

Página do projeto: <https://vulsearch.sourceforge.net/>. A página `gettext.html`, citada nos metadados do PDF, não
existe mais.

## Como este pacote cumpre os termos

1. **Reconhecimento da fonte.** A edição, o editor e o Clementine Text Project são creditados no README (português e
   inglês), no `CITATION.cff` (bloco `references`) e aqui.
2. **Citações literais.** Toda evidência do grafo (colunas `evidencia`, `evidencias` e as formas das pontas) é um
   trecho literal da edição, **sem alteração de palavras**. O teste do pacote confere cada uma das 561 ocorrências no
   texto do seu versículo.
3. **Modificações declaradas.** A única intervenção no texto corrige artefatos da extração do PDF, que não são
   diferenças da edição:
   - **trema separado** pela camada de texto («No ¨e» → «Noë»): 78 versículos de Gênesis;
   - **letra separada** («V ocavit» → «Vocavit»): 44;
   - **hífen de quebra de linha** («man- di» → «mandi»): 8.

   A lista completa, com o texto do PDF e o corrigido, está em `dados/texto/correcoes_ingestao.csv` (130 versículos).
   `dados/texto/versiculos_gen_1_50.json` guarda os dois textos (`texto_pdf` e `texto`).
4. **Obra derivada separada.** São obra derivada do autor deste pacote, e não parte da edição:
   - o grafo (nós, relações, modalidades, pontas);
   - as glosas e os nomes em português;
   - as conclusões da consulta;
   - o conjunto de avaliação.

   A licença CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)) vale **só** para essa obra. O texto latino segue em
   domínio público, conforme os termos acima.
5. **Erros tipográficos.** Até a versão 1.0.0 não se identificou erro tipográfico da edição. Os casos acima são da
   extração, não da edição. Erros que aparecerem serão comunicados ao mantenedor do projeto.

## Escopo

O pacote traz o texto de **Gênesis 1–50** (1530 versículos). O léxico de nomes (`dados/lexico/nomes.json`) lista as
formas de nome próprio da edição inteira, com contagens e a primeira ocorrência, **sem texto de versículo**. Ele é
usado para reconhecer nomes e agrupar as formas de cada um.
