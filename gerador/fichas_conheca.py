"""Fichas individuais do Conheça (operação 3.2), conforme o Conheça v1.6 e a avaliação técnica aprovada em 11/12/2026.

Seis categorias: lojas físicas, lojas online, bares de escuta, organizadores, leilões e fabricantes.
Regras:
- uma ficha por linha de cada aba, em /[categoria]/[id]/ (endereço provisório até o ID estável da etapa 4);
- só campos da allowlist; o e-mail dos organizadores nunca é lido para publicação;
- textos descritivos (observações, bio, descrição) entre a identificação e os serviços; sem texto, o bloco some;
  observações marcadas "sem perfil" não são publicadas, como no site atual;
- ponto exato só para lojas físicas e bares com coordenadas válidas; os demais, círculo do município;
- Como chegar só em lojas físicas e bares com coordenadas ou endereço cadastrado, nunca com a posição do município;
- INSTAGRAM só a palavra; Site oficial quando cadastrado; links externos em nova aba;
- loja e organizador ligados por nome e cidade iguais; organizador e feiras ligados pelo nome do organizador.
"""
import html
import json
from urllib.parse import quote

import componentes as c
import mapa as mod_mapa

e = html.escape
NA = '<span class="sr-only"> (abre em nova aba)</span>'
EXT = 'target="_blank" rel="noopener noreferrer"'
CATEGORIAS = {  # aba: (singular, rótulo da listagem, tipo schema.org)
    "Lojas": ("loja física", "Lojas físicas", "MusicStore"),
    "Lojas Online": ("loja online", "Lojas online", "Organization"),
    "Bares de Escuta": ("bar de escuta", "Bares de escuta", "BarOrPub"),
    "Organizadores": ("organizador", "Organizadores", "Organization"),
    "Leiloes": ("plataforma de leilões", "Leilões", "Organization"),
    "Fabricantes": ("fabricante", "Fabricantes", "Organization"),
}
COM_PONTO = {"Lojas", "Bares de Escuta"}
LEGENDA_APROX = {
    "Lojas": "O mapa indica o município, não o endereço exato da loja.",
    "Bares de Escuta": "O mapa indica o município, não o endereço exato do bar.",
    "Lojas Online": "O mapa indica o município de origem da loja online.",
    "Organizadores": "O mapa indica o município do organizador.",
    "Leiloes": "O mapa indica o município da plataforma de leilões.",
    "Fabricantes": "O mapa indica o município do fabricante.",
}


def uf_de(r):
    return r.get("UF") or r.get("Estado", "")


def coordenadas(aba, r):
    if aba not in COM_PONTO:
        return None
    la, lo = mod_mapa._coord(r.get("Latitude")), mod_mapa._coord(r.get("Longitude"))
    if la is not None and lo is not None and -34 <= la <= 6 and -74 <= lo <= -28:
        return (la, lo)
    return None


def texto_descritivo(aba, r):
    if aba == "Bares de Escuta":
        return ""
    t = r.get("Observações") or r.get("Bio") or r.get("Descrição") or ""
    return "" if "sem perfil" in t.lower() else t


def preparar(registros, hoje):
    """Ligações calculadas uma vez por geração."""
    import fichas_feiras as ff
    chave = lambda r: (c.slug(r.get("Nome")), c.slug(r.get("Cidade")))
    orgs_por_chave = {}
    for o in registros.get("Organizadores", []):
        orgs_por_chave.setdefault(chave(o), []).append(o)
    lojas_por_chave = {}
    for l in registros.get("Lojas", []):
        lojas_por_chave.setdefault(chave(l), []).append(l)
    achar_org = ff.ligar_organizadores(registros)
    feiras_do_org = {}
    for f in registros.get("Feiras", []):
        o = achar_org(f) if f.get("Organizador") else None
        if o is not None:
            feiras_do_org.setdefault(id(o), []).append(f)
    por_mun = {}
    for aba in CATEGORIAS:
        for r in registros.get(aba, []):
            por_mun.setdefault(r.get("_ibge"), []).append((aba, r))
    return {"orgs": orgs_por_chave, "lojas": lojas_por_chave, "feiras_do_org": feiras_do_org, "por_mun": por_mun,
            "hoje": hoje, "situacao": ff.situacao, "chave": chave}


