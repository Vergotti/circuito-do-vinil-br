"""IDs estáveis (Operação 4.6).

Cada aba do mapeamento pode ter, no fim, a coluna "ID". Quando ela existe, o ID é o endereço da ficha
e não muda mais, mesmo que o nome, o município ou a data do registro sejam corrigidos.

- Aba sem a coluna ID: o endereço continua provisório, calculado a cada geração (regra anterior).
- Aba com a coluna ID:
  - ID preenchido: vira o endereço;
  - ID vazio: o registro fica fora do site até receber ID (alerta A07). Nenhum registro é publicado
    com endereço provisório que depois mudaria;
  - ID repetido na mesma aba (B09) ou fora do formato (B10): a publicação é bloqueada e o site
    anterior continua no ar. O mesmo vale para uma aba com a coluna ID inteira vazia.

A regra do endereço provisório é a mesma do script IDs.gs, que preenche a coluna na planilha-mãe.
As duas precisam continuar idênticas: o teste do pacote compara as duas implementações.
"""
import re

from componentes import ROTA_CATEGORIA, slug
from config import COLUNA_ID

FORMATO = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def base_provisoria(aba, r):
    """Endereço provisório sem o sufixo de repetição."""
    if aba == "Feiras":
        nome = slug(r.get("Nome do Evento")) or "feira"
        if r.get("Data"):
            return f"{nome}-{r['Data'][:10]}"
        return f"{nome}-{'recorrente' if r.get('Tipo') == 'Recorrente' else 'sem-data'}"
    uf = r.get("UF") or r.get("Estado", "")
    return "-".join(p for p in (slug(r.get("Nome")), slug(r.get("Cidade")), slug(uf)) if p) or "registro"


def provisorios(aba, lista):
    """Endereços provisórios da aba inteira, na ordem da planilha (repetições recebem -2, -3)."""
    usados, saida = set(), []
    for r in lista:
        base = base_provisoria(aba, r)
        candidato, n = base, 1
        while candidato in usados:
            n += 1
            candidato = f"{base}-{n}"
        usados.add(candidato)
        saida.append(candidato)
    return saida


def conferir(registros, abas_com_id):
    """Separa os registros sem ID e confere os IDs. Altera `registros` (retira os registros sem ID).

    Devolve (achados, resumo):
    - achados: lista de (codigo, aba, linha, coluna) para o relatório de pendências;
    - resumo: por aba, {modo, total, sem_id, repetidos, fora_formato, iguais}.
    """
    achados, resumo = [], {}
    for aba, lista in registros.items():
        if aba not in ROTA_CATEGORIA:
            continue
        if aba not in abas_com_id:
            resumo[aba] = {"modo": "provisório", "total": len(lista)}
            continue
        prov = provisorios(aba, lista)
        contagem = {}
        for r in lista:
            v = r.get(COLUNA_ID, "")
            if v:
                contagem[v] = contagem.get(v, 0) + 1
        ficam, sem_id, repetidos, fora, iguais = [], 0, 0, 0, 0
        for r, p in zip(lista, prov):
            v = r.get(COLUNA_ID, "")
            if not v:
                sem_id += 1
                achados.append(("A07", aba, r["_linha"], COLUNA_ID))
                continue
            if contagem[v] > 1:
                repetidos += 1
                achados.append(("B09", aba, r["_linha"], COLUNA_ID))
            if not FORMATO.fullmatch(v):
                fora += 1
                achados.append(("B10", aba, r["_linha"], COLUNA_ID))
            iguais += v == p
            ficam.append(r)
        registros[aba] = ficam
        resumo[aba] = {"modo": "ID", "total": len(lista), "sem_id": sem_id, "repetidos": repetidos,
                       "fora_formato": fora, "iguais": iguais}
    return achados, resumo


def bloqueado(resumo):
    """ID repetido ou fora do formato, ou uma aba com a coluna ID inteira vazia (preenchimento inicial não feito)."""
    return any(d.get("repetidos") or d.get("fora_formato") or (d.get("modo") == "ID" and d["total"] and d["sem_id"] == d["total"])
               for d in resumo.values())


def atribuir(registros, abas_com_id):
    """Grava _id e _url em cada registro: o ID da planilha quando a aba tem a coluna; senão, o provisório."""
    for aba, lista in registros.items():
        if aba not in ROTA_CATEGORIA:
            continue
        ids = [r[COLUNA_ID] for r in lista] if aba in abas_com_id else provisorios(aba, lista)
        for r, i in zip(lista, ids):
            r["_id"] = i
            r["_url"] = f"{ROTA_CATEGORIA[aba]}/{i}/"
