"""Textos institucionais das seções (fonte única).

Aprovados por Marco em 14/12/2026 (revisão final da operação 4.2) como textos definitivos de cada seção.
Aparecem na abertura da seção na homepage e, de forma idêntica, na página principal da seção.
O texto do Leia foi substituído na operação 5.4, com aprovação de Marco em 15/12/2026.
Qualquer mudança é feita só aqui. Textos de subseções (listagens, arquivos anuais, fichas) não entram aqui.
"""

SECOES = {
    "explore": "Descubra as próximas feiras de discos pelo Brasil, acompanhe a agenda de eventos e consulte o histórico de edições realizadas.",
    "conheca": "Descubra lojas de discos, bares de escuta, organizadores, leilões e fabricantes que movimentam a cultura do vinil no Brasil.",
    "mapa": "Feiras, lojas físicas e online, bares de escuta, organizadores, leilões e fabricantes, por município, em uma única visualização do mapeamento.",
    "leia": "Reportagens, infográficos e guias sobre a cultura do vinil no Brasil.",
    "monitor": "Dados, mapas e análises sobre a cultura do vinil no Brasil.",
    "participe": "Contribua com o mapeamento do Circuito. Envie informações sobre feiras e lugares, sugira correções ou fale com a redação.",
}


def texto(secao):
    return SECOES[secao]
