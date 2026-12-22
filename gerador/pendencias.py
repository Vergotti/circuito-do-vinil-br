"""Relatório de pendências automático (operação 2.5).

Roda a cada geração, com as mesmas regras da auditoria da Etapa 1, sobre os campos autorizados.
Como o repositório é público, o relatório mostra só contagens, aba, número da linha, coluna e código
do motivo. Nunca mostra nomes, endereços, textos ou valores da planilha.

O relatório informa; não altera a planilha e não impede a publicação. A exceção é a trava de queda
anormal (seção 7 do plano): se uma categoria cair mais de 10% em relação ao site publicado, a
publicação é interrompida e o site anterior continua no ar.
"""
import collections
import datetime
import math
import re

import leitura

MOTIVOS = {
    "B01": ("Bloqueante", "Município não encontrado na UF informada"),
    "B02": ("Bloqueante", "UF inválida"),
    "B03": ("Bloqueante", "Campo obrigatório vazio"),
    "B04": ("Bloqueante", "Possível duplicidade de outra linha"),
    "B05": ("Bloqueante", "Data em formato não reconhecido (esperado AAAA-MM-DD)"),
    "B06": ("Bloqueante", "Valor fora da lista permitida (tipo da feira ou classificação do bar)"),
    "B07": ("Bloqueante", "Coordenada ilegível ou fora do Brasil"),
    "B08": ("Bloqueante", "Data vazia em feira que não é recorrente"),
    "A01": ("Alerta", "Coordenada a mais de 50 km da sede do município (não é excluída)"),
    "A02": ("Alerta", "Mesmo nome, cidade e UF de outra linha, com endereço diferente (provável unidade)"),
    "A03": ("Alerta", "Mesmo Instagram em registros de nomes diferentes"),
    "A04": ("Alerta", "Feira marcada como Realizada com data futura"),
    "A05": ("Alerta", "Local da feira vazio"),
    "A06": ("Alerta", "Data editorial em formato não reconhecido (esperado: Mai 2026)"),
    "A07": ("Alerta", "Registro sem ID: fica fora do site até o script de IDs preencher a coluna"),
    "B09": ("Bloqueante", "ID repetido na mesma aba (a publicação é bloqueada)"),
    "B10": ("Bloqueante", "ID fora do formato: só letras minúsculas sem acento, números e hífen (a publicação é bloqueada)"),
    "I01": ("Informativo", "Feira marcada como Proxima com data passada (a automação de status resolve)"),
    "I02": ("Informativo", "Grafia do município diferente da oficial (a geração usa o código IBGE)"),
    "I03": ("Informativo", "Coordenada com vírgula sobrando no fim (a geração ignora)"),
}
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
OBRIGATORIOS = {
    "Feiras": ["Nome do Evento", "Estado", "Cidade", "Tipo"], "Lojas": ["Nome", "Estado", "Cidade", "Endereço"],
    "Lojas Online": ["Nome", "Estado", "Cidade"], "Organizadores": ["Nome", "Estado", "Cidade"],
    "Bares de Escuta": ["Nome", "UF", "Cidade", "Endereço", "Tipo"], "Leiloes": ["Nome", "Estado", "Cidade"],
    "Fabricantes": ["Nome", "Estado", "Cidade", "Tipo"], "Guia": ["Título", "Data", "Link"],
    "Na Agulha": ["Título", "Data", "Link"], "No Lado B": ["Título", "Data", "Link"],
}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def _km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _num(v):
    t = str(v or "").strip().rstrip(",;").strip()
    if t.count(",") == 1 and "." not in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def auditar(registros, tabela, norm, hoje):
    """tabela: municípios por (UF, nome normalizado). Devolve lista de (codigo, aba, linha, coluna)."""
    achados = []
    def add(cod, aba, r, campo=""):
        letra = leitura.COLUNAS.get(aba, {}).get(campo, "")
        achados.append((cod, aba, r["_linha"], f"{letra} ({campo})" if letra else campo))

    for aba, lista in registros.items():
        uf_col = "UF" if aba == "Bares de Escuta" else "Estado"
        nome_col = "Nome do Evento" if aba == "Feiras" else ("Título" if aba in ("Guia", "Na Agulha", "No Lado B") else "Nome")
        vistos, igs = {}, collections.defaultdict(list)
        for r in lista:
            for c in OBRIGATORIOS.get(aba, []):
                if not r.get(c):
                    add("B03", aba, r, c)
            if aba in ("Guia", "Na Agulha", "No Lado B"):
                d = r.get("Data", "")
                m = re.fullmatch(r"([A-Za-zçÇ]{3})\w*\.?\s+(\d{4})", d)
                if d and (not m or norm(m.group(1))[:3] not in MESES):
                    add("A06", aba, r, "Data")
                continue
            uf, cid = r.get(uf_col, "").upper(), r.get("Cidade", "")
            if uf and uf not in UFS:
                add("B02", aba, r, uf_col)
            elif uf and cid:
                m = tabela.get((uf, norm(cid)))
                if not m:
                    add("B01", aba, r, "Cidade")
                elif m["municipio"] != cid:
                    add("I02", aba, r, "Cidade")
            if aba in ("Lojas", "Bares de Escuta"):
                brutos = (r.get("Latitude", ""), r.get("Longitude", ""))
                la, lo = _num(brutos[0]), _num(brutos[1])
                for campo, v in zip(("Latitude", "Longitude"), brutos):
                    if v and v.strip()[-1:] in ",;":
                        add("I03", aba, r, campo)
                if la is None or lo is None or not (-34 <= la <= 6 and -74 <= lo <= -28):
                    add("B07", aba, r, "Latitude")
                else:
                    m = tabela.get((uf, norm(cid)))
                    if m and _km((la, lo), (m["lat"], m["lng"])) > 50:
                        add("A01", aba, r, "Latitude")
            chave = (norm(r.get(nome_col)), norm(cid), uf) + ((r.get("Data", ""),) if aba == "Feiras" else ())
            end = norm(r.get("Endereço", ""))
            if chave in vistos:
                if aba in ("Lojas", "Bares de Escuta") and end and vistos[chave] and end != vistos[chave]:
                    add("A02", aba, r, nome_col)
                else:
                    add("B04", aba, r, nome_col)
            else:
                vistos[chave] = end
            ig = re.sub(r"^https?://(www\.)?instagram\.com/", "", r.get("Instagram", "").lower()).strip("@/ ")
            if ig and aba in ("Lojas", "Bares de Escuta", "Lojas Online"):
                igs[ig].append(r)
            if aba == "Feiras":
                tipo, d = r.get("Tipo", ""), r.get("Data", "")
                if tipo and tipo not in ("Realizada", "Proxima", "Recorrente"):
                    add("B06", aba, r, "Tipo")
                if not r.get("Local"):
                    add("A05", aba, r, "Local")
                if not d:
                    if tipo != "Recorrente":
                        add("B08", aba, r, "Data")
                else:
                    try:
                        dd = datetime.date.fromisoformat(d[:10])
                        if tipo == "Proxima" and dd < hoje:
                            add("I01", aba, r, "Tipo")
                        if tipo == "Realizada" and dd > hoje:
                            add("A04", aba, r, "Tipo")
                    except ValueError:
                        add("B05", aba, r, "Data")
            if aba == "Bares de Escuta" and r.get("Tipo") and r["Tipo"] not in ("Listening Bar", "Hi-Fi Bar/Café", "Vinyl Spot"):
                add("B06", aba, r, "Tipo")
        for ig, rs in igs.items():
            if len(rs) > 1 and len({norm(x.get(nome_col)) for x in rs}) > 1:
                for x in rs[1:]:
                    add("A03", aba, x, "Instagram")
    return achados


