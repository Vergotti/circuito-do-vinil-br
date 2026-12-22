"""Monitor · dashboard /monitor/ (operação 4.4).

Especificação: "Avaliação técnica do Monitor v2.2" (aprovada em 12/12/2026), com a composição gráfica do Monitor v2.2.
Fórmulas, agrupamentos e leituras vêm do Monitor atual (index-monitor.html), agora calculados uma vez na geração do
site: a página só exibe, não recalcula nada no navegador.

Decisões aprovadas aplicadas aqui:
1. Dispersão: linha da proporção média nacional; grupos de leitura (predomínio de feiras, predomínio de lojas, mais
   equilibrados) calculados da base.
2. Escala da dispersão: raiz quadrada, sem alternância e sem gráfico de detalhe.
3. Registros com pendência só geográfica contam no total e nos recortes em que a informação é válida (UF válida conta
   na UF; município reconhecido conta no município).
4. Rankings: dez posições iniciais; estados: VER MAIS mostra todos; cidades: mais dez por clique; VER MENOS volta.
   Empates na mesma posição (regra do Monitor do site), em ordem alfabética dentro do empate.
5. Marcos históricos fora; séries só quando houver dados suficientes.
6. Mapa-base CARTO mantido.

Endereços dos indicadores (fixos, para os links do dashboard; as páginas são da operação 4.5).
"""
import datetime
import hashlib
import html
import json
import math
import os
import re

import componentes as c
import mapa as mod_mapa
import textos

e = html.escape
UFS = set(c.NOME_UF)
K_RAIO = 21.3          # raio = K x raiz do valor (área proporcional), mapa de lojas por milhão
PISO_RAIO = 15         # piso de tamanho só para a leitura do número dentro do círculo
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
IND = ["placar", "fisicas-online", "lojas-uf", "lojas-cidade", "densidade", "lojas-milhao", "enderecos", "online-geo",
       "bares-geo", "feiras-uf", "feiras-cidade", "dispersao", "rankings"]
CATS = [("feiras", "Feiras", "Feiras", "feiras cadastradas", "feiras-uf"),
        ("lojas", "Lojas", "Lojas físicas", "lojas mapeadas", "lojas-uf"),
        ("online", "Lojas Online", "Lojas online", "lojas mapeadas", "online-geo"),
        ("bares", "Bares de Escuta", "Bares de escuta", "bares mapeados", "bares-geo")]


def fmt(n, dec=0):
    if dec:
        s = f"{n:,.{dec}f}"
    else:
        s = f"{n:,}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def uf_de(r):
    u = (r.get("UF") or r.get("Estado") or "").strip().upper()
    return u if u in UFS else None


def chave_nome(s):
    return c.slug(s or "")


def posicoes(itens, valor):
    """Posição de competição: empate na mesma posição; a seguinte pula (1, 2, 3, 3, 5)."""
    saida, pos = [], 0
    for i, it in enumerate(itens):
        if i == 0 or valor(it) != valor(itens[i - 1]):
            pos = i + 1
        saida.append((pos, it))
    return saida


def ate_posicao(itens, valor, limite):
    return [(p, it) for p, it in posicoes(itens, valor) if p <= limite]


def chave_do_predio(endereco):
    """Mesma regra do Monitor atual: galeria, shopping, centro comercial, edifício ou mercado quando o endereço
    menciona um; senão, a primeira parte (rua e número), ignorando andar, loja e complemento."""
    endereco = (endereco or "").strip()
    if not endereco:
        return None
    partes = [p.strip() for p in endereco.split(" - ") if p.strip()]
    marcador = next((p for p in partes if re.match(r"^(galeria|shopping|centro comercial|edif[ií]cio|mercado)\b", p, re.I)), None)
    rotulo = marcador or (partes[0] if partes else endereco)
    return rotulo.lower(), rotulo


