"""Conferência e preparo de uma matéria do Leia (operação 5.2).

Entrada: o HTML único produzido no MUSE e a capinha. Saída: conteúdo, estilos, código e imagens prontos para a moldura.
- só o que está dentro de <article class="materia"> é aproveitado;
- estilos passam a valer só dentro da matéria (isolar_materia), e os do site, só fora dela (isolar_site);
- o código vai para um arquivo próprio, em bloco fechado;
- imagens embutidas são separadas, reduzidas e convertidas para WebP, sem metadados.

Isolamento de estilo não é segurança de código. A segurança do JavaScript tem duas barreiras próprias: a conferência
abaixo, que recusa recursos de conexão, e a política de conteúdo da página (leia_paginas.CSP), aplicada pelo navegador.
"""
import base64
import hashlib
import io
import re
from urllib.parse import unquote_to_bytes, urlparse

LARGURAS_IMAGEM = (800, 1200, 2000)
LARGURAS_CAPA = (480, 960, 1920)
QUALIDADE = 82
PESO_MAXIMO = 25 * 1024 * 1024
DOMINIOS_PROPRIOS = {"circuitodovinil.com.br", "www.circuitodovinil.com.br"}

ERROS = {
    "M01": "é preciso um único <article class=\"materia\">",
    "M02": "a matéria precisa de um único título principal (h1)",
    "M03": "imagem, fonte ou estilo com endereço externo",
    "M04": "elemento não aceito (iframe, formulário, vídeo externo, objeto ou redirecionamento)",
    "M05": "código com recurso de conexão, armazenamento ou execução não permitido",
    "M06": "código escrito dentro de um elemento (use addEventListener)",
    "M07": "endereço de e-mail na matéria (use o link do Participe)",
    "M08": "identificador (id) repetido ou reservado pelo site",
    "M09": "imagem que não pode ser lida",
    "M10": "imagem citada e não encontrada na pasta imagens",
    "M11": "link com endereço não permitido",
    "M12": "texto igual a um dado interno da planilha-mãe",
    "M13": "arquivo acima de 25 MB",
    "M14": "capinha ilegível ou com menos de 1.200 px de largura",
}
AVISOS = {
    "A01": "conteúdo fora da matéria, descartado",
    "A02": "imagem sem texto alternativo",
    "A03": "fonte declarada na matéria, descartada (o site já tem as três fontes)",
    "A04": "capinha fora de 16:9, recortada ao centro",
    "A05": "sem capinha (aceito só no endereço de testes)",
    "A06": "sem data de publicação (aceito só no endereço de testes)",
    "A07": "parte do conteúdo é montada por código; textos e listas devem estar no HTML",
    "A08": "link para um infográfico antigo, que não existe no site novo",
    "A09": "posição de destaque repetida",
    "A10": "título ou linha fina sem margem lateral, encosta na borda da tela (usar ed-ampla, ed-intermediaria ou ed-leitura)",
    "A11": "destaque marcado em linha que não está Publicada, ignorado",
}

PROIBIDOS = ["iframe", "frame", "object", "embed", "form", "base", "applet", "portal", "template"]
# Recursos de conexão, armazenamento, navegação por código e execução dinâmica.
CODIGO_PROIBIDO = re.compile(
    r"\bfetch\b|XMLHttpRequest|\bWebSocket\b|WebTransport|EventSource|sendBeacon|RTCPeerConnection|RTCDataChannel|importScripts|\bimport\b|"
    r"\beval\b|\bFunction\s*\(|\.constructor\b|\bWorker\b|SharedWorker|serviceWorker|postMessage|BroadcastChannel|"
    r"localStorage|sessionStorage|indexedDB|\bcaches\b|document\s*\.\s*(?:cookie|write|domain)|"
    r"window\s*\.\s*open|\blocation\b|\bnavigator\b|\bhistory\b|\batob\b|\bsrcdoc\b|createElement\(\s*['\"](?:script|iframe|form|link|object|embed)")
MONTA_POR_CODIGO = re.compile(r"innerHTML|insertAdjacentHTML|outerHTML")
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
URL_CSS = re.compile(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)\"'\s]*))\s*\)", re.I)

