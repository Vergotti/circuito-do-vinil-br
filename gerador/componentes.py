"""Componentes reutilizáveis (operação 2.3), conforme os protótipos aprovados:
Explore v1.1 (linha de feira, trilha, filtros ativos, estado vazio), Conheça v1.6 (linha de registro e ficha),
homepage Estudo B v2.1 (linha de loja com iniciais) e Monitor v2.2 (barras, lista de ranking, VER MAIS / VER MENOS).

Todo destino é link; botões só para ações. Só entram campos da allowlist aprovada.
"""
import datetime
import html
import re
import unicodedata
from urllib.parse import quote

e = html.escape
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
SEMANA = "seg ter qua qui sex sáb dom".split()
NOME_UF = {"AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal",
           "ES": "Espírito Santo", "GO": "Goiás", "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais",
           "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí", "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte",
           "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins"}
ROTA_CATEGORIA = {"Feiras": "feiras", "Lojas": "lojas", "Lojas Online": "lojas-online", "Organizadores": "organizadores",
                  "Bares de Escuta": "bares-de-escuta", "Leiloes": "leiloes", "Fabricantes": "fabricantes"}
CLASSIFICACAO_BAR = {"Listening Bar": "LISTENING BAR", "Hi-Fi Bar/Café": "HI-FI BAR/CAFÉ", "Vinyl Spot": "VINYL SPOT"}