def _unico(lista):
    return lista[0] if lista and len(lista) == 1 else None


def info(rotulo, valor):
    return f"<div><dt>{e(rotulo)}</dt><dd>{e(valor)}</dd></div>" if valor else ""


def mapa_ficha(aba, r, registros, tabela_ibge):
    """Mapa da ficha: pontos exatos da categoria no município (o atual em destaque) e círculo com os demais."""
    mesmos = [o for o in registros[aba] if o.get("_ibge") and o.get("_ibge") == r.get("_ibge")]
    exatos = [(coordenadas(aba, o), o is r) for o in mesmos if coordenadas(aba, o)]
    agrupados = sum(1 for o in mesmos if not coordenadas(aba, o))
    ref = tabela_ibge.get(r.get("_ibge"), {})
    pt = coordenadas(aba, r)
    if not pt and not ref:
        return "", ""
    dados = {"p": [[la, lo, 1 if atual else 0] for (la, lo), atual in exatos],
             "c": [ref["lat"], ref["lng"], agrupados] if ref and agrupados else None,
             "cor": "branco" if aba == "Bares de Escuta" else "vermelho",
             "centro": list(pt) if pt else [ref["lat"], ref["lng"]], "zoom": 14 if pt else 11}
    # Padrão comum a Explore e Conheça: com localização exata, sem nota de precisão (só os totais);
    # sem ela, legenda curta de localização aproximada, adequada à categoria.
    if pt:
        nota = ""
    else:
        nota = "<b>Localização aproximada.</b> " + LEGENDA_APROX[aba]
    partes = []
    if exatos:
        partes.append(f"{len(exatos)} com localização exata")
    if agrupados:
        partes.append(f"{agrupados} agrupado{'s' if agrupados != 1 else ''} no círculo")
    total = f"{len(mesmos)} registro{'s' if len(mesmos) != 1 else ''} no total" + (" · " + " · ".join(partes) if partes else "")
    rotulo = (f"Mapa de {r.get('Cidade', '')}, {uf_de(r)}, com "
              + ("ponto de localização exata" if pt else "círculo numerado do município"))
    bloco = (f'<div class="loc-map" data-mapa-ficha="conheca" data-pontos="{e(json.dumps(dados, separators=(",", ":")))}" '
             f'role="img" aria-label="{e(rotulo)}"></div>')
    return bloco, f'<p class="loc-note">{nota + " " if nota else ""}{e(total[0].upper() + total[1:])}.</p>'


