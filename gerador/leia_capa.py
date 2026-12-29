"""Capa do Leia em /leia/ (operação 5.4), conforme os wireframes aprovados em 15/12/2026.

Tudo é calculado a cada geração, sem edição de código:
- três destaques, com as posições 1, 2 e 3 da planilha editorial; posição vazia é preenchida sozinha;
- um bloco por seção, só com o que não está nos destaques; sem publicação, o bloco não existe;
- faixa do Acervo a partir da quarta publicação; convite à busca a partir da 13ª;
- datas só nos Guias (Última atualização).
Só entra matéria que está no ar. Nenhuma matéria aparece duas vezes.
"""
import html
import os
import unicodedata

import leia_fontes as lf
import leia_paginas as lp

e = html.escape
POR_BLOCO = 4
MINIMO_BUSCA = 13  # a busca e os filtros do Acervo (operação 5.5) usam este mesmo número
# Seção, classe, descrição aprovada na especificação do Leia e texto do botão
BLOCOS = [("Lado B", "ladob", "Reportagens, entrevistas, histórias e crônicas.", "Ver todas"),
          ("Na Agulha", "agulha", "Infográficos, dados e curiosidades.", "Ver todas"),
          ("Guias", "guias", "Informações práticas e roteiros de garimpo.", "Ver todos")]


# ---------- seleção ----------
def _recente(m):
    """Mais recente por data de publicação; no empate, a linha mais nova da planilha. Sem data, vai para o fim."""
    return (str(lf.data_iso(m["reg"].get("Data de publicação")) or ""), m.get("linha", 0), m["slug"])


def _alfabetica(m):
    return unicodedata.normalize("NFKD", m["reg"]["Título"]).encode("ascii", "ignore").decode().lower(), m["slug"]


def selecionar(materias, posicoes):
    """Devolve (destaques, {seção: matérias do bloco}). posicoes: {slug: 1, 2 ou 3}."""
    ordem = sorted(materias, key=_recente, reverse=True)
    lugar = {}
    for m in ordem:  # posição repetida: vale a publicação mais recente; a outra volta às listas
        p = posicoes.get(m["slug"])
        if p in (1, 2, 3) and p not in lugar:
            lugar[p] = m
    for p in (1, 2, 3):
        if p not in lugar:
            livres = [m for m in ordem if m not in lugar.values()]
            if p == 1:
                livres = [m for m in livres if m["reg"]["Seção"] == "Lado B"] or livres
            if livres:
                lugar[p] = livres[0]
    destaques = [lugar[p] for p in sorted(lugar)]
    blocos = {}
    for secao, *_ in BLOCOS:
        do_bloco = [m for m in ordem if m["reg"]["Seção"] == secao and m not in destaques][:POR_BLOCO]
        blocos[secao] = sorted(do_bloco, key=_alfabetica) if secao == "Guias" else do_bloco
    return destaques, blocos


# ---------- montagem ----------
class _Imagens:
    """Capinhas em três larguras. As primeiras são pedidas com a página; as demais, perto da rolagem."""

    def __init__(self, base):
        self.base, self.n = base, 0

    def de(self, m, tamanhos):
        if "capa-480.webp" not in m["arquivos"]:
            return ""
        self.n += 1
        raiz = f"{self.base}leia/{m['slug']}/"
        pedido = 'fetchpriority="high"' if self.n == 1 else "" if self.n <= 3 else 'loading="lazy"'
        return (f'<span class="lc-img"><img src="{raiz}capa-960.webp" srcset="{raiz}capa-480.webp 480w, {raiz}capa-960.webp 960w, '
                f'{raiz}capa-1920.webp 1920w" sizes="(max-width:680px) {tamanhos[0]}, {tamanhos[1]}" width="960" height="540" alt="" '
                f'decoding="async"{" " + pedido if pedido else ""}></span>')


def _chamada(base, m, img, classe="", nivel="h3", secao=False, extra="", fina=True, atributos=""):
    r = m["reg"]
    etiqueta = f'<span class="lm-secao">{e(r["Seção"])}</span>' if secao else ""
    sem = "" if img else " sem-imagem"
    return (f'<a class="lc-item{" " + classe if classe else ""}{sem}" href="{base}leia/{m["slug"]}/"{atributos}>{img}<span class="lc-texto">{etiqueta}'
            f'<{nivel}>{e(r["Título"])}</{nivel}>{f'<span class="lc-fina">{e(r["Linha fina"])}</span>' if fina else ""}{extra}</span></a>')


def _destaques(base, ds, imgs):
    if not ds:
        return ""
    x = f'<section class="lc-destaques" aria-label="Destaques">{_chamada(base, ds[0], imgs.de(ds[0], ("100vw", "75vw")), "lc-abre", "h2", True)}'
    if len(ds) > 1:
        x += f'<div class="lc lc-segundos n{len(ds) - 1}">' + "".join(
            _chamada(base, m, imgs.de(m, t), secao=True) for m, t in zip(ds[1:], ((("calc(100vw - 36px)"), "57vw"), ("calc(100vw - 98px)", "40vw")))) + "</div>"
    return x + "</section>"


