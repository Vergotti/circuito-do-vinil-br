"""Leitura da planilha-mãe, já filtrada pela allowlist.

Duas origens:
- Sheets API com a conta de serviço (no GitHub Actions), escopo somente leitura;
- arquivo .xlsx local (para testes fora do GitHub).

Devolve dois conjuntos separados:
- registros: só colunas da allowlist (é o único conjunto que segue para a geração);
- protegidos: valores das colunas e abas fora da allowlist, mantidos só em memória para a
  varredura de segurança conferir que nenhum deles vazou. Nunca são gravados nem impressos.
"""
import json
import os

from config import ABAS_CONTROLE, ALLOWLIST, COLUNA_ID, LEGADO_LEIA

ESCOPO = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
# Letra da coluna de cada campo autorizado, por aba (para o relatório de pendências citar linha e coluna).
COLUNAS = {}
# Abas que têm a coluna ID (Operação 4.6); nas demais, o endereço continua provisório.
ABAS_COM_ID = set()


def _letra(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _tabela(valores):
    """Converte linhas brutas em (cabecalho, [(numero_da_linha, lista_de_celulas)])."""
    if not valores:
        return [], []
    cab = [str(c).strip() if c is not None else "" for c in valores[0]]
    linhas = []
    for n, linha in enumerate(valores[1:], start=2):
        celulas = ["" if c is None else str(c) for c in linha]
        celulas += [""] * (len(cab) - len(celulas))
        if any(c.strip() for c in celulas):
            linhas.append((n, celulas))
    return cab, linhas


def _de_api():
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    info = json.loads(os.environ["GOOGLE_SA_KEY"])
    cred = service_account.Credentials.from_service_account_info(info, scopes=ESCOPO)
    sessao = AuthorizedSession(cred)
    base = f"https://sheets.googleapis.com/v4/spreadsheets/{os.environ['SHEET_ID']}"
    r = sessao.get(base, params={"fields": "sheets.properties.title"}, timeout=60)
    r.raise_for_status()
    abas = [s["properties"]["title"] for s in r.json().get("sheets", [])]
    dados = {}
    for aba in abas:
        rv = sessao.get(f"{base}/values/'{aba}'", params={"valueRenderOption": "FORMATTED_VALUE"}, timeout=60)
        rv.raise_for_status()
        dados[aba] = rv.json().get("values", [])
    return dados


def _de_xlsx(caminho):
    import openpyxl

    wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}


def ler(xlsx=None):
    brutos = _de_xlsx(xlsx) if xlsx else _de_api()
    registros, protegidos, ausentes = {}, set(), []
    ABAS_COM_ID.clear()
    for aba, valores in brutos.items():
        if aba in ABAS_CONTROLE:
            continue
        cab, linhas = _tabela(valores)
        cfg = ALLOWLIST.get(aba)
        if cfg is None:
            for _, celulas in linhas:
                protegidos.update(c.strip() for c in celulas)
            continue
        obrigatorias = cfg["publicar"] + cfg["calculo"]
        permitidas = obrigatorias + cfg.get("opcionais", [])
        idx = {c: i for i, c in enumerate(cab) if c}
        COLUNAS[aba] = {c: _letra(idx[c]) for c in permitidas if c in idx}
        if aba not in LEGADO_LEIA:
            ausentes += [f"{aba}: {c}" for c in obrigatorias if c not in idx]
        if COLUNA_ID in cfg.get("opcionais", []) and COLUNA_ID in idx:
            ABAS_COM_ID.add(aba)
        fora = [i for i, c in enumerate(cab) if c not in permitidas]
        lista = []
        for n, celulas in linhas:
            nome = celulas[idx[cfg["nome"]]].strip() if cfg["nome"] in idx else ""
            if not nome:
                continue
            lista.append({"_linha": n, **{c: celulas[idx[c]].strip() for c in permitidas if c in idx}})
            protegidos.update(celulas[i].strip() for i in fora)
        registros[aba] = lista
    faltam_abas = [a for a in ALLOWLIST if a not in brutos and a not in LEGADO_LEIA]
    # Valores protegidos que também existem em colunas permitidas não são segredo: saem da conferência.
    permitidos = {v for lista in registros.values() for r in lista for k, v in r.items() if k != "_linha"}
    protegidos = {v for v in protegidos if len(v) >= 6 and v not in permitidos}
    return registros, protegidos, ausentes, faltam_abas
