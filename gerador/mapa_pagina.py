"""Página /mapa/ · Mapa do Circuito (operação 4.3).

Usa o módulo cartográfico único aprovado na operação 2.4 (modo "completo"), com o texto institucional da seção,
a contagem da vista, a etiqueta da cidade e o botão de compartilhar a vista com os filtros (wireframe v2.1).

Conferências automáticas, feitas sobre o dados/mapa.json já gravado:
- registros por categoria no arquivo do mapa contra a planilha lida nesta execução (feiras: do dia, próximas e
  recorrentes);
- registros representados contra marcadores visíveis: pontos de endereço exato (coordenadas iguais formam um só
  ponto, que lista todas as unidades) e círculos de município; a soma tem de fechar com o total de registros;
- cada registro do mapa com ficha individual gravada;
- só campos autorizados no arquivo do mapa.
"""
import html
import os

import componentes as c
import fichas_feiras as ff
import textos

e = html.escape
CAMPOS_AUTORIZADOS = {"c", "n", "u", "m", "i", "s", "t", "d", "la", "lo", "e"}
ABAS = {"feiras": "Feiras", "lojas": "Lojas", "online": "Lojas Online", "bares": "Bares de Escuta",
        "organizadores": "Organizadores", "leiloes": "Leiloes", "fabricantes": "Fabricantes"}


def fmt(n):
    return f"{n:,}".replace(",", ".")


def conferir(dados, registros, hoje, saida):
    regs = dados["registros"]
    por_cat = {k: 0 for k in ABAS}
    for r in regs:
        por_cat[r["c"]] = por_cat.get(r["c"], 0) + 1
    esperado = {}
    for k, aba in ABAS.items():
        lista = registros.get(aba, [])
        if k == "feiras":
            lista = [r for r in lista if ff.situacao(r, hoje) in ("proxima", "recorrente")]
        esperado[k] = sum(1 for r in lista if "_ibge" in r)
    coords, muns = {}, {}
    for r in regs:
        if r.get("la") is not None:
            ch = f'{r["la"]:.5f},{r["lo"]:.5f}'
            coords[ch] = coords.get(ch, 0) + 1
        else:
            muns[r["m"]] = muns.get(r["m"], 0) + 1
    compartilhadas = {ch: n for ch, n in coords.items() if n > 1}
    em_pontos, em_circulos = sum(coords.values()), sum(muns.values())
    sem_ficha = [r["u"] for r in regs if not os.path.isfile(os.path.join(saida, *r["u"].strip("/").split("/"), "index.html"))]
    campos_extra = sorted({k for r in regs for k in r} - CAMPOS_AUTORIZADOS)
    sem_mun = [r["u"] for r in regs if str(r["m"]) not in {str(k) for k in dados["municipios"]}]
    res = {
        "por_cat": por_cat, "esperado": esperado, "total": len(regs),
        "pontos": len(coords), "em_pontos": em_pontos, "compartilhadas": len(compartilhadas),
        "em_compartilhadas": sum(compartilhadas.values()), "maior_compartilhada": max(compartilhadas.values(), default=0),
        "circulos": len(muns), "em_circulos": em_circulos, "sem_ficha": sem_ficha, "campos_extra": campos_extra,
        "sem_municipio": sem_mun, "municipios": len({str(r["m"]) for r in regs}),
    }
    res["ok"] = (por_cat == esperado and em_pontos + em_circulos == len(regs) and not sem_ficha and not campos_extra and not sem_mun)
    return res


def gerar(dados, registros, hoje, saida, gravar):
    conf = conferir(dados, registros, hoje, saida)
    bloco = c.bloco_mapa("completo", titulo="Mapa do Circuito").replace('data-mapa="completo"', 'data-mapa="completo" data-endereco', 1)
    corpo = f"""<section class="block limite">
<div class="page-head"><div><p class="kicker">CONHEÇA</p><h1>Mapa do Circuito</h1></div>
<p class="desc">{e(textos.texto("mapa"))}</p></div>
<div class="mapa-vista">
<p class="mapa-contagem" role="status" data-contagem><b class="mc-total">{fmt(conf["total"])} registros em {fmt(conf["municipios"])} municípios</b><span class="mc-detalhe">{fmt(conf["em_pontos"])} com endereço exato · {fmt(conf["em_circulos"])} localizados por município</span></p>
<div class="chips" data-cidade-vista></div>
<button type="button" class="btn ghost" data-compartilhar>Compartilhar esta vista, com os filtros</button>
<p class="mapa-share-aviso" role="status" data-compartilhar-aviso hidden></p>
</div>
{bloco}
</section>"""
    gravar("mapa/index.html", corpo, titulo="Mapa do Circuito · Circuito do Vinil BR", descricao=textos.texto("mapa"),
           ativo="conheca", js_extra=["mapa-pagina.js"])
    return conf
