"""Página individual da matéria do Leia em /leia/slug/ (operação 5.2).

O MUSE diagrama a matéria; este módulo aplica a moldura do Circuito: trilha, seção, autoria, datas, compartilhamento,
relacionadas e metadados.

Garantias:
- cada matéria é conferida e montada em separado, na memória; erro em uma não impede as outras nem o restante do site;
- matéria já publicada que apresenta erro mantém a última versão válida, recuperada do próprio site publicado;
- só matéria com status Publicado é baixada; rascunho aparece nos registros apenas como quantidade;
- nenhum título, slug ou texto do cadastro vai para os registros.
"""
import hashlib
import html
import json
import os
import re

import leia_fontes as lf
import leia_materia as lm

e = html.escape
ROTAS = {"Lado B": "lado-b", "Na Agulha": "na-agulha", "Guias": "guias"}
AUTOR_PADRAO = "Marco Vergotti"
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
PUBLICOS = ["Título", "Linha fina", "Seção", "Data de publicação", "Última atualização", "Autor", "Tema", "Palavras-chave", "Texto alternativo"]
FORMATO = 1
# Códigos do cadastro que são só aviso; os demais retêm a matéria.
SO_AVISO = {"L12": "A09"}
# Aceitos como aviso apenas na prova de conceito, no endereço de testes (LEIA_PROVA).
NA_PROVA = {("L10", "Slug"): "A05", ("L01", "Data de publicação"): "A06"}

# Política de conteúdo da página: o navegador só carrega e só conecta ao próprio site. Operação 7.2: só no modo de
# medição "ativo" (produção), os endereços do Google Analytics entram, para a tag carregada depois do aceite.
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; "
       "connect-src 'self'; media-src 'self'; object-src 'none'; frame-src 'none'; worker-src 'none'; form-action 'self'; base-uri 'none'")

GA_SCRIPT = "https://www.googletagmanager.com"
GA_CONEXAO = "https://*.google-analytics.com https://*.analytics.google.com https://www.googletagmanager.com"


def csp():
    import modelo
    if modelo.MEDICAO != "ativo":
        return CSP
    return (CSP.replace("script-src 'self'", f"script-src 'self' {GA_SCRIPT}")
               .replace("img-src 'self' data:", f"img-src 'self' data: {GA_CONEXAO}")
               .replace("connect-src 'self'", f"connect-src 'self' {GA_CONEXAO}"))


def data_extenso(valor):
    d = lf.data_iso(valor)
    return f"{d.day}{'º' if d.day == 1 else ''} de {MESES[d.month - 1]} de {d.year}" if d else ""


