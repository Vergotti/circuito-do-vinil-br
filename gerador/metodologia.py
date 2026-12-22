"""Monitor · Fontes e metodologia (/monitor/metodologia/), operação 4.5, revisão 2 (emendas editoriais de Marco).

Página institucional em uma coluna editorial. Cada afirmação corresponde a um procedimento do gerador:
- contagens, municípios e UFs: monitor.calcular e gerar.enriquecer (código IBGE por UF e nome normalizado);
- lojas por milhão: monitor.calcular (população IBGE em dados/populacao-uf-ibge-2025.json, duas casas decimais);
- endereços com mais lojas: monitor.chave_do_predio;
- dispersão: monitor.calcular (raiz quadrada, proporção média nacional, grupos de leitura);
- rankings: monitor.posicoes (posição compartilhada) e Top 5 (revisão 7 da 4.4);
- localização exata e por município: mapa.py; situação das feiras: fichas_feiras.situacao;
- data efetiva: monitor.data_dos_dados; verificações: pendencias.py.
Textos sujeitos à aprovação editorial de Marco. Nada aqui recalcula dados: a página só lê o que o Monitor já calculou.
"""
import html

import componentes as c

e = html.escape


def _bloco(ident, num, titulo, corpo):
    return (f'<section class="met-bloco" id="{ident}" aria-labelledby="{ident}-t">'
            f'<header class="met-cab"><span class="met-num">{num}</span><h2 id="{ident}-t">{e(titulo)}</h2></header>'
            f'<div class="met-texto">{corpo}</div></section>')


def _dl(itens):
    return '<dl class="met-dl">' + "".join(f"<dt>{e(t)}</dt><dd>{d}</dd>" for t, d in itens) + "</dl>"


def _ext(url, rotulo):
    return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{rotulo}<span class="sr-only"> (abre em nova aba)</span></a>'


