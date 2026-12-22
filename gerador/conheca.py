"""Conheça: capa e listagens das seis categorias (operação 3.4), conforme o Conheça v1.6 e a avaliação técnica de 11/12/2026.

- /conheca/: cartão das lojas físicas, atalhos para as outras cinco categorias com totais, lojas em destaque
  (rodízio diário de três lojas de estados diferentes) e nota dos endereços próprios.
- /lojas/, /lojas-online/, /bares-de-escuta/, /organizadores/, /leiloes/, /fabricantes/: cabeçalho da categoria,
  números calculados (registros, municípios e UFs), abas das categorias, nota, cartões de classificação dos bares,
  filtros (busca, UF, município, classificação), Lista ou Mapa, etiquetas, contagem, agrupamento por município,
  "Carregar mais registros" de 20 em 20 e Perto de mim (só lojas físicas e bares, só pontos exatos).
- Os primeiros registros vêm prontos no HTML; o restante sai de um arquivo de dados por categoria.
- Estado no endereço: ?q=&uf=&cidade=&classe=&modo=.
"""
import datetime
import html
import json
import os

import componentes as c
import textos
import fichas_conheca as fc

e = html.escape
LOTE = 20
CATS = [  # aba, chave do mapa, rótulo, singular, plural, verbo, descrição, nota
    ("Lojas", "lojas", "Lojas físicas", "loja física", "lojas físicas", "mapeadas",
     "Lojas de discos cidade a cidade, com endereço quando conferido e página própria para cada estabelecimento.",
     "A categoria de maior peso do mapeamento. Busque pelo nome, filtre por unidade da Federação e município, ou encontre lojas perto de você. No mapa, pontos de localização exata e círculos por município aparecem juntos."),
    ("Lojas Online", "online", "Lojas online", "loja online", "lojas online", "mapeadas",
     "Lojas sem endereço de visita, preservadas no mapa pelo município de origem.",
     "Lojas que vendem pela internet, sem endereço aberto à visitação. Na lista e no mapa, cada uma aparece pelo município de origem."),
    ("Bares de Escuta", "bares", "Bares de escuta", "bar de escuta", "bares de escuta", "mapeados",
     "Onde ouvir discos com calma, com a classificação editorial de cada casa na listagem e na ficha.",
     "Três classificações editoriais: Listening Bars, Hi-Fi Bars/Cafés e Vinyl Spots. Filtre pela classificação, pela unidade da Federação e pelo município. No mapa, pontos de localização exata e círculos por município aparecem juntos."),
    ("Organizadores", "organizadores", "Organizadores", "organizador", "organizadores", "mapeados",
     "Quem realiza as feiras de discos, com as edições relacionadas quando cadastradas.",
     "Quem faz as feiras de discos acontecerem. A ficha de cada organizador mostra as feiras ligadas a ele, com caminho para a agenda do Explore."),
    ("Leiloes", "leiloes", "Leilões", "plataforma de leilões", "plataformas de leilões", "mapeadas",
     "Diretório de plataformas e sites responsáveis pela realização de leilões de discos.",
     "Plataformas que realizam leilões de discos, cada uma com sua ficha e acesso ao site oficial."),
    ("Fabricantes", "fabricantes", "Fabricantes", "fabricante", "fabricantes", "mapeados",
     "Prensagem e fabricação de discos de vinil no Brasil, por município.",
     "Fábricas e prensas de discos de vinil no Brasil, com o tipo de fabricação na ficha de cada uma. No mapa, cada fabricante aparece pelo município."),
]
CLASSES_BAR = [  # valor na planilha, título do cartão, descrição
    ("Listening Bar", "Listening Bars", "Música como protagonista, com curadoria e ambiente dedicado à escuta."),
    ("Hi-Fi Bar/Café", "Hi-Fi Bars/Cafés", "Sistema de alta fidelidade como parte essencial da experiência."),
    ("Vinyl Spot", "Vinyl Spots", "Vinil presente regularmente na programação ou na identidade musical da casa."),
]
NOTAS = {  # caixa explicativa só onde acrescenta informação ao texto da categoria
    "Leiloes": "<b>Catálogos e lances.</b> Consulte as datas, os catálogos e as condições de participação diretamente no site de cada plataforma.",
}
COM_PONTO = {"Lojas", "Bares de Escuta"}