def slug(texto):
    s = unicodedata.normalize("NFD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def atribuir_enderecos(registros):
    """Endereço da página de cada registro (Operação 4.6: regra e IDs estáveis no módulo ids).
    Aba com a coluna ID: o ID é o endereço. Aba sem a coluna: endereço provisório, como antes
    (feiras: nome e data; demais: nome, cidade e UF; repetições recebem -2, -3 na ordem da planilha)."""
    import ids
    import leitura
    ids.atribuir(registros, leitura.ABAS_COM_ID)


# Operação 6.3: código da categoria no formulário de correção, para o ?id= nunca ser ambíguo entre categorias
CODIGO_PARTICIPE = {"feiras": "feira", "lojas": "loja-fisica", "lojas-online": "loja-online", "bares-de-escuta": "bar",
                    "organizadores": "organizador", "leiloes": "leilao", "fabricantes": "fabricante"}


def link_correcao(base, r):
    """Endereço de "Corrigir informação" de uma ficha: ID do registro e categoria."""
    cod = CODIGO_PARTICIPE.get(r.get("_url", "").split("/")[0], "")
    return f'{base}participe/correcao/?id={quote(r["_id"])}' + (f"&amp;categoria={cod}" if cod else "")


def instagram_url(valor):
    v = str(valor or "").strip()
    if not v:
        return ""
    m = re.match(r"^(?:https?://)?(?:www\.)?instagram\.com/([A-Za-z0-9._]+)", v)
    perfil = m.group(1) if m else v.lstrip("@").split()[0].strip("/")
    return f"https://www.instagram.com/{perfil}/" if re.fullmatch(r"[A-Za-z0-9._]{1,30}", perfil) else ""


def site_url(valor):
    v = str(valor or "").strip()
    if not v:
        return ""
    return v if re.match(r"^https?://", v) else "https://" + v


def data_feira(iso):
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except ValueError:
        return None
    return d


def selo_data(r):
    d = data_feira(r.get("Data"))
    if r.get("Tipo") == "Recorrente" or not d:
        return '<span class="date-badge"><b aria-hidden="true">◷</b><span>recorrente</span></span>'
    return f'<span class="date-badge"><b>{d.day:02d}</b><span>{MESES[d.month - 1]}</span><span>{SEMANA[d.weekday()]}</span></span>'


SECOES = {"explore": ("01", "Explore"), "conheca": ("02", "Conheça"), "leia": ("03", "Leia"), "monitor": ("04", "Monitor"),
           "participe": ("05", "Participe")}


def cabecalho_secao(base, secao):
    """Cabeçalho único das páginas de abertura das cinco seções (revisão 1 da 4.4): trilha, número em vermelho em corpo
    pequeno, nome da seção, texto institucional (textos.py) à direita e fio preto abaixo. Páginas internas e fichas
    mantêm os cabeçalhos próprios."""
    import textos
    num, nome = SECOES[secao]
    return (trilha(base, [("Início", ""), (nome, None)])
            + f'<div class="page-head page-head-secao"><div><p class="kicker">{num}</p><h1>{e(nome)}</h1></div>'
            f'<p class="desc">{e(textos.texto(secao))}</p></div>')


def trilha(base, itens):
    partes = []
    for i, (rotulo, url) in enumerate(itens):
        if i:
            partes.append('<span class="sep" aria-hidden="true">/</span>')
        partes.append(f'<span aria-current="page">{e(rotulo)}</span>' if url is None else f'<a href="{base}{url}">{e(rotulo)}</a>')
    return f'<nav class="crumbs" aria-label="Você está aqui">{"".join(partes)}</nav>'


STATUS_FEIRA = {"proxima": ("●", "Próxima"), "recorrente": ("↻", "Recorrente"), "prevista": ("◷", "Prevista"),
                "realizada": ("✓", "Realizada"), "adiada": ("▸", "Adiada"), "cancelada": ("✕", "Cancelada")}


def linha_feira(base, r, situacao=None, destaque=False):
    """Linha de feira do Explore v1.1: selo de data, etiquetas (destaque da redação só no bloco de destaques;
    situação nas listas do acervo e em "Também no Circuito"), nome e dados."""
    d = data_feira(r.get("Data"))
    quando = f"{d.day:02d}/{d.month:02d}/{d.year}" if d else "Recorrente"
    t = []
    if destaque:
        t.append('<span class="tag">Destaque da redação</span>')
    if situacao in STATUS_FEIRA:
        s, rot = STATUS_FEIRA[situacao]
        t.append(f'<span class="tag st-{situacao}">{s} {rot}</span>')
    tags = f'<span class="tags">{"".join(t)}</span>' if t else ""
    meta = [f'<span class="mono">{e(r.get("Cidade", ""))} · {e(r.get("Estado", ""))}</span> · {quando}']
    if r.get("Local"):
        meta.append(e(r["Local"]))
    if r.get("Organizador"):
        meta.append("Organização: " + e(r["Organizador"]))
    return (f'<a class="row" href="{base}{r["_url"]}">{selo_data(r)}<span class="main">{tags}'
            f'<span class="name">{e(r.get("Nome do Evento", ""))}</span><span class="meta">{"<br>".join(meta)}</span></span>'
            f'<span class="go" aria-hidden="true">→</span></a>')


def linha_registro(base, aba, r):
    """Linha de listagem do Conheça v1.6: nome abre a ficha; INSTAGRAM é um acesso separado."""
    uf = r.get("UF") or r.get("Estado", "")
    tag = ""
    if aba == "Bares de Escuta" and r.get("Tipo") in CLASSIFICACAO_BAR:
        tag = f'<span class="bar-tag">{CLASSIFICACAO_BAR[r["Tipo"]]}</span>'
    if aba in ("Lojas", "Bares de Escuta") and r.get("Endereço"):
        segunda = f'<span class="meta">{e(r["Endereço"])}</span>'
    else:
        segunda = f'<span class="meta"><span class="mono">{e(r.get("Cidade", ""))} · {e(uf)}</span></span>'
    ig = instagram_url(r.get("Instagram"))
    itens = []
    if ig:
        itens.append(f'<a class="row-link" href="{ig}" target="_blank" rel="noopener noreferrer" aria-label="Instagram de {e(r.get("Nome", ""))} (abre em nova aba)">INSTAGRAM</a>')
    site = site_url(r.get("Site")) if aba == "Lojas Online" else ""
    if site:  # lojas online: Site como acesso separado, abaixo do município, como o INSTAGRAM
        itens.append(f'<a class="row-link" href="{e(site)}" target="_blank" rel="noopener noreferrer" aria-label="Site de {e(r.get("Nome", ""))} (abre em nova aba)">SITE</a>')
    links = f'<span class="row-links">{"".join(itens)}</span>' if itens else ""
    return (f'<div class="row"><div class="row-body{" has-links" if links else ""}">'
            f'<a class="row-main" href="{base}{r["_url"]}">{tag}<span class="name">{e(r.get("Nome", ""))}</span>{segunda}</a>'
            f'{links}</div></div>')


def linha_loja_iniciais(base, r):
    """Linha de loja da homepage, com iniciais (resolve as lojas sem foto)."""
    palavras = [p for p in re.split(r"\s+", r.get("Nome", "")) if p[:1].isalnum()]
    ini = "".join(p[0] for p in palavras[:2]).upper() or "?"
    onde = r.get("Endereço") or ""
    return (f'<a class="row" href="{base}{r["_url"]}"><span class="store-ini" aria-hidden="true">{e(ini)}</span>'
            f'<span class="main"><span class="name">{e(r.get("Nome", ""))}</span>'
            f'<span class="meta"><span class="mono">{e(r.get("Cidade", ""))}, {e(r.get("Estado", ""))}</span>{" · " + e(onde) if onde else ""}</span></span>'
            f'<span class="go" aria-hidden="true">→</span></a>')


def ficha(base, aba, r, rotulo_categoria):
    """Ficha individual do Conheça v1.6: identificação, endereço, texto descritivo, dados e serviços."""
    nome = r.get("Nome", "")
    uf = r.get("UF") or r.get("Estado", "")
    tags = f'<span class="tag soft">{e(rotulo_categoria)}</span>'
    if aba == "Bares de Escuta" and r.get("Tipo"):
        tags += f' <span class="bar-tag">{e(CLASSIFICACAO_BAR.get(r["Tipo"], r["Tipo"]))}</span>'
    endereco = r.get("Endereço", "")
    if endereco and r.get("Bairro"):
        endereco += " · " + r["Bairro"]
    bloco_end = f'<p class="ficha-address"><span>Endereço</span>{e(endereco)}</p>' if endereco else ""
    texto = r.get("Observações") or r.get("Bio") or r.get("Descrição") or ""
    bloco_txt = f'<p class="ficha-desc">{e(texto)}</p>' if texto else ""
    info = [("Município", f"{r.get('Cidade', '')}, {uf}")]
    if aba == "Bares de Escuta" and r.get("Tipo"):
        info.append(("Classificação", r["Tipo"]))
    if aba == "Fabricantes" and r.get("Tipo"):
        info.append(("Tipo de fabricação", r["Tipo"]))
    if aba == "Organizadores" and r.get("Feira principal"):
        info.append(("Feira", r["Feira principal"]))
    dl = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in info if v)
    servicos = []
    if aba in ("Lojas", "Bares de Escuta"):
        destino = quote(", ".join(p for p in (r.get("Endereço"), nome, r.get("Cidade"), uf) if p))
        servicos.append(f'<a class="btn red" href="https://www.google.com/maps/dir/?api=1&amp;destination={destino}" target="_blank" rel="noopener noreferrer">Como chegar<span class="sr-only"> (abre em nova aba)</span></a>')
    ig = instagram_url(r.get("Instagram"))
    if ig:
        servicos.append(f'<a class="btn" href="{ig}" target="_blank" rel="noopener noreferrer" aria-label="Instagram de {e(nome)} (abre em nova aba)">INSTAGRAM</a>')
    site = site_url(r.get("Site"))
    if site:
        servicos.append(f'<a class="btn" href="{e(site)}" target="_blank" rel="noopener noreferrer">Site oficial<span class="sr-only"> (abre em nova aba)</span></a>')
    servicos.append(f'<button class="btn ghost" type="button" data-compartilhar>Compartilhar</button>')
    servicos.append(f'<a class="btn ghost" href="{link_correcao(base, r)}">Corrigir informação</a>')
    return (f'<article class="ficha"><div class="ficha-top">{tags}</div>'
            f'<h1>{e(nome)}</h1>{bloco_end}{bloco_txt}'
            f'<dl class="ficha-info">{dl}</dl><div class="service-row">{"".join(servicos)}</div></article>')


