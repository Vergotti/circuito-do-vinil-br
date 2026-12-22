"""Configuração do gerador do Circuito 2027.

ALLOWLIST aprovada em 13/12/2026 (Etapa 1, operação 1.4).
- "publicar": colunas que podem aparecer em páginas e arquivos públicos.
- "calculo": colunas usadas em cálculos ou nos dados públicos dos mapas, sem aparecer como texto.
Qualquer coluna fora destas listas é descartada na leitura e nunca chega a arquivo algum.
Coluna nova na planilha fica excluída por padrão até sua publicação ser aprovada.

Operação 4.6: "opcionais" são colunas lidas quando existem, sem interromper a geração quando faltam.
A coluna ID (no fim de cada aba do mapeamento) é o endereço permanente da ficha; ver gerador/ids.py.
As colunas novas das feiras (Data final, Horário, Entrada, Latitude e Longitude) ficam fora da lista
de propósito: criadas vazias e sem leitura até depois do lançamento.
"""

COLUNA_ID = "ID"

# Operação 7.2: medição com consentimento prévio (especificação aprovada em 21/12/2026).
# MEDICAO_GA4 = False é a contingência de lançamento sem GA4: sem aviso, sem preferências, sem tag, e a Política de
# privacidade troca o item 6 pelo texto aprovado em gerador/institucional/privacidade-sem-ga4.md.
MEDICAO_GA4 = True
# Operação 7.4: domínio oficial (arquivo CNAME do site atual), usado nos endereços canônicos, no sitemap e na imagem de
# compartilhamento, em qualquer ambiente.
SITE_OFICIAL = "https://www.circuitodovinil.com.br/"
GA4_ID = "G-YLMW7CPWEM"
# Domínios em que a tag pode ser carregada de verdade, depois do aceite. Em qualquer outro endereço (testes, cópias), simulação.
GA4_DOMINIOS = ("www.circuitodovinil.com.br", "circuitodovinil.com.br")

ALLOWLIST = {
    "Feiras": {
        "publicar": ["Nome do Evento", "Estado", "Cidade", "Data", "Local", "Organizador", "Instagram", "Tipo", "Observações"],
        "calculo": ["Destaque"],
        "uf": "Estado", "cidade": "Cidade", "nome": "Nome do Evento",
        "opcionais": [COLUNA_ID],
    },
    "Lojas": {
        "publicar": ["Nome", "Estado", "Cidade", "Endereço", "Bairro", "Instagram", "Observações"],
        "calculo": ["Latitude", "Longitude"],
        "uf": "Estado", "cidade": "Cidade", "nome": "Nome",
        "opcionais": [COLUNA_ID],
    },
    "Lojas Online": {
        "publicar": ["Nome", "Cidade", "Estado", "Site", "Instagram", "Observações"],
        "calculo": [],
        "uf": "Estado", "cidade": "Cidade", "nome": "Nome",
        "opcionais": [COLUNA_ID],
    },
    "Organizadores": {
        # "Email" é de uso interno exclusivo: fora desta lista de propósito.
        "publicar": ["Nome", "Cidade", "Estado", "Feira principal", "Instagram", "Bio", "Site"],
        "calculo": [],
        "uf": "Estado", "cidade": "Cidade", "nome": "Nome",
        "opcionais": [COLUNA_ID],
    },
    "Bares de Escuta": {
        "publicar": ["Nome", "Cidade", "UF", "Endereço", "Bairro", "Instagram", "Tipo"],
        "calculo": ["Latitude", "Longitude"],
        "uf": "UF", "cidade": "Cidade", "nome": "Nome",
        "opcionais": [COLUNA_ID],
    },
    "Leiloes": {
        "publicar": ["Nome", "Cidade", "Estado", "Site", "Instagram", "Descrição"],
        "calculo": [],
        "uf": "Estado", "cidade": "Cidade", "nome": "Nome",
        "opcionais": [COLUNA_ID],
    },
    "Fabricantes": {
        "publicar": ["Nome", "Cidade", "Estado", "Instagram", "Site", "Tipo", "Descrição"],
        "calculo": [],
        "uf": "Estado", "cidade": "Cidade", "nome": "Nome",
        "opcionais": [COLUNA_ID],
    },
    "Guia": {"publicar": ["Título", "Data", "Resumo", "Link", "Imagem"], "calculo": [], "nome": "Título"},
    "Na Agulha": {"publicar": ["Título", "Data", "Resumo", "Link"], "calculo": ["Tipo"], "nome": "Título"},
    "No Lado B": {"publicar": ["Título", "Subtítulo", "Link", "Imagem", "Data"], "calculo": [], "nome": "Título"},
    # "LEIA-ME": fora da publicação (aba inteira).
}

# Abas de controle interno da planilha-mãe (Operação 4.6). Não são lidas: o registro de IDs só guarda IDs, que já
# são endereços públicos, datas e o nome das abas, e não pode virar valor protegido na varredura.
ABAS_CONTROLE = ("Registro de IDs",)

# Abas antigas do Leia (operação 5.5). O site novo não publica nada delas: o Leia vem da planilha editorial. Continuam na
# lista só para que seus textos, já públicos no site atual, não sejam tratados como dado interno. Não entram na trava de
# queda, no relatório de pendências nem no resumo, e a ausência delas não interrompe a geração.
LEGADO_LEIA = ("Guia", "Na Agulha", "No Lado B")

# Nomes de exibição das categorias no resumo
ROTULOS = {
    "Feiras": "Feiras", "Lojas": "Lojas físicas", "Lojas Online": "Lojas online", "Organizadores": "Organizadores",
    "Bares de Escuta": "Bares de escuta", "Leiloes": "Leilões", "Fabricantes": "Fabricantes",
    "Guia": "Leia · Guia", "Na Agulha": "Leia · Na Agulha", "No Lado B": "Leia · No Lado B",
}
