"""Modelo comum das páginas (operação 2.2): cabeçalho, painéis, rodapé e barra inferior.

Tudo o que leva a outra página é link (<a href>). Botões só para ações (buscar, trocar cidade).
Os endereços seguem as URLs curtas aprovadas; páginas ainda não geradas respondem 404 nos testes.
"""
import datetime
import html

from config import GA4_ID

PILARES = [("explore", "Explore", "feiras/"), ("conheca", "Conheça", "conheca/"), ("leia", "Leia", "leia/"),
           ("monitor", "Monitor", "monitor/"), ("participe", "Participe", "participe/")]

RODAPE = [
    ("Seções", [(nome, url) for _, nome, url in PILARES]),
    ("Mapeamento", [("Lojas físicas", "lojas/"), ("Lojas online", "lojas-online/"), ("Bares de escuta", "bares-de-escuta/"), ("Mapa do Circuito", "mapa/")]),
    ("O Circuito", [("Sobre o Circuito", "sobre/"), ("Critérios de curadoria", "criterios-de-curadoria/"),
                    ("Fontes e metodologia", "monitor/metodologia/"), ("Política de uso da base", "politica-de-uso-da-base/"),
                    ("Política de privacidade", "privacidade/")]),
]
# Ajuste global do footer (revisão 1): canais externos no quarto grupo, Acompanhe
RODAPE_EXTERNOS = ("Acompanhe", [("Instagram", "https://www.instagram.com/circuitodovinil/"), ("Substack", "https://circuitovinil.substack.com/")])
APRESENTACAO = "Uma plataforma independente dedicada à cultura do vinil no Brasil."

# Operação 7.2: medição com consentimento prévio. O gerador define o modo antes de gravar as páginas:
# "ativo" (produção), "simulado" (endereço de testes: aviso e preferências funcionam, nada vai ao Google) ou
# "desligado" (contingência sem GA4: sem aviso; o script só apaga cookies analíticos antigos).
MEDICAO = "simulado"
# Texto do aviso aprovado pelo editor em 21/12/2026, 14h41.
AVISO_TITULO = "Sua privacidade importa"
AVISO_TEXTO = ("Utilizamos cookies de análise para entender como o Circuito é utilizado e melhorar a experiência de navegação. "
               "Você pode aceitar ou recusar essa medição e alterar sua escolha a qualquer momento.")


def aviso(base):
    if MEDICAO == "desligado":
        return ""
    e = html.escape
    return (f'<section class="consent" id="aviso-privacidade" aria-labelledby="aviso-privacidade-t" hidden>'
            f'<p class="consent-t" id="aviso-privacidade-t">{e(AVISO_TITULO)}</p>'
            f'<p class="consent-txt">{e(AVISO_TEXTO)} <a href="{base}privacidade/">Saiba mais</a></p>'
            f'<div class="consent-acoes"><button class="btn ghost consent-btn" type="button" data-consentimento="aceitar">Aceitar</button>'
            f'<button class="btn ghost consent-btn" type="button" data-consentimento="recusar">Recusar</button></div></section>\n')

PIN = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
       '<path d="M12 21s-7-5.6-7-11a7 7 0 0 1 14 0c0 5.4-7 11-7 11z"/><circle cx="12" cy="10" r="2.6"/></svg>')
LUPA = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
        '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/></svg>')



# Versão dos arquivos estáticos (revisão 7 da 4.2): o endereço de cada CSS e JS leva ?v= com o início do hash do
# conteúdo, para que navegadores e o cache do GitHub Pages nunca sirvam uma versão antiga depois de uma publicação.
import hashlib as _hashlib
import os as _os
_ESTATICO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "estatico")
_VERSOES = {}


def versao(rel):
    if rel not in _VERSOES:
        try:
            with open(_os.path.join(_ESTATICO, rel), "rb") as f:
                _VERSOES[rel] = _hashlib.sha256(f.read()).hexdigest()[:10]
        except OSError:
            _VERSOES[rel] = "0"
    return _VERSOES[rel]