def barras(id_bloco, linhas, total, passo=None, inicial=10, rotulo_uf=False):
    """Gráfico de barras do Monitor com VER MAIS / VER MENOS.
    passo=None: VER MAIS mostra a lista completa (estados). passo=10: mais dez por clique (cidades)."""
    maximo = max((v for _, _, v in linhas), default=1) or 1
    itens = []
    for i, (rotulo, sub, valor) in enumerate(linhas):
        pct = f"{valor / total * 100:.1f}".replace(".", ",") + "%" if total else ""
        oculto = ' hidden' if i >= inicial else ""
        itens.append(f'<div class="barrow"{oculto}><span class="lab">{e(rotulo)}{f"<small>{e(sub)}</small>" if sub else ""}</span>'
                     f'<span class="bar" aria-hidden="true"><i style="width:{valor / maximo * 100:.1f}%"></i></span>'
                     f'<span class="val"><b>{valor}</b><small>{pct}</small></span></div>')
    botao = ""
    if len(linhas) > inicial:
        botao = (f'<div class="ver-mais-row"><button class="ver-mais" type="button" aria-expanded="false" aria-controls="{id_bloco}" '
                 f'data-inicial="{inicial}" data-passo="{passo or 0}">Ver mais</button></div>')
    return f'<div class="barras" id="{id_bloco}">{"".join(itens)}</div>{botao}'


