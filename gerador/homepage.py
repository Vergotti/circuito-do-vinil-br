"""Homepage (operação 4.2), conforme o Estudo B v2.1 e a avaliação técnica aprovada.

Ordem do Estudo B: apresentação institucional, placar do mapeamento, Explore (agenda do fim de semana e
destaques), Conheça (lojas em destaque com rodízio, Perto de mim e as demais categorias), Mapa do Circuito,
Leia, Monitor (leitura da agenda) e Participe (com a newsletter).

Regras aproveitadas das operações anteriores: fim de semana de quinta a domingo com feriado nacional; até três
feiras marcadas na coluna Destaque, senão as próximas em ordem cronológica ("Destaques da redação" ou
"Próximas feiras"); rodízio diário das lojas com três estados diferentes; com cidade escolhida no cabeçalho,
destaques e lojas dentro da cidade (feito no navegador, em home.js).
"""
import datetime
import html

import componentes as c
import textos
import conheca as k
import explore as ex
import fichas_feiras as ff

e = html.escape
SECOES_LEIA = [("Na Agulha", "Dados e o que está tocando", "Números, curiosidades sobre o mercado do vinil e o que está tocando agora na cultura do disco."),
               ("Lado B", "Histórias do lado menos óbvio", "Crônicas, histórias e obsessões analógicas, contadas com tempo de leitura."),
               ("Guias", "Roteiros por cidade", "Onde encontrar feiras e lojas de vinil nas cidades do Brasil, para garimpar e circular.")]


def bloco_leia(base, principal, secoes):
    """Bloco do Leia (operação 5.5). principal: a matéria que abre a capa do Leia, escolhida lá, pela mesma regra.
    secoes: as que têm publicação. Sem nenhuma publicação, o bloco não aparece."""
    if not principal:
        return ""
    import leia_paginas as lp
    r, raiz = principal["reg"], f"{base}leia/{principal['slug']}/"
    img = ""
    if "capa-480.webp" in principal["arquivos"]:
        img = (f'<img src="{raiz}capa-960.webp" srcset="{raiz}capa-480.webp 480w, {raiz}capa-960.webp 960w, {raiz}capa-1920.webp 1920w" '
               'sizes="(max-width:680px) 100vw, 55vw" width="960" height="540" alt="" loading="lazy" decoding="async">')
    feature = (f'<a class="leia-feature com-capa" href="{raiz}">{img}<span class="lf-texto"><span class="tag soft">{e(r["Seção"])}</span><h3>{e(r["Título"])}</h3>'
               f'<span class="lf-fina">{e(r["Linha fina"])}</span><span class="byline">Ler <span aria-hidden="true">→</span></span></span></a>')
    lista = "".join(f'<a href="{base}leia/{lp.ROTAS[s]}/"><span class="tag soft">{e(s)}</span><b>{e(t)}</b><span class="ld">{e(d)}</span></a>'
                    for s, t, d in SECOES_LEIA if s in secoes)
    return (f'<section class="block limite" id="leia">{sec_head("03", "Leia", e(textos.texto("leia")), ("Abrir o Leia", f"{base}leia/"))}\n'
            f'<div class="leia-grid">{feature}<div class="leia-list">{lista}</div></div></section>')


def ano_ranking_feiras(hoje):
    """Ano de referência do ranking de feiras realizadas: em janeiro, ainda o ano anterior; a partir de 1º de
    fevereiro, o ano corrente (decisão de 14/12/2026, válida para todos os anos)."""
    return hoje.year if hoje.month >= 2 else hoje.year - 1


def ranking_uf(contagem, limite=5):
    """Ranking do Monitor: maior valor primeiro; empate na mesma posição, em ordem alfabética do nome do estado.
    Entram todos os estados com posição até o limite (um empate na última posição traz mais de cinco linhas)."""
    ordem = sorted(contagem.items(), key=lambda x: (-x[1], c.NOME_UF.get(x[0], x[0])))
    saida, pos = [], 0
    for i, (uf, n) in enumerate(ordem):
        if i == 0 or n != ordem[i - 1][1]:
            pos = i + 1
        if pos > limite:
            break
        saida.append((pos, uf, n))
    return saida


