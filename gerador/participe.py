"""Participe (operações 6.1 e 6.3): página principal e três formulários, com envio para a planilha de contribuições.

Referências: Avaliação técnica do Participe v1.1 (especificação definitiva, aprovada em 12/12/2026), wireframe do
Participe (estrutura e navegação) e a identidade visual do Circuito 2027.

- /participe/                 página principal, com quatro cartões (três formulários e a newsletter no Substack)
- /participe/novo-registro/   um formulário para as sete categorias (?categoria=feira, loja-fisica, loja-online, bar,
                              organizador, leilao, fabricante)
- /participe/correcao/        correção, com o registro identificado pelo ?id= da ficha (índice da busca)
- /participe/pauta/           sugestão de pauta
Confirmação e falha aparecem na própria página do formulário, sem endereço próprio.

Envio (operação 6.3): os formulários enviam ao aplicativo da web do Apps Script (planilha privada de contribuições,
operação 6.2), que responde {"recebido": true} só depois de gravar. Antes do primeiro envio, a página pede ao script uma
ficha assinada, ligada ao ID do envio, que mede no relógio do servidor o tempo mínimo de 3 segundos.
No endereço de testes, ?simular=recebido, ?simular=erro e ?simular=demora continuam disponíveis para conferir os estados
sem gravar nada. A variável de ambiente PARTICIPE_ENVIO troca o endereço; vazia, desliga o envio (a página mostra a falha,
nunca uma confirmação). Nada é gravado no aparelho.
"""
import html
import json
import os

import componentes as c
import textos

e = html.escape

# endereço do aplicativo da web do Apps Script implantado na operação 6.2 (não é segredo: as proteções rodam no script)
ENDERECO_PADRAO = "https://script.google.com/macros/s/AKfycbxEJqStmrqDUUihOCn2uo5QQltY4r8xrOTUJxoMho7CeyWgQA1Jr6ahVzGgGzXo7UgSEw/exec"
ENDERECO_ENVIO = os.environ.get("PARTICIPE_ENVIO", ENDERECO_PADRAO).strip()
if ENDERECO_ENVIO and not ENDERECO_ENVIO.startswith("https://script.google.com/macros/s/"):
    raise SystemExit("PARTICIPE_ENVIO precisa ser um endereço https://script.google.com/macros/s/.../exec")
SUBSTACK = "https://circuitovinil.substack.com/subscribe"
INSTAGRAM = "https://www.instagram.com/circuitodovinil/"
LIMITES = {"linha": 200, "texto": 2000, "pauta": 4000}
MAX_LINKS = 10
TEMPO_LIMITE = 15  # segundos

CATEGORIAS = [  # código fixo do endereço, rótulo, aba da planilha-mãe (para identificar registros na correção)
    ("feira", "Feira de vinil", "feiras"), ("loja-fisica", "Loja física", "lojas"), ("loja-online", "Loja online", "lojas-online"),
    ("bar", "Bar de escuta", "bares-de-escuta"), ("organizador", "Organizador", "organizadores"), ("leilao", "Leilão", "leiloes"),
    ("fabricante", "Fabricante", "fabricantes")]
UFS = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
CLASSES_BAR = ["Listening Bar", "Hi-Fi Bar/Café", "Vinyl Spot", "Não sei"]
ENTRADA = ["Gratuita", "Paga", "Solidária", "Não sei"]
MUDANCAS = ["Data ou horário", "Endereço", "Nome", "Organizador", "Entrada", "Fechou ou foi cancelado", "Outro dado"]


# ---------- campos ----------
def _rotulo(cid, texto, obrig):
    marca = ' <span class="pt-ast" aria-hidden="true">*</span>' if obrig else ' <span class="pt-opc">(opcional)</span>'
    return f'<label for="{cid}">{e(texto)}{marca}</label>'