def lista_ranking(linhas):
    """Lista de ranking (Top 5, lojas por milhão)."""
    return '<ol class="ranklist">' + "".join(
        f'<li><span class="pos">{i:02d}</span><span class="nome">{e(n)}{f"<small>{e(s)}</small>" if s else ""}</span><span class="val">{e(v)}</span></li>'
        for i, (n, s, v) in enumerate(linhas, start=1)) + "</ol>"


def filtros_ativos(base, chips, limpar_url):
    itens = "".join(f'<a class="chip" href="{base}{u}">{e(t)}<span class="x" aria-hidden="true">✕</span><span class="sr-only">, remover filtro</span></a>' for t, u in chips)
    return f'<div class="chips" aria-label="Filtros ativos">{itens}<a class="linkbtn" href="{base}{limpar_url}">Limpar tudo</a></div>'


def estado_vazio(base, titulo, texto, acoes):
    botoes = "".join(f'<a class="btn{" ghost" if i else ""}" href="{base}{u}">{e(t)}</a>' for i, (t, u) in enumerate(acoes))
    return (f'<div class="empty"><img src="{base}estatico/img/vini-140.webp" width="70" height="86" alt="" style="height:86px;width:auto">'
            f'<h3>{e(titulo)}</h3><p>{e(texto)}</p><p class="panel-actions" style="justify-content:center">{botoes}</p></div>')


