"""Teste de acesso às fontes do Leia (operação 5.1). Não gera nem publica nada.

Uso: python gerador/testar_leia.py   (no GitHub Actions, pelo fluxo "Testar acesso do Leia")
Variáveis: GOOGLE_SA_KEY, EDITORIAL_SHEET_ID e LEIA_FOLDER_ID (Secrets do GitHub).

O relatório traz só contagens, códigos e números de linha. Ele é montado na memória e conferido contra os
valores privados antes de ser impresso; se algum aparecer, o relatório inteiro é descartado.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leia_fontes as lf  # noqa: E402
import seguranca  # noqa: E402

PASTA_TESTE, ARQUIVO_TESTE = "_teste", "leitura.txt"
CONTEUDO_TESTE = "Circuito do Vinil BR 2027. Arquivo de teste de leitura do Leia."


def acesso_publico(anonimo, url, marcas):
    """Tenta abrir sem login. Devolve "negado", "aberto" ou "inconclusivo"."""
    try:
        r = anonimo.get(url, timeout=60, allow_redirects=True)
    except Exception:
        return "inconclusivo"
    if r.status_code in (401, 403, 404) or "accounts.google.com" in r.url:
        return "negado"
    if r.status_code == 200 and any(m and m in r.text for m in marcas):
        return "aberto"
    return "inconclusivo"


def testar(sessao, anonimo, planilha, pasta):
    """Devolve (linhas do relatório, aprovado, valores privados)."""
    rel, ok, privados = [], True, {planilha, pasta}

    def item(certo, texto):
        nonlocal ok
        ok = ok and certo
        rel.append(f"{'OK  ' if certo else 'ERRO'} · {texto}")

    linhas, fora = lf.ler_cadastro(sessao, planilha)
    privados |= lf.valores_privados(linhas, {})
    item(True, f"Planilha editorial lida: {len(lf.CAMPOS)} colunas esperadas, {len(linhas)} linha(s) preenchida(s)")
    if fora:
        rel.append(f"AVISO · {fora} coluna(s) fora da lista autorizada, ignorada(s)")
    for s in lf.STATUS:
        rel.append(f"     · {s}: {sum(r['Status'] == s for r in linhas)}")

    materias, internas, repetidas = lf.listar_materias(sessao, pasta)
    privados |= lf.valores_privados(linhas, materias)
    item(True, f"Pasta Leia lida: {len(materias)} pasta(s) de matéria")

    arq = [a for a in (lf.listar(sessao, internas[PASTA_TESTE]) if PASTA_TESTE in internas else []) if a["name"] == ARQUIVO_TESTE]
    if arq:
        lido = lf.baixar(sessao, arq[0]["id"]).decode("utf-8", errors="replace").strip()
        item(lido == CONTEUDO_TESTE, "Conteúdo do arquivo de teste lido e conferido" if lido == CONTEUDO_TESTE else "Conteúdo do arquivo de teste diferente do esperado")
        privados.add(arq[0]["id"])
    else:
        item(False, "Arquivo de teste não encontrado na pasta _teste")

    for alvo, nome in ((planilha, "planilha editorial"), (pasta, "pasta Leia")):
        cap = lf.capacidades(sessao, alvo, "a " + nome)
        so_leitura = bool(cap) and not any(cap.get(k) for k in ("canEdit", "canAddChildren", "canDelete", "canShare"))
        item(so_leitura, f"Conta de serviço só como leitora: {nome}" if so_leitura else f"A conta de serviço pode alterar: {nome}; mude o acesso para Leitor")

    publicos = [("planilha editorial", f"https://docs.google.com/spreadsheets/d/{planilha}/gviz/tq?tqx=out:csv&sheet={lf.ABA}", lf.OBRIGATORIOS[:1]),
                ("pasta Leia", f"https://drive.google.com/drive/folders/{pasta}", [PASTA_TESTE, *materias])]
    if arq:
        publicos.append(("arquivo de teste", f"https://drive.google.com/uc?export=download&id={arq[0]['id']}", [CONTEUDO_TESTE]))
    for nome, url, marcas in publicos:
        res = acesso_publico(anonimo, url, marcas)
        if res == "inconclusivo":
            rel.append(f"AVISO · Acesso sem login inconclusivo: {nome}; confira no Drive se o acesso geral está como Restrito")
        else:
            item(res == "negado", f"Acesso sem login negado: {nome}" if res == "negado" else f"ABERTO sem login: {nome}; mude o acesso geral para Restrito")

    achados = lf.conferir(linhas, materias, repetidas)
    rel.append("")
    rel.append(f"Conferência do cadastro: {len(achados)} item(ns)")
    for cod, n, campo, st in sorted(achados, key=lambda a: (a[1] or 10 ** 6, a[0])):
        onde = f"linha {n} · {campo}" if n else "pasta"
        rel.append(f"  - {cod} · {onde} · {lf.MOTIVOS[cod]}" + (" · a completar antes de publicar" if st != "Publicado" and n else ""))
    return rel, ok, privados


def relatorio_seguro(rel, privados):
    texto = "\n".join(rel)
    if any(v in texto for v in privados if v) or any(p.search(texto) for p in seguranca.PADROES.values()):
        return None
    return texto


def main():
    planilha = lf.identificador(os.environ.get("EDITORIAL_SHEET_ID"))
    pasta = lf.identificador(os.environ.get("LEIA_FOLDER_ID"))
    ok, privados = False, {planilha, pasta}
    if not os.environ.get("GOOGLE_SA_KEY") or not planilha or not pasta:
        rel = ["ERRO · Secret ausente ou fora do formato: confira GOOGLE_SA_KEY, EDITORIAL_SHEET_ID e LEIA_FOLDER_ID"]
    else:
        try:
            import requests
            rel, ok, privados = testar(lf.abrir_sessao(), requests.Session(), planilha, pasta)
        except lf.ErroFonte as ex:
            rel = [f"ERRO · {ex}"]
        except Exception as ex:
            rel = [f"ERRO · falha inesperada ({type(ex).__name__})"]
    rel += ["", "RESULTADO: acesso aprovado." if ok else "RESULTADO: acesso não aprovado. Veja os itens com ERRO."]
    texto = relatorio_seguro(rel, privados)
    if texto is None:
        ok, texto = False, "ERRO · relatório descartado: ele conteria um valor privado.\n\nRESULTADO: acesso não aprovado."
    print(texto, flush=True)
    resumo = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumo:
        with open(resumo, "a", encoding="utf-8") as f:
            f.write("## Teste de acesso do Leia\n\n```text\n" + texto + "\n```\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
