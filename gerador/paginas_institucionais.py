"""Páginas institucionais (operação 6.4): /sobre/, /criterios-de-curadoria/, /politica-de-uso-da-base/ e /privacidade/.

Os textos aprovados pelo editor ficam em gerador/institucional/*.md, sem nenhuma alteração. Este módulo só converte
a marcação simples desses arquivos (# título, frase de destaque em negrito, ## seção, ### subtítulo, listas com "- ",
**negrito** e quebra de linha com dois espaços) para a composição aprovada de Fontes e metodologia (operação 4.5).

Única complementação autorizada (21/12): o e-mail institucional ao final de "Parcerias e solicitações especiais", na
Política de uso da base.

Política de privacidade com o GA4 em módulo (decisão de 21/12): config.MEDICAO_GA4 = True publica o item 6 e o Google Analytics
do item 7 como aprovados na v1.1. Com False (lançamento sem GA4), o item 6 é substituído pelo texto do arquivo
institucional/privacidade-sem-ga4.md e a linha do Google Analytics sai do item 7. Esse arquivo só existe depois de o
editor aprovar a redação; sem ele, a geração para com erro, para que nunca se publique um texto não aprovado.
"""
import html
import os
import re
import unicodedata

import componentes as c
import config

e = html.escape
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "institucional")
EMAIL = "circuitodovinil@gmail.com"

PAGINAS = [  # endereço, arquivo
    ("sobre/", "sobre.md"),
    ("criterios-de-curadoria/", "criterios-de-curadoria.md"),
    ("politica-de-uso-da-base/", "politica-de-uso-da-base.md"),
    ("privacidade/", "privacidade.md"),
]
# complementação autorizada: (arquivo, título da seção, parágrafo acrescentado ao final da seção)
ACRESCIMOS = {("politica-de-uso-da-base.md", "Parcerias e solicitações especiais"): EMAIL}

# Operação 7.2: área de preferências da medição, ao final do item 6 da Política de privacidade ("controles disponíveis
# nesta página"). Só existe com a medição ligada; o estado e os botões são atualizados por estatico/js/consentimento.js.
SECAO_PREFERENCIAS = "6. Cookies e análise de audiência"
PREFERENCIAS = ('<div class="prefs" id="suas-preferencias" data-preferencias><h3>Suas preferências</h3>'
                '<p class="prefs-estado" data-preferencias-estado aria-live="polite">Nenhuma escolha registrada neste navegador.</p>'
                '<div class="prefs-acoes"><button class="btn ghost consent-btn" type="button" data-consentimento="aceitar" aria-pressed="false">Aceitar</button>'
                '<button class="btn ghost consent-btn" type="button" data-consentimento="recusar" aria-pressed="false">Recusar</button></div></div>')


def ler(arquivo):
    with open(os.path.join(PASTA, arquivo), encoding="utf-8") as f:
        return f.read()


def texto_privacidade():
    """Texto da Política de privacidade no cenário configurado (módulo do GA4)."""
    t = ler("privacidade.md")
    if config.MEDICAO_GA4:
        return t
    alternativo = os.path.join(PASTA, "privacidade-sem-ga4.md")
    if not os.path.exists(alternativo):
        raise SystemExit("Privacidade sem GA4: falta institucional/privacidade-sem-ga4.md com a redação aprovada pelo editor.")
    with open(alternativo, encoding="utf-8") as f:
        novo6 = f.read().strip()
    inicio = t.index("\n## 6. ")
    fim = t.index("\n## 7. ")
    t = t[:inicio] + "\n" + novo6 + "\n" + t[fim:]
    t = re.sub(r"\n\*\*Google Analytics:\*\*[^\n]*\n", "\n", t)
    return t