def calcular(registros, tabela_ibge, raiz):
    with open(os.path.join(raiz, "dados", "populacao-uf-ibge-2025.json"), encoding="utf-8") as f:
        pop_doc = json.load(f)
    with open(os.path.join(raiz, "dados", "centroides-uf.json"), encoding="utf-8") as f:
        centr = json.load(f)["centroides"]
    pop = pop_doc["populacao"]

    def mun_rot(cod):
        m = tabela_ibge[cod]
        return f'{m["municipio"]} · {m["uf"]}'

    placar, por_uf, por_mun = {}, {}, {}
    for k, aba, rot, sufixo, ind in CATS:
        regs = registros.get(aba, [])
        ufs, muns = {}, {}
        for r in regs:
            u = uf_de(r)
            if u:
                ufs[u] = ufs.get(u, 0) + 1
            if r.get("_ibge"):
                muns[r["_ibge"]] = muns.get(r["_ibge"], 0) + 1
        placar[k] = {"n": len(regs), "municipios": len(muns), "ufs": len(ufs)}
        por_uf[k] = sorted(ufs.items(), key=lambda x: (-x[1], chave_nome(c.NOME_UF[x[0]])))
        por_mun[k] = sorted(muns.items(), key=lambda x: (-x[1], chave_nome(tabela_ibge[x[0]]["municipio"]), tabela_ibge[x[0]]["uf"]))

    lojas_uf = dict(por_uf["lojas"])
    feiras_uf = dict(por_uf["feiras"])

    milhao = []
    for u, p in pop.items():
        n = lojas_uf.get(u, 0)
        if n > 0:
            milhao.append({"uf": u, "nome": c.NOME_UF[u], "lojas": n, "taxa": round(n / p * 1e6, 2)})
    milhao.sort(key=lambda x: (-x["taxa"], chave_nome(x["nome"])))

    grupos = {}
    for r in registros.get("Lojas", []):
        ch = chave_do_predio(r.get("Endereço"))
        if not ch:
            continue
        cidade = (r.get("Cidade") or "").strip()
        uf = uf_de(r) or (r.get("Estado") or "").strip()
        k = ch[0] + "|" + cidade.lower()
        g = grupos.setdefault(k, {"endereco": ch[1], "cidade": cidade, "uf": uf, "n": 0})
        g["n"] += 1
    enderecos = sorted((g for g in grupos.values() if g["n"] >= 2), key=lambda g: (-g["n"], chave_nome(g["endereco"]), chave_nome(g["cidade"]), g["uf"]))

    fis, onl = placar["lojas"]["n"], placar["online"]["n"]

    # Dispersão (decisões 1 e 2): raiz quadrada nos dois eixos, linha da proporção média nacional
    pontos = [{"uf": u, "nome": c.NOME_UF[u], "lojas": lojas_uf.get(u, 0), "feiras": feiras_uf.get(u, 0)} for u in sorted(c.NOME_UF)]
    pontos = [p for p in pontos if p["lojas"] > 0 or p["feiras"] > 0]
    tl, tf = sum(p["lojas"] for p in pontos), sum(p["feiras"] for p in pontos)
    prop = tf / tl if tl else 0
    max_l = max([p["lojas"] for p in pontos] + [1])
    max_f = max([p["feiras"] for p in pontos] + [1])
    for p in pontos:
        p["x"] = round(math.sqrt(p["lojas"]) / math.sqrt(max_l) * 100, 3)
        p["y"] = round(math.sqrt(p["feiras"]) / math.sqrt(max_f) * 100, 3)
    ref_x2, ref_y2 = max_l, max_l * prop
    if ref_y2 > max_f:
        ref_y2, ref_x2 = max_f, (max_f / prop if prop else 0)
    linha = [round(math.sqrt(ref_x2) / math.sqrt(max_l) * 100, 3), round(math.sqrt(ref_y2) / math.sqrt(max_f) * 100, 3)]
    eleg = [dict(p, rel=(p["feiras"] / p["lojas"]) / prop) for p in pontos if p["lojas"] > 0 and p["feiras"] > 0] if prop else []
    leitura = {}
    if len(eleg) >= 3:
        leitura["feiras"] = sorted(eleg, key=lambda p: (-p["rel"], chave_nome(p["nome"])))[:3]
        leitura["lojas"] = sorted(eleg, key=lambda p: (p["rel"], chave_nome(p["nome"])))[:3]
        if len(eleg) >= 9:
            leitura["equilibrados"] = sorted(eleg, key=lambda p: (abs(p["rel"] - 1), chave_nome(p["nome"])))[:3]

    # Mapas temáticos: pontos reais das lojas físicas (calor) e círculos por UF (lojas por milhão)
    calor, mun_calor = [], {}
    for r in registros.get("Lojas", []):
        la, lo = mod_mapa._coord(r.get("Latitude")), mod_mapa._coord(r.get("Longitude"))
        if la is not None and lo is not None and -34 <= la <= 6 and -74 <= lo <= -28:
            calor.append([round(la, 5), round(lo, 5)])
            if r.get("_ibge"):
                mun_calor[r["_ibge"]] = mun_calor.get(r["_ibge"], 0) + 1
    mun_lojas = [[tabela_ibge[cod]["municipio"], tabela_ibge[cod]["uf"], round(tabela_ibge[cod]["lat"], 4), round(tabela_ibge[cod]["lng"], 4), n]
                 for cod, n in por_mun["lojas"]]
    circulos = [{"uf": m["uf"], "nome": m["nome"], "lojas": m["lojas"], "taxa": m["taxa"], "c": centr[m["uf"]],
                 "r": round(K_RAIO * math.sqrt(m["taxa"]), 2)} for m in milhao if m["uf"] in centr]

    return {
        "placar": placar, "por_uf": por_uf, "por_mun": por_mun, "mun_rot": {cod: mun_rot(cod) for k in por_mun for cod, _ in por_mun[k]},
        "milhao": milhao, "enderecos": enderecos, "fisicas": fis, "online": onl,
        "dispersao": {"pontos": pontos, "proporcao": prop, "max_l": max_l, "max_f": max_f, "linha": linha, "leitura": leitura},
        "calor": calor, "calor_mun": mun_calor, "mun_lojas": mun_lojas, "circulos": circulos, "fonte_pop": pop_doc["fonte"],
    }


