"""Pré-visualização editorial em /leia/previa/ (operação 5.3).

A página é pública, mas não contém nem lista rascunhos: o editor escolhe os arquivos no próprio aparelho e a montagem
acontece no navegador, sem envio. Ela fica fora da navegação e dos buscadores.

- A moldura é a da página publicada, gerada pela mesma função (leia_paginas.pagina_materia).
- Mensagens, expressões de conferência, medidas e estilos vêm de leia_materia.py; nada é digitado duas vezes.
- A matéria abre em quadro fechado (sandbox), em outro documento (quadro.html) com política de conteúdo própria.
"""
import html
import json
import os
import re

import leia_fontes as lf
import leia_materia as lm
import leia_paginas as lp

# Página de prévia: só arquivos do próprio site, e o quadro só pode abrir endereços do próprio site.
CSP_PAGINA = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; "
              "connect-src 'self'; frame-src 'self'; form-action 'self'; base-uri 'none'")
# Quadro da matéria: executa o código da matéria, sem nenhuma conexão.
CSP_QUADRO = ("default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
              "font-src 'self'; connect-src 'none'; form-action 'none'; base-uri 'none'")
DATA_MODELO = "2001-01-01"


def moldura(secao, base, site, materias, versao):
    """Página da matéria com marcas no lugar do conteúdo, preenchidas no navegador."""
    reg = {k: "" for k in lp.PUBLICOS} | {"Título": "@@TITULO@@", "Linha fina": "@@FINA@@", "Seção": secao, "Data de publicação": DATA_MODELO}
    m = {"slug": "", "base": base, "reg": reg, "conteudo": "@@CONTEUDO@@", "css": "", "js": "", "arquivos": {}}
    p = lp.pagina_materia(m, base, site, materias, versao, True, cab="@@ESTILO@@")
    p, n = re.subn(r'<script src="[^"]*/js/circuito\.js[^"]*" defer></script>', "@@CODIGO@@", p)
    if n != 1:
        raise RuntimeError("moldura da prévia fora do esperado")
    return p.replace(DATA_MODELO, "@@DATA@@").replace(lp.data_extenso(DATA_MODELO), "@@DATA_EXTENSO@@")


def dados(base, site, materias, versao, prova):
    return {
        "base": base, "quadro": f"{base}leia/previa/quadro.html", "prova": prova,
        "molduras": {s: moldura(s, base, site, materias, versao) for s in lf.SECOES},
        "idsSite": sorted(lp.ids_da_moldura(base)),
        "erros": lm.ERROS, "avisos": lm.AVISOS, "proibidos": lm.PROIBIDOS, "dominios": sorted(lm.DOMINIOS_PROPRIOS),
        "codigoProibido": lm.CODIGO_PROIBIDO.pattern, "montaPorCodigo": lm.MONTA_POR_CODIGO.pattern, "email": lm.EMAIL.pattern,
        "cssBase": lm.BASE_MATERIA + lm.SISTEMA_EDITORIAL, "pesoMaximo": lm.PESO_MAXIMO, "margemMinima": lm.MARGEM_MINIMA,
        "larguraMaxima": lm.LARGURAS_IMAGEM[-1], "capas": sorted(lf.ARQUIVOS_CAPA), "materia": lf.ARQUIVO_MATERIA, "pastaImagens": lf.PASTA_IMAGENS,
    }


