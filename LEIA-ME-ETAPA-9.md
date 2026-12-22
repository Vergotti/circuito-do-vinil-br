# Circuito 2027 · Etapa 9 · Pacote de produção · Revisão 1

Preparado em 22/12/2026, com autorização do editor apenas para a preparação. Nada foi aplicado.
Referências: Plano Executivo (revisão 290) e Bloco D do documento da Etapa 8.

Datas: transição técnica em 30/12/2026, reserva em 31/12, lançamento oficial em 01/01/2027.

Regra: uma operação por vez. Cada operação só começa depois da validação da anterior e da autorização do editor.
Nenhuma chave, ID de planilha ou senha vai para o chat, para arquivos ou para o repositório: só para os Secrets do GitHub.

---

## O que tem neste pacote

- O código homologado do Circuito 2027 (commit 2228f6a), sem mudança em nenhum arquivo do gerador ou do site.
- Um fluxo novo: `.github/workflows/gerar-site-producao.yml`.
- O texto da contingência sem GA4: `gerador/institucional/privacidade-sem-ga4.md`. Fica parado enquanto `MEDICAO_GA4 = True`.

Ficaram de fora, por serem só do endereço de testes: o fluxo `gerar-site.yml`, o fluxo `testar-leia.yml` e os dois LEIA-ME da operação 6.4.

### O que muda no fluxo de produção em relação ao de testes

| Item | Testes | Produção |
|---|---|---|
| BASE_PATH | /circuito-2027/ | / |
| SITE_URL | vergotti.github.io/circuito-2027/ | https://www.circuitodovinil.com.br/ (com www) |
| Medição | simulada | ativa (GA4 só depois do aceite) |
| robots.txt | bloqueia tudo | libera, com o sitemap |
| LEIA_PROVA e página de componentes | ligados | desligados |
| Publicação por push | sim | não: só pela execução agendada ou manual |
| Execução manual | sempre publica | escolha `publicar`: `nao` (ensaio, padrão) ou `sim` |
| Trava | não tem | só roda no repositório Vergotti/circuito-do-vinil-br, no ramo circuito-2027 |

### Conferido antes da entrega (ensaio local, dados de ensaio, modo produção)

- Geração sem erro; varredura de segurança: 215 arquivos, nenhum problema.
- Medição `ativo`; canônicos, sitemap e robots.txt com www.circuitodovinil.com.br.
- Nenhum endereço de testes no site gerado; página de componentes ausente.
- Contingência: com `MEDICAO_GA4 = False`, medição `desligado`, nenhuma menção ao Google e o item 6 alternativo publicado.
- Leia: as 14 matérias publicadas no endereço de testes têm data e endereço próprio; nenhuma depende da LEIA_PROVA.
- Fora do pacote, o código é idêntico ao commit homologado 2228f6a.

---

## Operação 9.0 · Preparação fora do GitHub (editor, até 29/12)

Não toca o site nem o repositório de produção.

1. Na planilha de contribuições, apague a linha TESTE HOMOLOGAÇÃO (pendência do Bloco C).
2. Backup da planilha-mãe: Arquivo → Fazer uma cópia, com o nome "Planilha-mãe · backup 2026-12-29", e Arquivo → Fazer download → .xlsx.
3. Faça o mesmo com a planilha editorial do Leia.
4. No repositório circuito-do-vinil-br, ramo main: Code → Download ZIP. Guarde como cópia do site atual.
5. Separe o arquivo JSON da conta de serviço usada no circuito-2027. Os Secrets do GitHub não podem ser lidos de volta: se você não tiver mais o arquivo, gere uma chave nova para a mesma conta de serviço no Google Cloud.

**Validação:** as cópias abrem, o .xlsx e o ZIP estão salvos, o JSON está à mão. Me avise antes de seguir.

---

## Operação 9.1 · Repositório de produção, sem efeito no site (sob autorização; sugestão: 29/12)

O site no ar continua sendo publicado do ramo main. Nada desta operação muda o que o público vê.

1. **Marcação do site atual:** em circuito-do-vinil-br, Releases → Draft a new release → Choose a tag → digite `site-anterior-2026-12-30` → Create new tag → Target: main → título "Site anterior" → Publish release.
2. **Marcação da versão homologada:** em circuito-2027, mesmo caminho, tag `lancamento-2027`, Target: main (commit 2228f6a).
3. **Ramo novo:** em circuito-do-vinil-br, no seletor de ramos, digite `circuito-2027` → Create branch circuito-2027 from main.
4. **Envio do pacote:** com o ramo circuito-2027 selecionado, Add file → Upload files. Arraste o conteúdo da pasta `circuito-2027-etapa9-rev1` (as pastas `.github`, `dados`, `estatico`, `gerador` e os arquivos soltos). Mensagem de commit:
   `Etapa 9 - Pacote de produção - Revisão 1`
   Os arquivos do site antigo continuam no ramo, mas não são publicados. A limpeza fica para depois do lançamento.
5. **Secrets:** Settings → Secrets and variables → Actions → New repository secret, um de cada vez, com os mesmos valores do circuito-2027:
   - `GOOGLE_SA_KEY`: o conteúdo inteiro do arquivo JSON;
   - `SHEET_ID`;
   - `EDITORIAL_SHEET_ID`;
   - `LEIA_FOLDER_ID`.
6. **Actions ligado:** Settings → Actions → General → Allow all actions and reusable workflows → Save (se já estiver assim, não mexa).

