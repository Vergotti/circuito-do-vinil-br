"""Fontes privadas do Leia (operações 5.1 e 5.2): planilha editorial e pasta de matérias no Google Drive.

As duas são lidas pela mesma conta de serviço da planilha-mãe, só como leitora.
Regras fixas:
- lista explícita de campos autorizados (CAMPOS); coluna nova fica fora até ser aprovada;
- as mensagens citam só código, linha e campo; nunca título, slug, nome de arquivo ou identificador;
- conteúdo de matéria só é baixado quando o status da linha é Publicado (a partir da operação 5.2).
Usado pelo teste de acesso (testar_leia.py) e, desde a operação 5.2, pela página da matéria (leia_paginas.py).
"""
import datetime
import json
import os
import re

ESCOPOS = ["https://www.googleapis.com/auth/spreadsheets.readonly", "https://www.googleapis.com/auth/drive.readonly"]
SHEETS = "https://sheets.googleapis.com/v4/spreadsheets"
DRIVE = "https://www.googleapis.com/drive/v3/files"
TIPO_PASTA = "application/vnd.google-apps.folder"

ABA = "EDITORIAL"
OBRIGATORIOS = ["Título", "Slug", "Linha fina", "Seção", "Data de publicação", "Status"]
OPCIONAIS = ["Destaque LEIA", "Destaque seção", "Tema", "Palavras-chave", "Última atualização", "Autor",
             "Crédito da capinha", "Texto alternativo", "URL original"]
CAMPOS = OBRIGATORIOS + OPCIONAIS

SECOES = ["Lado B", "Na Agulha", "Guias"]
STATUS = ["Rascunho", "Publicado", "Arquivado"]
SLUGS_RESERVADOS = {"lado-b", "na-agulha", "guias", "acervo", "previa"}
ARQUIVO_MATERIA = "materia.html"
ARQUIVOS_CAPA = {"capa.jpg", "capa.jpeg", "capa.png", "capa.webp"}

MOTIVOS = {
    "L01": "campo obrigatório vazio",
    "L02": "slug fora do formato (só letras minúsculas sem acento, números e hífen)",
    "L03": "slug repetido",
    "L04": "slug reservado pelo site",
    "L05": "seção fora da lista",
    "L06": "status fora da lista",
    "L07": "data inválida (use AAAA-MM-DD)",
    "L08": "pasta da matéria não encontrada",
    "L09": "materia.html não encontrado na pasta",
    "L10": "capinha ausente ou em duplicidade na pasta",
    "L11": "destaque do Leia fora de 1, 2 ou 3",
    "L12": "posição de destaque repetida",
    "L13": "pasta sem linha na planilha",
    "L14": "duas pastas com o mesmo nome",
}


class ErroFonte(Exception):
    """Erro com mensagem própria, segura para os registros públicos."""


def identificador(valor):
    """Aceita o ID puro ou o endereço completo da planilha ou da pasta."""
    v = str(valor or "").strip()
    m = re.search(r"/(?:d|folders)/([A-Za-z0-9_-]{15,})", v)
    if m:
        return m.group(1)
    return v if re.fullmatch(r"[A-Za-z0-9_-]{15,}", v) else ""


def abrir_sessao():
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    try:
        info = json.loads(os.environ["GOOGLE_SA_KEY"])
        return AuthorizedSession(service_account.Credentials.from_service_account_info(info, scopes=ESCOPOS))
    except Exception:
        raise ErroFonte("a chave da conta de serviço não foi aceita (Secret GOOGLE_SA_KEY)") from None


def _pedir(sessao, url, params, o_que):
    """Pedido de leitura. Nunca repassa a exceção original, que poderia trazer o endereço com o ID."""
    try:
        r = sessao.get(url, params=params, timeout=60)
    except Exception as ex:
        raise ErroFonte(f"falha de conexão ao ler {o_que} ({type(ex).__name__})") from None
    if r.status_code == 200:
        return r
    motivo = ""
    try:
        motivo = json.dumps(r.json())
    except Exception:
        pass
    if r.status_code == 403 and ("accessNotConfigured" in motivo or "SERVICE_DISABLED" in motivo):
        raise ErroFonte(f"a API do Google usada para ler {o_que} não está ativada no projeto")
    if r.status_code in (403, 404):
        raise ErroFonte(f"a conta de serviço não tem acesso a {o_que}; confira o compartilhamento e o Secret (HTTP {r.status_code})")
    raise ErroFonte(f"resposta inesperada ao ler {o_que} (HTTP {r.status_code})")


