# Benchmarks e parâmetros (subetapa 0.3)

Pesquisa de 06/12/2026. Os benchmarks dão a **ordem de grandeza** dos parâmetros do gerador; não são metas. Onde não há fonte pública confiável, o parâmetro tem uma justificativa. Cada linha tem um código (B1, B2…) que aparece como comentário no `generator/config.yaml`.

> Projeto fictício. Os números abaixo calibram dados inventados e não descrevem a Lattafa Perfumes.

## B2C · pedidos e pagamento

| # | Parâmetro | Valor no config | Referência pública | Adaptação |
|---|---|---|---|---|
| B1 | Ticket médio | ~R$ 315 | E-commerce geral no 1º sem/2026: R$ 275,50 e 1,97 item por pedido ([CNN/Confi](https://www.cnnbrasil.com.br/economia/negocios/e-commerce-cresce-16-9-no-1-semestre-e-fatura-r-208-bi-diz-confi/)). Lojas Nuvemshop em 2026: R$ 269 ([NuvemCommerce 2026](https://site.nuvemshop.com.br/hubfs/%5BBR%5D%20Descarreg%C3%A1veis/NuvemCommerce%202026.pdf)). | Acima da média porque o EDP de 100 ml custa ~R$ 240 (B2). |
| B2 | Preços e condições | catálogo, Pix, parcelas, cupons | Auditoria de preços reais ([catalog_audit.md](catalog_audit.md)). | — |
| B3 | Itens por pedido | 1,6 | 1,97 no e-commerce geral (B1). | Menor porque perfume é item de valor alto. |
| B4 | Mix de pagamento (pedidos) | Pix 48%, cartão 49%, boleto 3% | Na última compra: Pix 45% e cartão 47% ([Money Times](https://www.moneytimes.com.br/pix-rivaliza-com-cartao-de-credito-em-preferencia-no-e-commerce-diz-estudo/)). Pix com 50,2% dos pedidos D2C em maio/2026 (Radar Nuvemshop). O cartão fica com ~64% do faturamento e o boleto com 1,1% das transações ([Central do Varejo/Appmax](https://centraldovarejo.com.br/pix-lidera-transacoes-mas-cartao-concentra-64-do-faturamento-no-e-commerce/)). | O cartão pesa mais nos pedidos caros; o faturamento no cartão deve sair perto de 60%. |
| B5 | Aprovação de cartão | 88% | Faixa saudável de 85% a 95% ([Mercado Pago](https://www.mercadopago.com.br/blog/metricas-pagamento-melhorar-atendimento)). | — |
| B6 | Pix e boleto pagos | Pix 92%, boleto 50% | Só 49% dos boletos gerados são pagos (dado antigo, citado pela [Shopify](https://www.shopify.com/br/blog/como-recuperar-mais-boletos)). | Pix não pago expira e cancela o pedido. |
| B7 | Reembolso e chargeback | 3% e 0,4% dos pedidos | Reembolsos em até 3 a cada 100 compras online ([Monitor Mercantil](https://monitormercantil.com.br/reembolsos-atingem-ate-3-em-cada-100-compras-online/)). | Chargeback é justificativa: fica abaixo dos limites de monitoramento das bandeiras. O número de 3,48% de um blog não tem estudo original e foi descartado. |
| B8 | Recompra | 28% dos novos clientes em 12 meses; 35% de quem começa pelo decant | Até 30% é saudável para comprador novo ([E-commerce Brasil](https://www.ecommercebrasil.com.br/artigos/metas-crm-taxa-de-recompra)). Caso isolado de beleza com 40% ([Tray/Petrizi](https://tray.com.br/escola/petrizi/)). | O decant de 2 ml é a porta de entrada e converte mais. |
| B9 | Sazonalidade | Natal 1,8x, Black Friday 1,7x… | Beleza e Perfumaria liderou o crescimento da Black Friday 2026 com +27,8% ([Central do Varejo](https://centraldovarejo.com.br/?p=47955)). Dia das Mães 2025 no e-commerce: R$ 12,6 bi, +26% ([Central do Varejo](https://centraldovarejo.com.br/e-commerce-fatura-r-125-bi-no-dia-das-maes/)). | A forma foi escolhida na 0.1; não há série pública de perfumaria por mês. |

## Custos e impostos

| # | Parâmetro | Valor no config | Referência pública | Adaptação |
|---|---|---|---|---|
| B10 | Alíquota única | 34% da receita | ICMS de 25% para perfumes em SP ([RICMS/SP, art. 55](https://legislacao.fazenda.sp.gov.br/Paginas/RC18477_2018.aspx)). PIS/COFINS monofásico de 12,5% (2,2% + 10,3%) para o importador ([Lei 10.147/2000, via Normas Legais](https://www.normaslegais.com.br/legislacao/solucao-de-consulta-cosit-108-2015.htm)). | 25% + 12,5% sobre a base sem ICMS ≈ 34%. O IPI fica no custo de importação. É uma simplificação declarada: na vida real, a exportação é imune e o ICMS muda por estado. |
| B11 | CMV | 35% da receita líquida | Margem bruta da Natura: 66,4% a 67,5% em 2025 ([PR Newswire](https://tools.prnewswire.com/en-us/live/20823/release/20260316EN11666), [Safra](https://oespecialista.safra.com.br/analise/natura-resultados-4t25/)). | Margem bruta de ~65%, um pouco abaixo da Natura por ser produto importado. |
| B12 | Frete por pedido | R$ 18 (SE) a R$ 38 (N); exterior R$ 110 | Sem fonte atual de frete sobre o faturamento. 31% dos pedidos D2C saem com frete grátis ([Central do Varejo](https://centraldovarejo.com.br/lojas-com-frete-gratis-concentram-894-do-faturamento-d2c-e-prazo-de-entrega-vira-o-novo-diferencial/)). | Justificativa: um pacote de ~0,5 kg custa ~R$ 18 a R$ 38 por região, ou ~8% do ticket. A empresa paga o frete acima de R$ 200. |

## Marketing

| # | Parâmetro | Valor no config | Referência pública | Adaptação |
|---|---|---|---|---|
| B13 | Verba de mídia B2C | 16% da receita B2C | Marketing médio de 7,7% da receita e 9,7% em bens de consumo ([Gartner 2025](https://www.gartner.com/en/newsroom/press-releases/2025-05-12-gartner-2025-cmo-spend-survey-reveals-marketing-budgets-have-flatlined-at-seven-percent-of-overall-company-revenue)). MER de 2,5 a 4,0 em DTC de beleza ([Admetrics](https://www.admetrics.io/en/post/performance-reporting-benchmarks-dtc-ecommerce-72644)). | Uma marca de perfume D2C gasta mais que a média, mas menos que uma DTC em hipercrescimento. O ROAS total sai perto de 6x. |
| B14 | ROAS atribuído por canal | Google Search 6,0; Shopping 5,0; Meta 2,8; TikTok 2,0; influenciadores 1,6; afiliados 8,0 | Beleza: Google 6,1x e Meta 3,2x ([Ryze, via ClickZ](https://clickz.com/?p=272942)). Google em beleza: 5,2x ([ATTN](https://www.attnagency.com/blog/2026-roas-benchmarks-industry-vertical-performance-standards)). Meta em beleza: mediana de 1,53 ([Triple Whale](https://www.triplewhale.com/blog/facebook-ads-benchmarks)). | TikTok e influenciadores são justificativa: são canais de alcance, com ROAS menor. Afiliados pagam comissão de ~12%. Os canais pagos explicam ~62% da receita; o resto vem das origens sem custo. |
| B15 | Verba de mídia B2B | 5% da Receita Nova B2B | Sem fonte específica. | Justificativa: com o time comercial, o CAC B2B fica em ~15% do valor do contrato (B19). |

## B2B · funil, ciclo e contratos

| # | Parâmetro | Valor no config | Referência pública | Adaptação |
|---|---|---|---|---|
| B16 | Conversão por etapa | Lead→MQL 40%; MQL→SQL 45%; SQL→Oportunidade 70%; Oportunidade→Ganho 22% | Lead→MQL de 25% a 40%; MQL→SQL de 13% a 40%; Oportunidade→Ganho de 15% a 30% ([First Page Sage](https://firstpagesage.com/reports/b2b-saas-funnel-conversion-benchmarks/), [Visionary Marketing](https://visionary-marketing.co.uk/blog/demand-gen-funnel-benchmarks-2026)). | SQL→Oportunidade fica acima da referência (38% a 42%) porque aqui o SQL só nasce com reunião marcada. Com 45 mil leads, o funil fecha em ~1.250 contratos e ~5.700 oportunidades, como nas premissas. |
| B17 | Ciclo de vendas (SQL→fechamento) | mediana de 30 dias, cauda até ~90 | SMB: de 14 a 30 dias ([Optifai](https://optif.ai/learn/questions/sales-cycle-length-benchmark/)); de 30 a 45 dias ([Zeliq](https://www.zeliq.com/blog/sales-cycle)). | Ticket pequeno e decisor único (o dono da loja). |
| B18 | Cancelamento antecipado | 2,5% ao mês, ~20% dos contratos | Churn mensal SMB de 3% a 7% ([Vena](https://venasolutions.com/blog/saas-churn-rate)); 2,2% em contas acima de US$ 500/mês ([ChartMogul, via Churnbuster](https://churnbuster.io/articles/b2b-saas-churn-rate/)). | Contrato com prazo fixo segura mais que assinatura mensal livre. |
| B19 | Salários do time comercial | SDR R$ 3.500 + comissão; closer R$ 6.000 + 4% do contrato | SDR: média CLT de R$ 4.739 ([Salário.com.br](https://www.salario.com.br/profissao/sdr-cbo-354135/)). Closer: ~R$ 5.950/mês ([ERI](https://www.erieri.com/salary/job/closer/brazil)). | Encargos CLT de ~75% sobre o salário (justificativa: INSS, FGTS, 13º e férias). As demais áreas ficam para a 0.8. |

## Conferência de consistência

- **Funil:** 45.000 × 0,40 × 0,45 × 0,70 × 0,22 ≈ 1.250 contratos. Isso fica dentro da premissa de 1.000 a 1.500.
- **DRE B2C de um pedido médio (R$ 315):**

  | Linha | Valor |
  |---|---|
  | Pedido médio | R$ 315 |
  | Impostos | −R$ 107 |
  | Receita líquida | R$ 208 |
  | CMV | −R$ 73 |
  | Frete | −R$ 25 |
  | Lucro bruto | ~R$ 110 (35% da receita) |
  | Mídia | −R$ 50 |
  | Margem de contribuição | ~R$ 60 (19%) |

  É uma margem apertada e realista para quem importa perfume.
- **CAC B2C:** mídia de ~R$ 6 mi por ano ÷ ~65 mil clientes novos ≈ R$ 90. O lucro bruto do primeiro pedido já cobre esse CAC.
- **CAC B2B:** time comercial (~R$ 2,7 mi) + mídia (~R$ 1,3 mi), ÷ 1.250 contratos ≈ R$ 3.200, contra ~R$ 21 mil de valor médio de contrato.

O perfil dos dados gerados (0.12) compara os KPIs com estas faixas.

## Calibração da 0.6 (medido no gerador, escala 1.0)

Os valores abaixo são o que o gerador produz com a seed 42. A tabela mostra o alvo do config e o resultado medido; `tests/test_b2c.py` checa cada um.

| # | Parâmetro | Alvo | Medido | Nota |
|---|---|---|---|---|
| B1 | Ticket médio sem frete | R$ 315 | R$ 336 (+7%) | A mistura de produtos da 0.1 leva o EDP médio a R$ 248 (a mediana é R$ 240; Afeef e Atheeri, a R$ 400 e R$ 420, puxam a média). Premium e kits também pesam. Na calibração, o premium caiu de 6% para 4% dos itens e o ticket passou a ser medido sem frete: de R$ 348 para R$ 336. O alvo de R$ 315 é uma estimativa, então não se força mais. Decisão aberta: aceitar o desvio ou trocar o mix. |
| B3 | Itens por pedido | 1,6 | 1,60 | — |
| B4 | Mix de pagamento | Pix 48%, cartão 49%, boleto 3% | 48,1%, 49,0%, 2,9% | — |
| B5 | Aprovação do cartão (1ª tentativa) | 88% | 88,0% | Na recusa, uma segunda tentativa aprova 50% (`card_retry_success`). |
| B6 | Pix e boleto pagos | 92% e 50% | calculado a partir da taxa | Pedido com Pix ou boleto não pago vira `canceled`. |
| B7 | Estorno e chargeback | 3% e 0,4% dos pagos | 3,0% e 0,4% | — |
| B8 | Recompra em 12 meses | 28% dos novos | 27,3% | Mede compras pagas; a taxa de geração sobe pela taxa de pagamento esperada (~92%). |
| B8 | Mediana entre pedidos | 75 dias | 68 dias | Dentro do período, repetições longas caem fora da janela de 12 meses; a mediana medida fica abaixo da mediana da distribuição. |
| — | Cupons | sem benchmark | 5,6% dos pedidos | 30 cupons; cada um atinge 2% dos pedidos elegíveis dentro da validade. |

Frete: a empresa paga o transporte de todo pedido pago (linha em `freight_charges`); o cliente paga o frete abaixo de R$ 200 (`shipping_fee`).

## Calibração da 0.7 (medido no gerador, escala 1.0)

Mesma regra da 0.6: a tabela traz o alvo do config e o valor medido com a seed 42. `tests/test_b2b.py` checa as faixas (funil, ciclo e cancelamento na escala 1.0).

| # | Parâmetro | Alvo | Medido | Nota |
|---|---|---|---|---|
| B16 | Lead→MQL | 40% | 40,2% | — |
| B16 | MQL→SQL | 45% | 44,7% | — |
| B16 | SQL→Oportunidade | 70% | 70,7% | — |
| B16 | Oportunidade→Ganho | 22% | 21,2% | Medido nos negócios já fechados das leads criadas até 120 dias antes do fim do período. |
| B16 | Contratos novos no período | ~1.250 | 1.067 | Sem censura, o funil daria ~1.250. No último dia do período ficam 476 negócios abertos (178 em oportunidade, 173 em proposta, 125 em negociação) e 208 leads ainda não viraram oportunidade: ~150 contratos a menos. Dentro da premissa de 1.000 a 1.500. |
| B17 | Ciclo de vendas, mediana | 30 dias | 29,6 dias | Lognormal com mediana 30 e p90 75. |
| B17 | Ciclo de vendas, p90 | 75 dias | 74,9 dias | — |
| B18 | Cancelamento antecipado | 2,5% ao mês | 17,5% dos contratos novos com prazo encerrado no período | O alvo de ~20% é para contratos com prazo completo; a medição só usa contratos cujo prazo acabou até 30/11/2026. |
| — | Mudanças de etapa por negócio | ~3,5 | 3,4 | Abertura, proposta (90% dos negócios), negociação (70%) e fechamento. |
| — | Atividades por lead | ~3 toques por lead e ~5 por negócio | 3,5 por lead; 156.768 no total | Tabela de contrato: ~150 mil. |
| — | Mensalidade média por contrato | — | R$ 2.891 (novos), R$ 2.752 (carteira) | Já com o desconto negociado (0 a 15%). Planos: R$ 1.500, R$ 2.500 e R$ 4.000, por loja. |
| — | Faturamento B2B no período | — | R$ 21,2 mi em faturas | Para comparar: a B2C pagou ~R$ 39,3 mi no mesmo período (pedidos pagos, incluindo frete e antes de estornos). A B2B é ~35% da B2C. Premissa aprovada, só registrada aqui. |

Como as contas e os contratos são criados, a carteira de 800 contas está ativa no primeiro dia do período (1º de dezembro de 2025). Para isso, a janela de assinatura da carteira passou a começar em 1º de dezembro de 2024 (antes ela começava 60 dias antes), e o prazo de cada conta cobre o período.

Frete B2B: uma linha por fatura, com o valor de uma caixa por loja pela tabela regional do B12 (SE R$ 18 a N R$ 38). Essa tabela é do B2C; a tarifa da caixa B2B fica para a calibração da 0.8, junto com o CMV por plano.

Pendências da 0.7 resolvidas na 0.8 (ver a seção da 0.8 abaixo): custo da caixa de cada plano (30% da mensalidade de lista), comissões e salários do time (B19), e a verba de mídia B2B (B15).

## Calibração da 0.8 (medido no gerador, escala 1.0)

Marketing e finanças. Os valores vêm de `tests/test_marketing_finance.py` (faixas) e do `python -m generator`. O CMV é medido sobre a receita líquida depois do imposto (B10), como o B11 pede.

| # | Parâmetro | Alvo | Medido | Nota |
|---|---|---|---|---|
| B11 | CMV sobre receita líquida | 35% | 34,9% | Medido com a receita depois do desconto e do imposto único de 34%. Sobre a receita bruta sem imposto, dá 23%. |
| B13 | Verba de mídia B2C | 16% da receita paga | 16,0% | Blended ROAS (receita paga ÷ mídia) de 6,25x, perto dos ~6x do benchmark. |
| B14 | ROAS por canal | Meta 2,8; Google Search 6,0; Shopping 5,0; TikTok 2,0; influenciadores 1,6; afiliados 8,0 | 2,80; 6,00; 5,00; 2,00; 1,60; 8,01 | Medidos sobre a receita atribuída por UTM. |
| B14 | Receita atribuída aos canais pagos | ~62% | 61,9% | A parte que sobra vem das origens sem custo (orgânico, direto, e-mail, WhatsApp, indicação). |
| B15 | Verba de mídia B2B | 5% da receita nova B2B | 5,0% (R$ 1,39 mi) | 45% Google, 35% LinkedIn, 20% feiras. |
| B19 | Comissão do SDR | R$ 150 por contrato ganho | R$ 160.050 = 1.067 × R$ 150 | Conta o dono do lead. |
| B19 | Comissão do closer | 4% do valor do contrato | 4,00% | Conta o dono do negócio, no mês da assinatura. |
| B1 (contexto) | CAC B2C | ~R$ 90 | R$ 96,84 | Mídia B2C ÷ clientes novos. |
| B19 (contexto) | CAC B2B | ~15% do valor do contrato | 16,9% (R$ 4.403 contra R$ 26.047) | (folha comercial + mídia B2B) ÷ 1.067 contratos. Substitui a estimativa de 0.6 (R$ 3.200), que usava 1.250 contratos. |

Desvios em relação ao contrato (`generator/contract.yaml`):

| Tabela | Gerado | Contrato | Motivo |
|---|---|---|---|
| Meta Ads, diário | 1.660 | 9.000 | O contrato estimou o número de linhas. O plano tem 4 campanhas sempre ativas e 365 dias, mais as sazonais. Ajustar as linhas do contrato na 0.12. |
| Google Ads, diário | 2.718 | 8.000 | Mesmo motivo. |
| TikTok Ads, diário | 565 | 3.000 | Mesmo motivo. |
| LinkedIn Ads, diário | 426 | 1.500 | Mesmo motivo. |
| Feiras | 6 | 8 | O config tem 6 feiras. |
| Folha | 761 | 800 | 65 pessoas × 12 meses, menos os meses dos dois substitutos. |
| Orçamento | 276 | 1.500 | A lista fechada de KPIs tem 5 KPIs (receita nova, contratos novos, investimento de mídia, ROAS, CAC), com canal e negócio. |
| Afiliados | 8.899 | 9.000 | Ficou perto; a conta é a das vendas atribuídas. |

Decisões tomadas na 0.8 (para revisão):
- **Câmbio provisório de R$ 5,50 por dólar** para as campanhas em USD e o LinkedIn, até a 0.9 trazer o PTAX (resolvido na 0.9: a PTAX de venda do dia).
- **Comissão do closer depois da saída:** dois contratos foram assinados depois da saída de um closer, e o negócio ficou no nome dele (a 0.7 não redistribui a carteira). A comissão sai na folha do mês da assinatura, sem salário. Sem isso o contrato não bateria com a folha (R$ 8,3 mil de diferença). A correção de verdade seria redistribuir a carteira na 0.7.
- **Comissão do afiliado** de 12,5% da venda (1 ÷ ROAS de 8), contra os "~12%" do contrato.
- **Afiliados e influenciadores** entram como registros reais (cada comissão e cada pagamento), não como gasto diário.
- **Reversões de afiliado** ficam como status `reversed`, e o gasto bruto continua contando (não abate).
- **Atribuição:** cada canal pega os pedidos do mês até a receita atribuída chegar a gasto × ROAS. Um pedido só é atribuído a uma campanha que estava rodando no dia dele, e campanha brasileira só recebe pedido em BRL, e campanha internacional só recebe pedido fora do Brasil.
- **Outras áreas (44 pessoas):** cargos e salários no config (`team.other_roles`). Não há benchmark público para eles, então são premissas de planejamento.

## Calibração da 0.9 (dados reais: câmbio e feriados)

Os dados reais são cópias versionadas de fontes públicas, em `generator/real_data/`. O gerador lê só a cópia, então roda sem internet e dá o mesmo número com a mesma seed. `make fetch-ptax` atualiza a cópia; o `manifest.json` guarda a fonte, a data da extração (06/12/2026) e o checksum, que um teste confere.

| Item | Valor |
|---|---|
| Fonte | API PTAX do Banco Central (Olinda), boletim de fechamento |
| Cotações no período | 249 dias úteis × 2 moedas = 498 (o contrato previa ~500) |
| USD (compra) | R$ 4,90 a R$ 5,97; média de R$ 5,21 |
| EUR (compra) | R$ 5,58 a R$ 6,56; média de R$ 6,01 |
| Diferença venda − compra | R$ 0,001 em média, R$ 0,003 no máximo |
| Receita do exterior | 10,3% da receita em BRL (alvo ~10%); 55% dos pedidos internacionais em USD e 45% em EUR |

O que mudou no gerador:
- **Pedidos internacionais** passam a ter valores em USD ou EUR, pela PTAX de compra do dia do pedido (K7). Os pedidos em BRL não mudam. Cada pedido guarda `_net_brl` e `_total_brl`, o mesmo valor em reais, para o marketing e as finanças somarem receita sem misturar moedas. Essas colunas são internas e não vão para os arquivos brutos.
- **Mídia em USD** (as campanhas internacionais da Meta e do Google e o LinkedIn) converte pela PTAX de venda do dia, no lugar do câmbio fixo de R$ 5,50 da 0.8.
- **Fim de semana e feriado** usam a última PTAX publicada antes da data. O gerador guarda 14 dias de folga antes do período para isso.

Decisões da 0.9 (para revisão):
- **Dia útil bancário.** Carnaval (16 e 17/02/2026) e Corpus Christi (04/06/2026) são dias úteis no calendário, mas o Banco Central não publica PTAX neles. O calendário ganhou a coluna `is_banking_day`, e o teste "todo dia útil tem cotação" vale para ela. Nada que já usa números aleatórios mudou.
- **Feriados** continuam vindo da biblioteca `holidays` (10 feriados nacionais no período), como na 0.5. Os facultativos entram só onde mudam o dado (Carnaval e Corpus Christi, para a PTAX).
- **Campanha da Meta para a Europa** (`intl_eu`) é cobrada em USD, porque o contrato descreve a conta internacional da Meta como uma conta em USD.
- **O câmbio dos pedidos usa só a PTAX de compra.** Não há taxa do cartão nem spread do gateway, que é a diferença que existiria numa operação real.

## Calibração da 0.10 (choques)

Quatro choques entram na geração (`generator/shocks.py`, config `shocks`): falha de pagamento (2 dias), campanha viral (5 dias), falta de um carro-chefe (14 dias) e queda de qualidade de uma fonte de leads (30 dias). O gabarito, com datas e efeitos, está em `docs/shocks.md` e só é revelado no README. `tests/test_shocks.py` confere que cada choque aparece nas séries e que nenhuma coluna os marca.

Os choques são pequenos no total do ano, então os KPIs das etapas anteriores ficam nas mesmas faixas (aprovação de cartão, funil B2B, ROAS, CAC e CMV). Os pedidos totais do ano não mudam; a campanha viral só move pedidos entre os dias, e a falta do carro-chefe move unidades para outros SKUs.

## Calibration of step 0.11 (export dirt)

The dirt is applied to a copy, only when the raw files are written (step 0.12); every KPI is measured on the clean data.
Rates are in `dirt` of `generator/config.yaml`: states written in other ways 12%, money as text 40%, UTC times 30%,
duplicate payments 0.5%, test customers 0.3%, CNPJ with punctuation 40%, e-mail and name case/spaces 15%, channel
spellings 30%. They are a design choice (no public benchmark), set so that each dirt is frequent enough to be noticed in a
profile and rare enough that the clean rows remain the majority.
`generator.dirt.clean_reference` is the answer key of the cleaning. Not restorable by design: the case of a name (only
spaces are fixed; compare in lower case).

## Calibration of step 0.12 (output and profile)

At full scale (`python -m generator --write`) every KPI with a band in `generator/output.py` is inside it, and
`docs/data_profile.md` records the values. The raw export has 31 tables, 56.7 MB of CSV, ~110 MB estimated in Postgres
(limit 500 MB). Two runs with the same seed write identical files (checked by sha256 in `tests/test_output.py`).

## Step 1.1 (Supabase connection)

`make db-check` connects through the session pooler, creates the 9 schemas (7 sources, `ml`, `meta`) and reports the
space: PostgreSQL 17.12, 10.6 MB used of 500 MB at the start. The project region is not São Paulo (Americas option of the
form), which only adds latency to the one-off load. Credentials live only in `.env`.

## Step 1.2 (raw load)

`make load` creates the raw tables from the contract (no constraints) and loads the 31 files with COPY, one
transaction per table (truncate + copy, so a reload never duplicates). Every table matched its file row count; the
database holds 83.0 MB of the 500 MB. Each load is logged in `meta.load_runs` with rows, seconds and file sha256.
The full load takes about 7 minutes (round trips to a remote region).

## Step 1.3 (dbt project)

dbt Core 1.12.8 + dbt-postgres 1.11.0, packages dbt_utils 1.3.0 and dbt_expectations 0.10.4, profile read from the environment (`make dbt-debug`, `dbt-deps`, `dbt-seed`, `dbt-test`). Seeds (ref schema) come from the generator (`scripts/make_seeds.py`): UF to region, UF and channel de-para, seasonal dates, tax rate. `dbt/models/sources.yml` is generated from the contract (`scripts/make_sources.py`): 31 tables, descriptions and not_null; 165 source tests pass on the raw load.

## Step 1.4 (staging)

31 staging views (`stg_<source>__<table>`, 1 to 1), the 10 fixes as macros in `dbt/macros/cleaning.sql` plus dedupe and test-record filters. `scripts/cleaning_check.py` compares staging with the generator answer key and writes `docs/cleaning_log.md`: 0 mismatches. 31 staging tests pass (unique, not_null, accepted_values, ranges, relationships contract/account by CNPJ and freight/order).

## Fix found in 1.5

B2C freight (`PED-`, 114,676 rows) was overwritten by the B2B freight (`NF-`, 7,479) when the steps were merged, so the raw load only had `NF-` rows and fix 7 looked fine by accident (the invoice numbers match low order ids). `generator.core.merge_tables` now concatenates the shared table; staging splits `reference` into `order_id` (PED-) and `invoice_id` (NF-); the contract rule K2 is tested by relationships. Raw freight: 122,155 rows.

## Step 1.5 (intermediate)

6 views: int_fx_rates (last quote up to each day, K7), int_orders_enriched, int_deals_contracts, int_contracts_monthly (dbt_utils date spine), int_marketing_spend_unified, int_acquisition_costs. 18 tests pass with no orphans. Reconciliation with the generator: net B2C revenue R$ 38,579,805 in the database vs R$ 38,579,807 in the generator (rounding); B2B CAC R$ 4,399 (generator R$ 4,403); B2C CAC R$ 102.70 against R$ 96.84 in the generator: the model counts customers who signed up in the period and whose first paid order is in it, while the generator divides by all new signups. Decision to keep the stricter definition; to review in 2.x.

## Step 1.6 (marts, star schema)

9 dimensions and 11 facts generated by `scripts/make_marts.py`. Grain tests (unique_combination_of_columns) and relationships on every foreign key: 121 tests pass, plus a reconciliation test of row counts and totals against staging. Net B2C revenue R$ 38,579,805; B2B billed R$ 21,197,438, equal to the invoices. Database: 241.6 MB of 500 MB. Choices: dim_date keys on the date itself; unknown members (sem_campanha, sem_conta, sem_vendedor, nao_informado, sem_custo) keep foreign keys non-null; fct_contract_months holds only active months.

## Step 1.7 (tests and CI)

dbt_expectations ranges on the facts and a base reconciliation test against raw (orders, contracts, billing, media). `dbt build` passes 405 of 405 on Supabase. `.github/workflows/ci.yml` runs a throwaway Postgres 17, the generator at scale 0.05, the load and dbt build, with no secrets; the same steps pass 400 of 400 on a fresh local PostgreSQL 18. Not yet run on GitHub: there is no remote.

## Fix before G1 (refunds in the marts)

The approved New Revenue subtracts refunds, but no mart carried them. Added `fct_refunds` (one row per refund or chargeback, dated on the refund date): 3,935 rows, R$ 1,334,594 of net revenue reversed, equal to the net revenue of the refunded orders. `dbt build` passes 412 of 412 on Supabase.

## Step 1.8 (architecture documentation)

`docs/architecture.md` is rendered by `scripts/make_architecture.py` from the `ref()` calls and from `scripts/make_marts.py`, and a test fails if it drifts. Lineage images are Mermaid diagrams, which GitHub draws; the 9 blocks of the READMEs and the doc render with Mermaid 11. `dbt docs generate` builds the catalog locally (`make dbt-docs`). The CI actions moved to `checkout@v6` and `setup-python@v6` (Node 20 deprecation). 105 tests pass.

## Fix before step 2.1 (budget targets follow the metric dictionary)

The targets used a different definition from the metrics: B2C New Revenue with shipping and without refunds, ROAS on the same base, and B2C CAC divided by sign-ups. Now New Revenue = items - discounts - refunds, CAC divides by first-time buyers, and ROAS targets are restated on that base. Only `raw_finance.budget_monthly` changes (108 of 276 values); sales and media files keep the same hashes. B13 and B14 still calibrate media on the total paid, with shipping, as the benchmarks are quoted. A dbt test compares monthly realized and target. B2C CAC of the generator: R$ 102.90 (model R$ 102.70; the model drops reversed affiliate commissions). `dbt build` 413 of 413.

## Step 2.1 (deal history)

`int_deal_stage_periods` versions the stage of each deal (SCD type 2, 18,637 periods for 5,402 deals). The CRM log records stage changes only, so closer and value are attributes of the deal, not versioned. `fct_leads` became the accumulating snapshot of the whole funnel (opportunity to won or lost, with the deal value). A test rejects holes, overlaps and histories that disagree with the deal. All 419 dbt nodes pass on Supabase (354 in one run, the 65 left in a retry) and 419 of 419 on a local sample. The dbt profile now retries a dropped connection; the failed runs matched the computer going into standby.

## Step 2.2 (metric marts)

`mart_acquisition_monthly`, `mart_admin_monthly`, `mart_funnel_monthly` and `mart_kpi_targets`. `dbt build` passes 444 of 444; March 2026 recalculated by hand from staging matches the administrative DRE to the cent (`make dre-check`, also in CI). Year: revenue R$ 58.4 M, taxes 19.9 M, CMV 15.6 M, transport 3.8 M, marketing 7.6 M, commercial team 3.3 M, other payroll 7.1 M, operating profit R$ 1.10 M (1.9%); January, February and April lose money.

Choices to review: refunded orders drop revenue and CMV but keep the freight; the shipping fee paid by customers (R$ 710 k) is neither revenue nor a deduction of transport; transport of future contract months is estimated by state; monthly ROI leaves taxes out of the costs. Targets are within 5% of the actuals by construction, so no month is ever red.

## Step 2.4 (ML inputs without leakage)

`ml_lead_features` (17,723 MQL leads, 11,652 with the full 120-day window, 753 won, 6.5%), `ml_b2c_daily` (365 days, same revenue as the management DRE) and `ml_contract_portfolio` (767 contracts, R$ 13.1 M still to bill).

A leak was found in the generator before building the features: each lead had a fixed number of touches spread over its whole life, so leads that went on had fewer touches before MQL (win rate 7.4% with none, about 2% with three or more). Touches now happen at a constant daily rate while the lead is alive. Only `raw_crm.activities` changed. A pytest check fails on the old behaviour (ratio 0.50), and a dbt test recounts the touches up to the score moment.

Open before 2.5: lead outcomes do not depend on any attribute in the generator (win rate between 6.1% and 7.1% by company type), so no lead score can beat the baseline.

## Step 2.5 (lead scoring)

Premises approved on 2026-12-08 (`b2b.lead_signal` in the generator config): chance of winning by origin, company type, number of stores, first contact within 24 h and answer of the lead. Every funnel stage keeps its B16 average. Touches up to MQL are now drawn with the funnel, because they change the later stages. Totals moved little: 1,060 new contracts (1,054 before), B2B billed R$ 20.98 M (21.20 M), CAC B2B R$ 4,423 (4,399). B2C files are unchanged.

Test period (23 May to 3 August 2026, 3,508 leads): AUC 0.647 for the calibrated gradient boosting (95% interval 0.605 to 0.684), 0.643 for the logistic regression, 0.558 for the origin-only baseline; log loss 0.2334 against 0.2420 of the base rate; the top 20% wins 1.9 times the average. Ranking by the generator's own rule gives an AUC of about 0.65, so the models are close to the ceiling. `dbt build` 476 of 476 on Supabase after the reload.

## Step 2.6 (revenue forecast)

Rolling-origin backtest, six origins (April to September 2026), three months ahead. B2C WAPE: ETS 13.0%, last week repeated 13.3%, 28-day mean 15.0%, Prophet 17.9%. B2B built from contracts, open deals and new business: 2.7% (last month repeated: 11.0%). Total: 8.7% against 10.5% and 10.9% of the naive methods. The 80% band held the actual in 72% of 18 cases.

Ahead (December 2026 to February 2027): R$ 15.4 M in the base scenario (14.1 pessimistic, 16.9 optimistic). Quarter target, a premise: same months of last year + 10% = R$ 14.9 M; chance of hitting it 67% (97% with +0%, 43% with +15%). The B2C level of the months ahead is the same month of last year, because a single year cannot be used to test the yearly season; the daily model alone would put January and February at R$ 3.6 M and 3.3 M instead of 1.9 M.

## Gate G2 adjustments (shipping fee and board targets)

Approved by the project owner on 2026-12-08. The shipping fee charged to customers (R$ 710 k a year) is now deducted from the carrier cost: the DRE transport line is `shipping_net`, and refunds give the fee back in their month. Operating profit goes from R$ 956 k (1.6%) to R$ 1.67 M (2.9%), loss months from five to three (Feb, Apr, Jul) and the yearly ROI from 2.6% to 4.5%. Board targets now sit within ±15% of what happens, instead of ±5% (`finance.budget_target_noise`): of 270 company targets with a status, 131 are green, 110 yellow and 29 red (before: 128, 142 and none). ROAS targets are fixed from the config, so ROAS is still never red. Only `raw_finance.budget_monthly` changes in the raw data; the models and the forecast give the same numbers. The quarter target (last year +10%) and the thin margin were kept as they are. The budget test now allows ±15% per month and keeps a 6% limit over the year, which is weaker for single months than before.