BASE_MATERIA = """.materia{display:block;font-family:"DM Sans",system-ui,sans-serif;font-size:16px;font-weight:400;line-height:normal;letter-spacing:normal;text-align:start;text-transform:none;color:#1A1A1A;background:#FFFFFF;overflow-x:clip}
:where(.materia img){height:auto}
:where(.materia) :focus-visible{outline:3px solid #C83E3E;outline-offset:2px}
"""

# Sistema editorial do Leia: regras permanentes de alinhamento, iguais em toda matéria. As medidas são do conteúdo, já
# sem as margens, e a margem é a mesma do site. São classes opcionais: matéria com composição própria não muda. Valem
# sobre o estilo da matéria (por isso .materia repetido), para que uma regra genérica dela não anule a margem.
#   ed-leitura 700 px (texto corrido) | ed-intermediaria 960 px (gráficos médios) | ed-ampla 1360 px (título, linha fina,
#   infográficos, legendas) | ed-tela-cheia (fotografia panorâmica e fundo colorido; o texto dentro usa uma das outras três)
SISTEMA_EDITORIAL = """.materia{--ed-margem:40px;--ed-leitura:700px;--ed-intermediaria:960px;--ed-ampla:1360px}
@media (max-width:680px){.materia{--ed-margem:18px}}
.materia.materia .ed-leitura,.materia.materia .ed-intermediaria,.materia.materia .ed-ampla{box-sizing:border-box;max-width:none;margin-left:auto;margin-right:auto}
.materia.materia .ed-leitura{width:min(var(--ed-leitura),calc(100% - 2*var(--ed-margem)))}
.materia.materia .ed-intermediaria{width:min(var(--ed-intermediaria),calc(100% - 2*var(--ed-margem)))}
.materia.materia .ed-ampla{width:min(var(--ed-ampla),calc(100% - 2*var(--ed-margem)))}
.materia.materia .ed-tela-cheia{box-sizing:border-box;width:100%;max-width:none;margin-left:0;margin-right:0;padding-left:0;padding-right:0}
.materia.materia img.ed-tela-cheia,.materia.materia .ed-tela-cheia>img{display:block;width:100%;max-width:none}
"""
MARGEM_MINIMA = 12  # px, abaixo disso o título conta como encostado na borda
LIMITE_IMEDIATAS = 12  # imagens pedidas junto com a página; só o que passa disso espera a rolagem


# ---------- estilos ----------
def _separar(seletores):
    partes, nivel, atual = [], 0, ""
    for ch in seletores:
        nivel += (ch in "([") - (ch in ")]")
        if ch == "," and nivel == 0:
            partes.append(atual)
            atual = ""
        else:
            atual += ch
    return [p.strip() for p in partes + [atual] if p.strip()]


def _reescrever(css, seletor, fontes=True):
    """Aplica a função seletor a cada regra, inclusive dentro de @media, @supports, @container e @layer."""
    import tinycss2
    saida = []
    for regra in tinycss2.parse_stylesheet(css, skip_comments=True, skip_whitespace=True):
        if regra.type == "qualified-rule":
            novos = [n for s in _separar(tinycss2.serialize(regra.prelude)) for n in seletor(s)]
            if novos:
                saida.append(",".join(novos) + "{" + tinycss2.serialize(regra.content).strip() + "}")
        elif regra.type == "at-rule":
            nome = regra.lower_at_keyword
            if nome in ("media", "supports", "container", "layer") and regra.content is not None:
                saida.append(f"@{nome}{tinycss2.serialize(regra.prelude)}{{" + _reescrever(tinycss2.serialize(regra.content), seletor, fontes) + "}")
            elif nome == "font-face" and not fontes:
                continue
            elif nome in ("charset", "import", "namespace"):
                continue
            else:
                saida.append(regra.serialize())
    return "\n".join(saida)