def campo(nome, texto, tipo="text", obrig=False, limite="linha", dica="", cats="", largo=False, opcoes=None, extra=""):
    """Um campo do formulário. cats: categorias em que aparece (vazio = sempre). O erro é ligado ao campo."""
    cid = f"pt-{nome}"
    lim = LIMITES[limite]
    attrs = f'id="{cid}" name="{nome}" data-limite="{lim}"' + (" required" if obrig else "") + (f" {extra}" if extra else "")
    desc = []
    if dica:
        desc.append(f"{cid}-dica")
    if tipo == "textarea":
        ctrl = f'<textarea {attrs} maxlength="{lim}" rows="5"></textarea>'
    elif tipo == "select":
        ctrl = f'<select {attrs}><option value="">Selecione</option>' + "".join(f"<option>{e(o)}</option>" for o in opcoes) + "</select>"
    else:
        ctrl = f'<input {attrs} type="{tipo}" maxlength="{lim}">'
    d = f'<span class="pt-dica" id="{cid}-dica">{e(dica)}</span>' if dica else ""
    if desc:
        ctrl = ctrl.replace(f'id="{cid}"', f'id="{cid}" aria-describedby="{" ".join(desc)}"', 1)
    return (f'<div class="pt-campo{" pt-largo" if largo or tipo == "textarea" else ""}"{f" data-cats={json.dumps(cats)}" if cats else ""}>'
            f'{_rotulo(cid, texto, obrig)}{d}{ctrl}<span class="pt-erro" id="{cid}-erro" hidden></span></div>')


def contato():
    return (f'<fieldset class="pt-grupo"><legend>Contato para retorno (opcional)</legend>'
            f'<p class="pt-nota">Só usado se a redação precisar de um complemento. Nunca é publicado.</p><div class="pt-campos">'
            f'{campo("nome_contato", "Seu nome", extra="autocomplete=\"name\"")}'
            f'{campo("email", "Seu e-mail", tipo="email", extra="autocomplete=\"email\" inputmode=\"email\"")}</div></fieldset>')


def local(obrig=True, cats=""):
    return (f'{campo("uf", "Estado", tipo="select", obrig=obrig, opcoes=UFS, cats=cats)}'
            f'{campo("municipio", "Município", obrig=obrig, dica="Digite e escolha uma sugestão, ou escreva o nome.", cats=cats, extra="list=\"pt-municipios\" autocomplete=\"off\"")}')


ARMADILHA = ('<div class="pt-armadilha" aria-hidden="true"><label for="pt-website">Deixe este campo vazio</label>'
             '<input id="pt-website" name="website" type="text" tabindex="-1" autocomplete="off"></div>')


CONSENTIMENTO = {
    "pauta": "Ao enviar, você concorda que a redação avalie a sugestão de pauta e utilize as informações fornecidas para fins de apuração editorial. Seus dados de contato não são publicados.",
}
CONSENTIMENTO_PADRAO = "Ao enviar, você concorda que a redação confira as informações e, se aprovadas, publique os dados do evento ou do estabelecimento. Seus dados de contato não são publicados."


def formulario(tipo, grupos, botao="Enviar para a curadoria"):
    return f"""<form class="pt-form" id="pt-form" data-formulario="{tipo}" novalidate>
<p class="pt-obrig">Campos com <span aria-hidden="true">*</span> são obrigatórios.</p>
<div class="pt-resumo-erros" id="pt-resumo-erros" tabindex="-1" hidden><h2>Revise o preenchimento</h2><ul></ul></div>
{grupos}{contato()}{ARMADILHA}
<datalist id="pt-municipios"></datalist>
<div class="pt-acoes"><button class="btn red" type="submit" id="pt-enviar">{e(botao)}</button>
<a class="btn ghost" href="../">Voltar</a>
<p class="pt-fino">{e(CONSENTIMENTO.get(tipo, CONSENTIMENTO_PADRAO))} <a href="../../privacidade/">Política de privacidade</a></p></div>
<p class="sr-only" id="pt-status" role="status" aria-live="polite"></p>
</form>"""


