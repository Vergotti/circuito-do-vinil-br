"""Redirecionamentos dos endereços do site anterior (operação 7.3; inventário homologado na 7.1, em 21/12/2026).

Roda no fim da geração, quando todas as páginas já existem, para que cada destino seja conferido no próprio site gerado
(destino inexistente bloqueia a publicação) e para aplicar a regra das seções do Leia ainda ocultas (vão a /leia/).

1. Página inicial: ?tab=<aba> e #<aba> levam direto ao destino, sem salto intermediário. A consulta é preservada
   inteira (UTM, fbclid, gclid e outros), sem o tab. Valor desconhecido: fica na página inicial.
2. Páginas leves: mapa-lojas.html e os oito caminhos virtuais registrados pelo GA4 do site anterior, com e sem barra
   (/lojasonline/ e /lojasonline). Cada uma: noindex, endereço canônico do destino, redirecionamento imediato com
   consulta e âncora preservadas; sem aviso de consentimento e sem medição (a medição acontece só no destino).
3. Origem preservada: antes de redirecionar, o endereço de origem externo (referrer) fica na sessão do navegador e o
   consentimento.js o entrega ao GA4 na página de destino (page_referrer), se houver aceite. É apagado em seguida.
O Monitor (/monitor/) mantém o endereço e não passa por nenhum redirecionamento.
"""
import html
import json
import os

e = html.escape

# Inventário homologado na 7.1: valores de ?tab= e de #aba do site anterior (parceiros é o nome interno de fabricantes).
ABAS = {
    "feiras": "feiras/", "lojas": "lojas/", "bares": "bares-de-escuta/", "lojasonline": "lojas-online/",
    "leiloes": "leiloes/", "organizadores": "organizadores/", "fabricantes": "fabricantes/", "parceiros": "fabricantes/",
    "nomapa": "mapa/", "guia": "leia/guias/", "nagulha": "leia/na-agulha/", "noladob": "leia/lado-b/",
    "sugestoes": "participe/", "sobre": "sobre/",
}
# Caminhos virtuais do GA4 do site anterior que não coincidem com páginas novas (decisão do editor de 21/12, 17h00).
CAMINHOS = ["lojasonline", "nomapa", "bares", "nagulha", "noladob", "guia", "parceiros", "sugestoes"]
ARQUIVOS = {"mapa-lojas.html": "mapa/"}
LEIA_OCULTA = "leia/"  # regra aprovada: seção do Leia ainda sem publicação leva à capa do Leia

CHAVE_ORIGEM = "circuito-origem"


def destino(saida, alvo):
    """Destino final conferido no site gerado. Seção do Leia sem página vai a /leia/."""
    if os.path.exists(os.path.join(saida, alvo, "index.html")):
        return alvo
    if alvo.startswith("leia/"):
        # Leia sem a seção: capa do Leia; Leia inteiro fora do ar (sem fontes configuradas): página inicial
        return LEIA_OCULTA if os.path.exists(os.path.join(saida, LEIA_OCULTA, "index.html")) else ""
    raise SystemExit(f"Redirecionamentos: destino inexistente para {alvo}")


def _js_origem():
    # guarda o referrer externo para a página de destino (lido e apagado pelo consentimento.js)
    return ("try{var r=document.referrer;if(r&&new URL(r).host!==location.host)"
            f"sessionStorage.setItem('{CHAVE_ORIGEM}',JSON.stringify({{ref:r,para:d}}));}}catch(x){{}}")


def pagina_leve(base, site, dest):
    alvo = base + dest
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="robots" content="noindex, follow">
<link rel="canonical" href="{e(site + dest)}">
<title>Circuito do Vinil BR</title>
<script>(function(){{var d="{alvo}";{_js_origem()}location.replace(d+location.search+location.hash);}})();</script>
<noscript><meta http-equiv="refresh" content="0; url={e(alvo)}"></noscript>
</head>
<body>
<p>Este endereço mudou. Continue em <a href="{e(alvo)}">{e(site + dest)}</a>.</p>
</body>
</html>
"""


def script_inicial(base, mapa):
    """Script do topo da página inicial: ?tab= e #aba vão direto ao destino, preservando a consulta sem o tab."""
    return ("<script>(function(){try{var m=" + json.dumps(mapa, separators=(",", ":")) + ",b=" + json.dumps(base) + ";"
            "var q=new URLSearchParams(location.search),t=q.get('tab'),h=location.hash.slice(1),k=null;"
            "if(t!==null&&Object.prototype.hasOwnProperty.call(m,t))k=t;"
            "else if(t===null&&h&&Object.prototype.hasOwnProperty.call(m,h))k=h;"
            "if(k===null)return;q.delete('tab');var s=q.toString(),d=b+m[k];"
            + _js_origem() +
            "location.replace(d+(s?'?'+s:''));}catch(x){}})();</script>\n")


def gerar(base, saida, site, log):
    site = site.rstrip("/") + "/"
    mapa = {k: destino(saida, v) for k, v in ABAS.items()}
    # 1. página inicial
    inicio = os.path.join(saida, "index.html")
    with open(inicio, encoding="utf-8") as f:
        h = f.read()
    marca = '<meta charset="utf-8">\n'
    if h.count(marca) != 1:
        raise SystemExit("Redirecionamentos: cabeçalho da página inicial fora do padrão")
    h = h.replace(marca, marca + script_inicial(base, mapa))
    with open(inicio, "w", encoding="utf-8", newline="") as f:
        f.write(h)
    # 2. páginas leves (com e sem barra) e arquivo antigo
    feitas = []
    for c in CAMINHOS:
        d = mapa[c]
        for rel in (os.path.join(c, "index.html"), c + ".html"):
            caminho = os.path.join(saida, rel)
            if os.path.exists(caminho):
                raise SystemExit(f"Redirecionamentos: {rel} já existe no site")
            os.makedirs(os.path.dirname(caminho) or saida, exist_ok=True)
            with open(caminho, "w", encoding="utf-8", newline="") as f:
                f.write(pagina_leve(base, site, d))
            feitas.append(rel)
    for arq, alvo in ARQUIVOS.items():
        d = destino(saida, alvo)
        with open(os.path.join(saida, arq), "w", encoding="utf-8", newline="") as f:
            f.write(pagina_leve(base, site, d))
        feitas.append(arq)
    log(f"   Redirecionamentos: {len(mapa)} valores de ?tab= e #aba na página inicial · {len(feitas)} páginas leves "
        f"({len(CAMINHOS)} caminhos antigos com e sem barra e {len(ARQUIVOS)} arquivo) · seções do Leia ocultas: "
        f"{', '.join(k for k, v in mapa.items() if v == LEIA_OCULTA) or 'nenhuma'}"
        + (f" · sem Leia no site, para a página inicial: {', '.join(k for k, v in mapa.items() if v == '')}" if "" in mapa.values() else ""))
    return {"mapa": mapa, "paginas": feitas}
