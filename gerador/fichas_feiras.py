"""Fichas individuais de feiras (operação 3.1), conforme o Explore v1.1 e a avaliação técnica aprovada em 11/12/2026.

Regras:
- uma ficha por linha da aba Feiras, em /feiras/[id]/ (endereço provisório até o ID estável da etapa 4);
- só campos da allowlist; nada é preenchido pelo site quando falta no cadastro (horário, entrada, coordenadas);
- situação: Recorrente vem da planilha; Próxima e Realizada são calculadas pela data (feiras do dia são próximas);
- Como chegar só com local conhecido; Adicionar à agenda só em próximas com data, como evento de dia inteiro
  enquanto não houver coluna de horário; feiras de vários dias usam a coluna Data final quando ela existir;
- mapa da ficha: ponto exato só com coordenadas confiáveis; sem elas, círculo na sede do município, identificado
  como localização aproximada;
- dados estruturados de evento só para feiras com data.
"""
import datetime
import html
import json
import re
from urllib.parse import quote

import componentes as c

e = html.escape
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
DIAS = "Segunda Terça Quarta Quinta Sexta Sábado Domingo".split()
STATUS = {"proxima": ("●", "Próxima"), "recorrente": ("↻", "Recorrente"), "prevista": ("◷", "Prevista"),
          "realizada": ("✓", "Realizada"), "adiada": ("▸", "Adiada"), "cancelada": ("✕", "Cancelada")}
LOCAL_INDEFINIDO = re.compile(r"a (confirmar|definir|divulgar)|verificar", re.I)


def datas(r):
    """(início, fim) como date, ou (None, None). Fim = Data final quando existir e for válida; senão, o início."""
    ini = c.data_feira(r.get("Data")) if r.get("Data") else None
    fim = c.data_feira(r.get("Data final")) if r.get("Data final") else None
    if ini and (not fim or fim < ini):
        fim = ini
    return ini, fim


def situacao(r, hoje):
    if r.get("Tipo") == "Recorrente":
        return "recorrente"
    ini, fim = datas(r)
    if not ini:
        return "prevista"
    return "proxima" if fim >= hoje else "realizada"


def dia(d):
    return "1º" if d.day == 1 else str(d.day)


def quando(r):
    ini, fim = datas(r)
    if not ini:
        return "Periodicidade conforme o organizador" if r.get("Tipo") == "Recorrente" else "Data a confirmar pelo organizador"
    if fim == ini:
        return f"{DIAS[ini.weekday()]}, {dia(ini)} de {MESES[ini.month - 1]} de {ini.year}"
    liga = " e " if (fim - ini).days == 1 else " a "
    dias = f"{DIAS[ini.weekday()]}{liga}{DIAS[fim.weekday()].lower()}"
    if (ini.year, ini.month) == (fim.year, fim.month):
        return f"{dias}, {dia(ini)}{liga}{dia(fim)} de {MESES[fim.month - 1]} de {fim.year}"
    if ini.year == fim.year:
        return f"{dias}, {dia(ini)} de {MESES[ini.month - 1]} a {dia(fim)} de {MESES[fim.month - 1]} de {fim.year}"
    return f"{dias}, {dia(ini)} de {MESES[ini.month - 1]} de {ini.year} a {dia(fim)} de {MESES[fim.month - 1]} de {fim.year}"


def tag_status(s):
    simb, rot = STATUS[s]
    return f'<span class="tag st-{s}">{simb} {rot}</span>'


def faixa(s):
    textos = {
        "realizada": "Edição já realizada. A ficha permanece acessível como parte do acervo histórico do Circuito.",
        "prevista": "Próxima edição prevista, ainda sem data confirmada pelo organizador.",
        "recorrente": "Feira recorrente, com periodicidade própria definida pelo organizador.",
    }
    return f'<div class="status-banner" role="note">{tag_status(s)}<span>{textos[s]}</span></div>' if s in textos else ""