# ---------- formulários ----------
def form_novo():
    chips = "".join(f'<button type="button" class="pt-cat" data-cat="{k}" aria-pressed="{"true" if k == "feira" else "false"}">{e(r)}</button>'
                    for k, r, _ in CATEGORIAS)
    sobre = "".join([
        campo("nome", "Nome", obrig=True, largo=True, dica="Como aparece na divulgação oficial ou na fachada."),
        campo("data_inicio", "Data de início", tipo="date", obrig=True, cats="feira"),
        campo("data_fim", "Data de término", tipo="date", cats="feira", dica="Só se a feira durar mais de um dia."),
        campo("horario", "Horário", cats="feira", dica="Ex.: sábado, das 9h às 18h. Feiras mensais ou semanais: descreva aqui."),
        campo("entrada", "Entrada", tipo="select", opcoes=ENTRADA, cats="feira"),
        campo("local", "Local e endereço", obrig=True, largo=True, cats="feira", dica="Nome do lugar, rua e número, como na divulgação."),
        campo("organizador", "Organizador", cats="feira", largo=True),
        campo("endereco", "Endereço", obrig=True, largo=True, cats="loja-fisica bar", dica="Rua, número e bairro."),
        campo("classificacao", "Classificação sugerida", tipo="select", opcoes=CLASSES_BAR, cats="bar", largo=True),
        campo("caracteristicas", "Características", tipo="textarea", limite="texto", cats="bar", dica="Como o disco de vinil aparece na casa."),
        campo("feira_organizada", "Feira que organiza", cats="organizador", largo=True),
        campo("tipo_fabricacao", "Tipo de fabricação", cats="fabricante", largo=True, dica="Ex.: prensagem de discos, toca-discos, acessórios."),
        campo("descricao", "Descrição", tipo="textarea", limite="texto", cats="organizador leilao fabricante"),
        campo("observacoes", "Observações", tipo="textarea", limite="texto", cats="loja-fisica loja-online"),
        campo("instagram", "Instagram", dica="@perfil ou o link do perfil.", extra="autocapitalize=\"off\""),
        campo("site", "Site", tipo="text", dica="Ex.: www.exemplo.com.br", extra="inputmode=\"url\" autocapitalize=\"off\""),
        campo("fonte", "Link da fonte", largo=True, dica="Post do organizador, página oficial ou arte do evento. Ajuda a conferência.", extra="inputmode=\"url\" autocapitalize=\"off\""),
    ])
    grupos = (f'<fieldset class="pt-grupo"><legend>Categoria</legend><div class="pt-cats" role="group" aria-label="Categoria do registro">{chips}</div>'
              f'<input type="hidden" name="categoria" id="pt-categoria" value="feira"></fieldset>'
              f'<fieldset class="pt-grupo"><legend>Sobre o registro</legend><div class="pt-campos">{sobre}</div></fieldset>'
              f'<fieldset class="pt-grupo"><legend>Onde</legend><div class="pt-campos">{local()}</div></fieldset>')
    return formulario("novo-registro", grupos)


def form_correcao():
    cats = [r for _, r, _ in CATEGORIAS] + ["Outro"]
    quadro = ('<div class="pt-identificado" id="pt-identificado" hidden><p class="pt-kicker">Registro identificado a partir da ficha</p>'
              '<dl id="pt-id-dados"></dl><div class="pt-escolha" id="pt-id-escolha" hidden><p>Este endereço corresponde a mais de um registro. Qual deles?</p>'
              '<div class="pt-cats" role="group" aria-label="Registro a corrigir"></div></div></div>')
    campos = "".join([
        campo("categoria_registro", "Categoria do registro", tipo="select", obrig=True, opcoes=cats),
        campo("nome", "Nome do registro", obrig=True, dica="Nome da feira, da loja ou do lugar."),
        local(obrig=False),
        campo("link_pagina", "Link da página no Circuito", largo=True, dica="Se você não veio pela ficha, cole aqui o endereço da página.", extra="inputmode=\"url\" autocapitalize=\"off\""),
        campo("mudanca", "O que precisa mudar", tipo="select", opcoes=MUDANCAS, largo=True),
        campo("informacao", "Informação atualizada", tipo="textarea", obrig=True, limite="texto", dica="Escreva o dado como ele deve ficar."),
        campo("fonte", "Link da fonte", largo=True, dica="Onde a informação pode ser conferida.", extra="inputmode=\"url\" autocapitalize=\"off\""),
    ])
    grupos = (f'{quadro}<input type="hidden" name="id_registro" id="pt-id-registro" value="">'
              f'<fieldset class="pt-grupo"><legend>Onde está a informação</legend><div class="pt-campos">{campos}</div></fieldset>')
    return formulario("correcao", grupos, "Enviar a correção")


