"""Gerador do Circuito 2027 · operações 2.1 (gerador básico) e 2.2 (base visual).

Uso:
  No GitHub Actions:  python gerador/gerar.py            (lê a planilha-mãe pela conta de serviço)
  Teste local:        python gerador/gerar.py --xlsx arquivo.xlsx

Variáveis de ambiente:
  GOOGLE_SA_KEY, SHEET_ID   credenciais (Secrets do GitHub); nunca impressas nem gravadas
  BASE_PATH                 caminho-base do site: "/circuito-2027/" nos testes, "/" na produção
  SAIDA                     pasta do site gerado (padrão: _site)

Nesta etapa o site publicado é só uma página de teste, já com o modelo visual comum, e contagens agregadas.
Os registros impressos e o resumo mostram apenas contagens; nunca nomes, endereços ou textos da planilha.
"""
import argparse
import datetime
import html
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(__file__))
from config import ALLOWLIST, LEGADO_LEIA, ROTULOS  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUSO = datetime.timezone(datetime.timedelta(hours=-3))


LOG_ARQUIVO = os.environ.get("LOG_ARQUIVO", "")


def log(msg):
    """Imprime e guarda a mesma linha num arquivo, que também passa pela varredura."""
    print(msg, flush=True)
    if LOG_ARQUIVO:
        with open(LOG_ARQUIVO, "a", encoding="utf-8") as f:
            f.write(msg + "\n")


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[’'`´]", "", s)
    s = re.sub(r"[-.]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def municipios():
    with open(os.path.join(RAIZ, "dados", "municipios-br.json"), encoding="utf-8") as f:
        base = json.load(f)
    tabela = {}
    for codigo, nome, uf, lat, lng in base["municipios"]:
        tabela[(uf, norm(nome))] = {"codigo_ibge": codigo, "municipio": nome, "uf": uf, "lat": lat, "lng": lng}
    return tabela


def enriquecer(registros, tabela):
    """Acrescenta o código IBGE. Devolve contagens de registros sem município reconhecido, por aba."""
    sem_municipio = {}
    for aba, lista in registros.items():
        cfg = ALLOWLIST[aba]
        if "uf" not in cfg:
            continue
        faltas = 0
        for r in lista:
            chave = (r.get(cfg["uf"], "").upper(), norm(r.get(cfg["cidade"], "")))
            m = tabela.get(chave)
            if m:
                r["_ibge"] = m["codigo_ibge"]
            else:
                faltas += 1
        sem_municipio[aba] = faltas
    return sem_municipio


def conteudo_teste(resumo, com_componentes):
    """Página inicial do ambiente de testes: contagens agregadas e acesso à página de componentes."""
    e = html.escape
    linhas = "".join(
        f"<tr><td>{e(ROTULOS[aba])}</td><td class='t-dados'>{d['registros']}</td>"
        f"<td class='t-dados'>{d['municipios'] if d['municipios'] is not None else '–'}</td>"
        f"<td class='t-dados'>{d['sem_municipio'] if d['sem_municipio'] is not None else '–'}</td></tr>"
        for aba, d in resumo["abas"].items()
    )
    acesso = '<p><a class="linkbtn" href="componentes/">Página de componentes →</a></p>' if com_componentes else ""
    return f"""<section class="block limite" aria-labelledby="titulo-teste">
<div class="sec-head"><h1 id="titulo-teste"><span class="idx" aria-hidden="true">00</span>Ambiente de testes</h1>
<p class="desc">Dados gerados em <span class="t-dados">{e(resumo['gerado_em_texto'])}</span>. Página fora do Google.</p></div>
{acesso}
</section>
<section class="block tint" aria-labelledby="titulo-contagens"><div class="limite">
<div class="sec-head"><h2 id="titulo-contagens">Contagens da planilha</h2><p class="desc">Totais por categoria, calculados na geração com o código IBGE.</p></div>
<div style="overflow-x:auto"><table class="contagens"><thead><tr><th>Categoria</th><th>Registros</th><th>Municípios</th><th>Sem município reconhecido</th></tr></thead>
<tbody>{linhas}</tbody></table></div>
<style>.contagens{{border-collapse:collapse;width:min(680px,100%);background:var(--branco)}}.contagens th,.contagens td{{text-align:left;padding:10px 14px;border-bottom:1px solid var(--linha)}}.contagens th{{font-family:var(--dados);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--escuro)}}.contagens td+td,.contagens th+th{{text-align:right}}</style>
</div></section>"""


CORES = [("--preto", "#1A1A1A", "Fundo escuro, texto principal"), ("--escuro", "#2A2A2A", "Texto secundário"),
         ("--vermelho", "#D94747", "Destaques, botões e marcas"), ("--vermelho-texto", "#C83E3E", "Vermelho para texto (contraste)"),
         ("--azul", "#D3DAE2", "Faixas claras"), ("--cinza", "#888888", "Elementos gráficos"),
         ("--cinza-texto", "#6E6E6E", "Cinza para texto (contraste)"), ("--branco", "#FFFFFF", "Fundo claro")]


def conteudo_base_visual():
    """Referência da base visual aprovada na 2.2: tipografia, cores, botões e etiquetas (sem elemento novo)."""
    cores = "".join(
        f'<li style="display:flex;gap:12px;align-items:center;padding:8px 0;border-bottom:1px solid var(--linha)">'
        f'<span aria-hidden="true" style="width:44px;height:44px;flex:none;background:var({v});border:1px solid var(--linha-forte)"></span>'
        f'<span><span class="t-dados">{v} · {h}</span><br>{u}</span></li>' for v, h, u in CORES)
    return f"""<section class="block limite" aria-labelledby="titulo-componentes-pagina">
<div class="sec-head"><h1 id="titulo-componentes-pagina"><span class="idx" aria-hidden="true">2.6</span>Página de componentes</h1>
<p class="desc">Conferência dos componentes aprovados nas operações 2.2 a 2.5, com dados reais da planilha. Existe só no ambiente de desenvolvimento, fora da navegação e do Google. Cabeçalho, painéis de cidade e busca, rodapé e barra inferior do celular estão nesta própria página.</p></div>
<h2 class="t-titulo" style="font-size:25px;margin:8px 0 10px">Tipografia · referência: homepage e wireframe v2.1</h2>
<p class="t-titulo" style="font-size:clamp(34px,4vw,56px)">O maior mapeamento do <span class="r">vinil</span> no Brasil</p>
<p style="max-width:60ch;font-size:18px;line-height:1.62;color:var(--escuro)">Texto corrido em DM Sans. Dados, datas e informações complementares em <span class="t-dados">Space Mono</span>. Títulos e chamadas em Anton.</p>
<h2 class="t-titulo" style="font-size:25px;margin:28px 0 10px">Cores · referência: paleta aprovada</h2>
<ul style="list-style:none;margin:0;padding:0;max-width:520px">{cores}</ul>
<h2 class="t-titulo" style="font-size:25px;margin:28px 0 10px">Botões e etiquetas</h2>
<p><span class="tag">Etiqueta</span> <span class="tag soft">Etiqueta clara</span> <a class="btn" href="#conteudo">Botão</a> <a class="btn ghost" href="#conteudo">Botão vazado</a> <a class="btn red" href="#conteudo">Botão vermelho</a> <a class="linkbtn" href="#conteudo">Link de ação →</a></p>
</section>"""


def conteudo_componentes(base, registros, tabela_ibge):
    """Amostra dos componentes da operação 2.3 com dados reais (só campos da allowlist)."""
    import collections
    import componentes as c
    import fichas_conheca as fc
    ctx_fc = fc.preparar(registros, datetime.datetime.now(FUSO).date())

    hoje = datetime.datetime.now(FUSO).date().isoformat()
    proximas = sorted((r for r in registros["Feiras"] if r.get("Tipo") == "Proxima" and r.get("Data", "")[:10] >= hoje),
                      key=lambda r: (r["Data"], r["Nome do Evento"]))[:3]
    feiras_html = "".join(c.linha_feira(base, r, situacao="proxima") for r in proximas) or c.estado_vazio(
        base, "Nenhuma feira próxima", "Não há feiras com data futura na planilha neste momento.", [("Ver o Explore", "feiras/")])
    lojas = [r for r in registros["Lojas"] if r.get("Instagram") and r.get("Endereço")][:3]
    bar = next((r for r in registros["Bares de Escuta"] if r.get("Instagram")), registros["Bares de Escuta"][0])
    online = next((r for r in registros["Lojas Online"] if r.get("Site")), registros["Lojas Online"][0])
    org = next((r for r in registros["Organizadores"] if r.get("Bio")), registros["Organizadores"][0])

    por_uf = collections.Counter(r.get("Estado", "") for r in registros["Lojas"])
    total = sum(por_uf.values())
    linhas_uf = [(c.NOME_UF.get(uf, uf).upper(), "", n) for uf, n in sorted(por_uf.items(), key=lambda x: (-x[1], x[0]))]
    por_cidade = collections.Counter(r["_ibge"] for r in registros["Lojas"] if "_ibge" in r)
    linhas_cid = [(f"{tabela_ibge[k]['municipio']} · {tabela_ibge[k]['uf']}", "", n)
                  for k, n in sorted(por_cidade.items(), key=lambda x: (-x[1], tabela_ibge[x[0]]["municipio"]))]
    feiras_uf = collections.Counter(r.get("Estado", "") for r in registros["Feiras"])
    top5 = [(c.NOME_UF.get(uf, uf), "", str(n)) for uf, n in sorted(feiras_uf.items(), key=lambda x: (-x[1], x[0]))[:5]]

    return f"""<section class="block limite" aria-labelledby="titulo-componentes">
<div class="sec-head"><h2 id="titulo-componentes"><span class="idx" aria-hidden="true">2.3</span>Componentes de lista e ficha</h2>
<p class="desc">Amostra com dados reais da planilha. Os links das fichas ainda respondem 404: as páginas individuais entram na etapa 3. Os endereços das fichas são provisórios até a coluna de ID estável.</p></div>
{c.trilha(base, [("Início", ""), ("Conheça", "conheca/"), ("Lojas físicas", "lojas/"), (lojas[0]["Nome"] if lojas else "Loja", None)])}
<h3 class="t-titulo" style="font-size:25px;margin:28px 0 10px">Linha de feira com selo de data · referência: Explore</h3>
<div class="rows">{feiras_html}</div>
<h3 class="t-titulo" style="font-size:25px;margin:28px 0 10px">Linhas de registro e etiquetas · referência: Conheça v1.6</h3>
<div class="rows">{"".join(c.linha_registro(base, "Lojas", r) for r in lojas)}{c.linha_registro(base, "Bares de Escuta", bar)}{c.linha_registro(base, "Lojas Online", online)}</div>
<h3 class="t-titulo" style="font-size:25px;margin:28px 0 10px">Linha de loja com iniciais · referência: homepage</h3>
<div class="rows">{"".join(c.linha_loja_iniciais(base, r) for r in lojas[:2])}</div>
<h3 class="t-titulo" style="font-size:25px;margin:28px 0 10px">Trilha, filtros ativos e estado vazio · referência: Conheça e Explore</h3>
{c.filtros_ativos(base, [("Estado: SP", "lojas/"), ("Cidade: Campinas, SP", "lojas/?estado=SP")], "lojas/")}
<div style="margin-top:16px">{c.estado_vazio(base, "Nenhum registro com esses filtros", "Troque a cidade, limpe a busca ou indique o lugar que falta.", [("Limpar filtros", "lojas/"), ("Indicar um lugar", "participe/novo-registro/?categoria=loja-fisica")])}</div>
</section>
<section class="block tint" aria-label="Fichas"><div class="limite">
<h2 class="t-titulo" style="font-size:25px;margin:0 0 18px">Fichas · referência: Conheça</h2>
{fc.conteudo(base, "Lojas", lojas[0], registros, tabela_ibge, ctx_fc) if lojas else ""}
<hr style="border:0;border-top:3px solid var(--preto);margin:36px 0">
{fc.conteudo(base, "Organizadores", org, registros, tabela_ibge, ctx_fc)}
</div></section>
<section class="block limite" aria-labelledby="titulo-rankings">
<div class="sec-head"><h2 id="titulo-rankings">Rankings · referência: Monitor v2.2</h2><p class="desc">Dez posições iniciais. Estados: VER MAIS mostra a lista completa. Cidades: mais dez por clique. VER MENOS volta às dez iniciais.</p></div>
<h3 class="t-titulo" style="font-size:25px;margin:0 0 14px">Lojas por estado</h3>
{c.barras("ranking-lojas-uf", linhas_uf, total)}
<h3 class="t-titulo" style="font-size:25px;margin:34px 0 14px">Lojas por cidade</h3>
{c.barras("ranking-lojas-cidade", linhas_cid, total, passo=10)}
<h3 class="t-titulo" style="font-size:25px;margin:34px 0 14px">Top 5 · feiras por estado</h3>
<div style="max-width:420px">{c.lista_ranking(top5)}</div>
</section>"""


def conteudo_mapa():
    import componentes as c
    return f"""<section class="block limite" aria-labelledby="titulo-mapa">
<div class="sec-head"><h2 id="titulo-mapa"><span class="idx" aria-hidden="true">2.4</span>Mapa · referência: Explore e homepage</h2>
<p class="desc">Módulo cartográfico único, com dados reais. Primeiro, o Mapa do Circuito: filtros por categoria, lista lateral e Perto de mim. Depois, o bloco da homepage: zoom pela roda do mouse só após um clique; no celular, dois dedos.</p></div>
{c.bloco_mapa("completo", titulo="Mapa do Circuito")}
<h3 class="t-titulo" style="font-size:25px;margin:34px 0 14px">Bloco da homepage</h3>
{c.bloco_mapa("homepage", ["lojas", "bares", "online"], titulo="Mapa da homepage")}
</section>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", help="ler de um arquivo .xlsx local em vez da planilha-mãe")
    ap.add_argument("--leia", help="pasta local com a planilha editorial (.xlsx) e a pasta Leia, para testes")
    args = ap.parse_args()

    base_path = os.environ.get("BASE_PATH", "/")
    if not base_path.startswith("/") or not base_path.endswith("/"):
        log("Erro: BASE_PATH deve começar e terminar com '/'.")
        return 1
    saida = os.environ.get("SAIDA", os.path.join(RAIZ, "_site"))

    from leitura import ler
    from seguranca import varrer

    log("1. Leitura da planilha (allowlist aplicada na leitura)")
    registros, protegidos, ausentes, faltam_abas = ler(args.xlsx)
    if faltam_abas:
        log(f"   Erro: {len(faltam_abas)} aba(s) esperada(s) não encontrada(s): {', '.join(faltam_abas)}")
        return 1
    if ausentes:
        log(f"   Erro: {len(ausentes)} coluna(s) autorizada(s) não encontrada(s): {', '.join(ausentes)}")
        return 1
    log(f"   Abas lidas: {len(registros)} · valores protegidos em memória para conferência: {len(protegidos)}")

    # Operação 4.6: IDs estáveis. Registros sem ID ficam fora antes de qualquer contagem (a trava de queda
    # protege contra uma coluna ID esvaziada); ID repetido ou fora do formato bloqueia a publicação.
    import ids
    import leitura
    achados_ids, resumo_ids = ids.conferir(registros, leitura.ABAS_COM_ID)
    for aba, d in resumo_ids.items():
        if d["modo"] == "ID":
            log(f"   IDs · {ROTULOS[aba]}: {d['total'] - d['sem_id']} com ID ({d['iguais']} iguais ao endereço provisório), "
                f"{d['sem_id']} sem ID (fora do site), {d['repetidos']} repetido(s), {d['fora_formato']} fora do formato")
        else:
            log(f"   IDs · {ROTULOS[aba]}: sem coluna ID, endereço provisório")
    resumo_md = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if resumo_md:
        with open(resumo_md, "a", encoding="utf-8") as f:
            f.write("## IDs estáveis\n\n| Categoria | Modo | Registros | Iguais ao provisório | Sem ID (fora do site) | Repetidos | Fora do formato |\n"
                    "| --- | --- | ---: | ---: | ---: | ---: | ---: |\n")
            for aba, d in resumo_ids.items():
                if d["modo"] == "ID":
                    f.write(f"| {ROTULOS[aba]} | ID | {d['total']} | {d['iguais']} | {d['sem_id']} | {d['repetidos']} | {d['fora_formato']} |\n")
                else:
                    f.write(f"| {ROTULOS[aba]} | provisório | {d['total']} | | | | |\n")
            f.write("\n" + ("**ID repetido, fora do formato ou coluna ID vazia: publicação bloqueada. O site anterior continua no ar.** "
                             "Veja as linhas no registro da execução (códigos B09 e B10).\n\n" if ids.bloqueado(resumo_ids)
                             else "**IDs conferidos.**\n\n"))
    if ids.bloqueado(resumo_ids):
        for cod, aba, linha, coluna in sorted(achados_ids):
            if cod in ("B09", "B10"):
                log(f"   - {cod} · {aba} · linha {linha} · {coluna}")
        for aba, d in resumo_ids.items():
            if d["modo"] == "ID" and d["total"] and d["sem_id"] == d["total"]:
                log(f"   - {ROTULOS[aba]}: coluna ID inteira vazia (rode o preenchimento inicial)")
        log("   BLOQUEADO: ID repetido, fora do formato ou coluna ID vazia. O site anterior continua no ar.")
        return 5

    log("2. Código IBGE")
    tabela_mun = municipios()
    sem_municipio = enriquecer(registros, tabela_mun)

    agora = datetime.datetime.now(FUSO)
    resumo = {"gerado_em": agora.isoformat(timespec="minutes"), "gerado_em_texto": agora.strftime("%d/%m/%Y, %Hh%M"), "abas": {}}
    for aba, lista in registros.items():
        if aba in LEGADO_LEIA:
            continue
        cfg = ALLOWLIST[aba]
        tem_mun = "uf" in cfg
        resumo["abas"][aba] = {
            "registros": len(lista),
            "municipios": len({r["_ibge"] for r in lista if "_ibge" in r}) if tem_mun else None,
            "sem_municipio": sem_municipio.get(aba) if tem_mun else None,
        }
        log(f"   {ROTULOS[aba]}: {len(lista)} registros" + (f", {sem_municipio[aba]} sem município reconhecido" if tem_mun else ""))

    log("3. Relatório de pendências e trava de queda anormal")
    import pendencias
    achados = pendencias.auditar({a: l for a, l in registros.items() if a not in LEGADO_LEIA}, tabela_mun, norm, agora.date())
    achados += achados_ids
    niveis = {"Bloqueante": 0, "Alerta": 0, "Informativo": 0}
    for cod, aba, linha, coluna in achados:
        niveis[pendencias.MOTIVOS[cod][0]] += 1
    log(f"   Pendências: {niveis['Bloqueante']} bloqueante(s), {niveis['Alerta']} alerta(s), {niveis['Informativo']} informativo(s)")
    for cod, aba, linha, coluna in sorted(achados):
        if pendencias.MOTIVOS[cod][0] != "Informativo":
            log(f"   - {cod} · {aba} · linha {linha} · {coluna}")
    resumo["pendencias"] = niveis
    site_url = os.environ.get("SITE_URL", "")
    anterior, motivo = None, "SITE_URL não definido"
    if site_url:
        try:
            import requests
            rq = requests.get(site_url.rstrip("/") + "/dados/resumo.json", timeout=20)
            if rq.status_code == 200:
                anterior = rq.json()
            else:
                motivo = f"resumo publicado respondeu HTTP {rq.status_code}"
        except Exception as ex:  # primeira publicação ou site fora do ar
            motivo = f"falha ao ler o resumo publicado ({type(ex).__name__})"
    quedas = pendencias.queda_anormal(resumo, anterior)
    data_anterior = "data não informada"
    if anterior and anterior.get("gerado_em"):
        try:
            from datetime import datetime as _dt
            data_anterior = _dt.fromisoformat(anterior["gerado_em"]).strftime("%d/%m/%Y, %Hh%M")
        except ValueError:
            pass
    liberada = os.environ.get("LIBERAR_QUEDA", "") == "sim"
    md = ["## Trava de queda anormal\n"]
    if anterior is None:
        log(f"   Comparação com o site publicado: indisponível ({motivo}); publicação segue.")
        md.append(f"**Comparação indisponível nesta execução** ({motivo}). Publicação segue, como previsto no plano.\n")
    else:
        log(f"   Comparação com o site publicado (gerado em {data_anterior}): realizada.")
        md.append(f"Comparação realizada com o site publicado (gerado em {data_anterior}). Limite: queda de 10% em categorias com 10 registros ou mais.\n\n")
        md.append("| Categoria | Publicado | Agora | Variação | Situação |\n| --- | ---: | ---: | ---: | --- |\n")
        travadas = {a for a, _, _ in quedas}
        todas = list(resumo["abas"]) + [a for a in anterior.get("abas", {}) if a not in resumo["abas"] and a not in LEGADO_LEIA]
        for aba in todas:
            antes = (anterior.get("abas", {}).get(aba) or {}).get("registros")
            agora_n = resumo["abas"].get(aba, {}).get("registros", 0)
            var = "" if not antes else f"{(agora_n - antes) / antes * 100:+.1f}%"
            sit = "QUEDA ACIMA DO LIMITE" if aba in travadas else "ok"
            md.append(f"| {ROTULOS.get(aba, aba)} | {antes if antes is not None else 'sem dado'} | {agora_n} | {var} | {sit} |\n")
        if quedas:
            log(f"   BLOQUEADO: queda acima de 10% em {len(quedas)} categoria(s).")
            for aba, antes, agora_n in quedas:
                log(f"   - {ROTULOS.get(aba, aba)}: {antes} -> {agora_n}")
            if liberada:
                log("   Trava liberada manualmente nesta execução: publicação segue.")
                md.append("\n**Queda acima do limite, com trava liberada manualmente nesta execução. Publicação segue.**\n")
            else:
                md.append("\n**Publicação bloqueada. O site anterior continua no ar.** Confira a planilha. Se a queda for intencional, rode de novo com a opção de liberação.\n")
        else:
            log("   Comparação com o site publicado: nenhuma queda acima de 10%.")
            md.append("\n**Nenhuma queda acima de 10%. Publicação liberada.**\n")
    resumo_md = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if resumo_md:
        with open(resumo_md, "a", encoding="utf-8") as f:
            f.write("".join(md) + "\n")
    if quedas and not liberada:
        return 3

    log("4. Gravação do site")
    from modelo import pagina
    import shutil
    if os.path.isdir(saida):
        shutil.rmtree(saida)
    shutil.copytree(os.path.join(RAIZ, "estatico"), os.path.join(saida, "estatico"))
    shutil.copy(os.path.join(RAIZ, "estatico", "img", "favicon.ico"), os.path.join(saida, "favicon.ico"))  # endereço padrão dos navegadores
    os.makedirs(os.path.join(saida, "dados"), exist_ok=True)
    teste = base_path != "/"
    # Operação 7.2: modo da medição em todas as páginas. ativo só na produção; simulado no endereço de testes;
    # desligado na contingência sem GA4 (config.MEDICAO_GA4 = False).
    import config as _config
    import modelo
    modelo.MEDICAO = "desligado" if not _config.MEDICAO_GA4 else ("simulado" if teste else "ativo")
    log(f"   Medição (GA4 com consentimento prévio): {modelo.MEDICAO}")
    # Lista de municípios com registro, para o painel de cidade (dado agregado, sem registro individual)
    tabela_ibge = {v["codigo_ibge"]: v for v in municipios().values()}
    import componentes
    componentes.atribuir_enderecos(registros)
    codigos = sorted({r["_ibge"] for lista in registros.values() for r in lista if "_ibge" in r})
    cidades = sorted(({"nome": tabela_ibge[c]["municipio"], "uf": tabela_ibge[c].get("uf", ""), "ibge": c} for c in codigos),
                     key=lambda c: (norm(c["nome"]), c["uf"]))
    with open(os.path.join(saida, "dados", "cidades.json"), "w", encoding="utf-8") as f:
        json.dump(cidades, f, ensure_ascii=False, separators=(",", ":"))
    import mapa as mod_mapa
    dados_mapa, cont_mapa = mod_mapa.gerar(registros, tabela_ibge, datetime.datetime.now(FUSO).date().isoformat())
    with open(os.path.join(saida, "dados", "mapa.json"), "w", encoding="utf-8") as f:
        json.dump(dados_mapa, f, ensure_ascii=False, separators=(",", ":"))
    ff_fora = cont_mapa["feiras_fora"]
    log(f"   Mapa: {cont_mapa['pontos']} registros com endereço exato · {cont_mapa['municipio']} registros no círculo do município · "
        f"fora do mapa: {ff_fora.get('realizada', 0)} feiras realizadas, {ff_fora.get('prevista', 0)} feiras previstas sem data confirmada"
        + (f", sem município identificado: {cont_mapa['sem_municipio']}" if cont_mapa["sem_municipio"] else ""))
    # Página de componentes: só no desenvolvimento (PAGINA_COMPONENTES=sim e endereço de testes); nunca em produção.
    com_componentes = os.environ.get("PAGINA_COMPONENTES", "") == "sim" and teste
    paginas = 0  # a página inicial é a homepage (operação 4.2), gravada no fim
    if com_componentes:
        os.makedirs(os.path.join(saida, "componentes"), exist_ok=True)
        with open(os.path.join(saida, "componentes", "index.html"), "w", encoding="utf-8") as f:
            f.write(pagina(base_path, "Página de componentes · Circuito do Vinil BR (desenvolvimento)",
                           conteudo_base_visual() + conteudo_componentes(base_path, registros, tabela_ibge) + conteudo_mapa(),
                           noindex="sempre", mapa=True))
        paginas += 1
    log(f"   Páginas: {paginas} ({'com' if com_componentes else 'sem'} página de componentes) · arquivos estáticos copiados · municípios no painel de cidade: {len(cidades)}")

    # Operação 3.1: fichas de feiras, uma por linha da aba Feiras lida nesta execução
    import fichas_feiras
    def gravar(rel, texto, titulo="", descricao="", cabeca="", bruto=False, ativo="explore", js_extra=()):
        destino = os.path.join(saida, *rel.split("/"))
        if os.path.exists(destino):
            raise RuntimeError("endereço repetido")  # nenhuma ficha pode sobrescrever outra
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        conteudo_final = texto if bruto else pagina(base_path, titulo, texto, ativo=ativo, descricao=descricao,
                                                   noindex=teste, mapa=True, cabeca=cabeca, js_extra=js_extra)
        with open(destino, "w", encoding="utf-8", newline="") as f:
            f.write(conteudo_final)
    agora_utc = datetime.datetime.now(datetime.timezone.utc)
    cont_f = fichas_feiras.gerar(registros, tabela_ibge, datetime.datetime.now(FUSO).date(), agora_utc, base_path,
                                 os.environ.get("SITE_URL", "") or _config.SITE_OFICIAL, gravar)
    n_feiras = len(registros["Feiras"])
    ids = [r["_id"] for r in registros["Feiras"]]
    no_disco = sum(1 for d in os.listdir(os.path.join(saida, "feiras")) if os.path.isfile(os.path.join(saida, "feiras", d, "index.html")))
    integra = cont_f["fichas"] == n_feiras == no_disco and len(set(ids)) == len(ids)
    sit = cont_f["por_situacao"]
    log(f"   Fichas de feiras: {no_disco} geradas para {n_feiras} linhas da aba Feiras lidas agora · endereços repetidos: {len(ids) - len(set(ids))}")
    log(f"   Situação: {sit['proxima']} próximas · {sit['recorrente']} recorrentes · {sit['realizada']} realizadas · {sit['prevista']} previstas")
    log(f"   Agenda: {cont_f['agenda']} arquivos · Como chegar: {cont_f['como_chegar']} · organizador ligado à ficha: {cont_f['organizador_ligado']} · mapa: {cont_f['exato']} ponto exato, {cont_f['municipio']} por município")
    paginas += no_disco
    resumo_md_f = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Fichas de feiras\n\n| Conferência | Resultado |\n| --- | ---: |\n"
                    f"| Linhas da aba Feiras lidas nesta execução | {n_feiras} |\n| Fichas gravadas | {no_disco} |\n"
                    f"| Endereços repetidos | {len(ids) - len(set(ids))} |\n"
                    f"| Próximas · recorrentes · realizadas · previstas | {sit['proxima']} · {sit['recorrente']} · {sit['realizada']} · {sit['prevista']} |\n"
                    f"| Arquivos de agenda (próximas com data) | {cont_f['agenda']} |\n| Com Como chegar | {cont_f['como_chegar']} |\n"
                    f"| Organizador ligado à ficha do organizador | {cont_f['organizador_ligado']} |\n"
                    f"| Mapa com ponto exato · por município | {cont_f['exato']} · {cont_f['municipio']} |\n\n"
                    + ("**Uma ficha por linha, sem endereço repetido.**\n\n" if integra else "**DIVERGÊNCIA: publicação bloqueada.**\n\n"))

    # Operação 3.2: fichas do Conheça, seis categorias, uma por linha de cada aba lida nesta execução
    import fichas_conheca
    cont_c = fichas_conheca.gerar(registros, tabela_ibge, datetime.datetime.now(FUSO).date(), base_path,
                                  os.environ.get("SITE_URL", "") or _config.SITE_OFICIAL, gravar)
    linhas_md = []
    for aba, n in cont_c.items():
        pasta = os.path.join(saida, componentes.ROTA_CATEGORIA[aba])
        no_disco_c = sum(1 for d in os.listdir(pasta) if os.path.isfile(os.path.join(pasta, d, "index.html"))) if os.path.isdir(pasta) else 0
        ids_c = [r["_id"] for r in registros[aba]]
        rep = len(ids_c) - len(set(ids_c))
        ok = n["fichas"] == len(registros[aba]) == no_disco_c and rep == 0
        integra = integra and ok
        paginas += no_disco_c
        log(f"   Fichas · {ROTULOS[aba]}: {no_disco_c} geradas para {len(registros[aba])} linhas · repetidos: {rep} · ponto exato: {n['exato']} · Como chegar: {n['como_chegar']} · texto descritivo: {n['texto']}")
        linhas_md.append(f"| {ROTULOS[aba]} | {len(registros[aba])} | {no_disco_c} | {rep} | {n['exato']} | {n['como_chegar']} | {n['texto']} | {n['instagram']} | {n['site']} |\n")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Fichas do Conheça\n\n| Categoria | Linhas lidas | Fichas | Repetidos | Ponto exato | Como chegar | Texto descritivo | INSTAGRAM | Site oficial |\n"
                    "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n" + "".join(linhas_md)
                    + ("\n**Uma ficha por linha em todas as categorias, sem endereço repetido.**\n\n" if integra else "\n**DIVERGÊNCIA: publicação bloqueada.**\n\n"))
    if not integra:
        log("   BLOQUEADO: número de fichas diferente do número de linhas ou endereço repetido.")
        return 5

    # Operação 3.3: Explore, página principal e acervo de feiras
    import explore
    cont_e = explore.gerar(registros, tabela_ibge, datetime.datetime.now(FUSO).date(), base_path, RAIZ, saida, gravar)
    ab = cont_e["abas"]
    soma = sum(ab.values())
    ok_e = soma == len(registros["Feiras"])
    paginas += 1 + len(cont_e["anos"])
    log(f"   Explore: próximas {ab['proximas']} · recorrentes {ab['recorrentes']} · previstas {ab['previstas']} · realizadas {ab['realizadas']} (soma {soma} de {len(registros['Feiras'])})")
    log(f"   Agenda do fim de semana: {cont_e['fds']} · {cont_e['no_fds']} feiras em {cont_e['ufs_fds']} UFs · destaques: {cont_e['destaques']} ({'seleção editorial' if cont_e['editorial'] else 'ordem cronológica'}) · arquivo por ano: {', '.join(cont_e['anos'])}")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Explore\n\n| Aba | Feiras |\n| --- | ---: |\n"
                    f"| Próximas | {ab['proximas']} |\n| Recorrentes | {ab['recorrentes']} |\n| Previstas | {ab['previstas']} |\n| Realizadas | {ab['realizadas']} |\n"
                    f"| **Soma das abas · linhas da aba Feiras** | **{soma} · {len(registros['Feiras'])}** |\n\n"
                    f"Agenda do fim de semana: {cont_e['fds']}, {cont_e['no_fds']} feiras em {cont_e['ufs_fds']} UFs. "
                    f"Destaques: {cont_e['destaques']} ({'seleção editorial' if cont_e['editorial'] else 'ordem cronológica, sem marcação na coluna Destaque'}). "
                    f"Arquivo por ano: {', '.join(cont_e['anos'])}.\n\n"
                    + ("**Cada feira em exatamente uma aba.**\n\n" if ok_e else "**DIVERGÊNCIA nas abas: publicação bloqueada.**\n\n"))
    if not ok_e:
        log("   BLOQUEADO: a soma das abas do Explore difere do número de linhas da aba Feiras.")
        return 5

    # Operação 3.4: Conheça, capa e listagens das seis categorias
    import conheca
    # Data efetiva dos dados, a mesma do Monitor (revisão 10 da 4.4), para a "Última atualização" da capa do Conheça
    import monitor as mod_monitor
    _, dados_em_pre, _ = mod_monitor.data_dos_dados(mod_monitor.calcular(registros, tabela_ibge, RAIZ), anterior, agora)
    cont_k = conheca.gerar(registros, tabela_ibge, datetime.datetime.now(FUSO).date(), base_path, saida, gravar, dados_em=dados_em_pre)
    paginas += 7
    linhas_k, ok_k = [], True
    for aba, t in cont_k["totais"].items():
        with open(os.path.join(saida, "dados", "conheca", componentes.ROTA_CATEGORIA[aba] + ".json"), encoding="utf-8") as fp:
            no_arquivo = len(json.load(fp)["registros"])
        ok = t["n"] == len(registros[aba]) == no_arquivo
        ok_k = ok_k and ok
        log(f"   Conheça · {ROTULOS[aba]}: {t['n']} na listagem · {no_arquivo} no arquivo de dados · {t['municipios']} municípios · {t['ufs']} UFs")
        linhas_k.append(f"| {ROTULOS[aba]} | {len(registros[aba])} | {t['n']} | {no_arquivo} | {t['municipios']} | {t['ufs']} |\n")
    log(f"   Lojas em destaque hoje: {', '.join(n + ' (' + u + ')' for n, u in cont_k['trio_hoje'])} · ciclo de {cont_k['trios']} dias, {cont_k['trios_distintos']} com quatro estados diferentes")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Conheça\n\n| Categoria | Linhas lidas | Na listagem | No arquivo de dados | Municípios | UFs |\n| --- | ---: | ---: | ---: | ---: | ---: |\n"
                    + "".join(linhas_k)
                    + f"\nLojas em destaque hoje: {', '.join(n + ' (' + u + ')' for n, u in cont_k['trio_hoje'])}. Ciclo de {cont_k['trios']} dias; {cont_k['trios_distintos']} com quatro estados diferentes.\n\n"
                    + ("**Cada registro em sua listagem, sem perda.**\n\n" if ok_k else "**DIVERGÊNCIA nas listagens: publicação bloqueada.**\n\n"))
    if not ok_k:
        log("   BLOQUEADO: listagem do Conheça diferente do número de linhas da aba.")
        return 5

    # Operações 5.2, 5.4 e 5.5: Leia (matérias, capa, seções e Acervo). Vem antes da busca e da homepage, que usam o que está
    # no ar. Erro no Leia nunca impede a publicação do restante do site.
    import leia_capa
    import leia_paginas
    import leia_secoes
    site_publicado = (site_url or _config.SITE_OFICIAL).rstrip("/") + "/"
    textos_mae = [v for lista in registros.values() for r in lista for k, v in r.items() if isinstance(v, str) and len(v) >= 20]
    leia = leia_paginas.gerar(base_path, saida, site_publicado, anterior, RAIZ, log, local=args.leia, proibidos=protegidos,
                              textos_planilha=textos_mae, prova=os.environ.get("LEIA_PROVA", "") == "sim", liberada=liberada)
    capa = leia_capa.gerar(base_path, saida, site_publicado, leia, log)
    secoes = leia_secoes.gerar(base_path, saida, site_publicado, leia, log)
    resumo["leia"] = {"enderecos": leia["enderecos"], "capa": capa["destaques"], "secoes": secoes["destaques"]}
    for parte in (capa, secoes):
        leia["retidas"] += 0 if parte["ok"] else 1
        leia["resumo_md"] += parte["resumo_md"]
    leia_no_ar = [m for m in leia["materias"] if not m.get("orfa")]

    # Operação 4.1: busca global
    import busca
    cont_b = busca.gerar(registros, datetime.datetime.now(FUSO).date(), base_path, saida, gravar, leia=leia_no_ar)
    paginas += 1
    esperado = sum(cont_b["por_aba"].values())
    ok_b = cont_b["indice"] - cont_b["leia"] == esperado == sum(len(registros[a]) for a in cont_b["por_aba"])
    log(f"   Busca global: {cont_b['indice']} registros no índice ({esperado} do mapeamento e {cont_b['leia']} do Leia)")
    if secoes["ok"] and not cont_b["leia"] == secoes["acervo"] == sum(secoes["por_secao"].values()):
        leia["retidas"] += 1
        log("   Leia: DIVERGÊNCIA entre busca, Acervo e seções")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write(f"## Busca global\n\n{cont_b['indice']} registros no índice: {esperado} nas sete categorias do mapeamento e {cont_b['leia']} do Leia. "
                    + ("**Todos os registros pesquisáveis.**\n\n" if ok_b else "**DIVERGÊNCIA no índice: publicação bloqueada.**\n\n"))
    if not ok_b:
        log("   BLOQUEADO: índice da busca diferente do número de registros.")
        return 5

    # Operação 4.3: Mapa do Circuito (/mapa/), com as conferências do arquivo do mapa
    import mapa_pagina
    conf_m = mapa_pagina.gerar(dados_mapa, registros, datetime.datetime.now(FUSO).date(), saida, gravar)
    paginas += 1
    rot_m = {"feiras": "Feiras (do dia, próximas e recorrentes)", "lojas": "Lojas físicas", "online": "Lojas online", "bares": "Bares de escuta",
             "organizadores": "Organizadores", "leiloes": "Leilões", "fabricantes": "Fabricantes"}
    log(f"   Mapa do Circuito: {conf_m['total']} registros representados · {conf_m['pontos']} pontos de endereço exato com {conf_m['em_pontos']} registros "
        f"({conf_m['compartilhadas']} coordenadas compartilhadas por {conf_m['em_compartilhadas']} registros; no máximo {conf_m['maior_compartilhada']} no mesmo ponto) · "
        f"{conf_m['circulos']} círculos de município com {conf_m['em_circulos']} registros")
    for k, r in rot_m.items():
        log(f"      {r}: {conf_m['por_cat'].get(k, 0)} no mapa · {conf_m['esperado'][k]} esperados")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Mapa do Circuito\n\n| Categoria | No mapa | Esperado pela planilha |\n| --- | ---: | ---: |\n"
                    + "".join(f"| {r} | {conf_m['por_cat'].get(k, 0)} | {conf_m['esperado'][k]} |\n" for k, r in rot_m.items())
                    + f"| **Total de registros representados** | **{conf_m['total']}** | **{sum(conf_m['esperado'].values())}** |\n\n"
                    "| Marcadores visíveis (todas as categorias, Brasil todo) | Marcadores | Registros |\n| --- | ---: | ---: |\n"
                    f"| Pontos de endereço exato | {conf_m['pontos']} | {conf_m['em_pontos']} |\n"
                    f"| dos quais com coordenadas compartilhadas (galerias, mesmo edifício) | {conf_m['compartilhadas']} | {conf_m['em_compartilhadas']} |\n"
                    f"| Círculos de município | {conf_m['circulos']} | {conf_m['em_circulos']} |\n"
                    f"| **Soma** | **{conf_m['pontos'] + conf_m['circulos']}** | **{conf_m['em_pontos'] + conf_m['em_circulos']}** |\n\n"
                    f"Registros sem ficha: {len(conf_m['sem_ficha'])} · campos fora da lista autorizada: {', '.join(conf_m['campos_extra']) or 'nenhum'} · "
                    f"resultado: {'conforme' if conf_m['ok'] else 'BLOQUEADO'}\n\n")
    if not conf_m["ok"]:
        log(f"   BLOQUEADO: divergência no Mapa do Circuito (sem ficha: {conf_m['sem_ficha'][:5]}, campos extras: {conf_m['campos_extra']}, sem município: {conf_m['sem_municipio'][:5]}).")
        return 5

    # Operação 4.2: homepage (Estudo B v2.1)
    import homepage
    cont_h = homepage.gerar(registros, tabela_ibge, datetime.datetime.now(FUSO).date(), base_path, RAIZ, gravar,
                             leia_principal=capa["principal"], leia_secoes=leia_capa.presentes(leia_no_ar))
    paginas += 1
    placar_txt = " · ".join(f"{r} {n}" for n, r in cont_h["placar"])
    log(f"   Homepage: placar {placar_txt}")

    # Operação 4.4: Monitor (/monitor/), com as conferências de consistência entre as seções
    import monitor as mod_monitor
    dados_mon, info_mon = mod_monitor.gerar(registros, tabela_ibge, RAIZ, base_path, saida, gravar, anterior, agora)
    paginas += 1
    resumo["monitor"] = {"impressao": info_mon["impressao"], "dados_em": info_mon["dados_em"]}
    # Operação 4.5: Fontes e metodologia (/monitor/metodologia/), com a data efetiva e a fonte populacional do Monitor
    import metodologia
    metodologia.gerar(base_path, gravar, dados_mon, datetime.datetime.fromisoformat(info_mon["dados_em"]),
                      mod_monitor.data_texto(datetime.datetime.fromisoformat(info_mon["dados_em"])), conheca.CLASSES_BAR)
    paginas += 1
    log("   Fontes e metodologia: /monitor/metodologia/")
    # Operação 6.4: páginas institucionais, com os textos aprovados pelo editor (gerador/institucional/*.md)
    import paginas_institucionais
    feitas = paginas_institucionais.gerar(base_path, gravar)
    paginas += len(feitas)
    log(f"   Páginas institucionais: {', '.join('/' + u for u in feitas)} · medição: {modelo.MEDICAO}")
    # Operações 6.1 e 6.3: Participe, página principal e três formulários, com envio para a planilha de contribuições
    import participe
    cont_p = participe.gerar(base_path, RAIZ, saida, gravar, teste)
    paginas += cont_p["paginas"]
    log(f"   Participe: {cont_p['paginas']} páginas · municípios para sugestão {cont_p['municipios']} em {cont_p['ufs']} UFs · envio real: {'ativo' if cont_p['envio'] else 'desativado (PARTICIPE_ENVIO vazio)'}")
    PM = dados_mon["placar"]
    diverg = []
    placar_home = {r: n for n, r in cont_h["placar"]}
    for k, aba, rot_h in (("feiras", "Feiras", "Feiras mapeadas"), ("lojas", "Lojas", "Lojas físicas"), ("online", "Lojas Online", "Lojas online"), ("bares", "Bares de Escuta", "Bares de escuta")):
        if PM[k]["n"] != placar_home.get(rot_h):
            diverg.append(f"{rot_h}: Monitor {PM[k]['n']}, homepage {placar_home.get(rot_h)}")
        tk = cont_k["totais"].get(aba)
        if tk and (PM[k]["n"], PM[k]["municipios"], PM[k]["ufs"]) != (tk["n"], tk["municipios"], tk["ufs"]):
            diverg.append(f"{rot_h}: Monitor {PM[k]['n']}/{PM[k]['municipios']}/{PM[k]['ufs']}, Conheça {tk['n']}/{tk['municipios']}/{tk['ufs']}")
    soma_uf = {k: sum(n for _, n in dados_mon["por_uf"][k]) for k in PM}
    soma_mun = {k: sum(n for _, n in dados_mon["por_mun"][k]) for k in PM}
    D = dados_mon["dispersao"]
    log(f"   Monitor: dados de {info_mon['dados_em']} ({info_mon['motivo']}) · placar: " +
        " · ".join(f"{k} {PM[k]['n']} ({PM[k]['municipios']} municípios, {PM[k]['ufs']} UFs)" for k in PM))
    log(f"   Monitor: soma por UF {soma_uf} · soma por município {soma_mun} · lojas no mapa de calor {len(dados_mon['calor'])} · "
        f"UFs no mapa de lojas por milhão {len(dados_mon['circulos'])} · endereços com 2 ou mais lojas {len(dados_mon['enderecos'])} · "
        f"dispersão: {len(D['pontos'])} UFs, proporção média {D['proporcao']:.4f} feiras por loja")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Monitor\n\n| Categoria | Registros | Municípios | UFs | Soma por UF | Soma por município | Homepage | Conheça |\n| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n"
                    + "".join(f"| {k} | {PM[k]['n']} | {PM[k]['municipios']} | {PM[k]['ufs']} | {soma_uf[k]} | {soma_mun[k]} | {placar_home.get(r)} | "
                              f"{(cont_k['totais'].get(a) or {}).get('n', 'n/a')} |\n"
                              for k, a, r in (("feiras", "Feiras", "Feiras mapeadas"), ("lojas", "Lojas", "Lojas físicas"), ("online", "Lojas Online", "Lojas online"), ("bares", "Bares de Escuta", "Bares de escuta")))
                    + f"\nData dos dados: {info_mon['dados_em']} ({info_mon['motivo']}). Resultado: {'conforme' if not diverg else 'BLOQUEADO'}\n\n")
    if diverg:
        log("   BLOQUEADO: números do Monitor diferentes das demais seções: " + "; ".join(diverg))
        return 5
    rk = lambda l: ", ".join(f"{p}º {u} {n}" for p, u, n in l)
    log(f"   Homepage: ranking de lojas físicas {rk(cont_h['rk_lojas'])} · ranking de feiras realizadas {rk(cont_h['rk_feiras'])}")
    log(f"   Homepage: fim de semana {cont_h['fds']} ({cont_h['no_fds']} feiras) · destaques {cont_h['destaques']} ({'seleção editorial' if cont_h['editorial'] else 'próximas feiras'}) · lojas {', '.join(n + ' (' + u + ')' for n, u in cont_h['lojas'])} · Leia: {'destaque principal da capa do Leia' if cont_h['leia'] else 'sem publicação, bloco oculto'}")
    if resumo_md_f:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write("## Homepage\n\n| Placar | Total |\n| --- | ---: |\n" + "".join(f"| {r} | {n} |\n" for n, r in cont_h["placar"])
                    + f"\nFim de semana: {cont_h['fds']}, {cont_h['no_fds']} feiras. Feiras na home: {cont_h['destaques']} ({'seleção editorial' if cont_h['editorial'] else 'próximas feiras'}). "
                    f"Lojas em destaque: {', '.join(n + ' (' + u + ')' for n, u in cont_h['lojas'])}.\n\n"
                    f"Ranking de lojas físicas: {rk(cont_h['rk_lojas'])}. Ranking de feiras realizadas: {rk(cont_h['rk_feiras'])}.\n\n")
    # Operação 5.3: página de pré-visualização. Não recebe nada do cadastro; usa só o que já está publicado.
    import leia_previa
    leia_previa.gerar(base_path, saida, site_publicado, RAIZ, leia["materias"], log, prova=os.environ.get("LEIA_PROVA", "") == "sim")
    # Operação 7.3: redirecionamentos dos endereços do site anterior, com os destinos conferidos no site já gerado
    import redirecionamentos
    redir = redirecionamentos.gerar(base_path, saida, site_publicado, log)
    # Operação 7.4: endereços canônicos, Open Graph e Twitter Card, sitemap.xml e robots.txt por ambiente
    import seo
    seo.gerar(saida, teste, [os.path.dirname(p) for p in redir["paginas"] if p.endswith("index.html")], log)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"leia_retidas={leia['retidas']}\n")
    if resumo_md_f and leia["resumo_md"]:
        with open(resumo_md_f, "a", encoding="utf-8") as f:
            f.write(leia["resumo_md"])
    with open(os.path.join(saida, "dados", "resumo.json"), "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in resumo.items() if k != "gerado_em_texto"}, f, ensure_ascii=False, indent=1)

    resumo_md = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if resumo_md:
        with open(resumo_md, "a", encoding="utf-8") as f:
            f.write(f"## Geração do site · {resumo['gerado_em_texto']}\n\n| Categoria | Registros | Municípios | Sem município reconhecido |\n| --- | ---: | ---: | ---: |\n")
            for aba, d in resumo["abas"].items():
                f.write(f"| {ROTULOS[aba]} | {d['registros']} | {d['municipios'] if d['municipios'] is not None else '–'} | {d['sem_municipio'] if d['sem_municipio'] is not None else '–'} |\n")
            f.write("\n" + pendencias.relatorio_md(achados, ROTULOS))

    log("5. Varredura de segurança dos artefatos (site, registro da execução e resumo)")
    extras = [LOG_ARQUIVO, resumo_md] + [p for p in os.environ.get("VARRER_TAMBEM", "").split(os.pathsep) if p]
    conferidos, problemas = varrer([saida] + extras, protegidos, os.environ.get("SHEET_ID", ""))
    import leia_fontes
    for segredo in (leia_fontes.identificador(os.environ.get(k)) for k in ("EDITORIAL_SHEET_ID", "LEIA_FOLDER_ID")):
        if segredo:
            leia["privados"].add(segredo)
    problemas += [(nome, "texto de rascunho ou identificador do Leia") for nome in leia_paginas.procurar_rascunhos([saida] + extras, leia["privados"])]
    if problemas:
        log(f"   BLOQUEADO: {len(problemas)} problema(s) em {conferidos} arquivo(s) conferido(s).")
        for caminho, tipo in problemas:
            log(f"   - {os.path.basename(caminho)}: {tipo}")
        if resumo_md:
            with open(resumo_md, "a", encoding="utf-8") as f:
                f.write(f"\n**Publicação bloqueada pela varredura de segurança:** {len(problemas)} problema(s). Detalhes no registro da execução, sem os valores.\n")
        return 2
    log(f"   OK: {conferidos} arquivo(s) conferido(s), nenhum problema.")
    if resumo_md:
        with open(resumo_md, "a", encoding="utf-8") as f:
            f.write(f"\n**Varredura de segurança:** {conferidos} arquivo(s) conferido(s), nenhum problema. Publicação liberada.\n")
    with open(os.path.join(saida, "dados", "varredura.json"), "w", encoding="utf-8") as f:
        json.dump({"arquivos_conferidos": conferidos, "problemas": 0}, f)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # nunca imprime a mensagem original, que pode conter dados
        tb = e.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        log(f"Erro inesperado: {type(e).__name__} em {os.path.basename(tb.tb_frame.f_code.co_filename)}, linha {tb.tb_lineno}.")
        sys.exit(1)
