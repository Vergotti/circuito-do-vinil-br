"""Dados do módulo cartográfico único (operação 2.4).

Gera dados/mapa.json com a forma de representação de cada registro já decidida na publicação:
- ponto exato: lojas físicas e bares com coordenadas válidas;
- círculo do município: lojas e bares sem coordenadas válidas, lojas online, organizadores, leilões,
  fabricantes e feiras (as feiras ainda não têm colunas de coordenadas; ficam na sede do município).
Só campos da allowlist: nome, endereço, Instagram, site, classificação do bar e o link da ficha.
"""
import datetime

import componentes as c
import fichas_feiras as ff

CATEGORIAS = {  # aba: (código no mapa, rótulo)
    "Feiras": ("feiras", "Feiras"), "Lojas": ("lojas", "Lojas físicas"), "Lojas Online": ("online", "Lojas online"),
    "Bares de Escuta": ("bares", "Bares de escuta"), "Organizadores": ("organizadores", "Organizadores"),
    "Leiloes": ("leiloes", "Leilões"), "Fabricantes": ("fabricantes", "Fabricantes"),
}
COM_PONTO = {"Lojas", "Bares de Escuta"}


def _coord(valor):
    t = str(valor or "").strip().rstrip(",;").strip()
    if t.count(",") == 1 and "." not in t:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def gerar(registros, tabela_ibge, hoje_iso):
    """Devolve (dados para o JSON, contagens para o registro da execução)."""
    regs, muns = [], {}
    cont = {"pontos": 0, "municipio": 0, "fora": 0, "feiras_fora": {"realizada": 0, "prevista": 0}, "sem_municipio": {}}
    hoje = datetime.date.fromisoformat(hoje_iso)
    for aba, (cod, _) in CATEGORIAS.items():
        for r in registros.get(aba, []):
            if aba == "Feiras":
                # Mapa do Circuito (operação 4.3): feiras do dia, próximas e recorrentes, pela mesma regra de
                # situação do Explore; realizadas e previstas sem data confirmada ficam fora.
                sit = ff.situacao(r, hoje)
                if sit not in ("proxima", "recorrente"):
                    cont["fora"] += 1
                    cont["feiras_fora"][sit] = cont["feiras_fora"].get(sit, 0) + 1
                    continue
            if "_ibge" not in r:
                cont["fora"] += 1
                cont["sem_municipio"][cod] = cont["sem_municipio"].get(cod, 0) + 1
                continue
            m = tabela_ibge[r["_ibge"]]
            muns[r["_ibge"]] = [m["municipio"], m["uf"], round(m["lat"], 4), round(m["lng"], 4)]
            item = {"c": cod, "n": r.get("Nome") or r.get("Nome do Evento", ""), "u": r["_url"], "m": r["_ibge"]}
            ig = c.instagram_url(r.get("Instagram"))
            if ig:
                item["i"] = ig
            site = c.site_url(r.get("Site"))
            if site:
                item["s"] = site
            if aba == "Bares de Escuta" and r.get("Tipo"):
                item["t"] = r["Tipo"]
            if aba == "Feiras" and r.get("Data"):
                item["d"] = r["Data"][:10]
            if aba in COM_PONTO:
                la, lo = _coord(r.get("Latitude")), _coord(r.get("Longitude"))
                if la is not None and lo is not None and -34 <= la <= 6 and -74 <= lo <= -28:
                    item["la"], item["lo"] = round(la, 6), round(lo, 6)
                    end = r.get("Endereço", "")
                    if end:
                        item["e"] = end + (" · " + r["Bairro"] if r.get("Bairro") else "")
                    cont["pontos"] += 1
                else:
                    cont["municipio"] += 1
            else:
                cont["municipio"] += 1
            regs.append(item)
    rotulos = {cod: rot for cod, rot in CATEGORIAS.values()}
    return {"categorias": rotulos, "municipios": muns, "registros": regs}, cont