def _bloco(base, secao, classe, descricao, botao, ms, imgs):
    if not ms:
        return ""
    n = len(ms)
    cheia = "calc(100vw - 36px)"
    itens = []
    for i, m in enumerate(ms):
        extra = ""
        if classe == "guias":
            tam = ("112px", "24vw")
            d = lp.data_extenso(m["reg"].get("Última atualização"))
            if d:
                extra = f'<span class="lc-data">Atualizado em <time datetime="{lf.data_iso(m["reg"]["Última atualização"]).isoformat()}">{d}</time></span>'
        elif classe == "ladob":
            tam = (cheia if i == 0 else "138px", ("57vw" if n == 2 else "66vw") if i == 0 else "40vw" if n == 2 else f"{round(100 / (n - 1))}vw")
        else:
            tam = (cheia, "66vw" if n == 1 else "100vw" if n == 3 and i == 0 else "50vw")
        itens.append(_chamada(base, m, imgs.de(m, tam), extra=extra))
    return (f'<section class="lc-bloco lc-{classe}" aria-labelledby="lc-{classe}"><div class="lc">'
            f'<div class="lc-cab"><h2 id="lc-{classe}">{e(secao)}</h2><p>{e(descricao)}</p>'
            f'<a class="btn ghost" href="{base}leia/{lp.ROTAS[secao]}/" aria-label="{e(botao)}: {e(secao)}">{e(botao)}</a></div>'
            f'<div class="lc-itens n{n}">{"".join(itens)}</div></div></section>')


def navegacao(base, presentes, atual=""):
    """Navegação do Leia, igual na capa e nas páginas internas. Seção sem publicação não aparece (decisão de 15/12)."""
    if not presentes:
        return ""
    marca = lambda n: ' aria-current="page"' if n == atual else ""
    links = "".join(f'<a href="{base}leia/{rota}/"{marca(nome)}>{e(nome)}</a>' for nome, rota in lp.ROTAS.items() if nome in presentes)
    return f'<nav class="lc-nav" aria-label="Seções do Leia">{links}<a class="acervo" href="{base}leia/acervo/"{marca("Acervo")}>Acervo</a></nav>'


def presentes(materias):
    return {m["reg"]["Seção"] for m in materias}


def corpo(base, destaques, blocos, total):
    import componentes as c
    imgs = _Imagens(base)
    secoes = presentes(destaques + [m for b in blocos.values() for m in b])
    partes = [f'<div class="lc lc-topo">{c.cabecalho_secao(base, "leia")}{navegacao(base, secoes)}</div>', _destaques(base, destaques, imgs)]
    partes += [_bloco(base, *b, blocos[b[0]], imgs) for b in BLOCOS]
    if total > 3:
        convite = (f"Busque entre as {total} publicações por título, seção e ano." if total >= MINIMO_BUSCA
                   else f"As {total} publicações do Leia, da mais recente à mais antiga.")
        partes.append(f'<section class="lc lc-acervo" aria-labelledby="lc-acervo"><h2 id="lc-acervo">Acervo</h2><p>{convite}</p>'
                      f'<a class="btn" href="{base}leia/acervo/">Ver o Acervo</a></section>')
    if not total:
        partes.append('<div class="lc lc-vazia"><p>Nenhuma publicação no momento.</p></div>')
    return "\n".join(p for p in partes if p)


def cabeca(site, descricao, destaques, rota="", titulo="Leia", imagem=True):
    """imagem=False (capa do Leia): sem imagem própria; o SEO aplica a imagem institucional, como nas demais seções principais."""
    url = f"{site}leia/{rota}"
    og = [("og:type", "website"), ("og:site_name", "Circuito do Vinil BR"), ("og:locale", "pt_BR"), ("og:title", titulo), ("og:description", descricao), ("og:url", url)]
    com = [m for m in destaques[:1] if "compartilhar.jpg" in m["arquivos"]] if imagem else []
    if com:
        og += [("og:image", f"{site}leia/{com[0]['slug']}/compartilhar.jpg"), ("og:image:width", "1200"), ("og:image:height", "630")]
    return (f'<link rel="canonical" href="{e(url)}">\n' + "".join(f'<meta property="{p}" content="{e(v)}">\n' for p, v in og)
            + f'<meta name="twitter:card" content="{"summary_large_image" if com else "summary"}">')


def gerar(base, saida, site, leia, log):
    """Grava /leia/index.html. Uma falha aqui vira pendência do Leia e nunca impede a publicação do site."""
    import textos
    from modelo import pagina
    res = {"ok": True, "destaques": [], "principal": None, "resumo_md": ""}
    if not leia["lida"] and not leia["enderecos"]:
        return res
    try:
        ms = [m for m in leia["materias"] if not m.get("orfa")]
        destaques, blocos = selecionar(ms, leia["destaques"])
        usados = [m["slug"] for m in destaques] + [m["slug"] for b in blocos.values() for m in b]
        if len(usados) != len(set(usados)):
            raise RuntimeError("matéria repetida na capa")
        p = pagina(base, "Leia · Circuito do Vinil BR", corpo(base, destaques, blocos, len(ms)), ativo="leia", descricao=textos.texto("leia"),
                   noindex=base != "/", cabeca=cabeca(site, textos.texto("leia"), destaques, titulo="Leia · Circuito do Vinil BR", imagem=False))
        os.makedirs(os.path.join(saida, "leia"), exist_ok=True)
        with open(os.path.join(saida, "leia", "index.html"), "w", encoding="utf-8") as f:
            f.write(p)
        res["destaques"] = [m["slug"] for m in destaques]
        res["principal"] = destaques[0] if destaques else None  # a homepage usa esta mesma matéria
        linha = (f"{len(ms)} publicação(ões), {len(destaques)} nos destaques, " + ", ".join(f"{s} {len(b)}" for s, b in blocos.items())
                 + f", sem capinha {sum('capa-480.webp' not in m['arquivos'] for m in ms)}")
        log(f"   Leia: capa gerada · {linha}")
        res["resumo_md"] = f"Capa do Leia: {linha}.\n\n"
    except Exception as ex:
        res["ok"] = False
        log(f"   Leia: capa NÃO gerada ({type(ex).__name__}); o restante do site segue normalmente")
        res["resumo_md"] = "**Capa do Leia não gerada.**\n\n"
    return res