**Validação:**
- www.circuitodovinil.com.br continua mostrando o site atual;
- Settings → Pages continua em "Deploy from a branch", main;
- o ramo circuito-2027 tem `.github/workflows/gerar-site-producao.yml` e `gerador/institucional/privacidade-sem-ga4.md`;
- os quatro Secrets aparecem na lista (o valor nunca aparece).

---

## Operação 9.2 · Troca técnica (30/12, manhã; cerca de 1h)

Duas diferenças em relação ao Bloco D, por regra do GitHub: a execução agendada só roda no ramo padrão, e o botão Run workflow só aparece para fluxos do ramo padrão. Por isso o ramo padrão muda antes da troca, e a primeira execução é um ensaio sem publicação.

1. **Ramo padrão:** Settings → General → Default branch → trocar main por circuito-2027 → Update. O site não muda: o Pages ainda publica do main.
2. **Ensaio:** Actions → "Gerar e publicar o site (produção)" → Run workflow → ramo circuito-2027, `publicar = nao`, `liberar_queda = nao`.
   **Validação no resumo da execução:**
   - etapa gerar verde e etapa publicar pulada;
   - pendências: 0 bloqueantes;
   - varredura de segurança sem problemas;
   - Leia: 14 matérias no ar e 0 pendências que retêm;
   - "Comparação indisponível nesta execução" (esperado: o site atual não tem resumo);
   - totais iguais aos do endereço de testes no mesmo dia.
   Se algo falhar aqui, pare: o site atual segue no ar e nada foi trocado.
3. **Origem do Pages:** Settings → Pages → Source → GitHub Actions. Confira que o domínio personalizado continua www.circuitodovinil.com.br e que Enforce HTTPS está marcado.
4. **Ambiente de publicação:** Settings → Environments → github-pages → Deployment branches and tags. O ramo circuito-2027 precisa estar permitido; se aparecer só main, adicione circuito-2027.
5. **Publicação:** Run workflow de novo, `publicar = sim`. Validação: gerar e publicar verdes.
6. **Conferência da primeira hora** (celular e computador, roteiro do Bloco D2, item 4):
   - página inicial, Explore, Conheça, Mapa, Monitor, Leia e Participe abrem;
   - uma ficha de cada categoria; canônico com www numa ficha e numa matéria;
   - cinco endereços antigos: ?tab=lojas, ?tab=nomapa, #noladob, mapa-lojas.html, /monitor/ com fbclid;
   - sitemap.xml e robots.txt de produção;
   - circuitodovinil.com.br sem www leva ao endereço oficial;
   - um envio de teste do Participe, apagado depois.

Se algo grave falhar: Operação 9.5.

---

## Operação 9.3 · Validação real do GA4 (30/12, logo depois da 9.2)

Roteiro do Bloco D3, sem mudança: Tempo real; recusa sem visita; aceite com `utm_source=teste` aparecendo em até 1 minuto; uma visualização por página; recusa nas preferências.

**Se falhar e não houver solução no dia, contingência aprovada:**
1. No ramo circuito-2027, abra `gerador/config.py` → lápis → troque `MEDICAO_GA4 = True` por `MEDICAO_GA4 = False` → commit `Etapa 9 - Contingência sem GA4`.
2. Run workflow com `publicar = sim` (o commit sozinho não publica).
3. Validação: a Política de privacidade mostra o item 6 alternativo, nenhuma página tem o aviso de consentimento e nenhuma conexão com o Google aparece.

---

## Operação 9.4 · Privatização da planilha-mãe (30/12, depois de 9.2 e 9.3 validadas; reserva 31/12)

Precisa da sua autorização no momento. Roteiro do Bloco D4, sem mudança:
1. Compartilhar → Acesso geral → Restrito.
2. Arquivo → Compartilhar → Publicar na Web: interromper qualquer publicação ativa.
3. Lista de acesso: você como proprietário e a conta de serviço como Leitor, mais ninguém.
4. Backups e pasta também restritos.
5. Run workflow com `publicar = sim`: a geração precisa ler a planilha normalmente.
6. De fora (janela anônima), o link antigo da planilha e o endereço gviz pedem login.

---

## Operação 9.5 · Retorno ao site anterior (só em falha grave)

1. Settings → Pages → Source → Deploy from a branch → main → / (root) → Save. O site anterior volta em minutos.
2. Settings → General → Default branch → main. Isso para a execução agendada do site novo.
3. Antes da privatização, o site anterior funciona sozinho. Depois dela, ele precisa da planilha aberta por link: reabertura temporária só como emergência, com sua autorização expressa.
4. O site novo é corrigido no endereço de testes e volta pela Operação 9.2 quando aprovado.

---

## Depois da troca (Bloco D6)

- 14 dias de acompanhamento diário: geração, pendências e GA4.
- O site novo atualiza uma vez por dia, e o GitHub pode atrasar o horário. Depois de um cadastro urgente, rode o fluxo manualmente com `publicar = sim`.
- Em repositório público, o GitHub desliga a execução agendada depois de 60 dias sem atividade no repositório. Se isso acontecer, ele avisa por e-mail; basta reativar em Actions.
- Pendências pós-lançamento: as do Plano Executivo e as ressalvas do Bloco C (horário no calendário, Firefox e Android, VoiceOver no formulário, confirmações pontuais).
- Limpeza dos arquivos do site antigo no ramo circuito-2027: depois do lançamento, sem urgência.
- Sleevewise: fora do caminho crítico, tratado separadamente.