def _na_materia(s):
    if re.match(r"(?:article)?\.materia(?![\w-])", s):
        return [re.sub(r"^article", "", s)]
    if s == "*":
        return [".materia", ".materia *"]
    resto, raiz = s, False
    while True:
        m = re.match(r"(?::root|html|body)(?![\w-])", resto.lstrip() if raiz else resto)
        if not m:
            break
        resto = (resto.lstrip() if raiz else resto)[m.end():]
        raiz = True
    return [".materia" + resto] if raiz else [".materia " + s]


def isolar_materia(css):
    return BASE_MATERIA + SISTEMA_EDITORIAL + _reescrever(css, _na_materia, fontes=False)


# ---------- conferência da margem do título ----------
def _regras_na_largura(css, largura):
    """Regras que valem numa largura de tela, na ordem do arquivo: [(seletor, peso, {propriedade: valor})]."""
    import tinycss2
    saida = []

    def ler(regras):
        for regra in regras:
            if regra.type == "at-rule" and regra.lower_at_keyword == "media" and regra.content is not None:
                cond = tinycss2.serialize(regra.prelude).lower()
                limites = re.findall(r"\(\s*(min|max)-width\s*:\s*([\d.]+)px\s*\)", cond)
                if limites and "print" not in cond and all(largura >= float(v) if t == "min" else largura <= float(v) for t, v in limites):
                    ler(tinycss2.parse_rule_list(regra.content, skip_comments=True, skip_whitespace=True))
            elif regra.type == "qualified-rule":
                decl = {}
                for d in tinycss2.parse_declaration_list(regra.content, skip_comments=True, skip_whitespace=True):
                    if d.type == "declaration":
                        v = tinycss2.serialize(d.value).strip()
                        lados = re.findall(r"(?:[^\s()]|\([^()]*(?:\([^()]*\)[^()]*)*\))+", v)
                        nome = d.name if d.name.startswith("--") else d.lower_name
                        if nome in ("padding", "margin") and lados:
                            nome, v = nome + "-left", lados[{1: 0, 2: 1, 3: 1}.get(len(lados), -1)]
                        elif nome in ("padding-inline", "margin-inline", "padding-inline-start", "margin-inline-start") and lados:
                            nome, v = nome.split("-")[0] + "-left", lados[0]
                        decl[nome] = (v, d.important)
                for s in _separar(tinycss2.serialize(regra.prelude)):
                    limpo = re.sub(r":where\([^)]*\)", "", s)
                    peso = (limpo.count("#"), len(re.findall(r"\.[\w-]|\[|(?<!:):(?!:)", limpo)), len(re.findall(r"(?:^|[\s>+~])[a-zA-Z]", limpo)))
                    saida.append((s, peso, decl))
    ler(tinycss2.parse_stylesheet(css, skip_comments=True, skip_whitespace=True))
    return saida


def titulo_na_borda(art, css):
    """Verdadeiro quando o título ou a linha fina ficam sem margem lateral no computador ou no celular. Na dúvida, não acusa."""
    import soupsieve
    titulo = art.find("h1")
    if not titulo:
        return False
    alvos = [titulo, *art.select('[class*="linha-fina"]')[:1]]
    for largura in (1280, 390):
        regras = _regras_na_largura(css, largura)

        def valor(el, prop, padrao="0"):
            melhor, chave = padrao, None
            for i, (s, peso, decl) in enumerate(regras):
                if prop in decl:
                    try:
                        vale = soupsieve.match(s, el)
                    except Exception:
                        continue
                    k = (decl[prop][1], peso, i)
                    if vale and (chave is None or k >= chave):
                        melhor, chave = decl[prop][0], k
            for _ in range(4):
                m = re.search(r"var\(\s*(--[\w-]+)\s*(?:,[^()]*)?\)", melhor)
                if not m:
                    break
                melhor = melhor.replace(m.group(0), valor(art, m.group(1), "?"))
            return melhor.lower()

        for alvo in alvos:
            soma, certo = 0.0, False
            for el in [alvo, *alvo.parents]:
                if getattr(el, "name", None) in (None, "[document]"):
                    break
                if "padding" in (el.get("style") or "") or "margin" in (el.get("style") or ""):
                    certo = True
                for prop in ("padding-left", "margin-left"):
                    v = valor(el, prop)
                    if v == "auto":
                        w, mw = valor(el, "width", "auto"), valor(el, "max-width", "none")
                        certo |= "(" in w or "%" in w or "(" in mw or any(x.endswith("px") and float(x[:-2]) <= largura - 2 * MARGEM_MINIMA for x in (w, mw) if re.fullmatch(r"[\d.]+px", x))
                    elif re.fullmatch(r"-?[\d.]+(px)?", v):
                        soma += float(v.replace("px", ""))
                    else:
                        certo = True
                if el is art:
                    break
            if not certo and soma < MARGEM_MINIMA:
                return True
    return False