def pagina(base, titulo, conteudo, ativo="", descricao="", noindex=False, mapa=False, cabeca="", js_extra=()):
    e = html.escape
    def vini(classe, altura):
        return (f'<img class="{classe}" src="{base}estatico/img/vini-70.webp" '
                f'srcset="{base}estatico/img/vini-70.webp 1x, {base}estatico/img/vini-140.webp 2x, {base}estatico/img/vini-210.webp 3x" '
                f'width="57" height="70" alt="" style="height:{altura}px">')
    pilares = "".join(
        f'<a href="{base}{url}"{" aria-current=\"page\"" if chave == ativo else ""}><span class="n" aria-hidden="true">0{i}</span>{nome}</a>'
        for i, (chave, nome, url) in enumerate(PILARES, start=1))
    colunas = "".join(
        f'<div class="foot-grupo"><h2>{e(t)}</h2><ul>' + "".join(f'<li><a href="{base}{u}">{e(n)}</a></li>' for n, u in links) + "</ul></div>"
        for t, links in RODAPE)
    t_ext, l_ext = RODAPE_EXTERNOS
    colunas += (f'<div class="foot-grupo"><h2>{e(t_ext)}</h2><ul>' + "".join(
        f'<li><a href="{u}" target="_blank" rel="noopener noreferrer">{e(n)}<span class="ext" aria-hidden="true">↗</span><span class="sr-only"> (abre em nova aba)</span></a></li>'
        for n, u in l_ext) + "</ul></div>")
    ano = datetime.date.today().year
    # noindex="sempre": fora do índice em qualquer ambiente (pré-visualização, arquivadas, componentes); a marca orienta o
    # sitemap (operação 7.4). noindex=True sozinho é o do ambiente de testes.
    robots = ('<meta name="robots" content="noindex, nofollow" data-fora-do-indice>\n' if noindex == "sempre"
              else '<meta name="robots" content="noindex, nofollow">\n' if noindex else "")
    desc = f'<meta name="description" content="{e(descricao)}">\n' if descricao else ""
    return f"""<!doctype html>
<html lang="pt-BR" data-base="{base}" data-medicao="{MEDICAO}"{f' data-ga="{GA4_ID}"' if MEDICAO != "desligado" else ""}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
{robots}{desc}<title>{e(titulo)}</title>
{cabeca}
<link rel="preload" href="{base}estatico/fontes/anton-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{base}estatico/fontes/dmsans-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{base}estatico/css/circuito.css?v={versao('css/circuito.css')}">
<link rel="icon" href="{base}estatico/img/favicon.ico?v={versao('img/favicon.ico')}" sizes="16x16 32x32 48x48" type="image/x-icon">
<link rel="icon" href="{base}estatico/img/favicon.png?v={versao('img/favicon.png')}" sizes="192x192" type="image/png">
<link rel="apple-touch-icon" href="{base}estatico/img/apple-touch-icon.png?v={versao('img/apple-touch-icon.png')}">
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="site-head">
<div class="mast limite">
<a class="brand" href="{base}" aria-label="Circuito do Vinil BR, página inicial">{vini("vini", 70)}<img class="logo" src="{base}estatico/img/logo-positivo.svg" width="283" height="33" alt="Circuito do Vinil BR"></a>
<nav class="pillars" aria-label="Navegação principal">{pilares}</nav>
<div class="utils">
<button class="util" id="ferramenta-cidade" type="button" aria-expanded="false" aria-controls="painel-cidade">{PIN}<span id="cidade-rotulo">Brasil todo</span> <span class="ctx">trocar cidade</span></button>
<button class="util" id="ferramenta-busca" type="button" aria-expanded="false" aria-controls="painel-busca">{LUPA}<span>Buscar</span></button>
</div>
</div>
<div class="utility-panel" id="painel-busca" hidden>
<p class="guide"><b>Busca global</b>Busque feiras, lojas, bares de escuta, cidades e outros registros do Circuito.</p>
<form class="searchbar" role="search" action="{base}busca/" method="get"><label class="sr-only" for="campo-busca">Busca global</label>
<input id="campo-busca" name="q" type="search" placeholder="Feira, loja, bar de escuta, cidade, matéria" autocomplete="off"><button type="submit">Buscar</button></form>
<div class="panel-actions"><button class="btn ghost" type="button" data-fechar-painel>Fechar busca</button></div>
</div>
<div class="utility-panel" id="painel-cidade" hidden>
<p class="guide"><b>Sua cidade</b>Veja feiras e lojas a partir de um município, ou continue navegando pelo Brasil todo. A escolha não é condição para usar o Circuito.</p>
<form class="searchbar" id="form-cidade"><label class="sr-only" for="campo-cidade">Cidade e unidade da Federação</label>
<input id="campo-cidade" type="text" list="lista-cidades" placeholder="Digite a cidade, por exemplo Campinas, SP" autocomplete="off"><button type="submit">Aplicar</button></form>
<datalist id="lista-cidades"></datalist>
<p id="cidade-aviso" role="status" class="guide" style="margin:10px 0 0;font-size:14.5px"></p>
<div class="panel-actions"><button class="btn ghost" type="button" id="cidade-brasil">Brasil todo</button><button class="btn ghost" type="button" data-fechar-painel>Fechar</button></div>
</div>
</header>
<main id="conteudo">
{conteudo}
</main>
<footer class="site-foot">
<div class="limite">
<div class="foot-id">
<a class="foot-brand" href="{base}" aria-label="Circuito do Vinil BR, página inicial">{vini("vini", 84)}<img class="logo" src="{base}estatico/img/logo-negativo.svg" width="223" height="26" alt="Circuito do Vinil BR"></a>
<p class="foot-apresenta">{e(APRESENTACAO)}</p>
</div>
<nav class="foot-nav" aria-label="Rodapé">{colunas}</nav>
<div class="foot-base"><span>© {ano} Circuito do Vinil BR</span></div>
</div>
</footer>
<nav class="bottomnav" aria-label="Navegação principal no celular">{pilares}</nav>
{aviso(base)}<script src="{base}estatico/js/consentimento.js?v={versao('js/consentimento.js')}" defer></script>
<script src="{base}estatico/js/circuito.js?v={versao('js/circuito.js')}" defer></script>
{f'<script src="{base}estatico/js/mapa.js?v={versao("js/mapa.js")}" defer></script>' if mapa else ""}{"".join(f'<script src="{base}estatico/js/{j}?v={versao("js/" + j)}" defer></script>' for j in js_extra)}
</body>
</html>
"""