def jsonld(aba, r, url_ficha):
    tipo = CATEGORIAS[aba][2]
    end = {"@type": "PostalAddress", "addressLocality": r.get("Cidade", ""), "addressRegion": uf_de(r), "addressCountry": "BR"}
    if r.get("Endereço"):
        end["streetAddress"] = r["Endereço"]
    dados = {"@context": "https://schema.org", "@type": tipo, "name": r.get("Nome", ""), "url": url_ficha, "address": end}
    desc = texto_descritivo(aba, r)
    if desc:
        dados["description"] = desc
    pt = coordenadas(aba, r)
    if pt:
        dados["geo"] = {"@type": "GeoCoordinates", "latitude": pt[0], "longitude": pt[1]}
    mesmo = [u for u in (c.instagram_url(r.get("Instagram")), c.site_url(r.get("Site"))) if u]
    if mesmo:
        dados["sameAs"] = mesmo
    return '<script type="application/ld+json">' + json.dumps(dados, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def linha_feira_simples(base, f, situacao, hoje, oculto=False):
    d = c.data_feira(f.get("Data")) if f.get("Data") else None
    quando = f"{d.day:02d}/{d.month:02d}/{d.year}" if d else "Recorrente"
    rot = {"proxima": "Próxima", "realizada": "Realizada", "recorrente": "Recorrente", "prevista": "Prevista"}[situacao(f, hoje)]
    meta = f'<span class="mono">{e(f.get("Cidade", ""))} · {e(f.get("Estado", ""))}</span> · {quando} · {rot}'
    return (f'<a class="row" href="{base}{f["_url"]}"{" hidden" if oculto else ""}><span class="main"><span class="name">{e(f.get("Nome do Evento", ""))}</span>'
            f'<span class="meta">{meta}</span></span><span class="go" aria-hidden="true">→</span></a>')


def conteudo(base, aba, r, registros, tabela_ibge, ctx):
    singular, rotulo_lista, _ = CATEGORIAS[aba]
    nome, cidade, uf = r.get("Nome", ""), r.get("Cidade", ""), uf_de(r)
    endereco = r.get("Endereço", "") if aba in COM_PONTO else ""
    if endereco and r.get("Bairro"):
        endereco += " · " + r["Bairro"]
    bloco_end = f'<p class="ficha-address"><span>Endereço</span>{e(endereco)}</p>' if endereco else ""
    desc = texto_descritivo(aba, r)
    dl = ""
    if aba == "Bares de Escuta":
        dl += info("Classificação", r.get("Tipo", ""))
    elif aba == "Lojas Online" and not desc:
        dl += info("Atendimento", "Online, sem endereço de visita")
    elif aba == "Leiloes" and not desc:
        dl += info("Acesso", "Catálogos, datas e lances no site da plataforma")
    if aba == "Fabricantes":
        dl += info("Tipo de fabricação", r.get("Tipo", ""))
    bloco_info = f'<dl class="ficha-info">{dl}</dl>' if dl else ""
    bloco_desc = f'<p class="ficha-desc">{e(desc)}</p>' if desc else ""

    servicos = []
    pt = coordenadas(aba, r)
    if aba in COM_PONTO and (pt or r.get("Endereço")):
        destino = f"{pt[0]},{pt[1]}" if pt else ", ".join(p for p in (r.get("Endereço"), cidade, uf) if p)
        servicos.append(f'<a class="btn red" href="https://www.google.com/maps/dir/?api=1&amp;destination={quote(destino)}" {EXT}>Como chegar{NA}</a>')
    ig = c.instagram_url(r.get("Instagram"))
    if ig:
        servicos.append(f'<a class="btn" href="{ig}" {EXT} aria-label="Instagram de {e(nome)} (abre em nova aba)">INSTAGRAM</a>')
    site = c.site_url(r.get("Site"))
    if site:
        servicos.append(f'<a class="btn" href="{e(site)}" {EXT}>Site oficial{NA}</a>')
    if aba == "Lojas":
        o = _unico(ctx["orgs"].get(ctx["chave"](r)))
        if o:
            servicos.append(f'<a class="btn ghost" href="{base}{o["_url"]}">Ficha do organizador</a>')
    if aba == "Organizadores":
        l = _unico(ctx["lojas"].get(ctx["chave"](r)))
        if l:
            servicos.append(f'<a class="btn ghost" href="{base}{l["_url"]}">Ficha da loja</a>')
    servicos.append('<button class="btn ghost" type="button" data-compartilhar>Compartilhar</button>')
    servicos.append(f'<a class="btn ghost" href="{c.link_correcao(base, r)}">Corrigir informação</a>')

    mapa_html, nota = mapa_ficha(aba, r, registros, tabela_ibge)

    feiras_sec = ""
    if aba == "Organizadores":
        fs = ctx["feiras_do_org"].get(id(r), [])
        hoje, sit = ctx["hoje"], ctx["situacao"]
        prox = sorted((f for f in fs if sit(f, hoje) in ("proxima", "recorrente")), key=lambda f: f.get("Data") or "9999")
        real = sorted((f for f in fs if sit(f, hoje) == "realizada"), key=lambda f: f.get("Data") or "", reverse=True)
        partes = []
        if prox:
            partes.append('<h3 class="rel-sub">Próximas feiras</h3>'
                          f'<div class="rows">{"".join(linha_feira_simples(base, f, sit, hoje) for f in prox)}</div>')
        if real:
            id_lista = "realizadas-" + r["_id"]
            linhas = "".join(linha_feira_simples(base, f, sit, hoje, oculto=i >= 5) for i, f in enumerate(real))
            botao = (f'<div class="ver-mais-row"><button class="ver-mais" type="button" aria-expanded="false" aria-controls="{id_lista}" '
                     'data-inicial="5" data-passo="5" data-itens=".row" data-menos="nao">Ver mais</button></div>') if len(real) > 5 else ""
            partes.append(f'<h3 class="rel-sub">Feiras realizadas</h3><div class="rows" id="{id_lista}">{linhas}</div>{botao}')
        if partes:
            feiras_sec = ('<section class="related"><div class="subhead"><h2>Feiras relacionadas</h2><span class="scope">agenda e acervo do Explore</span></div>'
                          + "".join(partes) + '</section>')
        elif r.get("Feira principal"):
            feiras_sec = ('<section class="related"><div class="subhead"><h2>Feiras relacionadas</h2><span class="scope">feira organizada</span></div>'
                          f'<div class="rows"><div class="row is-static"><span class="main"><span class="name">{e(r["Feira principal"])}</span></span></div></div></section>')

    vizinhos = [(a, o) for a, o in ctx["por_mun"].get(r.get("_ibge"), []) if o is not r]
    if not vizinhos:
        vizinhos = [(aba, o) for o in registros[aba] if o is not r and uf_de(o) == uf]
    if not vizinhos:
        vizinhos = [(aba, o) for o in registros[aba] if o is not r][:3]
    vizinhos = vizinhos[:4]
    n = len(vizinhos)
    relacionados = (f'<section class="related"><div class="subhead"><h2>Também no Circuito</h2><span class="scope">{n} registro{"s" if n != 1 else ""}</span></div>'
                    f'<div class="rows">{"".join(c.linha_registro(base, a, o) for a, o in vizinhos)}</div></section>') if n else ""

    return f"""<div class="limite pagina-ficha">
<article class="ficha">
<div class="ficha-top"><a class="back-btn" href="{base}{c.ROTA_CATEGORIA[aba]}/">← Voltar à listagem</a></div>
<div class="ficha-grid"><div>
<p class="edition">{e(cidade)}, {e(uf)} · {e(singular)}</p>
<h1>{e(nome)}</h1>{bloco_end}{bloco_info}{bloco_desc}
<div class="service-row">{"".join(servicos)}</div>
</div>
<aside aria-label="Localização"><div class="subhead"><h2>Localização</h2></div>{mapa_html}{nota}</aside>
</div>
{feiras_sec}
{relacionados}
</article></div>"""


def gerar(registros, tabela_ibge, hoje, base, site_url, gravar):
    ctx = preparar(registros, hoje)
    cont = {}
    for aba, (singular, rotulo, _) in CATEGORIAS.items():
        n = {"fichas": 0, "exato": 0, "como_chegar": 0, "texto": 0, "site": 0, "instagram": 0}
        for r in registros.get(aba, []):
            url_ficha = site_url.rstrip("/") + "/" + r["_url"]
            corpo = conteudo(base, aba, r, registros, tabela_ibge, ctx)
            titulo = f"{r.get('Nome', '')} · {singular[0].upper() + singular[1:]} em {r.get('Cidade', '')}, {uf_de(r)} · Circuito do Vinil BR"
            desc = texto_descritivo(aba, r) or f"{singular[0].upper() + singular[1:]} em {r.get('Cidade', '')}, {uf_de(r)}, no mapeamento do Circuito do Vinil BR."
            gravar(r["_url"] + "index.html", corpo, titulo=titulo, descricao=desc[:300],
                   cabeca=jsonld(aba, r, url_ficha) + f'<link rel="canonical" href="{e(url_ficha)}">', ativo="conheca")
            n["fichas"] += 1
            n["exato"] += bool(coordenadas(aba, r))
            n["como_chegar"] += aba in COM_PONTO and bool(coordenadas(aba, r) or r.get("Endereço"))
            n["texto"] += bool(texto_descritivo(aba, r))
            n["site"] += bool(c.site_url(r.get("Site")))
            n["instagram"] += bool(c.instagram_url(r.get("Instagram")))
        cont[aba] = n
    return cont