FORA = ":where(:not(.materia,.materia *))"


def _fora_da_materia(s):
    m = re.search(r"(::?(?:before|after|first-line|first-letter|marker|placeholder|selection|backdrop|-[\w-]+|file-selector-button)(?:\([^)]*\))?(?::[\w-]+)*)$", s)
    return [s[:m.start()] + FORA + m.group(1)] if m else [s + FORA]


def isolar_site(css):
    """Cópia da folha de estilos do site que não entra na área da matéria. O original não é alterado."""
    return _reescrever(css, _fora_da_materia)


# ---------- imagens ----------
def _abrir(dados):
    from PIL import Image, ImageOps
    im = Image.open(io.BytesIO(dados))
    im.load()
    return im, ImageOps


def _webp(im):
    b = io.BytesIO()
    im.save(b, "WEBP", quality=QUALIDADE, method=5)
    return b.getvalue()


def _reduzir(im, largura):
    from PIL import Image
    return im if im.width <= largura else im.resize((largura, max(1, round(im.height * largura / im.width))), Image.LANCZOS)


class Imagens:
    """Imagens da matéria, sem repetição: a mesma imagem usada duas vezes gera um só conjunto de arquivos."""

    def __init__(self, locais=None):
        self.arquivos, self._feitas, self.locais = {}, {}, locais or {}

    def preparar(self, dados, mime=""):
        ch = hashlib.sha256(dados).hexdigest()[:12]
        if ch in self._feitas:
            return self._feitas[ch]
        if "svg" in mime or dados.lstrip()[:5].lower() in (b"<svg ", b"<?xml"):
            nome = f"img/{ch}.svg"
            self.arquivos[nome] = dados
            res = {"src": nome, "conjunto": [], "w": None, "h": None}
        else:
            im, ops = _abrir(dados)
            if getattr(im, "is_animated", False):
                nome = f"img/{ch}.{(im.format or 'gif').lower()}"
                self.arquivos[nome] = dados
                res = {"src": nome, "conjunto": [], "w": im.width, "h": im.height}
            else:
                im = ops.exif_transpose(im)
                im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
                alvos = [w for w in LARGURAS_IMAGEM if w < im.width] + [min(im.width, LARGURAS_IMAGEM[-1])]
                conjunto = []
                for w in sorted(set(alvos)):
                    r = _reduzir(im, w)
                    nome = f"img/{ch}-{r.width}.webp"
                    self.arquivos[nome] = _webp(r)
                    conjunto.append((nome, r.width))
                    ult = r
                res = {"src": conjunto[-1][0], "conjunto": conjunto, "w": ult.width, "h": ult.height}
        self._feitas[ch] = res
        return res

    def de_endereco(self, endereco):
        """Aceita imagem embutida (data:) ou arquivo da pasta imagens. Devolve (resultado, código de erro)."""
        e = endereco.strip()
        if e.startswith("data:"):
            m = re.match(r"data:([\w/+.-]*)((?:;[\w=-]+)*),(.*)$", e, re.S)
            if not m or not m.group(1).startswith("image/"):
                return None, "M09"
            try:
                dados = base64.b64decode(re.sub(r"\s+", "", m.group(3))) if ";base64" in m.group(2) else unquote_to_bytes(m.group(3))
                return self.preparar(dados, m.group(1)), None
            except Exception:
                return None, "M09"
        if re.match(r"[a-z][a-z0-9+.-]*:|//", e, re.I):
            return None, "M03"
        nome = re.sub(r"^(?:\./)?imagens/", "", e.split("?")[0])
        if nome not in self.locais:
            return None, "M10"
        try:
            return self.preparar(self.locais[nome]()), None
        except Exception:
            return None, "M09"