def form_pauta():
    campos = "".join([
        campo("assunto", "Assunto", obrig=True, largo=True, dica="Uma frase que resuma a história."),
        campo("descricao", "Descrição", tipo="textarea", obrig=True, limite="pauta", dica="O que aconteceu, quem são os personagens, onde e por que importa."),
        campo("links", "Links", tipo="textarea", limite="texto", dica=f"Opcional. Um por linha, até {MAX_LINKS}. Não há envio de arquivos.", extra="autocapitalize=\"off\""),
    ])
    return formulario("pauta", f'<fieldset class="pt-grupo"><legend>A pauta</legend><div class="pt-campos">{campos}</div></fieldset>', "Enviar a sugestão")


# ---------- estados: confirmação e falha (mesma página) ----------
ESTADOS = f"""<section class="pt-estado" id="pt-confirmacao" tabindex="-1" hidden aria-labelledby="pt-conf-t">
<p class="pt-marca" aria-hidden="true">✓</p><h2 id="pt-conf-t">Recebido. Obrigado.</h2>
<p class="pt-lead">Sua contribuição entrou na fila de curadoria do Circuito. A redação confere as informações antes de qualquer publicação, sem prazo obrigatório de resposta ou de entrada no site.</p>
<div class="pt-resumo"><p class="pt-resumo-cab"><b id="pt-resumo-tipo"></b><span>Resumo do envio</span></p><dl id="pt-resumo-dados"></dl></div>
<ol class="pt-passos-fim"><li><b>Fila de curadoria</b><span>O envio fica numa planilha privada, separada do cadastro oficial do Circuito.</span></li>
<li><b>Conferência</b><span>A redação cruza os dados com a fonte indicada. Se faltar algo essencial, pode pedir complemento pelo contato informado.</span></li>
<li><b>Publicação, se aprovado</b><span>Contribuição aprovada entra na seção correspondente. Sem garantia e sem prazo prometido.</span></li></ol>
<p class="pt-simulado" id="pt-simulado" hidden>Ambiente de testes: este envio foi simulado. Nada foi gravado.</p>
<div class="pt-acoes"><a class="btn red" href="../">Enviar outra contribuição</a><a class="btn ghost" href="{SUBSTACK}">Assinar a newsletter</a></div>
</section>
<section class="pt-estado pt-falha" id="pt-falha" tabindex="-1" hidden aria-labelledby="pt-falha-t">
<p class="pt-marca" aria-hidden="true">!</p><h2 id="pt-falha-t">Não foi possível enviar</h2>
<p class="pt-lead">A conexão falhou ou o envio não foi confirmado. O que você preencheu continua guardado nesta página.</p>
<p class="pt-simulado" id="pt-simulado-falha" hidden>Ambiente de testes: falha simulada. Nada foi gravado.</p>
<div class="pt-acoes"><button class="btn red" type="button" id="pt-tentar">Tentar novamente</button><button class="btn ghost" type="button" id="pt-revisar">Revisar o preenchimento</button></div>
<p class="sr-only" id="pt-status-falha" role="status" aria-live="polite"></p>
<p class="pt-alternativo">Se a falha continuar, fale com a redação pelo Instagram <a href="{INSTAGRAM}" target="_blank" rel="noopener noreferrer">@circuitodovinil<span class="sr-only"> (abre em nova aba)</span></a>.</p>
</section>"""


