"""Explore: página principal e listagens de feiras (operação 3.3), conforme o Explore v1.1 e a avaliação técnica de 11/12/2026.

- /feiras/: Agenda do Fim de Semana, destaques, nota das recorrentes e acervo em quatro abas
  (Próximas, Recorrentes, Previstas, Realizadas), com busca, UF, município, período, Lista ou Mapa,
  etiquetas removíveis, contagem e "Carregar mais feiras" de 20 em 20.
- A aba Próximas vem pronta no HTML; os dados das abas saem em dois arquivos: agenda (próximas, recorrentes
  e previstas) e realizadas, este carregado só quando a aba é aberta.
- Estado no endereço: ?aba=&q=&uf=&cidade=&periodo=&modo=.
- Fim de semana: quinta a domingo, mais a segunda-feira quando for feriado nacional (calendário em
  dados/feriados-nacionais.json). Recorrentes ficam fora da contagem.
- Destaques: até três próximas marcadas na coluna Destaque; sem marcação, as próximas em ordem cronológica.
- Arquivo de realizadas por ano: /feiras/realizadas/AAAA/.
"""
import datetime
import html
import json
import os

import componentes as c
import textos
import fichas_feiras as ff

e = html.escape
MESES = ff.MESES
TABS = [
    ("proximas", "Próximas", "Feiras com data confirmada, em ordem cronológica crescente. É a agenda para planejar o próximo garimpo."),
    ("recorrentes", "Recorrentes", "Feiras que acontecem com periodicidade própria, fora da contagem das feiras pontuais da agenda do fim de semana."),
    ("previstas", "Previstas", "Próximas edições aguardadas, ainda sem data confirmada pelo organizador."),
    ("realizadas", "Realizadas", "Acervo histórico do Circuito, em ordem cronológica decrescente, incluindo edições adiadas e canceladas."),
]
ABA_DA_SITUACAO = {"proxima": "proximas", "recorrente": "recorrentes", "prevista": "previstas", "realizada": "realizadas"}


def feriados(raiz):
    with open(os.path.join(raiz, "dados", "feriados-nacionais.json"), encoding="utf-8") as f:
        return {datetime.date.fromisoformat(d) for d in json.load(f)["datas"]}


def bloco_fim_de_semana(hoje, fer):
    """Dias da agenda do fim de semana: quinta a domingo, mais a segunda se for feriado nacional.
    Se hoje estiver dentro de um bloco, é esse; senão, o próximo."""
    def bloco(quinta):
        dias = [quinta + datetime.timedelta(days=i) for i in range(4)]
        seg = quinta + datetime.timedelta(days=4)
        if seg in fer:
            dias.append(seg)
        return dias
    quinta = hoje - datetime.timedelta(days=(hoje.weekday() - 3) % 7)
    b = bloco(quinta)
    if hoje in b:
        return b
    return bloco(quinta + datetime.timedelta(days=7))


def texto_periodo(dias):
    a, b = dias[0], dias[-1]
    if a.month == b.month:
        return f"{a.day} a {b.day} de {MESES[b.month - 1]} de {b.year}"
    if a.year == b.year:
        return f"{a.day} de {MESES[a.month - 1]} a {b.day} de {MESES[b.month - 1]} de {b.year}"
    return f"{a.day} de {MESES[a.month - 1]} de {a.year} a {b.day} de {MESES[b.month - 1]} de {b.year}"


def curto(d):
    return f"{d.day}/{d.month:02d}"


def periodos(hoje, fds, feiras_aba, aba):
    """Opções de período, calculadas pela data (nunca fixas)."""
    if aba == "proximas":
        seg = fds[-1] + datetime.timedelta(days=(7 - fds[-1].weekday()) % 7 or 7)  # segunda seguinte ao bloco
        dom = seg + datetime.timedelta(days=6)
        ops = [["fds", f"Este fim de semana, {curto(fds[0])} a {curto(fds[-1])}", fds[0].isoformat(), fds[-1].isoformat()],
               ["semana", f"Semana seguinte, {curto(seg)} a {curto(dom)}", seg.isoformat(), dom.isoformat()]]
        meses = sorted({f["d"][:7] for f in feiras_aba if f.get("d")})
        ops += [[m, f"{MESES[int(m[5:]) - 1].capitalize()} de {m[:4]}", m + "-01", m + "-31"] for m in meses]
        return ops
    if aba == "realizadas":
        anos = sorted({f["d"][:4] for f in feiras_aba if f.get("d")}, reverse=True)
        meses = sorted({f["d"][:7] for f in feiras_aba if f.get("d")}, reverse=True)
        ops = []
        for a in anos:
            ops.append([a, a, a + "-01-01", a + "-12-31"])
            ops += [[m, f"{MESES[int(m[5:]) - 1].capitalize()} de {m[:4]}", m + "-01", m + "-31"] for m in meses if m[:4] == a]
        return ops
    return None