def impressao(d):
    """Impressão digital dos dados do Monitor: muda só quando algum número publicado muda."""
    base = {k: v for k, v in d.items() if k != "fonte_pop"}
    return hashlib.sha256(json.dumps(base, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def data_dos_dados(d, anterior, agora):
    """Data efetiva da última mudança nos dados (já aprovada): se os números são os mesmos da publicação anterior,
    mantém a data anterior; senão, a data desta geração."""
    h = impressao(d)
    ant = (anterior or {}).get("monitor") or {}
    if ant.get("impressao") == h and ant.get("dados_em"):
        try:
            return h, datetime.datetime.fromisoformat(ant["dados_em"]), "mantida da publicação anterior"
        except ValueError:
            pass
    return h, agora, ("dados alterados desde a publicação anterior" if ant else "sem publicação anterior para comparar")


def data_texto(dt):
    return f'<span class="r">{dt.day if dt.day != 1 else "1º"} de {MESES[dt.month - 1]} de {dt.year}</span>, às {dt.hour}h{dt.minute:02d}'


# ---------- blocos ----------

def tabela(titulo, cab, linhas):
    corpo = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in l) + "</tr>" for l in linhas)
    cabecalho = "".join('<th scope="col">' + e(h) + "</th>" for h in cab)
    return (f'<details class="ver-tabela"><summary>Ver tabela</summary><table><caption class="sr-only">{e(titulo)}</caption>'
            f'<thead><tr>{cabecalho}</tr></thead><tbody>{corpo}</tbody></table></details>')


def sem_tabela(*_):
    """Revisão 8 da 4.4: VER TABELA só nos mapas de densidade e de lojas por milhão; os demais blocos não têm tabela."""
    return ""


def viz(base, ind, titulo, sub, corpo, cls="s6", ident="", link=False):
    a = f' id="{ident}"' if ident else ""
    lk = (f'<a class="ver-todas" href="{base}monitor/{ind}/" aria-label="Abrir a página do indicador {e(titulo)}">Abrir indicador →</a>' if link else "")
    s = f'<p class="viz-sub">{e(sub)}</p>' if sub else ""
    return f'<article class="viz {cls}"{a}><div class="viz-head"><div class="vh-txt"><h4>{e(titulo)}</h4>{s}</div>{lk}</div>{corpo}</article>'


def ranklist(itens, cls="", ponto=True):
    return f'<ol class="ranklist{(" " + cls) if cls else ""}">' + "".join(
        f'<li><span class="pos">{p:02d}</span><span class="nome">{nome}{f"<small>{'· ' if ponto else ''}{sub}</small>" if sub else ""}</span><span class="val">{val}</span></li>'
        for p, nome, sub, val in itens) + "</ol>"