LATERAL = {
    "novo-registro": "A contribuição entra na fila do levantamento. Se os dados conferirem com a fonte, o registro entra na seção correspondente: feiras no Explore, lojas, bares e demais lugares no Conheça.",
    "correcao": "A correção entra na fila de conferência. Confirmada na fonte, o cadastro é atualizado.",
    "pauta": "A sugestão entra na pauta da redação, sem compromisso de publicação. Se a história avançar, a redação pode procurar você pelo contato informado.",
}
CABECA = {
    "novo-registro": ("Novo registro", "Indicar um registro",
                      "Feira, loja física, loja online, bar de escuta, organizador, leilão ou fabricante que ainda não está no mapeamento. Escolha a categoria: o formulário mostra só os campos dela."),
    "correcao": ("Correção", "Corrigir uma informação",
                 "Horário mudou, endereço trocou, loja fechou, feira foi adiada: diga onde está a informação e qual é o dado correto."),
    "pauta": ("Pauta", "Sugerir uma pauta",
              "Uma história, um personagem, um lugar ou um dado sobre a cultura do vinil no Brasil que merece reportagem."),
}


def pagina_form(base, tipo, form, teste):
    curto, titulo, sub = CABECA[tipo]
    lado = (f'<aside class="pt-lado" aria-labelledby="pt-lado-t"><p class="pt-kicker">Como funciona</p><h2 id="pt-lado-t">Curadoria antes de qualquer publicação</h2>'
            f'<p>{e(LATERAL[tipo])}</p><ul><li>Sem cadastro, sem login e sem perfil público.</li><li>Sem prazo obrigatório de resposta ou de publicação.</li>'
            f'<li>Nome e e-mail são opcionais e nunca são publicados.</li></ul></aside>')
    cfg = {"envio": ENDERECO_ENVIO, "teste": teste, "limites": LIMITES, "maxLinks": MAX_LINKS, "tempoLimite": TEMPO_LIMITE,
           "categorias": [[k, r, a] for k, r, a in CATEGORIAS]}
    return f"""<div class="limite pt-pagina" data-participe>
{c.trilha(base, [("Início", ""), ("Participe", "participe/"), (curto, None)])}
<div class="page-head pt-head-{tipo}"><div><p class="kicker">05 PARTICIPE · {e(curto.upper())}</p><h1>{e(titulo)}</h1></div><p class="desc">{e(sub)}</p></div>
<div class="pt-layout">{lado}<div class="pt-principal">{form}{ESTADOS}</div></div>
</div>
<script type="application/json" id="pt-config">{json.dumps(cfg, ensure_ascii=False).replace("<", "\\u003c")}</script>"""