def relatorio_md(achados, rotulos):
    """Texto do relatório: contagens por aba e nível; bloqueantes e alertas linha a linha; informativos só contados."""
    cont = collections.Counter((a, MOTIVOS[c][0]) for c, a, _, _ in achados)
    abas = sorted({a for _, a, _, _ in achados}, key=lambda a: list(rotulos).index(a) if a in rotulos else 99)
    n = collections.Counter(MOTIVOS[c][0] for c, _, _, _ in achados)
    out = ["## Relatório de pendências", "",
           f"**{n['Bloqueante']} bloqueante(s) · {n['Alerta']} alerta(s) · {n['Informativo']} informativo(s).** "
           "Só contagens, linhas, colunas e códigos; nenhum valor da planilha.", ""]
    if abas:
        out += ["| Aba | Bloqueantes | Alertas | Informativos |", "| --- | ---: | ---: | ---: |"]
        out += [f"| {rotulos.get(a, a)} | {cont[(a, 'Bloqueante')]} | {cont[(a, 'Alerta')]} | {cont[(a, 'Informativo')]} |" for a in abas]
    for nivel in ("Bloqueante", "Alerta"):
        itens = [x for x in achados if MOTIVOS[x[0]][0] == nivel]
        if itens:
            out += ["", f"### {nivel}s", "", "| Código | Aba | Linha | Coluna |", "| --- | --- | ---: | --- |"]
            out += [f"| {c} | {a} | {l} | {col} |" for c, a, l, col in sorted(itens, key=lambda x: (x[0], x[1], x[2]))]
    usados = sorted({c for c, _, _, _ in achados})
    if usados:
        out += ["", "### Códigos", ""] + [f"- **{c}** ({MOTIVOS[c][0].lower()}): {MOTIVOS[c][1]}" for c in usados]
    return "\n".join(out) + "\n"


def queda_anormal(atual, anterior, limite=0.10):
    """Compara as contagens com as do site publicado. Devolve a lista de categorias com queda acima do limite."""
    from config import LEGADO_LEIA
    quedas = []
    for aba, d in (anterior or {}).get("abas", {}).items():
        if aba in LEGADO_LEIA:
            continue
        antes = d.get("registros") or 0
        agora = atual.get("abas", {}).get(aba, {}).get("registros", 0)
        if antes >= 10 and agora < antes * (1 - limite):
            quedas.append((aba, antes, agora))
    return quedas