def blocos(texto):
    """Lista de blocos: (tipo, conteúdo). Tipos: titulo, h2, h3, lista (itens), par (linhas)."""
    saida = []
    for trecho in re.split(r"\n\s*\n", texto.strip()):
        linhas = trecho.split("\n")
        if trecho.startswith("# "):
            saida.append(("titulo", trecho[2:].strip()))
        elif trecho.startswith("## "):
            saida.append(("h2", trecho[3:].strip()))
        elif trecho.startswith("### "):
            saida.append(("h3", trecho[4:].strip()))
        elif all(l.startswith("- ") for l in linhas):
            saida.append(("lista", [l[2:] for l in linhas]))
        else:
            saida.append(("par", [l.rstrip() for l in linhas]))
    return saida


def inline(t):
    t = e(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return t.replace(EMAIL, f'<a href="mailto:{EMAIL}">{EMAIL}</a>')


def ancora(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def _par(linhas, lead=False):
    txt = "<br>".join(inline(l) for l in linhas)
    so_negrito = len(linhas) == 1 and re.fullmatch(r"\*\*[^*]+\*\*", linhas[0])
    if so_negrito and linhas[0].startswith("**Fonte:"):
        return f'<p class="met-cita">{txt}</p>'
    return f'<p class="met-lead">{txt}</p>' if lead else f"<p>{txt}</p>"


def _secao(ident, titulo, corpo):
    cab = f'<header class="met-cab"><h2 id="{ident}-t">{inline(titulo)}</h2></header>' if titulo else '<header class="met-cab"></header>'
    rot = f' aria-labelledby="{ident}-t"' if titulo else ' aria-label="Apresentação"'
    return f'<section class="met-bloco{"" if titulo else " inst-intro"}" id="{ident}"{rot}>{cab}<div class="met-texto">{corpo}</div></section>'


def montar(base, arquivo, texto):
    bl = blocos(texto)
    assert bl[0][0] == "titulo", arquivo
    titulo = bl[0][1]
    assert bl[1][0] == "par" and len(bl[1][1]) == 1 and re.fullmatch(r"\*\*[^*]+\*\*", bl[1][1][0]), arquivo
    destaque = bl[1][1][0][2:-2]
    secoes, atual = [], [None, []]
    for tipo, cont in bl[2:]:
        if tipo == "h2":
            secoes.append(atual)
            atual = [cont, []]
        else:
            atual[1].append((tipo, cont))
    secoes.append(atual)
    html_secoes = []
    for i, (tit, itens) in enumerate(secoes):
        if tit is None and not itens:
            continue
        partes = []
        for j, (tipo, cont) in enumerate(itens):
            if tipo == "h3":
                partes.append(f"<h3>{inline(cont)}</h3>")
            elif tipo == "lista":
                partes.append('<ul class="met-lista">' + "".join(f"<li>{inline(x)}</li>" for x in cont) + "</ul>")
            else:
                partes.append(_par(cont, lead=(tit is None and j == 0)))
        extra = ACRESCIMOS.get((arquivo, tit))
        if extra:
            partes.append(f"<p>{inline(extra)}</p>")
        if arquivo == "privacidade.md" and tit == SECAO_PREFERENCIAS and config.MEDICAO_GA4:
            partes.append(PREFERENCIAS)
        ident = ancora(tit) if tit else "apresentacao"
        html_secoes.append(_secao(ident, tit, "".join(partes)))
    corpo = f"""<div class="metodo inst">
<section class="limite pagina-explore met-cabeca">{c.trilha(base, [("Início", ""), (titulo, None)])}
<div class="page-head met-head"><div><p class="kicker">O CIRCUITO</p><h1>{e(titulo)}</h1></div>
<p class="desc">{e(destaque)}</p></div></section>
<div class="limite met-corpo">
{"".join(html_secoes)}
</div>
</div>"""
    return titulo, destaque, corpo


def gerar(base, gravar):
    feitas = []
    for url, arquivo in PAGINAS:
        texto = texto_privacidade() if arquivo == "privacidade.md" else ler(arquivo)
        titulo, destaque, corpo = montar(base, arquivo, texto)
        gravar(f"{url}index.html", corpo, titulo=f"{titulo} · Circuito do Vinil BR", descricao=destaque, ativo="")
        feitas.append(url)
    return feitas