# ---------- página principal ----------
def capa(base):
    cartoes = [
        ("participe/novo-registro/", "Novo registro", "Indicar uma feira ou um lugar",
         "Feira, loja física, loja online, bar de escuta, organizador, leilão ou fabricante que ainda não está no mapeamento.", "Abrir o formulário"),
        ("participe/correcao/", "Correção", "Corrigir uma informação",
         "Horário mudou, endereço trocou, loja fechou, feira foi adiada: avise a redação.", "Abrir o formulário"),
        ("participe/pauta/", "Pauta", "Sugerir uma pauta",
         "Uma história, um personagem, um lugar ou um dado sobre a cultura do vinil no Brasil que merece reportagem.", "Abrir o formulário"),
    ]
    cards = "".join(f'<a class="pt-cartao" href="{base}{u}"><span class="pt-kicker">{e(k)}</span><b>{e(t)}</b><span class="pt-cartao-txt">{e(d)}</span>'
                    f'<span class="pt-ir">{e(a)} <span aria-hidden="true">→</span></span></a>' for u, k, t, d, a in cartoes)
    cards += (f'<a class="pt-cartao pt-cartao-news" href="{SUBSTACK}"><span class="pt-kicker">Newsletter</span><b>Acompanhar o Circuito</b>'
              f'<span class="pt-cartao-txt">A agenda do fim de semana e as publicações de Leia, pela newsletter no Substack.</span>'
              f'<span class="pt-ir">Assinar no Substack <span aria-hidden="true">→</span></span></a>')
    faq = [
        ("Preciso criar conta para enviar?", "Não. O Participe não tem cadastro, login nem perfil público. Você preenche o formulário do tipo de contribuição e pronto. Nome e e-mail são opcionais, pedidos só para a curadoria poder pedir um complemento."),
        ("Quando a minha feira ou loja entra no site?", "Não há prazo prometido. As contribuições entram numa fila de conferência e são tratadas no ritmo do levantamento semanal do Circuito, que é feito por uma pessoa. Feira com data próxima e link da fonte do organizador costuma ser conferida antes."),
        ("Enviar garante a publicação?", "Não. Toda contribuição passa por curadoria editorial: a redação confere a fonte, cruza com o que já está cadastrado e aplica os critérios do mapeamento. Indicação duplicada, sem fonte ou fora do escopo pode não entrar."),
        ("Posso corrigir o cadastro da minha loja ou da minha feira?", "Pode, e deve. Use o formulário de correção, indicando a página e o dado correto. Pela ficha do registro, o formulário já abre com ele identificado."),
        ("Posso indicar feira ou loja de outra cidade?", "Pode. O mapeamento cobre o Brasil inteiro e a indicação de quem está na cidade é justamente o que faz o Circuito enxergar além das fontes que já acompanha."),
        ("O Circuito vende discos ou anuncia vendedores?", "Não. O Circuito é uma publicação editorial independente e uma plataforma de serviços e mapeamento, não uma loja nem um marketplace."),
    ]
    faq_html = "".join(f'<details class="pt-faq-item"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq)
    ctx = [("Explore", "A feira que você indicou", "Feiras aprovadas entram na agenda, com data, local e organizador conferidos.", "feiras/", "Ver a agenda"),
           ("Conheça", "O lugar que você indicou", "Lojas, bares de escuta e outros lugares entram no diretório e no mapa do município.", "conheca/", "Ver os lugares"),
           ("Leia", "A pauta que você sugeriu", "Sugestões de pauta alimentam as reportagens, os infográficos e os guias.", "leia/", "Ler o Circuito"),
           ("Monitor", "O retrato que você ajuda a desenhar", "Cada registro aprovado melhora os indicadores e a cobertura geográfica do mapeamento.", "monitor/", "Ver os dados")]
    ctx_html = "".join(f'<div class="pt-ctx-cel"><p class="pt-kicker">{e(k)}</p><h3>{e(t)}</h3><p>{e(d)}</p><a class="btn ghost" href="{base}{u}">{e(b)}</a></div>'
                       for k, t, d, u, b in ctx)
    return f"""<div class="limite pt-pagina pt-capa">
{c.trilha(base, [("Início", ""), ("Participe", None)])}
<div class="page-head"><div><p class="kicker">05 PARTICIPE</p><h1>Participe</h1></div><p class="desc">{e(textos.texto("participe"))}</p></div>
<div class="pt-abre">
<div><p class="pt-lead">O Circuito do Vinil BR é uma publicação independente, feita com a ajuda de quem organiza feiras, mantém lojas, toca discos em bares e garimpa pelo Brasil. Se você sabe de uma feira, uma loja ou um lugar que ainda não está no mapeamento, conte para a redação.</p>
<p class="pt-selos"><span class="tag">Sem cadastro e sem login</span><span class="tag soft">Curadoria editorial antes da publicação</span><span class="tag soft">Sem prazo obrigatório de resposta</span></p></div>
<aside class="pt-manifesto"><p class="pt-kicker">Um projeto independente</p><h2>Feito por uma pessoa, com os olhos de muita gente.</h2>
<p>Nenhuma agenda enxerga o país inteiro sozinha: é a indicação de quem está na cidade que faz o mapeamento chegar onde a busca não chega.</p>
<p>Cada contribuição passa por conferência editorial antes de entrar no site. Enviar não garante publicação, e a redação não promete prazo de resposta ou de entrada na agenda.</p>
<p class="pt-assina">Redação do Circuito do Vinil BR</p></aside>
</div>
<section class="pt-secao" aria-labelledby="pt-como"><div class="sec-head"><h2 id="pt-como">Você indica, a redação confere</h2><p class="desc">Três passos, sem conta, sem perfil público e sem comentários.</p></div>
<ol class="pt-passos"><li><span class="pt-n" aria-hidden="true">1</span><h3>Você envia</h3><p>Escolha o tipo de contribuição e preencha só o essencial: nome, cidade, data ou endereço e um link que comprove a informação, quando houver.</p></li>
<li><span class="pt-n" aria-hidden="true">2</span><h3>A curadoria confere</h3><p>A redação cruza o envio com as fontes acompanhadas, verifica data, local e organizador e decide se entra, seguindo os critérios do mapeamento.</p></li>
<li><span class="pt-n" aria-hidden="true">3</span><h3>Entra no Circuito</h3><p>Feira aprovada vai para a agenda do Explore, loja e bar vão para o Conheça, pauta pode virar matéria no Leia. Sem prazo prometido, no ritmo do levantamento semanal.</p></li></ol></section>
<section class="pt-secao" aria-labelledby="pt-oque"><div class="sec-head"><h2 id="pt-oque">O que você quer enviar?</h2><p class="desc">Cada cartão abre o formulário daquele tipo de contribuição, com os campos necessários e nada além disso.</p></div>
<div class="pt-cartoes">{cards}</div></section>
<section class="pt-secao pt-duas" aria-label="Antes de enviar">
<div><div class="sec-head"><h2>O que ajuda a curadoria</h2></div><ul class="pt-checa">
<li><b>Um link da fonte.</b> O post do organizador, a página da loja ou a arte do evento valem mais que qualquer descrição longa.</li>
<li><b>Data, cidade e endereço completos.</b> Feira sem data ou loja sem município volta para a fila de conferência.</li>
<li><b>Quem organiza ou mantém.</b> Nome e perfil de quem responde pelo evento ou pelo estabelecimento.</li>
<li><b>Só o que você sabe.</b> Campo em branco é melhor que informação chutada: a redação prefere conferir a corrigir.</li></ul></div>
<aside class="pt-nao"><p class="pt-kicker">O que o Participe não é</p><h2>Um canal de colaboração, não uma rede social.</h2><ul>
<li>Sem cadastro de usuário, sem login e sem perfil público.</li><li>Sem comentários, avaliações, notas ou sistema de reputação.</li>
<li>Sem publicação automática: tudo passa por curadoria editorial.</li><li>Sem prazo obrigatório de resposta ou de publicação.</li>
<li>Sem venda de discos: o Circuito não é loja nem marketplace.</li></ul></aside></section>
<section class="pt-secao" aria-labelledby="pt-faq"><div class="sec-head"><h2 id="pt-faq">Perguntas frequentes</h2></div><div class="pt-faq">{faq_html}</div></section>
</div>
<section class="pt-ctx" aria-label="Onde as contribuições aparecem"><div class="limite pt-ctx-grade">{ctx_html}</div></section>"""


def municipios_por_uf(raiz):
    with open(os.path.join(raiz, "dados", "municipios-br.json"), encoding="utf-8") as f:
        base = json.load(f)
    por = {}
    for _, nome, uf, _, _ in base["municipios"]:
        por.setdefault(uf, []).append(nome)
    return {uf: sorted(v) for uf, v in sorted(por.items())}


def gerar(base, raiz, saida, gravar, teste):
    """Grava as quatro páginas e a lista de municípios por UF. Devolve contagens para o registro."""
    por_uf = municipios_por_uf(raiz)
    os.makedirs(os.path.join(saida, "dados"), exist_ok=True)
    with open(os.path.join(saida, "dados", "municipios-uf.json"), "w", encoding="utf-8") as f:
        json.dump(por_uf, f, ensure_ascii=False, separators=(",", ":"))
    desc = textos.texto("participe")
    gravar("participe/index.html", capa(base), titulo="Participe · Circuito do Vinil BR", descricao=desc, ativo="participe")
    for tipo, form in (("novo-registro", form_novo()), ("correcao", form_correcao()), ("pauta", form_pauta())):
        gravar(f"participe/{tipo}/index.html", pagina_form(base, tipo, form, teste), titulo=f"{CABECA[tipo][1]} · Participe · Circuito do Vinil BR",
               descricao=CABECA[tipo][2], ativo="participe", js_extra=["participe.js"])
    return {"paginas": 4, "municipios": sum(len(v) for v in por_uf.values()), "ufs": len(por_uf), "envio": bool(ENDERECO_ENVIO)}