def registro_json(f, s):
    """Só campos da allowlist já publicados nas fichas; o código IBGE e o endereço da ficha para os filtros e o mapa."""
    item = {"u": f["_url"], "n": f.get("Nome do Evento", ""), "c": f.get("Cidade", ""), "uf": f.get("Estado", ""),
            "m": f.get("_ibge"), "s": s}
    for chave, campo in (("d", "Data"), ("l", "Local"), ("o", "Organizador")):
        if f.get(campo):
            item[chave] = f[campo][:10] if chave == "d" else f[campo]
    if str(f.get("Destaque", "")).strip().lower() == "sim":
        item["x"] = 1
    return item


def gerar(registros, tabela_ibge, hoje, base, raiz, saida, gravar):
    feiras = registros["Feiras"]
    fer = feriados(raiz)
    fds = bloco_fim_de_semana(hoje, fer)
    sit = {id(f): ff.situacao(f, hoje) for f in feiras}
    por_aba = {k: [] for k, _, _ in TABS}
    for f in feiras:
        por_aba[ABA_DA_SITUACAO[sit[id(f)]]].append(f)
    por_aba["proximas"].sort(key=lambda f: (f.get("Data", ""), f.get("Nome do Evento", "")))
    por_aba["realizadas"].sort(key=lambda f: f.get("Data", ""), reverse=True)
    for k in ("recorrentes", "previstas"):
        por_aba[k].sort(key=lambda f: (f.get("Cidade", ""), f.get("Nome do Evento", "")))

    js = {k: [registro_json(f, sit[id(f)]) for f in lista] for k, lista in por_aba.items()}
    usados = {f.get("_ibge") for f in feiras if f.get("_ibge")}
    municipios = {str(k): [tabela_ibge[k]["municipio"], tabela_ibge[k]["uf"], tabela_ibge[k]["lat"], tabela_ibge[k]["lng"]] for k in usados if k in tabela_ibge}
    escala = {}
    for k, lista in por_aba.items():
        cont = {}
        for f in lista:
            cont[f.get("_ibge")] = cont.get(f.get("_ibge"), 0) + 1
        escala[k] = max(cont.values(), default=1)
    meta = {"hoje": hoje.isoformat(), "fds": [fds[0].isoformat(), fds[-1].isoformat()],
            "periodos": {k: periodos(hoje, fds, js[k], k) for k, _, _ in TABS}, "escala": escala,
            "contagem": {k: len(v) for k, v in por_aba.items()}, "abas": [[k, r, n] for k, r, n in TABS],
            "exatas": 0}  # nenhuma feira tem coordenadas na planilha hoje: Perto de mim fica oculto
    os.makedirs(os.path.join(saida, "dados"), exist_ok=True)
    with open(os.path.join(saida, "dados", "feiras-agenda.json"), "w", encoding="utf-8") as fp:
        json.dump({"meta": meta, "municipios": municipios, "proximas": js["proximas"], "recorrentes": js["recorrentes"],
                   "previstas": js["previstas"]}, fp, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(saida, "dados", "feiras-realizadas.json"), "w", encoding="utf-8") as fp:
        json.dump({"realizadas": js["realizadas"]}, fp, ensure_ascii=False, separators=(",", ":"))

    # Agenda do fim de semana
    no_fds = [f for f in por_aba["proximas"] if fds[0].isoformat() <= f.get("Data", "")[:10] <= fds[-1].isoformat()]
    ufs_fds = {f.get("Estado") for f in no_fds}
    marcadas = [f for f in por_aba["proximas"] if str(f.get("Destaque", "")).strip().lower() == "sim"][:3]
    destaques, editorial = (marcadas, True) if marcadas else (por_aba["proximas"][:3], False)
    rec_nomes = [f.get("Nome do Evento", "") for f in por_aba["recorrentes"]]
    if rec_nomes:
        lista_rec = ", ".join(rec_nomes[:5]) + (" e outras feiras" if len(rec_nomes) > 5 else "")
        nota_rec = (f'<div class="recorr-note"><p><b>Feiras recorrentes ficam fora desta contagem.</b> {e(lista_rec)} '
                    f'{"têm" if len(rec_nomes) > 1 else "tem"} aba separada no acervo.</p>'
                    f'<a class="btn ghost" href="{base}feiras/?aba=recorrentes#acervo">Ver recorrentes</a></div>')
    else:
        nota_rec = ""
    n_fds = len(no_fds)
    link_fds = f"{base}feiras/?aba=proximas&amp;periodo=fds#acervo"
    agenda = f"""<section class="agenda" aria-label="Agenda do Final de Semana"><div class="explore-grid">
<div class="agenda-card"><h2>Agenda do Final<br>de Semana</h2>
<p class="period">{e(texto_periodo(fds))}</p>
<p class="count"><b>{n_fds}<span>{"feira" if n_fds == 1 else "feiras"}</span></b><span class="linha">em {len(ufs_fds)} {"unidade" if len(ufs_fds) == 1 else "unidades"} da Federação</span></p>
<a class="btn" href="{link_fds}">Programação completa →</a>
<div class="agenda-links">
<a href="{base}feiras/?aba=proximas#acervo">Feiras próximas <span aria-hidden="true">→</span></a>
<a href="{base}feiras/?aba=recorrentes#acervo">Feiras recorrentes <span aria-hidden="true">→</span></a>
<a href="{base}feiras/?aba=previstas#acervo">Feiras previstas <span aria-hidden="true">→</span></a>
<a href="{base}feiras/?aba=realizadas#acervo">Feiras realizadas <span aria-hidden="true">→</span></a>
</div></div>
<div><div class="subhead"><h2>{"Destaques da redação" if editorial else "Próximas feiras"}</h2><span class="scope">{"seleção editorial · Brasil todo" if editorial else "Brasil todo"}</span><a class="linkbtn" href="{link_fds}">Todas as {n_fds} {"feira" if n_fds == 1 else "feiras"} →</a></div>
<div class="rows">{"".join(c.linha_feira(base, f, situacao=sit[id(f)], destaque=editorial) for f in destaques)}</div>
{nota_rec}
</div></div></section>"""

    # Acervo: aba Próximas pronta no HTML (20 primeiras); o restante é montado pelo navegador
    prox = por_aba["proximas"]
    tabs = "".join(f'<a role="tab" href="{base}feiras/?aba={k}#acervo" data-aba="{k}" aria-selected="{"true" if k == "proximas" else "false"}">{r}<span class="cnt">{len(por_aba[k])}</span></a>'
                   for k, r, _ in TABS)
    ufs = sorted({f.get("Estado") for f in prox})
    linhas = "".join(c.linha_feira(base, f, situacao="proxima") for f in prox[:20])
    mais = (f'<div class="load-more"><button class="btn ghost" type="button" data-carregar>Carregar mais feiras</button>'
            f'<span class="shown">Mostrando {min(20, len(prox))} de {len(prox)} registros</span></div>') if len(prox) > 20 else ""
    vazio = c.estado_vazio(base, "Nenhuma feira encontrada", "Nenhum registro desta aba corresponde aos filtros aplicados. Ajuste a busca, a unidade da Federação ou o município, ou limpe todos os filtros.", [("Limpar todos os filtros", "feiras/?aba=proximas#acervo")])
    anos = sorted({f.get("Data", "")[:4] for f in por_aba["realizadas"] if f.get("Data")}, reverse=True)
    arquivo = ('<p class="tab-arquivo" data-so-aba="realizadas" hidden>Arquivo por ano: '
               + " · ".join(f'<a href="{base}feiras/realizadas/{a}/">{a}</a>' for a in anos) + "</p>") if anos else ""
    acervo = f"""<section id="acervo" aria-label="Acervo de feiras" data-explore>
<div class="acervo-head"><h2>Acervo de feiras</h2><p class="desc">Agenda futura e histórico do mapeamento, com busca, filtros por unidade da Federação, município e período, em lista ou no mapa.</p></div>
<div class="tabs" role="tablist" aria-label="Situação das feiras">{tabs}</div>
<p class="tab-note" data-nota-aba>{e(TABS[0][2])}</p>{arquivo}
<div class="filters"><form class="filters-grid" role="search" data-filtros onsubmit="return false">
<div class="field search-field"><label for="fq">Buscar pelo nome da feira</label><input id="fq" name="q" type="search" placeholder="Nome, cidade ou organizador" autocomplete="off"></div>
<div class="field"><label for="fuf">Unidade da Federação</label><select id="fuf" name="uf"><option value="">Todas</option>{"".join(f'<option value="{u}">{u}</option>' for u in ufs)}</select></div>
<div class="field"><label for="fcidade">Município</label><select id="fcidade" name="cidade"><option value="">Todos</option></select></div>
<div class="field periodo-field"><label for="fperiodo">Período</label><select id="fperiodo" name="periodo"><option value="">Todos os períodos</option></select></div>
<div class="mode-toggle" role="group" aria-label="Alternar visualização"><button type="button" data-modo="lista" aria-pressed="true">Lista</button><button type="button" data-modo="mapa" aria-pressed="false">Mapa</button></div>
</form>
<div class="results-bar"><span class="results-count" aria-live="polite" data-contagem><b>{len(prox)}</b> {"feira" if len(prox) == 1 else "feiras"} · próximas</span><span class="chips" data-chips></span><button class="btn red near-btn" type="button" data-perto-feiras hidden>◎ Perto de mim</button></div>
</div>
<div class="list-wrap" data-lista><div class="rows" data-linhas>{linhas}</div>{mais}</div>
<div class="list-wrap" data-vazio hidden>{vazio}</div>
<div class="explore-mapa" data-area-mapa hidden>{c.bloco_mapa("explore", ["feiras"], titulo="Mapa das feiras")}</div>
</section>"""

    corpo = f"""<div class="limite pagina-explore">
{c.cabecalho_secao(base, "explore")}
{agenda}
{acervo}
</div>"""
    gravar("feiras/index.html", corpo, titulo="Feiras de vinil · Explore · Circuito do Vinil BR",
           descricao="Agenda do fim de semana e acervo de feiras de discos de vinil em todo o Brasil, com busca, filtros e mapa.",
           ativo="explore", js_extra=["explore.js"])

    # Arquivo de realizadas por ano
    for a in anos:
        do_ano = [f for f in por_aba["realizadas"] if f.get("Data", "").startswith(a)]
        blocos = []
        for m in sorted({f["Data"][5:7] for f in do_ano}, reverse=True):
            fs = [f for f in do_ano if f["Data"][5:7] == m]
            blocos.append(f'<section class="related"><div class="subhead"><h2>{MESES[int(m) - 1].capitalize()} de {a}</h2>'
                          f'<span class="scope">{len(fs)} {"feira" if len(fs) == 1 else "feiras"}</span></div>'
                          f'<div class="rows">{"".join(c.linha_feira(base, f, situacao="realizada") for f in fs)}</div></section>')
        corpo_a = f"""<div class="limite pagina-explore">
{c.trilha(base, [("Início", ""), ("Explore", "feiras/"), ("Feiras de vinil", "feiras/"), (f"Realizadas em {a}", None)])}
<div class="page-head"><div><p class="kicker">01 EXPLORE · ACERVO</p><h1>Feiras realizadas em {a}</h1></div>
<p class="desc"><b>{len(do_ano)} {"feira" if len(do_ano) == 1 else "feiras"}</b> do acervo histórico do Circuito, em ordem cronológica decrescente. Para buscar e filtrar, use o <a href="{base}feiras/?aba=realizadas#acervo">acervo de feiras</a>.</p></div>
{"".join(blocos)}
</div>"""
        gravar(f"feiras/realizadas/{a}/index.html", corpo_a, titulo=f"Feiras realizadas em {a} · Explore · Circuito do Vinil BR",
               descricao=f"Acervo das feiras de discos de vinil realizadas em {a}, cadastradas no Circuito do Vinil BR.", ativo="explore")

    return {"abas": {k: len(v) for k, v in por_aba.items()}, "fds": texto_periodo(fds), "no_fds": n_fds, "ufs_fds": len(ufs_fds),
            "destaques": len(destaques), "editorial": editorial, "anos": anos}