def bloco_ranking(titulo, linhas, legenda):
    maxb = max((n for _, _, n in linhas), default=1) or 1
    barras = "".join(
        f'<div class="bar-row"><span><span class="pos">{p}º</span>{e(c.NOME_UF.get(u, u))}</span><span class="bar" aria-hidden="true"><i style="width:{round(n / maxb * 100)}%"></i></span><b>{n}</b></div>'
        for p, u, n in linhas)
    return f'<div class="ranking"><h3>{e(titulo)}</h3>{barras}<p class="caption">{e(legenda)}</p></div>'


def linha_loja(base, r):
    """Linha de loja da homepage, sem iniciais (revisão da 4.2)."""
    onde = r.get("Endereço") or ""
    return (f'<a class="row" href="{base}{r["_url"]}"><span class="main"><span class="name">{e(r.get("Nome", ""))}</span>'
            f'<span class="meta"><span class="mono">{e(r.get("Cidade", ""))}, {e(r.get("Estado", ""))}</span>{" · " + e(onde) if onde else ""}</span></span>'
            f'<span class="go" aria-hidden="true">→</span></a>')


def sec_head(idx, nome, desc="", link=None, acoes=""):
    l = f'<a class="linkbtn" href="{link[1]}">{e(link[0])} →</a>' if link else acoes
    d = f'<p class="desc">{desc}</p>' if desc else ""
    return f'<div class="sec-head{" head-side" if desc else ""}"><h2><span class="idx" aria-hidden="true">{idx}</span>{nome}</h2>{d}{l}</div>'