def local_conhecido(r):
    return bool(r.get("Local")) and not LOCAL_INDEFINIDO.search(r["Local"])


def coordenadas(r):
    """Coordenadas confiáveis da feira, quando a planilha as tiver (hoje a aba Feiras não tem essas colunas)."""
    try:
        la, lo = float(str(r.get("Latitude", "")).replace(",", ".")), float(str(r.get("Longitude", "")).replace(",", "."))
    except ValueError:
        return None
    return (la, lo) if -34 <= la <= 6 and -74 <= lo <= -28 else None


def texto_apresentacao(r):
    if r.get("Observações"):
        return r["Observações"]
    partes = f"Feira de discos de vinil em {r.get('Cidade', '')}, {r.get('Estado', '')}"
    if r.get("Organizador"):
        partes += f", organizada por {r['Organizador']}"
    return partes + ". Informações conforme o cadastro do Circuito, sem dados não confirmados."


def ligar_organizadores(registros):
    """Organizador da feira -> ficha do organizador, pelo nome (mesma UF tem preferência). Sem ligação única, só texto."""
    por_nome = {}
    for o in registros.get("Organizadores", []):
        por_nome.setdefault(c.slug(o.get("Nome")), []).append(o)
    def achar(r):
        cands = por_nome.get(c.slug(r.get("Organizador")), [])
        mesma_uf = [o for o in cands if o.get("Estado") == r.get("Estado")]
        escolha = mesma_uf if mesma_uf else cands
        return escolha[0] if len(escolha) == 1 else None
    return achar


def relacionadas(r, proximas):
    outras = [o for o in proximas if o is not r]
    mesma = [o for o in outras if o.get("_ibge") and o.get("_ibge") == r.get("_ibge")]
    uf = [o for o in outras if o.get("Estado") == r.get("Estado") and o not in mesma]
    lista = (mesma + uf)[:3]
    return lista if lista else outras[:3]