def corpo(base, d):
    import componentes as c
    secoes = "".join(f"<option>{s}</option>" for s in lf.SECOES)
    larguras = "".join(f'<button type="button" data-largura="{v}" aria-pressed="false">{r}</button>'
                       for v, r in (("390x844", "Celular"), ("820x1180", "Tablet"), ("1440x900", "Desktop"), ("livre", "Esta tela")))
    return f"""<div class="lm pv" id="previa">
{c.trilha(base, [("Início", ""), ("Leia", "leia/"), ("Pré-visualização", None)])}
<h1>Pré-visualização</h1>
<p class="pv-intro">Confira uma matéria antes de publicar. Os arquivos abrem só neste navegador e não são enviados a nenhum lugar.</p>
<div class="pv-entrada" id="pv-entrada">
<p><b>Arraste para cá os arquivos da matéria</b>, ou a pasta inteira: <code>materia.html</code> e <code>capa.jpg</code>.</p>
<label class="btn" for="pv-arquivos">Escolher arquivos</label>
<input class="sr-only" id="pv-arquivos" type="file" multiple accept=".html,.htm,image/*">
</div>
<p class="pv-estado" id="pv-estado" role="status"></p>
<noscript><p>A pré-visualização precisa de JavaScript.</p></noscript>
<div id="pv-resultado" hidden>
<section aria-labelledby="pv-t-conf"><h2 id="pv-t-conf">Conferência</h2>
<p class="pv-veredito" id="pv-veredito"></p>
<div class="pv-listas" id="pv-listas"></div>
<p class="pv-nota">Só na publicação são conferidos o endereço (slug), as datas, o status, os destaques e os dados internos da planilha.</p></section>
<section aria-labelledby="pv-t-dados"><h2 id="pv-t-dados">Dados da planilha</h2>
<p class="pv-nota">A prévia não lê a planilha. Estes campos vêm da própria matéria e servem só para montar a página e a chamada. A data é a de hoje, como exemplo.</p>
<div class="pv-campos"><label>Seção<select id="pv-secao">{secoes}</select></label>
<label>Título<input id="pv-titulo" type="text" autocomplete="off"></label>
<label class="largo">Linha fina<textarea id="pv-fina" rows="2" autocomplete="off" placeholder="A da planilha, para ver a chamada completa"></textarea></label></div></section>
<section aria-labelledby="pv-t-pagina" id="pv-pagina"><h2 id="pv-t-pagina">Página da matéria</h2>
<div class="pv-cheia" id="pv-cheia"><div class="pv-barra"><div class="pv-larguras" role="group" aria-label="Largura da prévia">{larguras}</div>
<button type="button" id="pv-expandir" aria-pressed="false">Tela cheia</button><span id="pv-medida"></span></div>
<div class="pv-palco" id="pv-palco"></div><p class="pv-link" id="pv-link" role="status"></p></div></section>
<section aria-labelledby="pv-t-chamada"><h2 id="pv-t-chamada">Chamada</h2><div class="pv-chamadas" id="pv-chamadas"></div></section>
</div>
</div>
<script type="application/json" id="pv-dados">{json.dumps(d, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>"""


def gerar(base, saida, site, raiz, materias, log, prova=False):
    """Grava a página e o quadro. Uma falha aqui nunca impede a publicação do site."""
    from modelo import pagina, versao as versao_js
    destino = os.path.join(saida, "leia", "previa")
    try:
        publicas = [m for m in materias if not m.get("orfa")]
        d = dados(base, site, publicas, lp.estilos_da_moldura(raiz, saida), bool(prova and base != "/"))
        p = pagina(base, "Pré-visualização · Leia · Circuito do Vinil BR", corpo(base, d), ativo="leia", noindex="sempre", js_extra=("previa.js",),
                   cabeca=f'<meta http-equiv="Content-Security-Policy" content="{CSP_PAGINA}">\n<meta name="referrer" content="no-referrer">')
        quadro = ('<!doctype html>\n<html lang="pt-BR"><head><meta charset="utf-8">\n'
                  f'<meta http-equiv="Content-Security-Policy" content="{CSP_QUADRO}">\n<meta name="robots" content="noindex, nofollow">\n'
                  f'<meta name="referrer" content="no-referrer"><title>Quadro da pré-visualização</title>\n'
                  f'<script src="{html.escape(base)}estatico/js/previa-quadro.js?v={versao_js("js/previa-quadro.js")}"></script></head><body></body></html>\n')
        os.makedirs(destino, exist_ok=True)
        for nome, t in (("index.html", p), ("quadro.html", quadro)):
            with open(os.path.join(destino, nome), "w", encoding="utf-8") as f:
                f.write(t)
        log("   Leia: página de pré-visualização gerada")
        return True
    except Exception as ex:
        log(f"   Leia: página de pré-visualização NÃO gerada ({type(ex).__name__}); o restante do site segue normalmente")
        return False