def uf_de(r):
    return r.get("UF") or r.get("Estado", "")


def ordenar(lista):
    return sorted(lista, key=lambda r: (c.slug(r.get("Cidade")), uf_de(r), c.slug(r.get("Nome"))))


def registro_json(aba, chave, r):
    item = {"u": r["_url"], "n": r.get("Nome", ""), "c": r.get("Cidade", ""), "uf": uf_de(r), "m": r.get("_ibge"), "k": chave}
    if aba in COM_PONTO and r.get("Endereço"):
        item["e"] = r["Endereço"]
    ig = c.instagram_url(r.get("Instagram"))
    if ig:
        item["i"] = ig
    if aba == "Lojas Online" and c.site_url(r.get("Site")):
        item["s"] = c.site_url(r.get("Site"))
    if aba == "Bares de Escuta" and r.get("Tipo"):
        item["t"] = r["Tipo"]
    pt = fc.coordenadas(aba, r)
    if pt:
        item["la"], item["lo"] = pt
    return item


def lista_agrupada(base, aba, regs, contagem_mun):
    """Linhas agrupadas por município, como no protótipo (cabeçalho do município com a contagem)."""
    partes, atual = [], None
    for r in regs:
        k = r.get("_ibge")
        if k != atual:
            if atual is not None:
                partes.append("</div>")
            atual = k
            n = contagem_mun.get(k, 0)
            partes.append(f'<div class="group-head"><h3>{e(r.get("Cidade", ""))}, {e(uf_de(r))}</h3><span>{n} {"registro" if n == 1 else "registros"}</span></div><div class="rows">')
        partes.append(c.linha_registro(base, aba, r))
    if atual is not None:
        partes.append("</div>")
    return "".join(partes)