def gerar(registros, tabela_ibge, raiz, base, saida, gravar, anterior, agora):
    d = calcular(registros, tabela_ibge, raiz)
    h, dados_em, motivo = data_dos_dados(d, anterior, agora)
    P = d["placar"]

    # Placar
    cel = "".join(
        f'<div class="cel"><span class="cat">{e(rot)}</span>'
        f'<span class="big">{fmt(P[k]["n"])}<small>{e(suf)}</small></span><span class="sub-nums">'
        f'<span><b>{fmt(P[k]["municipios"])}</b><span>{"município" if P[k]["municipios"] == 1 else "municípios"}</span></span>'
        f'<span><b>{fmt(P[k]["ufs"])}</b><span>{"unidade" if P[k]["ufs"] == 1 else "unidades"} da Federação</span></span></span></div>'
        for k, aba, rot, suf, ind in CATS)
    tab_placar = sem_tabela("Placar do mapeamento", ["Categoria", "Registros", "Municípios", "Unidades da Federação"],
                        [[e(rot), fmt(P[k]["n"]), fmt(P[k]["municipios"]), fmt(P[k]["ufs"])] for k, aba, rot, suf, ind in CATS])

    # Mapa principal: módulo cartográfico único (operação 2.4), com lojas físicas, bares de escuta e lojas online
    mapa_tab = sem_tabela("Registros do mapa principal por unidade da Federação", ["Unidade da Federação", "Lojas físicas", "Bares de escuta", "Lojas online"],
                      [[e(c.NOME_UF[u]), fmt(dict(d["por_uf"]["lojas"]).get(u, 0)), fmt(dict(d["por_uf"]["bares"]).get(u, 0)), fmt(dict(d["por_uf"]["online"]).get(u, 0))]
                       for u in sorted(c.NOME_UF, key=lambda u: chave_nome(c.NOME_UF[u]))
                       if any(dict(d["por_uf"][k]).get(u) for k in ("lojas", "bares", "online"))])
    mapa_html = (f'<section class="map-wrap" id="mapa-principal" aria-label="Mapa de lojas físicas, bares de escuta e lojas online">'
                 f'{c.bloco_mapa("completo", ["lojas", "bares", "online"], titulo="Mapa do Monitor: lojas físicas, bares de escuta e lojas online")}{mapa_tab}</section>')

    # Densidade de lojas
    n_calor = len(d["calor"])
    dens = (f'<div class="mini-map" data-monitor-mapa="calor" role="region" aria-label="Mapa de densidade das lojas físicas, a partir de {fmt(n_calor)} lojas com endereço exato"></div>'
            '<div class="mm-foot"><div class="heat-leg"><span>Menos</span><i aria-hidden="true"></i><span>Mais lojas</span></div>'
            '<p class="mm-info" aria-live="polite" data-mm-info></p></div>'
            + tabela("Lojas físicas com endereço exato por município", ["Município", "Lojas físicas com endereço exato"],
                     [[e(d["mun_rot"][cod]), fmt(n)] for cod, n in sorted(d["calor_mun"].items(), key=lambda x: (-x[1], chave_nome(d["mun_rot"][x[0]])))]))
    # Lojas por milhão (mapa)
    prop_map = ('<div class="mini-map" data-monitor-mapa="proporcional" role="region" aria-label="Mapa de lojas físicas por milhão de habitantes, por unidade da Federação"></div>'
                '<div class="mm-foot"><div class="prop-leg"><i aria-hidden="true"></i><span>Área do círculo proporcional ao valor</span></div>'
                '<p class="mm-info" aria-live="polite" data-mm-info></p></div>'
                + tabela("Lojas físicas por milhão de habitantes", ["Unidade da Federação", "Lojas físicas", "Lojas por milhão"],
                         [[e(m["nome"]), fmt(m["lojas"]), fmt(m["taxa"], 2)] for m in d["milhao"]]))

    def barras_uf(k):
        linhas = [(c.NOME_UF[u].upper(), "", n) for u, n in d["por_uf"][k]]
        tot = P[k]["n"]
        t = sem_tabela("Por unidade da Federação", ["Unidade da Federação", "Registros", "Participação"],
                   [[e(c.NOME_UF[u]), fmt(n), fmt(n / tot * 100, 1) + "%"] for u, n in d["por_uf"][k]])
        return c.barras(f"barras-{k}-uf", linhas, tot) + t

    def barras_mun(k):
        linhas = [(d["mun_rot"][cod], "", n) for cod, n in d["por_mun"][k]]
        tot = P[k]["n"]
        t = sem_tabela("Por município", ["Município", "Registros", "Participação"],
                   [[e(d["mun_rot"][cod]), fmt(n), fmt(n / tot * 100, 1) + "%"] for cod, n in d["por_mun"][k]])
        return c.barras(f"barras-{k}-cidade", linhas, tot, passo=10) + t

    milhao10 = ate_posicao(d["milhao"], lambda m: m["taxa"], 10)
    milhao_html = ranklist([(p, e(m["nome"]), f'{fmt(m["lojas"])} {"loja" if m["lojas"] == 1 else "lojas"}', f'{fmt(m["taxa"], 2)} lojas/milhão') for p, m in milhao10], "rk-milhao", ponto=False)
    # Os dez primeiros, numerados de 01 a 10, sem posição repetida; no empate, ordem alfabética (a lista já vem assim ordenada).
    end10 = list(enumerate(d["enderecos"][:10], 1))
    end_html = ranklist([(p, e(g["endereco"]), f'{e(g["cidade"])} · {e(g["uf"])}', f'{g["n"]} lojas') for p, g in end10], "rk-end", ponto=False) + sem_tabela(
        "Endereços com mais lojas", ["Posição", "Endereço", "Município", "Lojas"],
        [[f"{p:02d}", e(g["endereco"]), e(f'{g["cidade"]}/{g["uf"]}'), fmt(g["n"])] for p, g in end10])
    milhao_tab = sem_tabela("Lojas por milhão de habitantes", ["Posição", "Unidade da Federação", "Lojas físicas", "Lojas por milhão"],
                        [[f"{p:02d}", e(m["nome"]), fmt(m["lojas"]), fmt(m["taxa"], 2)] for p, m in milhao10])

    tot_lojas = d["fisicas"] + d["online"]
    pf = d["fisicas"] / tot_lojas * 100 if tot_lojas else 0
    po = 100 - pf if tot_lojas else 0
    comp = (f'<div class="propbar" role="img" aria-label="Lojas físicas {fmt(d["fisicas"])}, {fmt(pf, 1)} por cento. Lojas online {fmt(d["online"])}, {fmt(po, 1)} por cento.">'
            f'<i class="a" style="width:{pf:.1f}%"></i><i class="b" style="width:{po:.1f}%"></i></div>'
            f'<div class="prop-leg2"><span><i class="dot a"></i>Físicas <b>{fmt(d["fisicas"])}</b> · {fmt(pf, 1)}%</span>'
            f'<span><i class="dot b"></i>Online <b>{fmt(d["online"])}</b> · {fmt(po, 1)}%</span></div>'
            + sem_tabela("Lojas físicas e online", ["Categoria", "Lojas", "Participação"],
                     [["Lojas físicas", fmt(d["fisicas"]), fmt(pf, 1) + "%"], ["Lojas online", fmt(d["online"]), fmt(po, 1) + "%"], ["Total", fmt(tot_lojas), "100%"]]))

    # Dispersão
    D = d["dispersao"]

    def ticks(maximo):
        cand = [0, 5, 25, 50, 100, 150, 200, 250, 300, 400, 500]
        return [v for v in cand if v <= maximo]
    tx = "".join(f'<span class="scatter-tick x" style="left:{math.sqrt(v) / math.sqrt(D["max_l"]) * 100:.2f}%">{v}</span>' for v in ticks(D["max_l"]))
    ty = "".join(f'<span class="scatter-tick y" style="bottom:{math.sqrt(v) / math.sqrt(D["max_f"]) * 100:.2f}%">{v}</span>' for v in ticks(D["max_f"]))
    grade = "".join(f'<line x1="{math.sqrt(v) / math.sqrt(D["max_l"]) * 100:.2f}" y1="0" x2="{math.sqrt(v) / math.sqrt(D["max_l"]) * 100:.2f}" y2="100"/>' for v in ticks(D["max_l"])[1:]) + \
        "".join(f'<line x1="0" y1="{100 - math.sqrt(v) / math.sqrt(D["max_f"]) * 100:.2f}" x2="100" y2="{100 - math.sqrt(v) / math.sqrt(D["max_f"]) * 100:.2f}"/>' for v in ticks(D["max_f"])[1:])
    pts = ""
    for p in D["pontos"]:
        rot = f'{p["nome"]}, {p["uf"]}: {p["lojas"]} {"loja física mapeada" if p["lojas"] == 1 else "lojas físicas mapeadas"}, {p["feiras"]} {"feira cadastrada" if p["feiras"] == 1 else "feiras cadastradas"}'
        pts += (f'<button type="button" class="scatter-pt" data-scatter="{p["uf"]}" data-info="{e(rot)}" aria-pressed="false" style="left:{p["x"]:.2f}%;bottom:{p["y"]:.2f}%" aria-label="{e(rot)}"><i></i></button>'
                f'<button type="button" class="scatter-lab" data-scatter="{p["uf"]}" data-info="{e(rot)}" aria-pressed="false" tabindex="-1" aria-hidden="true" style="left:{p["x"]:.2f}%;bottom:{p["y"]:.2f}%">{p["uf"]}</button>')
    x2, y2 = D["linha"]
    scatter = (f'<div class="scatter-main"><span class="scatter-axis-y" aria-hidden="true">Feiras por estado</span>'
               f'<div class="scatter-plot" role="group" aria-label="Gráfico de dispersão de lojas físicas e feiras por unidade da Federação, em escala de raiz quadrada. Cada ponto pode ser selecionado para identificação.">'
               f'<svg class="grade" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{grade}</svg>'
               f'<svg class="eq" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="0" y1="100" x2="{x2}" y2="{100 - y2}"/></svg>'
               f'{tx}{ty}{pts}</div><p class="scatter-axis-x" aria-hidden="true">Lojas por estado</p>'
               f'<p class="scatter-info" aria-live="polite" data-scatter-info><span class="dica">Linha tracejada: proporção média nacional, {fmt(D["proporcao"], 2)} feiras por loja. Escala de raiz quadrada nos dois eixos.</span></p></div>')
    blocos_leit = [("feiras", "Predomínio de feiras"), ("lojas", "Predomínio de lojas"), ("equilibrados", "Mais equilibrados")]
    leit = "".join(f'<div><h5>{t}</h5>' + "".join(f'<p>{e(p["nome"])}<b>{p["lojas"]} {"loja" if p["lojas"] == 1 else "lojas"} · {p["feiras"]} {"feira" if p["feiras"] == 1 else "feiras"}</b></p>' for p in D["leitura"][k]) + "</div>"
                   for k, t in blocos_leit if k in D["leitura"])
    scatter += f'<div class="leitura">{leit}</div>' if leit else ""
    scatter += sem_tabela("Lojas e feiras por unidade da Federação", ["Unidade da Federação", "Lojas físicas", "Feiras"],
                      [[e(f'{p["nome"]} · {p["uf"]}'), fmt(p["lojas"]), fmt(p["feiras"])] for p in sorted(D["pontos"], key=lambda p: chave_nome(p["nome"]))])

    # Top 5 por categoria
    def top(itens, nome_f, suf):
        # Top 5 (revisão 7 da 4.4): exatamente cinco registros, numeração de 01 a 05, ordem decrescente pelo número de
        # registros e, no empate, ordem alfabética (a lista já vem assim ordenada). A tabela abaixo mantém o critério
        # de posição compartilhada, com todos os empatados.
        cinco = [(i + 1, it) for i, it in enumerate(itens[:5])]
        return ranklist([(p, nome_f(it), "", fmt(it[1])) for p, it in cinco]), ate_posicao(itens, lambda x: x[1], 5)
    t1, s1 = top(d["por_uf"]["lojas"], lambda it: e(c.NOME_UF[it[0]].upper()), "lojas")
    t2, s2 = top(d["por_mun"]["lojas"], lambda it: e(d["mun_rot"][it[0]]), "lojas")
    t3, s3 = top(d["por_uf"]["feiras"], lambda it: e(c.NOME_UF[it[0]].upper()), "feiras")
    t4, s4 = top(d["por_mun"]["feiras"], lambda it: e(d["mun_rot"][it[0]]), "feiras")
    rank = (f'<div class="rank-grid"><div><h5>Estados com mais lojas</h5>{t1}</div><div><h5>Cidades com mais lojas</h5>{t2}</div>'
            f'<div><h5>Estados com mais feiras</h5>{t3}</div><div><h5>Cidades com mais feiras</h5>{t4}</div></div>'
            + sem_tabela("Top 5 por categoria", ["Lista", "Posição", "Nome", "Registros"],
                     [[lst, f"{p:02d}", e(nm(it)), fmt(it[1])] for lst, sel, nm in
                      (("Estados com mais lojas", s1, lambda it: c.NOME_UF[it[0]]), ("Cidades com mais lojas", s2, lambda it: d["mun_rot"][it[0]]),
                       ("Estados com mais feiras", s3, lambda it: c.NOME_UF[it[0]]), ("Cidades com mais feiras", s4, lambda it: d["mun_rot"][it[0]]))
                      for p, it in sel]))

    corpo = f"""<div class="monitor">
<section class="limite pagina-explore mon-cabeca">{c.cabecalho_secao(base, "monitor")}
<div class="atualizado"><div><span class="rot">Dados atualizados</span><span class="val">{data_texto(dados_em)}</span></div></div></section>
<section class="placar-wrap limite" aria-label="Placar geral do mapeamento"><div class="placar-head"><h2>O mapeamento em números</h2>
</div><div class="placar">{cel}</div></section>
<nav class="dashnav limite-in" aria-label="Blocos do dashboard"><span class="lab">Neste dashboard</span>
<a href="#mapa-principal">Mapa</a><a href="#bloco-geografia">Mapas temáticos</a><a href="#bloco-lojas">Lojas físicas</a><a href="#bloco-feiras">Feiras</a><a href="#bloco-comparativas">Comparações</a></nav>
<div class="limite">{mapa_html}</div>
<div class="dash limite">
{viz(base, "densidade", "Densidade de lojas", "", dens, "s6", "bloco-geografia")}
{viz(base, "lojas-milhao", "Lojas por milhão de habitantes", "", prop_map, "s6")}
{viz(base, "lojas-uf", "Lojas por estado", "Lojas físicas mapeadas", barras_uf("lojas"), "s6 grupo", "bloco-lojas")}
{viz(base, "lojas-cidade", "Lojas por cidade", "Lojas físicas mapeadas", barras_mun("lojas"), "s6 grupo")}
{viz(base, "lojas-milhao", "Lojas por milhão de habitantes", "Estados com maior concentração de lojas físicas mapeadas em relação à população", milhao_html + milhao_tab, "s6")}
{viz(base, "enderecos", "Endereços com mais lojas", "Endereços que concentram mais de uma loja de discos, como galerias e centros comerciais", end_html, "s6 viz-end")}
{viz(base, "feiras-uf", "Feiras por estado", "Distribuição das feiras mapeadas", barras_uf("feiras"), "s6 grupo", "bloco-feiras")}
{viz(base, "feiras-cidade", "Feiras por cidade", "Distribuição das feiras mapeadas", barras_mun("feiras"), "s6 grupo")}
{viz(base, "fisicas-online", "Lojas físicas × online", f"Participação no total de {fmt(tot_lojas)} lojas mapeadas", comp, "s12 grupo", "bloco-comparativas")}
{viz(base, "dispersao", "Lojas × feiras por estado", "Cada ponto representa um estado. Quanto mais à direita, maior o número de lojas. Quanto mais acima, maior o número de feiras. Escalas ajustadas para melhor distribuição visual.", scatter, "s12")}
{viz(base, "rankings", "Top 5 por categoria", "", rank, "s12")}
<section class="catalogo-band" aria-label="Fontes e metodologia"><div class="acessos acessos-um">
<a href="{base}monitor/metodologia/"><span>Fontes e metodologia</span><span class="seta" aria-hidden="true">→</span></a></div></section>
</div>
<p class="fonte-geral limite">Fonte: Mapeamento do Circuito do Vinil BR · população: {e(d["fonte_pop"])}</p>
</div>"""
    gravar("monitor/index.html", corpo, titulo="Monitor · Circuito do Vinil BR", descricao=textos.texto("monitor"),
           ativo="monitor", js_extra=["monitor.js"])

    publico = {"calor": d["calor"], "municipios_lojas": d["mun_lojas"], "circulos": d["circulos"], "dados_em": dados_em.isoformat(timespec="minutes")}
    with open(os.path.join(saida, "dados", "monitor.json"), "w", encoding="utf-8") as f:
        json.dump(publico, f, ensure_ascii=False, separators=(",", ":"))
    return d, {"impressao": h, "dados_em": dados_em.isoformat(timespec="minutes"), "motivo": motivo}