def preparar_capa(dados):
    """Capinha em três larguras e imagem de compartilhamento. Devolve (arquivos, aviso ou None); erro vira ValueError."""
    from PIL import Image
    try:
        im, ops = _abrir(dados)
        im = ops.exif_transpose(im).convert("RGB")
    except Exception:
        raise ValueError("M14") from None
    if im.width < 1200:
        raise ValueError("M14")
    aviso = None

    def recortar(im, prop):
        if im.width / im.height > prop:
            w = round(im.height * prop)
            x = (im.width - w) // 2
            return im.crop((x, 0, x + w, im.height))
        h = round(im.width / prop)
        y = (im.height - h) // 2
        return im.crop((0, y, im.width, y + h))

    if abs(im.width / im.height - 16 / 9) > 0.02:
        aviso = "A04"
        im = recortar(im, 16 / 9)
    arquivos = {f"capa-{w}.webp": _webp(_reduzir(im, w)) for w in LARGURAS_CAPA}
    b = io.BytesIO()
    recortar(im, 1200 / 630).resize((1200, 630), Image.LANCZOS).save(b, "JPEG", quality=85, optimize=True)
    arquivos["compartilhar.jpg"] = b.getvalue()
    return arquivos, aviso


# ---------- matéria ----------
# A pré-visualização (estatico/js/previa.js) repete esta montagem no navegador. Mensagens, expressões, medidas e estilos
# daqui vão para ela na geração (leia_previa.py); mudança na ordem ou na lógica desta função precisa ser feita nas duas.
def preparar(html, base, endereco, ids_site=(), locais=None, proibidos=()):
    """Devolve {"conteudo","css","js","arquivos","erros","avisos"}. Com algum erro, a matéria não é publicada."""
    from bs4 import BeautifulSoup, Comment
    erros, avisos = set(), set()
    vazio = {"conteudo": "", "css": "", "js": "", "arquivos": {}}
    if len(html) > PESO_MAXIMO:
        return {**vazio, "erros": {"M13"}, "avisos": avisos}
    sopa = BeautifulSoup(html, "html5lib", from_encoding="utf-8")
    for c in sopa.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()

    estilos, codigos = [], []
    for s in sopa.find_all("style"):
        css = "".join(str(c) for c in s.contents)
        estilos.append(f"@media {s['media']}{{{css}}}" if s.get("media") else css)
        s.decompose()
    for s in sopa.find_all("script"):
        if s.get("src"):
            erros.add("M03")
        elif (s.get("type") or "text/javascript").strip().lower() in ("text/javascript", "application/javascript", "module"):
            codigos.append("".join(str(c) for c in s.contents))
        else:
            avisos.add("A01")
        s.decompose()
    for s in sopa.find_all("link"):
        rel = " ".join(s.get("rel") or []).lower()
        if "stylesheet" in rel:
            (avisos if "fonts.googleapis.com" in (s.get("href") or "") else erros).add("A03" if "fonts.googleapis.com" in (s.get("href") or "") else "M03")
        s.decompose()
    if sopa.find("meta", attrs={"http-equiv": re.compile("refresh", re.I)}) or sopa.find(PROIBIDOS):
        erros.add("M04")

    artigos = sopa.select("article.materia")
    if len(artigos) != 1:
        return {**vazio, "erros": erros | {"M01"}, "avisos": avisos}
    art = artigos[0].extract()
    if sopa.body and (sopa.body.get_text(strip=True) or sopa.body.find(["img", "svg", "button"])):
        avisos.add("A01")
    if len(art.find_all("h1")) != 1:
        erros.add("M02")

    ids = [x["id"] for x in [art, *art.find_all(id=True)] if x.get("id")]
    if len(ids) != len(set(ids)) or set(ids) & set(ids_site):
        erros.add("M08")

    imagens = Imagens(locais)

    def css_com_imagens(css):
        def troca(m):
            alvo = next((g for g in m.groups() if g is not None), "")
            if alvo.startswith("#") or not alvo:
                return m.group(0)
            r, erro = imagens.de_endereco(alvo)
            if erro:
                erros.add(erro)
                return "none"
            return f'url("{endereco}{r["src"]}")'
        return URL_CSS.sub(troca, css)

    n_imagens = 0
    for x in [art, *art.find_all(True)]:
        for a in list(x.attrs):
            if a.lower().startswith("on"):
                erros.add("M06")
        if x.get("style"):
            x["style"] = css_com_imagens(x["style"])
        if x.name in ("video", "audio", "source", "track"):
            erros.add("M04")
        if x.name == "img":
            if x.get("alt") is None:
                avisos.add("A02")
                x["alt"] = ""
            r, erro = imagens.de_endereco(x.get("src") or "")
            if erro:
                erros.add(erro)
                continue
            x["src"] = endereco + r["src"]
            for a in ("srcset", "sizes", "loading", "fetchpriority"):
                if a in x.attrs:
                    del x[a]
            if len(r["conjunto"]) > 1:
                x["srcset"] = ", ".join(f"{endereco}{n} {w}w" for n, w in r["conjunto"])
                x["sizes"] = "100vw"
            if r["w"]:
                x["width"], x["height"] = str(r["w"]), str(r["h"])
            x["decoding"] = "async"
            # Carregamento adiado deixava blocos vazios para quem rola depressa: só vale depois de muitas imagens.
            n_imagens += 1
            x["fetchpriority"] = "high" if n_imagens == 1 else "low"
            if n_imagens > LIMITE_IMEDIATAS:
                x["loading"] = "lazy"
        elif x.name == "image" or x.name == "use" or x.name == "feImage":
            for a in ("href", "xlink:href"):
                v = x.get(a)
                if v and not v.startswith("#"):
                    r, erro = imagens.de_endereco(v)
                    if erro:
                        erros.add(erro)
                    else:
                        x[a] = endereco + r["src"]
        elif x.name in ("a", "area") and (x.get("href") is not None or x.get("xlink:href")):
            h = (x.get("href") or x.get("xlink:href") or "").strip()
            p = urlparse(h)
            if h.startswith("#"):
                continue
            if p.scheme == "mailto":
                erros.add("M07")
            elif p.scheme in ("http", "https") and (p.hostname or "") in DOMINIOS_PROPRIOS:
                if p.path.startswith("/infografico-"):
                    avisos.add("A08")
                x["href"] = base + p.path.lstrip("/") + (f"?{p.query}" if p.query else "") + (f"#{p.fragment}" if p.fragment else "")
                for a in ("target", "rel"):
                    if a in x.attrs:
                        del x[a]
            elif p.scheme in ("http", "https"):
                x["target"], x["rel"], x["aria-describedby"] = "_blank", "noopener noreferrer", "lm-nova-aba"
            elif p.scheme != "tel":
                erros.add("M11")

    css = "\n".join(estilos)
    if re.search(r"@import", css, re.I):
        erros.add("M03")
    if re.search(r"@font-face", css, re.I):
        avisos.add("A03")
        css = re.sub(r"@font-face\s*\{[^}]*\}", "", css, flags=re.I)
    css = isolar_materia(css_com_imagens(css))
    if titulo_na_borda(art, css):
        avisos.add("A10")
    js = "\n".join(c for c in codigos if c.strip())
    if CODIGO_PROIBIDO.search(js) or "</script" in js.lower():
        erros.add("M05")
    if MONTA_POR_CODIGO.search(js):
        avisos.add("A07")
    js = "(function () {\n" + js + "\n})();\n" if js else ""
    conteudo = str(art)
    textos = conteudo + css + js
    if EMAIL.search(textos):
        erros.add("M07")
    if any(v in textos for v in proibidos):
        erros.add("M12")
    return {"conteudo": conteudo, "css": css, "js": js, "arquivos": imagens.arquivos, "erros": erros, "avisos": avisos}