def _h(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()[:10]


def ids_da_moldura(base):
    from modelo import pagina
    return set(re.findall(r'\bid="([^"]+)"', pagina(base, "", ""))) | {"lm-nova-aba", "lm-relacionadas"}


def relacionadas(atual, todas):
    """Até três: tema igual pesa 3; cada palavra-chave em comum, 2; mesma seção, 1. No empate, a mais recente."""
    chaves = lambda m: {p.strip().lower() for p in m["reg"].get("Palavras-chave", "").split(",") if p.strip()}

    def pontos(m):
        a, b = atual["reg"], m["reg"]
        tema = bool(a.get("Tema")) and a["Tema"].lower() == (b.get("Tema") or "").lower()
        return 3 * tema + 2 * len(chaves(atual) & chaves(m)) + (a["Seção"] == b["Seção"])

    outras = [m for m in todas if m["slug"] != atual["slug"] and not m.get("orfa")]
    return sorted(outras, key=lambda m: (pontos(m), str(lf.data_iso(m["reg"].get("Data de publicação")) or ""), m["slug"]), reverse=True)[:3]


def jsonld(reg, url, imagem):
    d = {"@context": "https://schema.org", "@type": "Article", "headline": reg["Título"], "description": reg["Linha fina"],
         "inLanguage": "pt-BR", "articleSection": reg["Seção"], "mainEntityOfPage": url,
         "author": {"@type": "Person", "name": reg["Autor"] or AUTOR_PADRAO},
         "publisher": {"@type": "Organization", "name": "Circuito do Vinil BR"}}
    for campo, nome in (("Data de publicação", "datePublished"), ("Última atualização", "dateModified")):
        if lf.data_iso(reg.get(campo)):
            d[nome] = lf.data_iso(reg[campo]).isoformat()
    if imagem:
        d["image"] = imagem
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def cabeca(m, base, site):
    reg, url = m["reg"], f"{site}leia/{m['slug']}/"
    imagem = url + "compartilhar.jpg" if "compartilhar.jpg" in m["arquivos"] else ""
    og = [("og:type", "article"), ("og:site_name", "Circuito do Vinil BR"), ("og:locale", "pt_BR"), ("og:title", reg["Título"]),
          ("og:description", reg["Linha fina"]), ("og:url", url)]
    if imagem:
        og += [("og:image", imagem), ("og:image:width", "1200"), ("og:image:height", "630"), ("og:image:alt", reg["Texto alternativo"] or reg["Título"])]
    raiz = f"{base}leia/{m['slug']}/"
    return (f'<meta http-equiv="Content-Security-Policy" content="{csp()}">\n<link rel="canonical" href="{e(url)}">\n'
            + "".join(f'<meta property="{p}" content="{e(v)}">\n' for p, v in og)
            + f'<meta name="twitter:card" content="{"summary_large_image" if imagem else "summary"}">\n' + jsonld(reg, url, imagem)
            + f'\n<link rel="stylesheet" href="{raiz}materia.css?v={_h(m["css"])}">'
            + (f'\n<script src="{raiz}materia.js?v={_h(m["js"])}" defer></script>' if m["js"] else ""))


# Largura das imagens de "Leia também", conforme o número de relacionadas (1, 2 ou 3). Orienta o navegador na escolha do arquivo
# e não muda o desenho: com uma ou duas, a imagem chega a 663 px; com três, a 431 px. A folga de 680 px atende telas de alta densidade.
TAMANHOS_RELACIONADAS = {1: "(max-width:760px) 100vw, 680px", 2: "(max-width:760px) 100vw, (max-width:1200px) 50vw, 680px",
                         3: "(max-width:760px) 100vw, 440px"}


def cartao(base, m, quantas):
    reg, raiz = m["reg"], f"{base}leia/{m['slug']}/"
    img = ""
    if "capa-480.webp" in m["arquivos"]:
        img = (f'<img src="{raiz}capa-960.webp" srcset="{raiz}capa-480.webp 480w, {raiz}capa-960.webp 960w, {raiz}capa-1920.webp 1920w" '
               f'sizes="{TAMANHOS_RELACIONADAS[quantas]}" width="960" height="540" alt="" loading="lazy" decoding="async">')
    return (f'<a class="lm-cartao" href="{raiz}">{img}<span class="lm-secao">{e(reg["Seção"])}</span>'
            f'<b>{e(reg["Título"])}</b><span class="lm-fina">{e(reg["Linha fina"])}</span></a>')


def corpo(m, base, todas):
    import componentes as c
    reg = m["reg"]
    # A página da seção só existe com publicação em dia; matéria sem linha na planilha, sozinha na seção, aponta para a capa.
    tem_secao = not m.get("orfa") or any(x["reg"]["Seção"] == reg["Seção"] and not x.get("orfa") for x in todas)
    rota = f'leia/{ROTAS[reg["Seção"]]}/' if tem_secao else "leia/"
    datas = [f"<span>Por <b>{e(reg['Autor'] or AUTOR_PADRAO)}</b></span>"]
    for campo, rotulo in (("Data de publicação", "Publicado em"), ("Última atualização", "Atualizado em")):
        d = lf.data_iso(reg.get(campo))
        if d:
            datas.append(f'<span>{rotulo} <time datetime="{d.isoformat()}">{data_extenso(reg[campo])}</time></span>')
    rel = relacionadas(m, todas)
    bloco = ""
    if rel:
        bloco = ('<section class="lm-rel" aria-labelledby="lm-relacionadas"><h2 id="lm-relacionadas">Leia também</h2>'
                 f'<div class="lm-grade n{len(rel)}">{"".join(cartao(base, r, len(rel)) for r in rel)}</div></section>')
    return (f'<div class="lm lm-topo">{c.trilha(base, [("Início", ""), ("Leia", "leia/"), (reg["Seção"], rota), (reg["Título"], None)])}'
            f'<div class="lm-dados"><a class="lm-secao" href="{base}{rota}">{e(reg["Seção"])}</a>{"".join(datas)}</div></div>\n'
            f'{m["conteudo"]}\n<p id="lm-nova-aba" hidden>Abre em nova aba</p>\n'
            f'<div class="lm lm-fim"><div class="lm-acoes"><button class="btn ghost" type="button" data-compartilhar>Compartilhar</button>'
            f'<a class="btn ghost" href="{base}leia/">← Voltar para o Leia</a></div>{bloco}</div>')


def pagina_materia(m, base, site, todas, versao_site, noindex, cab=None):
    from modelo import pagina
    p = pagina(base, f"{m['reg']['Título']} · Leia · Circuito do Vinil BR", corpo(m, base, todas), ativo="leia",
               descricao=m["reg"]["Linha fina"], noindex=noindex, cabeca=cabeca(m, base, site) if cab is None else cab)
    # A página da matéria usa a cópia da folha de estilos que não entra na área da matéria.
    p, n = re.subn(r'(<link rel="stylesheet" href="[^"]*estatico/css/)circuito\.css\?v=[^"]*"', rf'\1circuito-materia.css?v={versao_site}"', p)
    if n != 1:
        raise RuntimeError("folha de estilos da moldura não encontrada")
    return p


def estilos_da_moldura(raiz, saida):
    """Grava a cópia da folha de estilos que não entra na área da matéria e devolve a versão dela."""
    with open(os.path.join(raiz, "estatico", "css", "circuito.css"), encoding="utf-8") as f:
        css_site = lm.isolar_site(f.read())
    with open(os.path.join(saida, "estatico", "css", "circuito-materia.css"), "w", encoding="utf-8") as f:
        f.write(css_site)
    return _h(css_site)


def pagina_arquivada(base):
    from modelo import pagina
    import componentes as c
    texto = (f'<div class="lm lm-topo">{c.trilha(base, [("Início", ""), ("Leia", "leia/"), ("Publicação arquivada", None)])}'
             '<div class="lm-aviso"><h1>Publicação arquivada</h1><p>Esta matéria não está mais disponível no Circuito.</p>'
             f'<a class="btn" href="{base}leia/acervo/">Ver o Acervo</a></div></div>')
    return pagina(base, "Publicação arquivada · Leia · Circuito do Vinil BR", texto, ativo="leia", noindex="sempre")


# ---------- última versão válida ----------
def pacote(m):
    """Dados públicos da matéria, gravados com ela para permitir a recuperação da última versão válida."""
    return json.dumps({"formato": FORMATO, "base": m["base"], "reg": {k: m["reg"].get(k, "") for k in PUBLICOS}, "conteudo": m["conteudo"], "css": m["css"],
                       "js": m["js"], "arquivos": {n: hashlib.sha256(b).hexdigest() for n, b in m["arquivos"].items()}}, ensure_ascii=False)


def recuperar(slug, base, site, baixar):
    """Última versão publicada, com cada arquivo conferido. Devolve None se não puder ser recuperada por inteiro."""
    try:
        raiz = f"{site}leia/{slug}/"
        d = json.loads(baixar(raiz + "materia.json"))
        if d["formato"] != FORMATO or d["base"] != base or d["reg"]["Seção"] not in ROTAS:
            return None
        arquivos = {}
        for nome, h in d["arquivos"].items():
            if not re.fullmatch(r"(?:img/)?[a-z0-9-]+\.[a-z0-9]+", nome):
                return None
            b = baixar(raiz + nome)
            if hashlib.sha256(b).hexdigest() != h:
                return None
            arquivos[nome] = b
        return {"slug": slug, "base": base, "reg": d["reg"], "conteudo": d["conteudo"], "css": d["css"], "js": d["js"], "arquivos": arquivos}
    except Exception:
        return None


def _baixador():
    import requests
    s = requests.Session()

    def baixar(url):
        r = s.get(url, timeout=60, headers={"Cache-Control": "no-cache"})
        r.raise_for_status()
        return r.content
    return baixar


# ---------- geração ----------
def montar(fonte, reg, base, ids_site, proibidos, prova, achados):
    """Monta uma matéria na memória. Devolve (matéria ou None, códigos de erro, códigos de aviso)."""
    erros, avisos = [], []
    for cod, n, campo, _ in achados:
        if n != reg["_linha"]:
            continue
        if cod in SO_AVISO:
            avisos.append((SO_AVISO[cod], campo))
        elif prova and (cod, campo) in NA_PROVA:
            avisos.append((NA_PROVA[(cod, campo)], campo))
        else:
            erros.append((cod, campo))
    if erros:
        return None, erros, avisos
    slug = reg["Slug"]
    arquivos = {a["name"].lower(): a for a in fonte.materias[slug]}
    r = lm.preparar(fonte.conteudo(arquivos[lf.ARQUIVO_MATERIA]), base, f"{base}leia/{slug}/", ids_site, fonte.imagens(slug), proibidos)
    erros += [(c, "materia.html") for c in sorted(r["erros"])]
    avisos += [(c, "materia.html") for c in sorted(r["avisos"])]
    capas = [a for n, a in arquivos.items() if n in lf.ARQUIVOS_CAPA]
    if len(capas) == 1:
        try:
            novos, aviso = lm.preparar_capa(fonte.conteudo(capas[0]))
            r["arquivos"].update(novos)
            if aviso:
                avisos.append((aviso, "capinha"))
        except ValueError as ex:
            erros.append((str(ex), "capinha"))
    if erros:
        return None, erros, avisos
    return {"slug": slug, "base": base, "reg": {k: reg.get(k, "") for k in PUBLICOS}, "linha": reg["_linha"],
            **{k: r[k] for k in ("conteudo", "css", "js", "arquivos")}}, erros, avisos


def rascunhos_privados(linhas, publicos, textos_planilha):
    """Textos de rascunho que não podem aparecer em nenhum arquivo. Ficam fora os que já são públicos na planilha-mãe."""
    v = set()
    for r in linhas:
        if r["Status"] == "Publicado":
            continue
        if len(r["Linha fina"]) >= 40:
            v.add(r["Linha fina"].rstrip("."))
        if len(r["Título"]) >= 20:
            v.add(r["Título"])
        if len(r["Slug"]) >= 6 and r["Slug"] not in publicos:
            v.add(f"leia/{r['Slug']}/")
    return {x for x in v if not any(x in t for t in textos_planilha)}


def gerar(base, saida, site, anterior, raiz, log, local=None, proibidos=(), textos_planilha=(), prova=False, baixar=None, fonte=None, liberada=False):
    """Gera as páginas do Leia. Devolve {"enderecos", "retidas", "privados", "resumo_md"}.
    Nunca interrompe a geração do site: qualquer falha vira pendência do Leia."""
    publicadas_antes = dict(((anterior or {}).get("leia") or {}).get("enderecos") or {})
    baixar = baixar or _baixador()
    teste = base != "/"
    prova = prova and teste
    res = {"enderecos": {}, "retidas": 0, "privados": set(), "resumo_md": "", "materias": [], "lida": False,
           "destaques": {s: n for n, s in enumerate(((anterior or {}).get("leia") or {}).get("capa") or [], start=1)},
           "destaques_secao": set((((anterior or {}).get("leia") or {}).get("secoes") or {}).values())}
    linhas_rel, materias, retidas = [], [], 0

    def recuperar_ou_avisar(slug, onde):
        m = recuperar(slug, base, site, baixar) if publicadas_antes.get(slug) == "publicada" else None
        if m:
            materias.append(m)
            linhas_rel.append(f"{onde}: mantida a última versão publicada")
        return m

    falha = ""
    if fonte is None:
        try:
            fonte = lf.abrir_fonte(local)
        except lf.ErroFonte as ex:
            falha = str(ex)
        except Exception as ex:
            falha = f"falha inesperada ao ler as fontes ({type(ex).__name__})"
    if fonte is None and not falha and publicadas_antes:
        falha = "Secrets do Leia ausentes (EDITORIAL_SHEET_ID e LEIA_FOLDER_ID)"
    if fonte is None and not falha:
        log("   Leia: fontes não configuradas; nenhuma página gerada")
        return res

    if falha:
        retidas += 1
        linhas_rel.append(f"fontes do Leia: {falha}")
        for slug, estado in sorted(publicadas_antes.items()):
            if estado == "arquivada":
                res["enderecos"][slug] = "arquivada"
            else:
                recuperar_ou_avisar(slug, "matéria já publicada")
        contagem = None
    else:
        res["lida"] = True
        # Posições 1 a 3 da planilha. Com a planilha fora do ar, valem as da última capa publicada.
        res["destaques"] = {r["Slug"]: int(r["Destaque LEIA"]) for r in reversed(fonte.linhas)
                            if r["Status"] == "Publicado" and r["Destaque LEIA"] in ("1", "2", "3")}
        res["destaques_secao"] = {r["Slug"] for r in fonte.linhas if r["Status"] == "Publicado" and r["Destaque seção"].strip().lower() == "sim"}
        linhas_rel += [f"linha {r['_linha']} · aviso A11 · Destaque LEIA · {lm.AVISOS['A11']}" for r in fonte.linhas
                       if r["Destaque LEIA"] and r["Status"] in ("Rascunho", "Arquivado")]
        achados = lf.conferir(fonte.linhas, fonte.materias, fonte.repetidas)
        contagem = {s: sum(r["Status"] == s for r in fonte.linhas) for s in lf.STATUS}
        ids_site = ids_da_moldura(base)
        from seguranca import PADROES, _fragmentos
        frag = _fragmentos(proibidos)
        vistos = set()
        # Trava de queda do cadastro editorial, com o mesmo critério das demais categorias: com 10 ou mais matérias no ar,
        # a saída de mais de 10% numa só execução fica suspensa e as matérias continuam publicadas.
        no_ar = {s for s, v in publicadas_antes.items() if v == "publicada"}
        # Conta como saída a mudança de status e também a linha apagada.
        saem = no_ar - {r["Slug"] for r in fonte.linhas if r["Status"] == "Publicado"}
        suspensas = saem if len(no_ar) >= 10 and len(saem) > len(no_ar) * 0.10 and not liberada else set()
        if suspensas:
            retidas += 1
            linhas_rel.append(f"saída de {len(suspensas)} de {len(no_ar)} matérias suspensa pela trava de queda; se for intencional, rode de novo com a opção de liberação")
        for reg in fonte.linhas:
            slug, n = reg["Slug"], reg["_linha"]
            if reg["Status"] != "Publicado":
                # Volta a rascunho ou arquivamento de algo que já foi público: o endereço passa a mostrar o aviso.
                if slug in suspensas and slug not in vistos and recuperar_ou_avisar(slug, f"linha {n}"):
                    vistos.add(slug)
                elif slug in publicadas_antes and reg["Status"] in ("Arquivado", "Rascunho") and slug not in vistos:
                    res["enderecos"][slug] = "arquivada"
                    vistos.add(slug)
                continue
            try:
                m, erros, avisos = montar(fonte, reg, base, ids_site, frag, prova, achados)
                if m and any(p.search(m["conteudo"] + m["css"] + m["js"]) for k, p in PADROES.items()):
                    m, erros = None, [("M12", "materia.html")]
            except lf.ErroFonte as ex:
                m, erros, avisos = None, [(str(ex), "")], []
            except Exception as ex:
                m, erros, avisos = None, [(f"falha inesperada ({type(ex).__name__})", "")], []
            for cod, campo in avisos:
                linhas_rel.append(f"linha {n} · aviso {cod} · {campo} · {lm.AVISOS.get(cod, '')}")
            for cod, campo in erros:
                motivo = lf.MOTIVOS.get(cod) or lm.ERROS.get(cod) or ""
                linhas_rel.append(f"linha {n} · RETIDA {cod}" + (f" · {campo} · {motivo}" if campo else ""))
            if m:
                materias.append(m)
                vistos.add(slug)
            else:
                retidas += 1
                if slug and slug not in vistos and recuperar_ou_avisar(slug, f"linha {n}"):
                    vistos.add(slug)
        # Matéria publicada cuja linha sumiu ou mudou de slug: o endereço continua no ar, com aviso.
        for slug, estado in sorted(publicadas_antes.items()):
            if slug in vistos or slug in res["enderecos"]:
                continue
            if estado == "arquivada":
                res["enderecos"][slug] = "arquivada"
            else:
                retidas += 1
                linhas_rel.append("matéria publicada sem linha na planilha (para retirar do ar, use o status Arquivado)")
                m = recuperar_ou_avisar(slug, "matéria sem linha")
                if m and slug not in suspensas:
                    m["orfa"] = True

    # Gravação, só do que está completo
    unicas = {}
    for m in materias:
        unicas.setdefault(m["slug"], m)
    materias = res["materias"] = list(unicas.values())
    if materias:
        versao = estilos_da_moldura(raiz, saida)
        for m in materias:
            destino = os.path.join(saida, "leia", m["slug"])
            textos = {"index.html": pagina_materia(m, base, site, materias, versao, teste), "materia.css": m["css"], "materia.json": pacote(m)}
            if m["js"]:
                textos["materia.js"] = m["js"]
            for nome, b in [(k, v.encode("utf-8")) for k, v in textos.items()] + list(m["arquivos"].items()):
                cam = os.path.join(destino, *nome.split("/"))
                os.makedirs(os.path.dirname(cam), exist_ok=True)
                with open(cam, "wb") as f:
                    f.write(b)
            res["enderecos"][m["slug"]] = "publicada"
    for slug, estado in res["enderecos"].items():
        if estado == "arquivada":
            destino = os.path.join(saida, "leia", slug)
            os.makedirs(destino, exist_ok=True)
            with open(os.path.join(destino, "index.html"), "w", encoding="utf-8") as f:
                f.write(pagina_arquivada(base))
    if not falha:
        res["privados"] = rascunhos_privados([r for r in fonte.linhas if res["enderecos"].get(r["Slug"]) != "publicada"], set(res["enderecos"]), textos_planilha)

    n_pub = sum(v == "publicada" for v in res["enderecos"].values())
    n_arq = len(res["enderecos"]) - n_pub
    peso = sum(len(b) for m in materias for b in m["arquivos"].values()) / 1e6
    log(f"   Leia: {n_pub} matéria(s) no ar · {n_arq} arquivada(s) · {retidas} pendência(s) que retém publicação · imagens: {peso:.1f} MB"
        + (f" · planilha: {contagem['Publicado']} publicado(s), {contagem['Rascunho']} rascunho(s), {contagem['Arquivado']} arquivado(s)" if contagem else ""))
    for l in linhas_rel:
        log(f"   - Leia · {l}")
    res["retidas"] = retidas
    res["resumo_md"] = (f"## Leia\n\n{n_pub} matéria(s) no ar, {n_arq} arquivada(s), {retidas} pendência(s).\n\n"
                        + "".join(f"- [{site}leia/{m['slug']}/]({site}leia/{m['slug']}/)\n" for m in materias) + "\n"
                        + "".join(f"- {l}\n" for l in linhas_rel) + "\n")
    return res


def procurar_rascunhos(pastas_e_arquivos, privados):
    """Arquivos que contêm texto de rascunho. Devolve só os nomes dos arquivos."""
    from seguranca import EXTENSOES_BINARIAS, _arquivos
    achados = []
    if privados:
        formas = privados | {e(v) for v in privados} | {json.dumps(v)[1:-1] for v in privados}
        for cam in _arquivos(pastas_e_arquivos):
            if os.path.splitext(cam)[1].lower() in EXTENSOES_BINARIAS:
                continue
            with open(cam, encoding="utf-8", errors="replace") as f:
                t = f.read()
            if any(v in t for v in formas):
                achados.append(os.path.basename(cam))
    return achados