def ciclo_destaques(lojas, n=3):
    """Rodízio das lojas em destaque: a cada dia, três lojas de estados diferentes.
    O estado com mais lojas (hoje SP, 259 de 562) não cabe num ciclo sem repetição em que todo dia tenha três estados:
    cada loja dele aparece uma vez por ciclo, e as lojas dos demais estados completam os trios, repetindo-se quando
    necessário (decisão pendente, ver nota da operação 3.4). Sem estado dominante, nenhuma loja se repete no ciclo."""
    por_uf = {}
    for r in sorted(lojas, key=lambda r: (uf_de(r), c.slug(r.get("Nome")))):
        por_uf.setdefault(uf_de(r), []).append(r)
    if len(por_uf) < n:
        fila = [r for u in sorted(por_uf) for r in por_uf[u]]
        return [fila[i:i + n] for i in range(0, len(fila), n)]
    maior = max(por_uf, key=lambda u: (len(por_uf[u]), u))
    S = por_uf[maior]
    # Demais estados espalhados de modo uniforme ao longo da fila, para lojas vizinhas serem de estados diferentes
    O = sorted((r for u in por_uf if u != maior for r in por_uf[u]),
               key=lambda r: ((por_uf[uf_de(r)].index(r) + 0.5) / len(por_uf[uf_de(r)]), uf_de(r)))
    T = max(len(S), -(-len(O) // (n - 1)))
    grupos = []
    j = 0
    for i in range(T):
        grupo, usados = [S[i % len(S)]], {maior}
        for t in range(n - 1):
            p = j + t
            k = p
            while uf_de(O[k % len(O)]) in usados and k - p < len(O):
                k += 1
            if k != p:  # troca de lugar para não perder a loja pulada
                O[p % len(O)], O[k % len(O)] = O[k % len(O)], O[p % len(O)]
            grupo.append(O[p % len(O)])
            usados.add(uf_de(O[p % len(O)]))
        grupos.append(grupo)
        j += n - 1
    return grupos


N_DESTAQUES = 4
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def destaques_do_dia(lojas, hoje):
    """Fonte única das lojas em destaque (revisão 10 da 4.4), usada pela homepage e pela capa do Conheça: mesmo
    rodízio da operação 3.4 (opção A), agora com quatro lojas de estados diferentes por dia. Com cidade escolhida,
    as duas páginas usam a mesma rotina no navegador (CircuitoDestaquesCidade, em circuito.js)."""
    grupos = ciclo_destaques(lojas, n=N_DESTAQUES)
    dia = (hoje - datetime.date(2026, 1, 1)).days
    return grupos, (grupos[dia % len(grupos)] if grupos else [])


def data_extenso(dt):
    return f'{"1º" if dt.day == 1 else dt.day} de {MESES[dt.month - 1]} de {dt.year}'


def gerar(registros, tabela_ibge, hoje, base, saida, gravar, dados_em=None):
    dia = (hoje - datetime.date(2026, 1, 1)).days
    totais = {}
    os.makedirs(os.path.join(saida, "dados", "conheca"), exist_ok=True)
    for aba, chave, rot, sing, plur, verbo, desc, nota in CATS:
        regs = ordenar(registros.get(aba, []))
        mun = {}
        for r in regs:
            mun[r.get("_ibge")] = mun.get(r.get("_ibge"), 0) + 1
        ufs = {uf_de(r) for r in regs}
        totais[aba] = {"n": len(regs), "municipios": len(mun), "ufs": len(ufs)}
        sem_ponto = {}
        for r in regs:
            if not fc.coordenadas(aba, r):
                sem_ponto[r.get("_ibge")] = sem_ponto.get(r.get("_ibge"), 0) + 1
        municipios = {str(k): [tabela_ibge[k]["municipio"], tabela_ibge[k]["uf"], tabela_ibge[k]["lat"], tabela_ibge[k]["lng"]] for k in mun if k in tabela_ibge}
        dados = {"meta": {"aba": aba, "chave": chave, "singular": sing, "plural": plur, "rotulo": rot, "perto": aba in COM_PONTO, "ordenado": "ordenada" if verbo == "mapeadas" else "ordenado", "ordenados": "ordenadas" if verbo == "mapeadas" else "ordenados",
                          "escala": max((v for k, v in sem_ponto.items()), default=1), "hoje": hoje.isoformat()},
                 "municipios": municipios, "registros": [registro_json(aba, chave, r) for r in regs]}
        rota = c.ROTA_CATEGORIA[aba]
        with open(os.path.join(saida, "dados", "conheca", rota + ".json"), "w", encoding="utf-8") as fp:
            json.dump(dados, fp, ensure_ascii=False, separators=(",", ":"))

    def abas_html(atual):
        return '<div class="cat-tabs" role="tablist" aria-label="Categorias do Conheça">' + "".join(
            f'<a role="tab" href="{base}{c.ROTA_CATEGORIA[a]}/" aria-selected="{"true" if a == atual else "false"}">{r}<span class="cnt">{totais[a]["n"]}</span></a>'
            for a, _, r, *_ in CATS) + "</div>"

    for aba, chave, rot, sing, plur, verbo, desc, nota in CATS:
        regs = ordenar(registros.get(aba, []))
        t = totais[aba]
        mun = {}
        for r in regs:
            mun[r.get("_ibge")] = mun.get(r.get("_ibge"), 0) + 1
        stats = (f'<div class="stats" aria-label="Dimensão da categoria">'
                 f'<div class="stat"><b>{t["n"]}</b><span>{e(plur)} {verbo} no Circuito</span></div>'
                 f'<div class="stat"><b>{t["municipios"]}</b><span>{"município" if t["municipios"] == 1 else "municípios"}</span></div>'
                 f'<div class="stat"><b>{t["ufs"]}</b><span>{"unidade" if t["ufs"] == 1 else "unidades"} da Federação</span></div></div>')
        extras = ""
        if aba == "Bares de Escuta":
            extras = '<div class="class-grid" role="group" aria-label="Classificações dos bares de escuta">' + "".join(
                f'<button type="button" class="class-card" data-classe="{e(v)}" aria-pressed="false"><h3>{e(titulo)}</h3><p>{e(d)}</p>'
                f'<span class="act">Filtrar · {sum(1 for r in regs if r.get("Tipo") == v)} {"registro" if sum(1 for r in regs if r.get("Tipo") == v) == 1 else "registros"}</span></button>'
                for v, titulo, d in CLASSES_BAR) + "</div>"
        elif aba in NOTAS:
            extras = f'<div class="note-banner"><p>{NOTAS[aba]}</p></div>'
        ufs = sorted({uf_de(r) for r in regs})
        campo_classe = ('<div class="field"><label for="fclasse">Classificação</label><select id="fclasse" name="classe"><option value="">Todas</option>'
                        + "".join(f'<option value="{e(v)}">{e(titulo)}</option>' for v, titulo, _ in CLASSES_BAR) + "</select></div>") if aba == "Bares de Escuta" else ""
        perto = '<button class="btn red near-btn" type="button" data-perto-conheca aria-pressed="false">◎ Perto de mim</button>' if aba in COM_PONTO else ""
        primeiras = lista_agrupada(base, aba, regs[:LOTE], mun)
        mais = (f'<div class="load-more"><button class="btn ghost" type="button" data-carregar>Carregar mais registros</button>'
                f'<span class="shown">Mostrando {min(LOTE, len(regs))} de {len(regs)} registros</span></div>') if len(regs) > LOTE else ""
        vazio = c.estado_vazio(base, "Nenhum registro encontrado", f"Nenhum registro de {rot.lower()} corresponde aos filtros aplicados. Ajuste a busca, a unidade da Federação ou o município, ou limpe todos os filtros.", [("Limpar todos os filtros", c.ROTA_CATEGORIA[aba] + "/")])
        rota = c.ROTA_CATEGORIA[aba]
        corpo = f"""<div class="limite pagina-explore" data-conheca data-rota="{rota}">
{c.trilha(base, [("Início", ""), ("Conheça", "conheca/"), (rot, None)])}
<div class="page-head"><div><p class="kicker">02 CONHEÇA</p><h1>{e(rot)}</h1></div><p class="desc">{e(desc)}</p></div>
{stats}
{abas_html(aba)}
<p class="cat-note">{e(nota)}</p>
{extras}
<div class="filters"><form class="filters-grid{" has-extra" if campo_classe else ""}" role="search" onsubmit="return false">
<div class="field search-field"><label for="fq">Buscar pelo nome</label><input id="fq" name="q" type="search" placeholder="{"Nome, cidade ou classificação" if aba == "Bares de Escuta" else "Nome ou cidade"}" autocomplete="off"></div>
<div class="field"><label for="fuf">Unidade da Federação</label><select id="fuf" name="uf"><option value="">Todas</option>{"".join(f'<option value="{u}">{u}</option>' for u in ufs)}</select></div>
<div class="field"><label for="fcidade">Município</label><select id="fcidade" name="cidade"><option value="">Todos</option></select></div>
{campo_classe}
<div class="mode-toggle" role="group" aria-label="Alternar visualização"><button type="button" data-modo="lista" aria-pressed="true">Lista</button><button type="button" data-modo="mapa" aria-pressed="false">Mapa</button></div>
</form>
<div class="results-bar"><span class="results-count" aria-live="polite" data-contagem><b>{len(regs)}</b> {e(sing if len(regs) == 1 else plur)}</span><span class="chips" data-chips></span>{perto}</div>
<div class="near-panel" data-painel-perto hidden><p><b>Perto de mim</b> considera só {e(plur)} com localização confiável, com ordenação pela distância. Sem acesso à localização do aparelho, escolha um município de referência.</p>
<div class="field"><label for="fref">Município de referência</label><select id="fref"></select></div>
<button class="btn" type="button" data-perto-aplicar>Ordenar por distância</button><button class="btn ghost" type="button" data-perto-cancelar>Cancelar</button></div>
<p class="perto-fora" data-perto-fora hidden></p>
</div>
<div class="list-wrap" data-lista><div data-linhas>{primeiras}</div>{mais}</div>
<div class="list-wrap" data-vazio hidden>{vazio}</div>
<div class="explore-mapa" data-area-mapa hidden>{c.bloco_mapa("conheca", [chave], titulo="Mapa de " + rot.lower())}</div>
</div>"""
        gravar(f"{rota}/index.html", corpo, titulo=f"{rot} · Conheça · Circuito do Vinil BR",
               descricao=f"{desc} {t['n']} registros em {t['municipios']} municípios e {t['ufs']} unidades da Federação.", ativo="conheca", js_extra=["conheca.js"])

    # Capa
    lojas = registros.get("Lojas", [])
    trios, trio = destaques_do_dia(lojas, hoje)
    n_lojas, n_ufs = totais["Lojas"]["n"], totais["Lojas"]["ufs"]
    atualizacao = f'<p class="period">Última atualização<br>{data_extenso(dados_em)}</p>' if dados_em else ""
    links = "".join(
        f'<a href="{base}{c.ROTA_CATEGORIA[a]}/"><span>{e(rot)}<small>{e(desc)}</small></span><span class="tot">{totais[a]["n"]}</span><span class="go" aria-hidden="true">→</span></a>'
        for a, _, rot, _, _, _, desc, _ in CATS[1:])
    corpo = f"""<div class="limite pagina-explore" data-capa-conheca>
{c.cabecalho_secao(base, "conheca")}
<div class="capa-grid"><div class="destaque-card">
<h2>Lojas mapeadas<br>em todo o Brasil</h2>
{atualizacao}
<p class="count count-lojas"><b>{n_lojas}<span>{"loja" if n_lojas == 1 else "lojas"}</span></b><span class="linha">em {n_ufs} {"unidade" if n_ufs == 1 else "unidades"} da Federação</span></p>
<a class="btn" href="{base}lojas/">Ver todas →</a>
<div class="cat-links">{links}</div></div>
<div><div class="subhead"><h2>Lojas em destaque</h2><span class="scope" data-escopo-destaque>Brasil todo</span><a class="linkbtn" href="{base}lojas/">Ver todas →</a></div>
<div class="rows" data-destaques>{"".join(c.linha_registro(base, "Lojas", r) for r in trio)}</div>
<div class="note-banner"><p><b>Cada categoria tem endereço próprio.</b> Lojas físicas, lojas online, bares de escuta, organizadores, leilões e fabricantes podem ser acessados diretamente, compartilhados e encontrados pelos mecanismos de busca.</p>
<a class="btn ghost" href="{base}lojas/">Começar pelas lojas</a></div>
</div></div></div>"""
    gravar("conheca/index.html", corpo, titulo="Conheça · Circuito do Vinil BR",
           descricao="Lojas de discos, lojas online, bares de escuta, organizadores de feiras, leilões e fabricantes de vinil no Brasil.",
           ativo="conheca", js_extra=["conheca.js"])
    return {"totais": totais, "trios": len(trios), "trio_hoje": [(r.get("Nome"), uf_de(r)) for r in trio],
            "trios_distintos": sum(1 for t in trios if len({uf_de(r) for r in t}) == len(t))}
