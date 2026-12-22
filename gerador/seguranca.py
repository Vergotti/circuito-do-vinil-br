"""Varredura de segurança de todos os artefatos públicos.

Confere cada arquivo da pasta publicada e os arquivos de registro (log e resumo da execução).
Bloqueia a publicação se encontrar:
- sinais de credencial (chave privada, conta de serviço, token);
- qualquer endereço de e-mail;
- o ID da planilha-mãe;
- qualquer valor de coluna ou aba fora da allowlist (por exemplo, os e-mails dos organizadores).
As mensagens dizem só o arquivo e o tipo de problema; nunca repetem o valor encontrado.
"""
import os
import re

PADROES = {
    "chave privada": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\"private_key\"|private_key_id"),
    "credencial de conta de serviço": re.compile(r"\"type\"\s*:\s*\"service_account\"|iam\.gserviceaccount\.com"),
    "token de acesso": re.compile(r"\bya29\.[0-9A-Za-z_\-]{20,}"),
    "endereço de e-mail": re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
}
# Operação 6.4: o e-mail institucional é a única exceção, e só nas duas páginas definidas pelo editor em 21/12
# (Política de privacidade e Política de uso da base). Em qualquer outro arquivo, continua bloqueando.
EMAIL_INSTITUCIONAL = "circuitodovinil@gmail.com"
PAGINAS_COM_EMAIL = (os.sep + os.path.join("privacidade", "index.html"), os.sep + os.path.join("politica-de-uso-da-base", "index.html"))
# Tudo é tratado como texto (inclusive tipos novos, como .ics), exceto os binários conhecidos abaixo.
EXTENSOES_BINARIAS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff", ".woff2", ".ttf", ".otf", ".pdf", ".zip", ".gz"}


def _arquivos(pastas_e_arquivos):
    for item in pastas_e_arquivos:
        if not item or not os.path.exists(item):
            continue
        if os.path.isfile(item):
            yield item
            continue
        for raiz, _, nomes in os.walk(item):
            for nome in nomes:
                yield os.path.join(raiz, nome)


def _fragmentos(protegidos, tamanho=40, passo=20):
    """Valores longos viram trechos sobrepostos, para detectar também vazamentos parciais."""
    saida = set()
    for v in protegidos:
        if len(v) <= tamanho:
            saida.add(v)
        else:
            saida.update(v[i:i + tamanho] for i in range(0, len(v) - tamanho + 1, passo))
            saida.add(v[-tamanho:])
    return saida


def varrer(alvos, protegidos, sheet_id=""):
    problemas, conferidos = [], 0
    protegidos = _fragmentos(protegidos)
    for caminho in _arquivos(alvos):
        conferidos += 1
        ext = os.path.splitext(caminho)[1].lower()
        with open(caminho, "rb") as f:
            bruto = f.read()
        if ext in EXTENSOES_BINARIAS:
            texto = bruto.decode("latin-1")  # binários: confere só sinais de credencial
            alvos_padrao = {k: v for k, v in PADROES.items() if k != "endereço de e-mail"}
        else:
            texto = bruto.decode("utf-8", errors="replace")
            alvos_padrao = PADROES
        texto_padroes = texto
        if caminho.endswith(PAGINAS_COM_EMAIL) and os.path.isfile(caminho):
            texto_padroes = texto.replace(EMAIL_INSTITUCIONAL, "")
        for tipo, padrao in alvos_padrao.items():
            if padrao.search(texto_padroes):
                problemas.append((caminho, tipo))
        if sheet_id and sheet_id in texto:
            problemas.append((caminho, "ID da planilha-mãe"))
        if ext not in EXTENSOES_BINARIAS and any(v in texto for v in protegidos):
            problemas.append((caminho, "valor de coluna ou aba fora da allowlist"))
    return conferidos, problemas