def gerar(registros, tabela_ibge, hoje, base, raiz, gravar, leia_principal=None, leia_secoes=()):
    feiras = registros["Feiras"]
    sit = {id(f): ff.situacao(f, hoje) for f in feiras}
    proximas = sorted((f for f in feiras if sit[id(f)] == "proxima"), key=lambda f: (f.get("Data", ""), f.get("Nome do Evento", "")))
    fer = ex.feriados(raiz)
    fds = ex.bloco_fim_de_semana(hoje, fer)
    no_fds = [f for f in proximas if fds[0].isoformat() <= f.get("Data", "")[:10] <= fds[-1].isoformat()]
    ufs_fds = {f.get("Estado") for f in no_fds}
    marcadas = [f for f in proximas if str(f.get("Destaque", "")).strip().lower() == "sim"][:3]
    destaques, editorial = (marcadas, True) if marcadas else (proximas[:3], False)

    # Placar: totais do acervo e municípios com pelo menos um registro do mapeamento
    abas = ["Feiras", "Lojas", "Lojas Online", "Bares de Escuta", "Organizadores", "Leiloes", "Fabricantes"]
    rot = ["Feiras mapeadas", "Lojas físicas", "Lojas online", "Bares de escuta", "Organizadores", "Leilões", "Fabricantes"]
    municipios = {r.get("_ibge") for a in abas for r in registros.get(a, []) if r.get("_ibge")}
    placar = [(len(registros.get(a, [])), r) for a, r in zip(abas, rot)] + [(len(municipios), "Municípios")]

    # Lojas em destaque: mesmo rodízio da capa do Conheça, com quatro lojas de estados diferentes por dia
    grupos, trio = k.destaques_do_dia(registros.get("Lojas", []), hoje)

    # Monitor: dois rankings estaduais, calculados a cada geração
    lojas_uf = {}
    for r in registros.get("Lojas", []):
        if r.get("Estado"):
            lojas_uf[r["Estado"]] = lojas_uf.get(r["Estado"], 0) + 1
    ANO_RANKING_FEIRAS = ano_ranking_feiras(hoje)
    real_uf = {}
    for f in feiras:
        if sit[id(f)] == "realizada" and str(f.get("Data", ""))[:4] == str(ANO_RANKING_FEIRAS) and f.get("Estado"):
            real_uf[f["Estado"]] = real_uf.get(f["Estado"], 0) + 1
    rk_lojas, rk_feiras = ranking_uf(lojas_uf), ranking_uf(real_uf)
    data_ger = f"{hoje.day}/{hoje.month}/{hoje.year}"
    ate = min(hoje - datetime.timedelta(days=1), datetime.date(ANO_RANKING_FEIRAS, 12, 31))
    periodo_feiras = f"1º/1 a {ate.day}/{ate.month}/{ate.year}" if ate.year == ANO_RANKING_FEIRAS else f"ano de {ANO_RANKING_FEIRAS}"

    n_fds = len(no_fds)
    link_fds = f"{base}feiras/?aba=proximas&amp;periodo=fds#acervo"
    destaques_html = "".join(c.linha_feira(base, f, situacao="proxima", destaque=editorial) for f in destaques)
    lojas_html = "".join(linha_loja(base, r) for r in trio)
    cats = "".join(f'<a href="{base}{c.ROTA_CATEGORIA[a]}/"><b>{e(r)}</b><span class="cd">{e(d)}</span><span class="go" aria-hidden="true">→</span></a>'
                   for a, _, r, _, _, _, d, _ in k.CATS[1:])
    corpo = f"""<section class="institutional" aria-label="Apresentação do Circuito do Vinil BR"><div class="limite inst-grid">
<h1><span class="inst-line">O maior mapeamento do</span><span class="inst-line"><span class="r">vinil</span> no Brasil</span></h1>
<p>Uma plataforma independente dedicada a mapear, documentar e divulgar a cultura do vinil no país. Encontre feiras, lojas de discos, bares de escuta e outros protagonistas dessa cena, além de reportagens, guias e análises de dados.</p></div></section>
<section class="scoreboard" aria-label="Placar do mapeamento"><div class="limite"><div class="score-head"><h2>Placar do mapeamento</h2><p>Totais do acervo do Circuito</p><a class="linkbtn" href="{base}monitor/">Análises no Monitor →</a></div>
<div class="scores">{"".join(f'<div class="score"><b>{n}</b><span>{e(r)}</span></div>' for n, r in placar)}</div></div></section>
<section class="block limite" id="explore">{sec_head("01", "Explore", e(textos.texto("explore")))}
<div class="explore-grid"><div class="agenda-card"><h3>Agenda do Fim de Semana</h3>
<p class="period">{e(ex.texto_periodo(fds))}</p>
<p class="count"><b>{n_fds} {"feira" if n_fds == 1 else "feiras"}</b>em {len(ufs_fds)} {"unidade" if len(ufs_fds) == 1 else "unidades"} da Federação</p>
<a class="btn" href="{link_fds}">Agenda completa →</a>
<div class="agenda-links">
<a href="{base}feiras/?aba=proximas#acervo">Feiras próximas <span aria-hidden="true">→</span></a>
<a href="{base}feiras/?aba=recorrentes#acervo">Feiras recorrentes <span aria-hidden="true">→</span></a>
<a href="{base}feiras/?aba=previstas#acervo">Feiras previstas <span aria-hidden="true">→</span></a>
<a href="{base}feiras/?aba=realizadas#acervo">Feiras realizadas <span aria-hidden="true">→</span></a></div></div>
<div data-home-feiras><div class="subhead"><h3 data-titulo>{"Destaques da redação" if editorial else "Próximas feiras"}</h3><span class="scope" data-escopo>no Brasil todo</span><a class="linkbtn" href="{link_fds}">Todas as {n_fds} {"feira" if n_fds == 1 else "feiras"} →</a></div>
<div class="rows" data-linhas>{destaques_html}</div></div></div></section>
<section class="block tint" id="conheca"><div class="limite">{sec_head("02", "Conheça", e(textos.texto("conheca")),
                 acoes=f'<div class="conheca-actions"><button class="btn red" type="button" data-home-perto aria-pressed="false">Perto de mim</button><a class="btn ghost" href="{base}lojas/">Diretório de lojas</a></div>')}
<div class="conheca-grid"><div data-home-lojas><div class="subhead"><h3 data-titulo>Lojas em destaque</h3><span class="scope" data-escopo>no Brasil todo</span><a class="linkbtn" href="{base}lojas/">VER TODAS →</a></div>
<div class="rows" data-linhas>{lojas_html}</div><p class="perto-fora" data-aviso hidden></p></div>
<div><div class="subhead"><h3>Também no mapeamento</h3></div><div class="catlist">{cats}</div></div></div></div></section>
<section class="block limite" id="mapa"><div class="sec-head head-side"><h2>Mapa do Circuito</h2>
<p class="desc">{e(textos.texto("mapa"))}</p>
<a class="linkbtn" href="{base}mapa/">Abrir o Mapa do Circuito →</a></div>
{c.bloco_mapa("homepage", ["feiras", "lojas", "online", "bares", "organizadores", "leiloes", "fabricantes"], titulo="Mapa do Circuito")}</section>
{bloco_leia(base, leia_principal, leia_secoes)}
<section class="block tint" id="monitor"><div class="limite">{sec_head("04", "Monitor", e(textos.texto("monitor")))}
<div class="monitor-grid"><div class="chart-card"><span class="tag soft">Rankings estaduais</span>
{bloco_ranking("Top 5 · lojas físicas mapeadas", rk_lojas, f"Lojas físicas por unidade da Federação, em número absoluto de registros. Situação em {data_ger}. Fonte: mapeamento do Circuito do Vinil BR.")}
</div>
<div class="monitor-side"><span class="tag">Monitor completo</span><h3>Indicadores, séries históricas e rankings</h3>
<p>O retrato do mapeamento ao longo do tempo, com distribuição geográfica e rankings estaduais e municipais.</p>
<ul><li>Feiras de discos <span aria-hidden="true">→</span></li><li>Lojas físicas e online <span aria-hidden="true">→</span></li><li>Bares de escuta <span aria-hidden="true">→</span></li><li>Geografia e evolução <span aria-hidden="true">→</span></li></ul>
<a class="btn red" href="{base}monitor/">Entrar no Monitor →</a></div></div></div></section>
<section class="block limite" id="participe">{sec_head("05", "Participe", e(textos.texto("participe")))}
<div class="part-grid">
<a href="{base}participe/novo-registro/?categoria=feira"><b>Enviar uma feira</b><span class="pd">Data, cidade, local e organização de uma próxima edição.</span></a>
<a href="{base}participe/novo-registro/?categoria=loja-fisica"><b>Indicar um lugar</b><span class="pd">Loja física, loja online, bar de escuta ou outra iniciativa.</span></a>
<a href="{base}participe/correcao/"><b>Corrigir informação</b><span class="pd">Atualize cadastro, endereço, data ou horário de um registro.</span></a>
<a href="{base}participe/pauta/"><b>Falar com a redação</b><span class="pd">Sugira uma pauta ou fale sobre parcerias e publicidade.</span></a></div>
<div class="newsletter"><div><h3>Newsletter do Circuito</h3><p>A agenda do fim de semana e as publicações de Leia, pelo Substack.</p></div>
<a class="btn red" href="https://circuitovinil.substack.com/subscribe" target="_blank" rel="noopener noreferrer">Assinar a newsletter<span class="sr-only"> (abre em nova aba)</span></a></div></section>"""
    gravar("index.html", corpo, titulo="Circuito do Vinil BR · o maior mapeamento do vinil no Brasil",
           descricao="Feiras de discos, lojas, bares de escuta e outros protagonistas da cultura do vinil no Brasil, com agenda, mapa, reportagens e dados.",
           ativo="", js_extra=["home.js"])
    return {"placar": placar, "fds": ex.texto_periodo(fds), "no_fds": n_fds, "destaques": len(destaques), "editorial": editorial,
            "lojas": [(r.get("Nome"), r.get("Estado")) for r in trio], "rk_lojas": rk_lojas, "rk_feiras": rk_feiras,
            "leia": bool(leia_principal)}
