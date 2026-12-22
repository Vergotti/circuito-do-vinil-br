"""SEO e metadados (operação 7.4; decisões do editor de 21/12/2026, 15h40 e 16h34).

Roda no fim da geração, depois dos redirecionamentos, sobre o site já gerado:
1. Endereço canônico em cada página pública, sempre no domínio oficial (config.SITE_OFICIAL), sem a consulta.
2. Open Graph e Twitter Card em cada página pública. Páginas sem imagem própria de compartilhamento recebem a imagem
   institucional (estatico/img/og-circuito.jpg, 1.200 × 630 px), com URL absoluta, dimensões e texto alternativo.
   Metadados que a página já tem (as matérias do Leia) são mantidos.
3. sitemap.xml gerado a cada execução, sem manutenção manual, com os endereços canônicos do domínio oficial e só as
   páginas públicas, válidas e indexáveis. Ficam fora: páginas de redirecionamento, pré-visualização do Leia,
   publicações arquivadas, página de componentes (só nos testes), busca e qualquer página marcada como "sempre fora
   do índice". No endereço de testes, todas as páginas levam noindex por causa do ambiente: o sitemap é gerado com a
   mesma regra (o noindex do ambiente não conta), só para conferência; o domínio dos endereços é sempre o oficial.
4. robots.txt por ambiente: na produção libera o site e indica o sitemap; nos testes, bloqueia tudo (sem substituir o
   noindex, que continua em todas as páginas de teste).
"""
import html
import os
import re

import config

e = html.escape
IMAGEM = "estatico/img/og-circuito.jpg"
IMAGEM_ALT = ("Vini, o mascote do Circuito do Vinil BR, sorridente, com fones de ouvido e um disco de vinil nas mãos, "
              "sobre o nome Circuito do Vinil BR repetido ao fundo.")
SEMPRE_FORA = 'data-fora-do-indice'          # marca posta por modelo.pagina quando noindex="sempre"
FORA_DO_SITEMAP = ("busca/", "componentes/", "leia/previa/")


def _meta(h, prop):
    return re.search(r'<meta (?:property|name)="' + re.escape(prop) + r'" content="([^"]*)"', h)


def paginas(saida):
    for raiz, _, nomes in os.walk(saida):
        for n in nomes:
            if n == "index.html":
                caminho = os.path.join(raiz, n)
                rel = os.path.relpath(raiz, saida).replace(os.sep, "/")
                yield caminho, ("" if rel == "." else rel + "/")


def cabecalho(h, url, imagem_padrao):
    """Etiquetas que faltam no <head>: canônico, Open Graph e Twitter Card."""
    novo = []
    if 'rel="canonical"' not in h:
        novo.append(f'<link rel="canonical" href="{e(url)}">')
    titulo = re.search(r"<title>(.*?)</title>", h, re.S)
    titulo = html.unescape(titulo.group(1)) if titulo else "Circuito do Vinil BR"
    desc = _meta(h, "description")
    desc = html.unescape(desc.group(1)) if desc else ""
    if not _meta(h, "og:type"):
        og = [("og:type", "website"), ("og:site_name", "Circuito do Vinil BR"), ("og:locale", "pt_BR"),
              ("og:title", titulo), ("og:url", url)] + ([("og:description", desc)] if desc else [])
        novo += [f'<meta property="{p}" content="{e(v)}">' for p, v in og]
    if not _meta(h, "og:image"):
        novo += [f'<meta property="{p}" content="{e(v)}">' for p, v in
                 [("og:image", imagem_padrao), ("og:image:type", "image/jpeg"), ("og:image:width", "1200"),
                  ("og:image:height", "630"), ("og:image:alt", IMAGEM_ALT)]]
        h = re.sub(r'<meta name="twitter:card" content="summary">\n?', "", h)  # sem imagem própria: cartão grande
    if not _meta(h, "twitter:card"):
        novo.append('<meta name="twitter:card" content="summary_large_image">')
    if not _meta(h, "twitter:image"):
        img = _meta(h, "og:image")
        alt = _meta(h, "og:image:alt")
        novo.append(f'<meta name="twitter:image" content="{e(html.unescape(img.group(1)) if img else imagem_padrao)}">')
        # texto alternativo só quando ele descreve a imagem usada (página com imagem própria sem texto: nenhum)
        if alt or not img or html.unescape(img.group(1)) == imagem_padrao:
            novo.append(f'<meta name="twitter:image:alt" content="{e(html.unescape(alt.group(1)) if alt else IMAGEM_ALT)}">')
    if not novo:
        return h
    return h.replace("</title>\n", "</title>\n" + "\n".join(novo) + "\n", 1)


def gerar(saida, teste, fora, log):
    """fora: endereços relativos que não entram no sitemap (páginas de redirecionamento)."""
    site = config.SITE_OFICIAL
    imagem_padrao = site + IMAGEM
    if not os.path.exists(os.path.join(saida, IMAGEM)):
        raise SystemExit("SEO: falta a imagem institucional de compartilhamento")
    no_sitemap, metadados, ambiente = [], 0, '<meta name="robots" content="noindex, nofollow">'
    fora = {f.rstrip("/") + "/" for f in fora}
    for caminho, rel in sorted(paginas(saida), key=lambda x: x[1]):
        with open(caminho, encoding="utf-8") as f:
            h = f.read()
        if rel in fora or "</title>\n" not in h:
            continue
        sempre_fora = SEMPRE_FORA in h or 'http-equiv="refresh"' in h
        if not sempre_fora:
            novo = cabecalho(h, site + rel, imagem_padrao)
            if novo != h:
                metadados += 1
                with open(caminho, "w", encoding="utf-8", newline="") as f:
                    f.write(novo)
        indexavel = not sempre_fora and not rel.startswith(FORA_DO_SITEMAP) and (teste or ambiente not in h)
        if indexavel:
            no_sitemap.append(site + rel)
    with open(os.path.join(saida, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"  <url><loc>{e(u)}</loc></url>\n" for u in no_sitemap) + "</urlset>\n")
    with open(os.path.join(saida, "robots.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("User-agent: *\nDisallow: /\n" if teste else f"User-agent: *\nAllow: /\n\nSitemap: {site}sitemap.xml\n")
    log(f"   SEO: canônico e metadados de compartilhamento em {metadados} páginas · sitemap com {len(no_sitemap)} endereços "
        f"do domínio oficial · robots.txt {'de testes (bloqueio total; noindex mantido nas páginas)' if teste else 'de produção, com o sitemap'}")
    return {"sitemap": no_sitemap, "metadados": metadados}
