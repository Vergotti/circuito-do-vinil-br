"""Páginas internas do Leia (operação 5.5): /leia/lado-b/, /leia/na-agulha/, /leia/guias/ e /leia/acervo/.

Conforme os wireframes aprovados em 15/12/2026:
- cada seção abre com uma publicação em destaque (coluna Destaque seção da planilha; vazia, a mais recente) e traz as
  demais abaixo: Lado B e Na Agulha por data, em grade; Guias em lista alfabética;
- com uma publicação, só o destaque; sem nenhuma, a página não existe e a seção some da navegação;
- o Acervo reúne tudo o que está no ar; busca e filtros a partir da 13ª publicação (leia_capa.MINIMO_BUSCA);
- nenhuma linha da grade fica com espaço vazio: quando a conta não fecha, as primeiras linhas têm menos colunas.
"""
import html
import os

import leia_capa as lc
import leia_fontes as lf
import leia_paginas as lp

e = html.escape
LOTE = 12
CLASSE = {"Lado B": "ladob", "Na Agulha": "agulha", "Guias": "guias"}
DESCRICAO = {secao: descricao for secao, _, descricao, _ in lc.BLOCOS}
TEXTO_ACERVO = "Todas as publicações do Leia."


# ---------- seleção ----------
def separar(materias, marcadas):
    """(destaque, demais) de uma seção. marcadas: slugs com Destaque seção = Sim; com mais de uma, vale a mais recente."""
    ordem = sorted(materias, key=lc._recente, reverse=True)
    if not ordem:
        return None, []
    destaque = next((m for m in ordem if m["slug"] in marcadas), ordem[0])
    demais = [m for m in ordem if m is not destaque]
    return destaque, sorted(demais, key=lc._alfabetica) if destaque["reg"]["Seção"] == "Guias" else demais