def bloco_mapa(modo="completo", categorias=None, titulo="Mapa do Circuito"):
    """Bloco do módulo cartográfico único. modo: "completo" (filtros, lista lateral, Perto de mim) ou
    "homepage" (zoom pela roda só após clique; no celular, dois dedos). O mapa só carrega perto da tela."""
    cats = categorias or ["feiras", "lojas", "online", "bares", "organizadores", "leiloes", "fabricantes"]
    rot = {"feiras": "Feiras", "lojas": "Lojas físicas", "online": "Lojas online", "bares": "Bares de escuta",
           "organizadores": "Organizadores", "leiloes": "Leilões", "fabricantes": "Fabricantes"}
    filtros = ""
    if modo == "completo":
        filtros = ('<div class="mapa-barra" role="group" aria-label="Categorias no mapa"><span class="rot">Mostrar</span>'
                   + '<button type="button" class="m-filtro m-todos" data-todos aria-pressed="true">Todos</button>'
                   + "".join(f'<button type="button" class="m-filtro" data-filtro="{c}" aria-pressed="true">{rot[c]}</button>' for c in cats)
                   + '<button type="button" class="m-perto" data-perto>◎ Perto de mim</button></div>'
                   + ('<div class="mapa-subfiltros" role="group" aria-label="Classificação dos bares de escuta" data-subfiltros hidden></div>' if "bares" in cats else ""))
    lista = '<div class="mapa-lista" aria-live="polite"></div>' if modo in ("completo", "explore", "conheca") else ""
    if modo == "conheca":  # Conheça v1.6: mesma vista de pontos exatos e círculos; legenda compacta dentro do mapa (revisão 5 da 4.4)
        cat = cats[0]
        sub = '<div class="mapa-subfiltros" role="group" aria-label="Classificação dos bares de escuta" data-subfiltros></div>' if cat == "bares" else ""
        leg = ('<span><i class="lg-loja"></i>Loja física</span>' if cat == "lojas" else "") + ('<span><i class="lg-bar"></i>Bar de escuta</span>' if cat == "bares" else "")
        leg += '<span><i class="lg-mun"></i>Registros por município</span>'
        return (f'<div class="mapa" data-mapa="explore" data-categorias="{cat}" role="region" aria-label="{e(titulo)}">{sub}'
                f'<div class="mapa-corpo"><div class="mapa-area"></div>{lista}<p class="mapa-aviso" role="status" hidden></p></div>'
                f'<div class="mapa-legenda mapa-legenda-sobre" aria-label="Legenda do mapa">{leg}</div></div>')
    if modo == "explore":  # Explore v1.1: legenda de feiras; pontos exatos só com coordenadas confiáveis
        return (f'<div class="mapa" data-mapa="explore" data-categorias="feiras" role="region" aria-label="{e(titulo)}">'
                f'<div class="mapa-corpo"><div class="mapa-area"></div>{lista}<p class="mapa-aviso" role="status" hidden></p></div>'
                '<div class="mapa-legenda"><span><i class="lg-mun"></i>Círculo numerado: quantidade de feiras por município, em escala fixa</span>'
                '<span><i class="lg-loja"></i>Ponto vermelho e branco: localização física exata, quando há coordenadas confiáveis</span>'
                '<span class="nota">Sem coordenadas confiáveis, a feira é representada pelo município.</span></div></div>')
    if modo == "homepage":  # revisão 3 da 4.4: legenda compacta dentro do mapa, sem a nota e sem faixa inferior
        return (f'<div class="mapa mapa-home" data-mapa="homepage" data-categorias="{",".join(cats)}" role="region" aria-label="{e(titulo)}">'
                '<div class="mapa-corpo"><div class="mapa-area"></div><p class="mapa-aviso" role="status" hidden></p></div></div>')
    return (f'<div class="mapa" data-mapa="{modo}" data-categorias="{",".join(cats)}" role="region" aria-label="{e(titulo)}">{filtros}'
            f'<div class="mapa-corpo"><div class="mapa-area"></div>{lista}<p class="mapa-aviso" role="status" hidden></p></div>'
            '<div class="mapa-legenda mapa-legenda-sobre" aria-label="Legenda do mapa"><span><i class="lg-loja"></i>Loja física</span><span><i class="lg-bar"></i>Bar de escuta</span>'
            '<span><i class="lg-mun"></i>Registros por município</span></div></div>')