def gerar(base, gravar, d, dados_em, data_texto, definicoes_bares):
    pop = e(d["fonte_pop"])
    bares = "".join(f"<dt>{e(rot)}</dt><dd>{e(txt)}</dd>" for rot, _, txt in definicoes_bares)

    sobre = f"""<p class="met-lead">O Circuito do Vinil BR é um levantamento independente da cultura do vinil físico no Brasil. Reúne, em uma base própria, feiras de discos, lojas físicas e online, bares de escuta, organizadores, leilões e fabricantes de todo o território nacional.</p>
<p>O mapeamento tem como objetivo identificar, documentar e dar visibilidade à cultura do vinil no Brasil, contribuindo para a compreensão de sua abrangência territorial, diversidade e dinâmica.</p>
<p>O trabalho é contínuo. Os registros resultam de pesquisa e verificação manual permanentes, e a base muda sempre que novos lugares e eventos são identificados ou que alguma informação é corrigida.</p>
<p>O Monitor apresenta os indicadores calculados a partir dessa base em quatro categorias: feiras, lojas físicas, lojas online e bares de escuta. Organizadores, leilões e fabricantes aparecem no <a href="{base}mapa/">Mapa do Circuito</a> e na seção <a href="{base}conheca/">Conheça</a>, mas não entram nos indicadores.</p>"""

    fontes = f"""<h3>Fonte primária</h3>
<p>A base de dados do Circuito do Vinil BR, mantida pela redação, é a origem de todos os registros e de todas as contagens do Monitor. A base não é publicada: o site exibe apenas os campos autorizados para divulgação, e dados de contato de uso interno nunca chegam às páginas.</p>
<p>As informações são reunidas por meio de pesquisa contínua, consulta a sites e redes sociais de estabelecimentos e organizadores de eventos, além de contribuições da comunidade e dos próprios responsáveis pelas iniciativas mapeadas.</p>
<h3>Fontes externas</h3>
{_dl([
        ("População", f'{pop}. Usada no indicador de lojas físicas por milhão de habitantes. {_ext("https://www.ibge.gov.br/estatisticas/sociais/populacao/9103-estimativas-de-populacao.html", "Estimativas da População no site do IBGE")}'),
        ("Municípios", f'Códigos do IBGE e coordenadas de referência das sedes municipais, da base aberta Municípios Brasileiros (licença MIT). Usados para identificar o município de cada registro e para posicionar no mapa os registros localizados por município. {_ext("https://github.com/kelvins/municipios-brasileiros", "Repositório da base")}'),
        ("Mapa-base", f'Cartografia de {_ext("https://www.openstreetmap.org/copyright", "OpenStreetMap")} e estilo de {_ext("https://carto.com/attributions", "CARTO")}, usados como fundo de todos os mapas.'),
    ])}"""

    criterios = f"""<h3>Registros e classificação</h3>
<p>Cada linha da base corresponde a um registro: uma feira, uma loja, um bar. Lojas de uma mesma marca em endereços diferentes contam como registros distintos.</p>
{_dl([
        ("Lojas físicas", "Lojas com endereço de visita."),
        ("Lojas online", "Lojas sem endereço de atendimento presencial, associadas ao município informado na base."),
        ("Feiras", "Cada edição é um registro. A situação de cada uma é definida pela data: <b>próxima</b>, com data confirmada a partir de hoje; <b>prevista</b>, ainda sem data confirmada; <b>realizada</b>, com data já passada. Feiras <b>recorrentes</b>, que acontecem com periodicidade própria, formam um único registro."),
    ])}
<h3>Contagem de feiras e estabelecimentos</h3>
<p>O Monitor conta todos os registros de cada categoria. No caso das feiras, a contagem reúne edições realizadas, próximas, previstas e recorrentes: é o acervo cadastrado pelo Circuito, e não o número de feiras em atividade.</p>
<h3>Distribuição geográfica</h3>
<p>A unidade da Federação vem da sigla informada em cada registro. O município é identificado pelo código do IBGE, a partir da combinação de UF e nome, sem diferenciar acentos, maiúsculas e pontuação. Um registro cujo município não é reconhecido continua no total da categoria e na sua UF, mas fica fora das contagens por município.</p>
{_dl([
        ("Localização exata", "Lojas físicas e bares de escuta com coordenadas válidas aparecem no ponto do endereço."),
        ("Localização por município", "Registros sem coordenadas, lojas online, feiras, organizadores, leilões e fabricantes aparecem na sede do município. Essa posição é uma referência e não indica endereço de atendimento."),
    ])}
<h3>Classificação dos bares de escuta</h3>
<p>Cada bar recebe uma única classificação editorial, atribuída pela redação:</p>
<dl class="met-dl">{bares}</dl>
<h3>Cálculo dos indicadores</h3>
{_dl([
        ("Placar", "Para cada categoria, o número de registros, de municípios distintos e de unidades da Federação distintas."),
        ("Lojas e feiras por estado e por cidade", "Contagem de registros em cada UF ou município, com a participação de cada um no total da categoria."),
        ("Lojas por milhão de habitantes", 'Número de lojas físicas da UF dividido pela população estimada pelo IBGE, multiplicado por um milhão, com duas casas decimais. Entram apenas as UFs com ao menos uma loja física.<span class="met-formula" role="math" aria-label="lojas por milhão é igual a lojas físicas da UF, dividido pela população da UF, multiplicado por um milhão">lojas por milhão = (lojas físicas da UF ÷ população da UF) × 1.000.000</span>'),
        ("Densidade de lojas", "Mapa de calor feito apenas com as lojas físicas de localização exata, dentro dos limites aproximados do território brasileiro."),
        ("Mapa de lojas por milhão", "Um círculo por UF, posicionado num ponto de referência aproximado da unidade da Federação. A área do círculo é proporcional ao valor do indicador."),
        ("Endereços com mais lojas", "Lojas físicas agrupadas pelo prédio. Quando o endereço menciona galeria, shopping, centro comercial, edifício ou mercado, esse é o nome do grupo; nos demais casos, vale a rua com o número, sem andar, sala ou complemento. Entram os endereços com duas lojas ou mais, na mesma cidade."),
        ("Lojas físicas × online", "Participação de cada tipo no total de lojas mapeadas."),
        ("Lojas × feiras por estado", "Cada ponto é uma UF, em escala de raiz quadrada nos dois eixos, para que os estados com poucos registros continuem legíveis. A linha tracejada marca a proporção média nacional: total de feiras dividido pelo total de lojas físicas. Os grupos de leitura comparam a proporção de cada UF com essa média e reúnem os três estados com maior predomínio de feiras, os três com maior predomínio de lojas e, quando há ao menos nove estados com lojas e feiras, os três mais próximos da média."),
    ])}
<h3>Ordenação dos rankings</h3>
<p>Os rankings seguem a ordem decrescente do valor. Valores iguais dividem a mesma posição, e a posição seguinte pula os números ocupados pelo empate: 1, 2, 2, 4. Dentro de um empate, a ordem é alfabética. As listas abrem com as dez primeiras posições e se completam em <b>Ver mais</b>.</p>
<p>O <b>Top 5 por categoria</b> mostra exatamente cinco nomes, numerados de 01 a 05, sem posições compartilhadas. Quando há empate na quinta posição, a ordem alfabética define quem aparece. O ranking <b>Endereços com mais lojas</b> segue a mesma regra, com dez endereços, numerados de 01 a 10.</p>"""

    atualizacao = f"""<p class="met-lead">O mapeamento é dinâmico. A base recebe novos registros e correções continuamente, e o Monitor acompanha essas mudanças.</p>
<p>O site é gerado automaticamente todos os dias a partir da base, sem edição manual dos números. A data de <b>Dados atualizados</b>, no alto do Monitor, indica a última vez em que algum número publicado mudou. Se uma geração não altera nenhum número, a data anterior é mantida. Hoje ela é <span class="met-data">{data_texto}</span>.</p>
<h3>Limitações</h3>
<ul class="met-lista">
<li>O levantamento representa o universo identificado e mapeado pelo Circuito do Vinil BR. Não é um censo oficial do mercado brasileiro de vinil.</li>
<li>A cobertura depende do alcance da pesquisa. Diferenças entre estados e cidades podem refletir tanto a realidade local quanto o grau de mapeamento de cada lugar.</li>
<li>A contagem de feiras inclui o acervo de edições realizadas e não mede, sozinha, a atividade atual.</li>
<li>Registros localizados por município aparecem na sede municipal, e não no endereço real.</li>
<li>O indicador por milhão de habitantes usa estimativas populacionais do IBGE, e não contagens censitárias.</li>
</ul>"""

    citar = f"""<p>Os dados do Monitor podem ser citados livremente, com a identificação do Circuito do Vinil BR como fonte, o link para o site e a data da consulta, já que os números mudam a cada atualização.</p>
<h3>Referência completa</h3>
<p class="met-cita">CIRCUITO DO VINIL BR. <i>Monitor</i>. Disponível em: circuitodovinil.com.br/monitor. Acesso em: [data da consulta].</p>
<h3>Crédito em gráficos e publicações</h3>
<p class="met-cita">Fonte: Monitor do Circuito do Vinil BR (circuitodovinil.com.br), dados consultados em [data].</p>"""

    blocos = [("sobre", "01", "Sobre o mapeamento", sobre), ("fontes", "02", "Fontes dos dados", fontes),
              ("criterios", "03", "Critérios metodológicos", criterios), ("atualizacao", "04", "Atualização e limitações", atualizacao),
              ("como-citar", "05", "Como citar", citar)]
    sumario = "".join(f'<li><a href="#{i}"><span class="met-num">{n}</span><span>{e(t)}</span></a></li>' for i, n, t, _ in blocos)

    corpo = f"""<div class="metodo">
<section class="limite pagina-explore met-cabeca">{c.trilha(base, [("Início", ""), ("Monitor", "monitor/"), ("Fontes e metodologia", None)])}
<div class="page-head met-head"><div><p class="kicker">MONITOR</p><h1>Fontes e metodologia</h1></div>
<p class="desc">Esta página reúne as fontes e os critérios metodológicos utilizados na produção dos dados do Monitor, garantindo transparência sobre a origem, o tratamento e os limites das informações.</p></div>
<nav class="met-sumario" aria-label="Nesta página"><ol>{sumario}</ol></nav></section>
<div class="limite met-corpo">
{"".join(_bloco(*b) for b in blocos)}
<nav class="met-retorno" aria-label="Retorno"><a href="{base}monitor/"><span class="seta" aria-hidden="true">←</span><span>Voltar ao Monitor</span></a></nav>
</div>
</div>"""
    gravar("monitor/metodologia/index.html", corpo, titulo="Fontes e metodologia · Monitor · Circuito do Vinil BR",
           descricao="Fontes, critérios e limitações dos dados publicados no Monitor do Circuito do Vinil BR.", ativo="monitor")