def data_iso(valor):
    """Data completa em AAAA-MM-DD ou DD/MM/AAAA. Devolve None se não for uma data."""
    v = str(valor or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(v, formato).date()
        except ValueError:
            pass
    return None


def ler_cadastro(sessao, planilha):
    """Linhas da aba EDITORIAL, só com os campos autorizados. Devolve (linhas, colunas_fora_da_lista)."""
    r = _pedir(sessao, f"{SHEETS}/{planilha}", {"fields": "sheets.properties.title"}, "a planilha editorial")
    abas = [s["properties"]["title"] for s in r.json().get("sheets", [])]
    if ABA not in abas:
        raise ErroFonte(f"a planilha editorial não tem a aba {ABA}")
    r = _pedir(sessao, f"{SHEETS}/{planilha}/values/'{ABA}'", {"valueRenderOption": "FORMATTED_VALUE"}, "a planilha editorial")
    valores = r.json().get("values", [])
    cab = [str(c).strip() for c in (valores[0] if valores else [])]
    faltam = [c for c in CAMPOS if c not in cab]
    if faltam:
        raise ErroFonte(f"faltam colunas na aba {ABA}: {', '.join(faltam)}")
    if len([c for c in cab if c in CAMPOS]) != len(CAMPOS):
        raise ErroFonte(f"há colunas repetidas na aba {ABA}")
    idx = {c: cab.index(c) for c in CAMPOS}
    linhas = []
    for n, linha in enumerate(valores[1:], start=2):
        cel = [str(c).strip() for c in linha] + [""] * (len(cab) - len(linha))
        reg = {c: cel[idx[c]] for c in CAMPOS}
        if any(reg.values()):
            linhas.append({"_linha": n, **reg})
    return linhas, len([c for c in cab if c and c not in CAMPOS])


def listar(sessao, pasta):
    """Itens diretos de uma pasta do Drive (sem a lixeira)."""
    itens, pagina = [], None
    while True:
        params = {"q": f"'{pasta}' in parents and trashed = false", "pageSize": 1000,
                  "fields": "nextPageToken,files(id,name,mimeType,size,md5Checksum,modifiedTime)"}
        if pagina:
            params["pageToken"] = pagina
        d = _pedir(sessao, DRIVE, params, "a pasta Leia do Drive").json()
        itens += d.get("files", [])
        pagina = d.get("nextPageToken")
        if not pagina:
            return itens


def listar_materias(sessao, pasta):
    """Pastas de matérias: {slug: [arquivos]}. Nomes que começam com _ são internos e ficam fora.
    Devolve também as pastas internas e a quantidade de nomes repetidos."""
    materias, internas, repetidas = {}, {}, 0
    for item in listar(sessao, pasta):
        if item["mimeType"] != TIPO_PASTA:
            continue
        if item["name"].startswith("_"):
            internas[item["name"]] = item["id"]
            continue
        if item["name"] in materias:
            repetidas += 1
            continue
        materias[item["name"]] = listar(sessao, item["id"])
    return materias, internas, repetidas


def baixar(sessao, arquivo_id):
    return _pedir(sessao, f"{DRIVE}/{arquivo_id}", {"alt": "media"}, "um arquivo do Drive").content


def capacidades(sessao, item_id, o_que):
    """Permissões da própria conta no item. Só leitura: nenhuma tentativa de escrita é feita."""
    r = _pedir(sessao, f"{DRIVE}/{item_id}", {"fields": "mimeType,capabilities(canEdit,canAddChildren,canDelete,canShare)"}, o_que)
    return r.json().get("capabilities", {})


def conferir(linhas, materias, repetidas=0):
    """Conferência do cadastro contra as pastas. Devolve [(código, linha ou None, campo, status)]."""
    achados = []
    slugs, destaques = {}, {}
    for r in linhas:
        n, st = r["_linha"], r["Status"]

        def add(cod, campo):
            achados.append((cod, n, campo, st))

        for c in OBRIGATORIOS:
            if not r[c]:
                add("L01", c)
        if st and st not in STATUS:
            add("L06", "Status")
        if r["Seção"] and r["Seção"] not in SECOES:
            add("L05", "Seção")
        for c in ("Data de publicação", "Última atualização"):
            if r[c] and not data_iso(r[c]):
                add("L07", c)
        s = r["Slug"]
        if s:
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", s):
                add("L02", "Slug")
            if s in SLUGS_RESERVADOS:
                add("L04", "Slug")
            if s in slugs:
                add("L03", "Slug")
            slugs.setdefault(s, n)
            if s not in materias:
                add("L08", "Slug")
            else:
                nomes = [a["name"].lower() for a in materias[s]]
                if nomes.count(ARQUIVO_MATERIA) != 1:
                    add("L09", "Slug")
                if len([a for a in nomes if a in ARQUIVOS_CAPA]) != 1:
                    add("L10", "Slug")
        d = r["Destaque LEIA"]
        if d:
            if d not in ("1", "2", "3"):
                add("L11", "Destaque LEIA")
            elif st == "Publicado":
                if d in destaques:
                    add("L12", "Destaque LEIA")
                destaques.setdefault(d, n)
    achados += [("L13", None, "", "") for s in materias if s not in slugs]
    achados += [("L14", None, "", "")] * repetidas
    return achados


def valores_privados(linhas, materias):
    """Textos que nunca podem aparecer nos registros: cadastro inteiro e nomes das pastas."""
    livres = set(SECOES) | set(STATUS) | {""}
    v = {r[c] for r in linhas for c in CAMPOS} | set(materias)
    return {x for x in v if len(x) >= 6 and x not in livres and not data_iso(x)}


# ---------- operação 5.2: as duas origens, com a mesma forma de uso ----------
PASTA_IMAGENS = "imagens"


class FonteDrive:
    """Planilha editorial e pasta do Drive, pela conta de serviço (no GitHub Actions)."""

    def __init__(self, planilha, pasta, sessao=None):
        self.sessao = sessao or abrir_sessao()
        self.linhas, _ = ler_cadastro(self.sessao, planilha)
        self.materias, _, self.repetidas = listar_materias(self.sessao, pasta)

    def conteudo(self, arquivo):
        return baixar(self.sessao, arquivo["id"])

    def imagens(self, slug):
        sub = [a for a in self.materias[slug] if a["name"] == PASTA_IMAGENS and a.get("mimeType") == TIPO_PASTA]
        itens = listar(self.sessao, sub[0]["id"]) if sub else []
        return {a["name"]: (lambda a=a: self.conteudo(a)) for a in itens if a.get("mimeType") != TIPO_PASTA}


class FonteLocal:
    """Pasta do computador com a planilha em .xlsx e a pasta Leia (só para testes fora do GitHub)."""

    def __init__(self, raiz):
        import openpyxl
        xlsx = sorted(f for f in os.listdir(raiz) if f.endswith(".xlsx"))[0]
        linhas = list(openpyxl.load_workbook(os.path.join(raiz, xlsx), data_only=True)[ABA].iter_rows(values_only=True))
        cab = [str(c or "").strip() for c in linhas[0]]
        texto = lambda v: "" if v is None else v.date().isoformat() if hasattr(v, "date") else str(v).strip()
        self.linhas = []
        for n, l in enumerate(linhas[1:], start=2):
            reg = {c: texto(l[cab.index(c)]) for c in CAMPOS}
            if any(reg.values()):
                self.linhas.append({"_linha": n, **reg})
        self.materias, self.repetidas = {}, 0
        base = os.path.join(raiz, "Leia")
        for slug in sorted(os.listdir(base)):
            p = os.path.join(base, slug)
            if os.path.isdir(p) and not slug.startswith("_"):
                self.materias[slug] = [{"name": f, "caminho": os.path.join(p, f)} for f in sorted(os.listdir(p))]

    def conteudo(self, arquivo):
        with open(arquivo["caminho"], "rb") as f:
            return f.read()

    def imagens(self, slug):
        sub = [a["caminho"] for a in self.materias[slug] if a["name"] == PASTA_IMAGENS]
        nomes = os.listdir(sub[0]) if sub else []
        return {n: (lambda n=n: self.conteudo({"caminho": os.path.join(sub[0], n)})) for n in nomes}


def abrir_fonte(local=None):
    """Fonte configurada, ou None quando os Secrets do Leia não existem."""
    if local:
        return FonteLocal(local)
    planilha, pasta = identificador(os.environ.get("EDITORIAL_SHEET_ID")), identificador(os.environ.get("LEIA_FOLDER_ID"))
    if not os.environ.get("EDITORIAL_SHEET_ID") and not os.environ.get("LEIA_FOLDER_ID"):
        return None
    if not planilha or not pasta:
        raise ErroFonte("Secret do Leia ausente ou fora do formato (EDITORIAL_SHEET_ID e LEIA_FOLDER_ID)")
    return FonteDrive(planilha, pasta)