def _ics_texto(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")


def _dobrar(linha):
    """Dobra linhas em 75 octetos (RFC 5545), sem cortar caracteres UTF-8."""
    saida, atual = [], ""
    for ch in linha:
        if len((atual + ch).encode("utf-8")) > (75 if not saida else 74):
            saida.append(atual)
            atual = ch
        else:
            atual += ch
    saida.append(atual)
    return "\r\n ".join(saida)


def ics(r, url_ficha, agora_utc):
    ini, fim = datas(r)
    onde = ", ".join(p for p in (r.get("Local") if local_conhecido(r) else "", r.get("Cidade"), r.get("Estado")) if p)
    desc = (r.get("Observações") + "\n\n" if r.get("Observações") else "") + "Ficha no Circuito do Vinil BR: " + url_ficha
    linhas = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Circuito do Vinil BR//Feiras//PT-BR", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:circuitodovinil-feira-{r['_id']}",  # sem "@": nada com formato de e-mail nos arquivos públicos
        f"DTSTAMP:{agora_utc.strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART;VALUE=DATE:{ini.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{(fim + datetime.timedelta(days=1)).strftime('%Y%m%d')}",  # fim exclusivo, regra do formato
        f"SUMMARY:{_ics_texto(r.get('Nome do Evento', ''))}",
        f"LOCATION:{_ics_texto(onde)}",
        f"DESCRIPTION:{_ics_texto(desc)}",
        f"URL:{url_ficha}",
        "TRANSP:TRANSPARENT",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(_dobrar(l) for l in linhas) + "\r\n"


def jsonld(r, url_ficha):
    ini, fim = datas(r)
    if not ini:
        return ""
    lugar = {"@type": "Place", "name": r.get("Local") or r.get("Cidade", ""),
             "address": {"@type": "PostalAddress", "addressLocality": r.get("Cidade", ""), "addressRegion": r.get("Estado", ""), "addressCountry": "BR"}}
    dados = {"@context": "https://schema.org", "@type": "Event", "name": r.get("Nome do Evento", ""),
             "startDate": ini.isoformat(), "endDate": fim.isoformat(),
             "eventStatus": "https://schema.org/EventScheduled",
             "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
             "location": lugar, "url": url_ficha, "description": texto_apresentacao(r)}
    if r.get("Organizador"):
        dados["organizer"] = {"@type": "Organization", "name": r["Organizador"]}
    corpo = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{corpo}</script>'


def fato(rotulo, valor_html, pequeno=""):
    if not valor_html:
        return ""
    return f'<div class="fact"><span>{e(rotulo)}</span><b>{valor_html}</b>{f"<small>{e(pequeno)}</small>" if pequeno else ""}</div>'


def conteudo(base, r, s, tabela_ibge, org, relac, tem_agenda):
    nome = r.get("Nome do Evento", "")
    cidade, uf = r.get("Cidade", ""), r.get("Estado", "")
    org_html = ""
    if r.get("Organizador"):
        org_html = f'<a href="{base}{org["_url"]}">{e(r["Organizador"])}</a>' if org else e(r["Organizador"])
    fatos = (fato("Data ou período", e(quando(r))) + fato("Município e UF", e(f"{cidade}, {uf}")) +
             fato("Local", e(r.get("Local", ""))) + fato("Organizador", org_html))
    servicos = []
    if local_conhecido(r) or coordenadas(r):
        pt = coordenadas(r)
        destino = f"{pt[0]},{pt[1]}" if pt else ", ".join(p for p in (r.get("Local"), cidade, uf) if p)
        servicos.append(f'<a class="btn red" href="https://www.google.com/maps/dir/?api=1&amp;destination={quote(destino)}" target="_blank" rel="noopener noreferrer">Como chegar<span class="sr-only"> (abre em nova aba)</span></a>')
    if tem_agenda:
        servicos.append(f'<a class="btn" href="{base}{r["_url"]}agenda.ics" download="{e(r["_id"])}.ics">Adicionar à agenda</a>')
    ig = c.instagram_url(r.get("Instagram"))
    if ig:  # padrão do Conheça para todo o site: só a palavra INSTAGRAM, sem perfil; nome no rótulo para leitores de tela
        servicos.append(f'<a class="btn" href="{ig}" target="_blank" rel="noopener noreferrer" aria-label="Instagram de {e(nome)} (abre em nova aba)">INSTAGRAM</a>')
    servicos.append('<button class="btn ghost" type="button" data-compartilhar>Compartilhar</button>')
    correcao = c.link_correcao(base, r)
    servicos.append(f'<a class="btn ghost" href="{correcao}">Corrigir informação</a>')

    pt = coordenadas(r)
    ref = tabela_ibge.get(r.get("_ibge"), {})
    if pt:
        mapa = (f'<div class="loc-map" data-mapa-ficha="exato" data-lat="{pt[0]}" data-lng="{pt[1]}" '
                f'role="img" aria-label="Mapa com a localização exata de {e(nome)}"></div>')  # exata: sem nota de precisão
    elif ref:
        mapa = (f'<div class="loc-map muni" data-mapa-ficha="municipio" data-lat="{ref["lat"]}" data-lng="{ref["lng"]}" '
                f'role="img" aria-label="Mapa com círculo no município de {e(cidade)}, {e(uf)}"></div>'
                '<p class="loc-note"><b>Localização aproximada.</b> O mapa indica o município, não o endereço exato da feira.</p>')
    else:
        mapa = ""
    ig_txt = " no Instagram" if ig else ""
    if s == "realizada":
        quadro_garimpo = ('<div class="share-box"><h2>Quer garimpar?</h2><p>Confira as próximas feiras de discos cadastradas no Circuito.</p>'
                          f'<a class="btn ghost" href="{base}feiras/?aba=proximas">Ver outras feiras próximas</a></div>')
    else:
        quadro_garimpo = ('<div class="share-box"><h2>Vai garimpar?</h2><p>Confira data, horário e entrada antes de sair. '
                          f'Mudanças de última hora são informadas pelo organizador{ig_txt}.</p>'
                          f'<a class="btn ghost" href="{base}feiras/?aba=proximas">Ver outras feiras próximas</a></div>')
    linhas_rel = "".join(c.linha_feira(base, o, situacao="proxima") for o in relac)
    return f"""<div class="limite pagina-ficha">
{c.trilha(base, [("Início", ""), ("Explore", "feiras/"), ("Feiras de vinil", "feiras/"), (nome, None)])}
<article class="ficha">
<div class="ficha-top"><a class="back-btn" href="{base}feiras/">← Voltar para as feiras</a>{tag_status(s)}</div>
{faixa(s)}
<div class="ficha-grid"><div>
<h1>{e(nome)}</h1>
<p class="lede"><b>{e(cidade)}, {e(uf)}.</b> {e(texto_apresentacao(r))}</p>
<div class="fact-grid">{fatos}</div>
<div class="service-row">{"".join(servicos)}</div>
{quadro_garimpo}
</div>
<aside class="ficha-side" aria-label="Localização e correção">
<div class="subhead"><h2>Localização</h2></div>{mapa}
<div class="share-box"><h2>Informação incorreta?</h2><p>Data, endereço, horário ou organizador diferentes do cadastro podem ser corrigidos pela redação, com curadoria editorial.</p>
<a class="btn ghost" href="{correcao}">Corrigir informação</a></div>
</aside></div>
<section class="related" aria-labelledby="titulo-relacionadas"><div class="subhead"><h2 id="titulo-relacionadas">Também no Circuito</h2><span class="scope">feiras próximas em {e(uf)} e no Brasil</span></div>
<div class="rows">{linhas_rel}</div></section>
</article></div>"""


def gerar(registros, tabela_ibge, hoje, agora_utc, base, site_url, gravar):
    """Gera todas as fichas de feiras. gravar(caminho_relativo, texto, **opcoes_pagina) cuida da escrita.
    Devolve contagens para o registro e a Summary."""
    feiras = registros["Feiras"]
    situ = {id(r): situacao(r, hoje) for r in feiras}
    proximas = sorted((r for r in feiras if situ[id(r)] == "proxima"), key=lambda r: (r.get("Data", ""), r.get("Nome do Evento", "")))
    achar_org = ligar_organizadores(registros)
    cont = {"fichas": 0, "agenda": 0, "organizador_ligado": 0, "como_chegar": 0, "exato": 0, "municipio": 0,
            "por_situacao": {k: 0 for k in STATUS}}
    for r in feiras:
        s = situ[id(r)]
        org = achar_org(r) if r.get("Organizador") else None
        tem_agenda = s == "proxima" and datas(r)[0] is not None
        url_ficha = site_url.rstrip("/") + "/" + r["_url"]
        corpo = conteudo(base, r, s, tabela_ibge, org, relacionadas(r, proximas), tem_agenda)
        titulo = f"{r.get('Nome do Evento', '')} · Feiras de vinil · Circuito do Vinil BR"
        desc = f"{quando(r)}. {r.get('Cidade', '')}, {r.get('Estado', '')}. {texto_apresentacao(r)}"
        gravar(r["_url"] + "index.html", corpo, titulo=titulo, descricao=desc[:300], cabeca=jsonld(r, url_ficha) +
               f'<link rel="canonical" href="{e(url_ficha)}">')
        if tem_agenda:
            gravar(r["_url"] + "agenda.ics", ics(r, url_ficha, agora_utc), bruto=True)
            cont["agenda"] += 1
        cont["fichas"] += 1
        cont["por_situacao"][s] += 1
        cont["organizador_ligado"] += bool(org)
        cont["como_chegar"] += local_conhecido(r) or bool(coordenadas(r))
        cont["exato" if coordenadas(r) else "municipio"] += 1
    return cont