def linhas_secao(n):
    """Colunas de cada linha, na base de três: 7 vira [2, 2, 3]. Uma só ocupa a linha inteira."""
    if n < 3:
        return [n] if n else []
    return {0: [], 1: [2, 2], 2: [2]}[n % 3] + [3] * ((n - {0: 0, 1: 4, 2: 2}[n % 3]) // 3)


def linhas_acervo(n):
    """Colunas de cada linha, na base de quatro: 7 vira [3, 4]. O mesmo cálculo está em estatico/js/leia-acervo.js."""
    if n < 4:
        return [n] if n else []
    if n == 5:
        return [2, 3]
    tres = {0: 0, 3: 1, 2: 2, 1: 3}[n % 4]
    return [3] * tres + [4] * ((n - 3 * tres) // 4)


def _colunas(linhas):
    return [c for c in linhas for _ in range(c)]


# ---------- montagem ----------
def _data(m, guia):
    reg = m["reg"]
    campo = "Última atualização" if guia else "Data de publicação"
    d = lf.data_iso(reg.get(campo))
    if not d:
        return ""
    return f'<span class="lc-data">{"Atualizado em " if guia else ""}<time datetime="{d.isoformat()}">{lp.data_extenso(reg[campo])}</time></span>'


def _topo(base, nome, descricao, presentes):
    import componentes as c
    return (f'<div class="lc lc-topo">{c.trilha(base, [("Início", ""), ("Leia", "leia/"), (nome, None)])}'
            f'<div class="page-head page-head-secao"><div><p class="kicker">LEIA</p><h1>{e(nome)}</h1></div><p class="desc">{e(descricao)}</p></div>'
            f'{lc.navegacao(base, presentes, nome)}</div>')


def corpo_secao(base, secao, destaque, demais, presentes):
    imgs, classe, guia = lc._Imagens(base), CLASSE[secao], secao == "Guias"
    tam = {"ladob": ("100vw", "75vw"), "agulha": ("calc(100vw - 36px)", "66vw"), "guias": ("calc(100vw - 36px)", "58vw")}[classe]
    abre = lc._chamada(base, destaque, imgs.de(destaque, tam), "ls-abre", "h2", extra=_data(destaque, guia))
    lista = ""
    if demais and guia:
        lista = '<div class="lc-itens">' + "".join(lc._chamada(base, m, imgs.de(m, ("112px", "24vw")), extra=_data(m, True)) for m in demais) + "</div>"
    elif demais:
        lotes = []
        for i in range(0, len(demais), LOTE):
            parte = demais[i:i + LOTE]
            itens = []
            for m, col in zip(parte, _colunas(linhas_secao(len(parte)))):
                t = ("138px" if classe == "ladob" else "calc(100vw - 36px)", {1: "66vw", 2: "50vw", 3: "33vw"}[col])
                itens.append(lc._chamada(base, m, imgs.de(m, t), f"c{col}", extra=_data(m, False)))
            lotes.append(f'<div class="ls-lote">{"".join(itens)}</div>')
        mais = ('<div class="ver-mais-row"><button class="ver-mais" type="button" aria-expanded="false" aria-controls="ls-lista" data-inicial="1" '
                'data-passo="1" data-itens=".ls-lote" data-menos="nao">Ver mais</button></div>') if len(lotes) > 1 else ""
        lista = f'<div id="ls-lista">{"".join(lotes)}</div>{mais}'
    topo = _topo(base, secao, DESCRICAO[secao], presentes)
    if classe == "ladob":
        return f'{topo}<section class="ls-ladob" aria-label="Publicações">{abre}{f"""<div class="lc">{lista}</div>""" if lista else ""}</section>'
    return f'{topo}<section class="ls-{classe} lc-{classe}" aria-label="Publicações"><div class="lc">{abre}{lista}</div></section>'


def corpo_acervo(base, materias, presentes):
    import componentes as c
    ordem, n = sorted(materias, key=lc._recente, reverse=True), len(materias)
    topo = _topo(base, "Acervo", TEXTO_ACERVO, presentes)
    if not n:
        return f'{topo}<div class="lc lc-vazia"><p>Nenhuma publicação no momento.</p></div>'
    imgs, cartoes, filtros = lc._Imagens(base), [], n >= lc.MINIMO_BUSCA
    for i in range(0, n, LOTE):
        parte = ordem[i:i + LOTE]
        for m, col in zip(parte, _colunas(linhas_acervo(len(parte)))):
            reg = m["reg"]
            d = lf.data_iso(reg.get("Data de publicação"))
            at = ""
            if filtros:
                busca = " ".join((reg["Título"], reg["Linha fina"], reg.get("Palavras-chave", "")))
                at = f' data-secao="{lp.ROTAS[reg["Seção"]]}" data-data="{d.isoformat() if d else ""}" data-titulo="{e(reg["Título"])}" data-busca="{e(busca)}"'
            t = ("138px", {1: "66vw", 2: "50vw", 3: "33vw", 4: "25vw"}[col])
            cartoes.append(lc._chamada(base, m, imgs.de(m, t), f"c{col}", "h2", secao=True, extra=_data(m, False), fina=False, atributos=at))
    grade = f'<div class="la-grade" data-grade>{"".join(cartoes)}</div>'
    if not filtros:
        conta = "publicação" if n == 1 else "publicações, da mais recente à mais antiga"
        return f'{topo}<section class="lc la" aria-label="Publicações"><p class="results-count"><b>{n}</b> {conta}</p>{grade}</section>'
    secoes = "".join(f'<option value="{r}">{e(s)}</option>' for s, r in lp.ROTAS.items() if s in presentes)
    anos = "".join(f'<option value="{a}">{a}</option>' for a in sorted({str(lf.data_iso(m["reg"].get("Data de publicação")) or "")[:4] for m in ordem} - {""}, reverse=True))
    vazio = c.estado_vazio(base, "Nenhuma publicação encontrada", "Nenhuma publicação corresponde à busca e aos filtros aplicados. Ajuste a busca ou limpe todos os filtros.",
                           [("Limpar todos os filtros", "leia/acervo/")])
    return f"""{topo}<section class="lc la" aria-label="Publicações" data-acervo-leia>
<div class="filters"><form class="filters-grid la-filtros" role="search" data-filtros onsubmit="return false">
<div class="field search-field"><label for="aq">Buscar</label><input id="aq" name="q" type="search" placeholder="Título, linha fina ou palavra-chave" autocomplete="off"></div>
<div class="field"><label for="asecao">Seção</label><select id="asecao" name="secao"><option value="">Todas</option>{secoes}</select></div>
<div class="field"><label for="aano">Ano</label><select id="aano" name="ano"><option value="">Todos</option>{anos}</select></div>
<div class="field"><label for="aordem">Ordenar</label><select id="aordem" name="ordem"><option value="">Mais recentes</option><option value="antigas">Mais antigas</option><option value="titulo">Título, de A a Z</option></select></div>
</form><div class="results-bar"><span class="results-count" aria-live="polite" data-contagem><b>{n}</b> publicações</span><span class="chips" data-chips></span></div></div>
{grade}
<div class="load-more" data-mais hidden><button class="ver-mais" type="button">Ver mais</button><span class="shown" data-mostrando></span></div>
<div class="list-wrap" data-vazio hidden>{vazio}</div>
</section>"""


def gerar(base, saida, site, leia, log):
    """Grava as páginas. Uma falha aqui vira pendência do Leia e nunca impede a publicação do site."""
    from modelo import pagina
    res = {"ok": True, "destaques": {}, "por_secao": {}, "acervo": 0, "resumo_md": ""}
    if not leia["lida"] and not leia["enderecos"]:
        return res
    try:
        ms = [m for m in leia["materias"] if not m.get("orfa")]
        presentes, paginas = lc.presentes(ms), []
        for secao, rota in lp.ROTAS.items():
            destaque, demais = separar([m for m in ms if m["reg"]["Seção"] == secao], leia["destaques_secao"])
            if not destaque:
                continue
            res["destaques"][secao], res["por_secao"][secao] = destaque["slug"], 1 + len(demais)
            paginas.append((f"{rota}/", secao, DESCRICAO[secao], corpo_secao(base, secao, destaque, demais, presentes), [destaque], ()))
        filtros = len(ms) >= lc.MINIMO_BUSCA
        paginas.append(("acervo/", "Acervo", TEXTO_ACERVO, corpo_acervo(base, ms, presentes), sorted(ms, key=lc._recente, reverse=True)[:1],
                        ("leia-acervo.js",) if filtros else ()))
        for rota, nome, descricao, corpo, imagem, js in paginas:
            p = pagina(base, f"{nome} · Leia · Circuito do Vinil BR", corpo, ativo="leia", descricao=descricao, noindex=base != "/",
                       cabeca=lc.cabeca(site, descricao, imagem, rota, f"{nome} · Leia"), js_extra=js)
            destino = os.path.join(saida, "leia", *rota.strip("/").split("/"))
            os.makedirs(destino, exist_ok=True)
            with open(os.path.join(destino, "index.html"), "w", encoding="utf-8") as f:
                f.write(p)
        res["acervo"] = len(ms)
        linha = (", ".join(f"{s} {n}" for s, n in res["por_secao"].items()) or "nenhuma seção com publicação") + f", Acervo {len(ms)}" + (" com busca e filtros" if filtros else "")
        ocultas = [s for s in lp.ROTAS if s not in presentes]
        if ocultas:
            linha += f"; fora da navegação, sem publicação: {', '.join(ocultas)}"
        log(f"   Leia: páginas internas geradas · {linha}")
        res["resumo_md"] = f"Páginas internas do Leia: {linha}.\n\n"
    except Exception as ex:
        res["ok"] = False
        log(f"   Leia: páginas internas NÃO geradas ({type(ex).__name__}); o restante do site segue normalmente")
        res["resumo_md"] = "**Páginas internas do Leia não geradas.**\n\n"
    return res
