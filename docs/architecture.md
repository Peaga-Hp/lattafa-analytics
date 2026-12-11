# Arquitetura e modelo de dados (subetapa 1.8)

<!-- Gerado por scripts/make_architecture.py. Não edite à mão: rode `make architecture`. -->

> Projeto fictício, criado para portfólio. Os sistemas, os dados e os números descrevem uma Lattafa inventada e não representam a Lattafa Perfumes. O projeto não tem afiliação com a empresa.

A empresa fictícia tem dois negócios: o e-commerce (B2C) e contratos mensais com lojistas (B2B). Os dados cobrem dezembro de 2025 a novembro de 2026.

## O caminho dos dados

```mermaid
flowchart LR
    gen["Gerador em Python<br/>dados sintéticos + PTAX real"] --> csv["CSV por tabela"]
    csv -->|"loader: COPY"| raw[("raw_*<br/>como chegou")]
    raw --> stg["staging<br/>limpeza"]
    stg --> int["intermediate<br/>cruzamento das fontes"]
    int --> marts[("marts<br/>esquema estrela")]
    stg --> marts
    seeds["seeds (ref)<br/>tabelas de apoio"] --> stg
    seeds --> marts
    marts --> mlin["entradas de ML"]
    mlin --> ml[("ml<br/>lead scoring, previsão e alertas")]
    ml --> final[("marts finais<br/>previsão, alertas, score")]
    marts -.-> dash["Dashboard (Etapa 3)"]
    final -.-> dash
```

As setas tracejadas ainda não foram construídas. O banco é um Postgres no Supabase; o CI repete o caminho num Postgres temporário do GitHub Actions, com 5% do volume.

## Camadas

| Camada | Onde | Objetos | Materialização | O que faz |
|---|---|---|---|---|
| Fontes brutas | `raw_*` (9 schemas) | 35 tabelas | tabela | Guarda o dado como o sistema de origem entregou, com as sujeiras |
| Apoio | `ref` | 8 seeds | tabela | UF e região, de-para, datas sazonais, alíquota |
| Staging | `staging` | 35 modelos | view | Um modelo por tabela: renomeia, tipa, padroniza o fuso e limpa |
| Intermediate | `intermediate` | 9 modelos | view | Cruza as fontes: câmbio, pedido, contrato, mídia, custo de aquisição |
| Marts | `marts` | 9 dimensões e 12 fatos | tabela | Esquema estrela para análise |
| Métricas | `marts` | 5 marts | tabela | DRE de aquisição e administrativa, funil e metas; fórmulas em [metrics.md](metrics.md) |
| Entradas de ML | `marts` | 3 tabelas | tabela | Variáveis do lead scoring, receita diária e carteira a faturar |
| Marts finais | `marts` | 3 marts | tabela | Previsão, alertas e leads por faixa, depois que os modelos gravam o schema `ml` |

## Fontes

| Schema | Sistema simulado | Tabelas |
|---|---|---|
| `raw_shop` | Plataforma do e-commerce | 7 |
| `raw_logistics` | Faturas da transportadora | 3 |
| `raw_crm` | CRM | 7 |
| `raw_billing` | Cobrança B2B | 4 |
| `raw_ads` | Plataformas de mídia e cadastro de campanhas | 8 |
| `raw_finance` | ERP financeiro | 3 |
| `raw_retail` | Sistema de estoque das lojas físicas (PDV) | 1 |
| `raw_web` | Google Analytics 4 do site (exportação diária) | 1 |
| `raw_fx` | Banco Central (dado real) | 1 |

O detalhe de cada coluna está em [data_contract.md](data_contract.md) e o que o staging corrige, em [cleaning_log.md](cleaning_log.md).

## Linhagem

De qual modelo de staging cada fato vem. As dimensões ficam de fora para os desenhos serem legíveis.

### E-commerce (B2C)

```mermaid
flowchart LR
    int_fx_rates --> int_orders_enriched
    int_orders_enriched --> fct_order_items
    int_orders_enriched --> fct_orders
    int_orders_enriched --> fct_payments
    int_orders_enriched --> fct_refunds
    stg_ads__campaigns --> int_orders_enriched
    stg_fx__ptax_daily --> int_fx_rates
    stg_logistics__freight_charges --> int_orders_enriched
    stg_shop__customers --> fct_order_items
    stg_shop__customers --> fct_orders
    stg_shop__customers --> fct_refunds
    stg_shop__order_items --> fct_order_items
    stg_shop__order_items --> int_orders_enriched
    stg_shop__orders --> int_orders_enriched
    stg_shop__payments --> fct_payments
    stg_shop__payments --> int_orders_enriched
    stg_shop__refunds --> fct_refunds
```

### Comercial (B2B)

```mermaid
flowchart LR
    int_contracts_monthly --> fct_contract_months
    int_deal_stage_periods --> fct_leads
    int_deals_contracts --> fct_contract_months
    int_deals_contracts --> fct_contracts
    int_deals_contracts --> int_contracts_monthly
    stg_billing__contract_items --> fct_contract_months
    stg_billing__contracts --> int_deals_contracts
    stg_billing__invoices --> int_contracts_monthly
    stg_crm__accounts --> int_deals_contracts
    stg_crm__activities --> fct_activities
    stg_crm__deal_stage_changes --> fct_deal_stage_changes
    stg_crm__deal_stage_changes --> int_deal_stage_periods
    stg_crm__deals --> fct_activities
    stg_crm__deals --> fct_deal_stage_changes
    stg_crm__deals --> fct_leads
    stg_crm__deals --> int_deal_stage_periods
    stg_crm__deals --> int_deals_contracts
    stg_crm__leads --> fct_activities
    stg_crm__leads --> fct_contracts
    stg_crm__leads --> fct_deal_stage_changes
    stg_crm__leads --> fct_leads
    stg_crm__leads --> int_deals_contracts
```

### Marketing e finanças

```mermaid
flowchart LR
    int_deals_contracts --> int_acquisition_costs
    int_fx_rates --> int_marketing_spend_unified
    int_marketing_spend_unified --> fct_marketing_spend
    int_marketing_spend_unified --> int_acquisition_costs
    int_orders_enriched --> int_acquisition_costs
    stg_ads__affiliate_commissions --> int_marketing_spend_unified
    stg_ads__campaigns --> int_marketing_spend_unified
    stg_ads__google_ads_daily --> int_marketing_spend_unified
    stg_ads__influencer_payments --> int_marketing_spend_unified
    stg_ads__linkedin_ads_daily --> int_marketing_spend_unified
    stg_ads__meta_ads_daily --> int_marketing_spend_unified
    stg_ads__tiktok_ads_daily --> int_marketing_spend_unified
    stg_ads__trade_show_costs --> int_marketing_spend_unified
    stg_crm__sales_targets --> fct_budget
    stg_finance__budget_monthly --> fct_budget
    stg_finance__payroll_monthly --> fct_payroll
    stg_finance__payroll_monthly --> int_acquisition_costs
    stg_fx__ptax_daily --> int_fx_rates
    stg_shop__customers --> int_acquisition_costs
```

A origem de `int_orders_enriched` e `int_deals_contracts` está nos desenhos acima.

### Marts de métricas

```mermaid
flowchart LR
    fct_leads --> mart_funnel_monthly
    fct_refunds --> mart_admin_monthly
    int_acquisition_costs --> mart_acquisition_monthly
    int_contract_costs --> mart_acquisition_monthly
    int_deals_contracts --> mart_acquisition_monthly
    int_marketing_spend_unified --> mart_admin_monthly
    int_order_costs --> mart_acquisition_monthly
    int_order_costs --> mart_admin_monthly
    int_orders_enriched --> mart_acquisition_monthly
    int_orders_enriched --> mart_admin_monthly
    mart_acquisition_monthly --> mart_admin_monthly
    mart_acquisition_monthly --> mart_kpi_targets
    mart_admin_monthly --> mart_kpi_targets
    stg_billing__b2b_products --> mart_admin_monthly
    stg_billing__contract_items --> mart_admin_monthly
    stg_billing__invoices --> mart_admin_monthly
    stg_crm__deals --> mart_seller_targets
    stg_crm__leads --> mart_seller_targets
    stg_crm__sales_targets --> mart_seller_targets
    stg_crm__users --> mart_seller_targets
    stg_finance__budget_monthly --> mart_kpi_targets
    stg_finance__payroll_monthly --> mart_admin_monthly
    stg_finance__product_costs --> mart_admin_monthly
    stg_logistics__freight_charges --> mart_admin_monthly
```

### Entradas de ML

Cada variável do lead scoring usa só o que se sabia no momento do MQL; um teste confere.

```mermaid
flowchart LR
    fct_refunds --> ml_b2c_daily
    int_deals_contracts --> ml_contract_portfolio
    int_orders_enriched --> ml_b2c_daily
    stg_billing__contract_items --> ml_contract_portfolio
    stg_crm__activities --> ml_lead_features
    stg_crm__deals --> ml_lead_features
    stg_crm__leads --> ml_lead_features
```

### Marts finais

Leem as saídas dos modelos (schema `ml`) e por isso são construídos depois deles. `make all` faz o caminho inteiro.

```mermaid
flowchart LR
    mart_acquisition_monthly --> mart_kpi_targets
    mart_admin_monthly --> mart_forecast
    mart_admin_monthly --> mart_kpi_targets
    ml_anomalies["ml.anomalies"] --> mart_daily_alerts
    ml_b2c_expected["ml.b2c_expected"] --> mart_daily_alerts
    ml_forecast_monthly["ml.forecast_monthly"] --> mart_forecast
    ml_forecast_monthly["ml.forecast_monthly"] --> mart_kpi_targets
    ml_lead_features --> mart_open_leads_score
    ml_lead_scores["ml.lead_scores"] --> mart_open_leads_score
```

## Modelo estrela

Cada fato guarda o que aconteceu; as dimensões dizem quem, onde, quando e por qual canal. As dimensões são compartilhadas, então canal ou data significam a mesma coisa em qualquer fato.

### E-commerce (B2C)

```mermaid
erDiagram
    dim_date ||--o{ fct_orders : "date_day"
    dim_channel ||--o{ fct_orders : "channel_key"
    dim_geography ||--o{ fct_orders : "geography_key"
    dim_customer ||--o{ fct_orders : "customer_key"
    dim_campaign ||--o{ fct_orders : "campaign_key"
    dim_date ||--o{ fct_order_items : "date_day"
    dim_channel ||--o{ fct_order_items : "channel_key"
    dim_geography ||--o{ fct_order_items : "geography_key"
    dim_customer ||--o{ fct_order_items : "customer_key"
    dim_campaign ||--o{ fct_order_items : "campaign_key"
    dim_product_b2c ||--o{ fct_order_items : "product_key"
    dim_date ||--o{ fct_payments : "date_day"
    dim_channel ||--o{ fct_payments : "channel_key"
    dim_customer ||--o{ fct_payments : "customer_key"
    dim_date ||--o{ fct_refunds : "date_day"
    dim_channel ||--o{ fct_refunds : "channel_key"
    dim_geography ||--o{ fct_refunds : "geography_key"
    dim_customer ||--o{ fct_refunds : "customer_key"
    dim_campaign ||--o{ fct_refunds : "campaign_key"
```

### Comercial (B2B)

```mermaid
erDiagram
    dim_date ||--o{ fct_leads : "date_day"
    dim_channel ||--o{ fct_leads : "channel_key"
    dim_geography ||--o{ fct_leads : "geography_key"
    dim_account ||--o{ fct_leads : "account_key"
    dim_seller ||--o{ fct_leads : "seller_key"
    dim_campaign ||--o{ fct_leads : "campaign_key"
    dim_date ||--o{ fct_deal_stage_changes : "date_day"
    dim_channel ||--o{ fct_deal_stage_changes : "channel_key"
    dim_account ||--o{ fct_deal_stage_changes : "account_key"
    dim_seller ||--o{ fct_deal_stage_changes : "seller_key"
    dim_date ||--o{ fct_activities : "date_day"
    dim_channel ||--o{ fct_activities : "channel_key"
    dim_account ||--o{ fct_activities : "account_key"
    dim_seller ||--o{ fct_activities : "seller_key"
    dim_date ||--o{ fct_contracts : "date_day"
    dim_channel ||--o{ fct_contracts : "channel_key"
    dim_geography ||--o{ fct_contracts : "geography_key"
    dim_account ||--o{ fct_contracts : "account_key"
    dim_seller ||--o{ fct_contracts : "seller_key"
    dim_campaign ||--o{ fct_contracts : "campaign_key"
    dim_date ||--o{ fct_contract_months : "date_day"
    dim_channel ||--o{ fct_contract_months : "channel_key"
    dim_geography ||--o{ fct_contract_months : "geography_key"
    dim_account ||--o{ fct_contract_months : "account_key"
    dim_product_b2b ||--o{ fct_contract_months : "product_key"
```

### Marketing e finanças

```mermaid
erDiagram
    dim_date ||--o{ fct_marketing_spend : "date_day"
    dim_channel ||--o{ fct_marketing_spend : "channel_key"
    dim_campaign ||--o{ fct_marketing_spend : "campaign_key"
    dim_date ||--o{ fct_payroll : "date_day"
    dim_date ||--o{ fct_budget : "date_day"
    dim_channel ||--o{ fct_budget : "channel_key"
    dim_seller ||--o{ fct_budget : "seller_key"
```

## Matriz de barramento

| Fato | Data | Canal | Geografia | Cliente B2C | Conta B2B | Produto B2C | Produto B2B | Vendedor | Campanha |
|---|---|---|---|---|---|---|---|---|---|
| `fct_orders` | ✓ | ✓ | ✓ | ✓ |  |  |  |  | ✓ |
| `fct_order_items` | ✓ | ✓ | ✓ | ✓ |  | ✓ |  |  | ✓ |
| `fct_payments` | ✓ | ✓ |  | ✓ |  |  |  |  |  |
| `fct_refunds` | ✓ | ✓ | ✓ | ✓ |  |  |  |  | ✓ |
| `fct_leads` | ✓ | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |
| `fct_deal_stage_changes` | ✓ | ✓ |  |  | ✓ |  |  | ✓ |  |
| `fct_activities` | ✓ | ✓ |  |  | ✓ |  |  | ✓ |  |
| `fct_contracts` | ✓ | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |
| `fct_contract_months` | ✓ | ✓ | ✓ |  | ✓ |  | ✓ |  |  |
| `fct_marketing_spend` | ✓ | ✓ |  |  |  |  |  |  | ✓ |
| `fct_payroll` | ✓ |  |  |  |  |  |  |  |  |
| `fct_budget` | ✓ | ✓ |  |  |  |  |  | ✓ |  |

## Fatos

| Fato | Uma linha por | Tipo | Conteúdo |
|---|---|---|---|
| `fct_orders` | pedido | transacional | Todos os status; receita líquida e total em BRL e custo do frete. |
| `fct_order_items` | item de pedido | transacional | Quantidade, preço e valor bruto em BRL por produto. |
| `fct_payments` | tentativa de pagamento | transacional | Método, parcelas, status e valor. |
| `fct_refunds` | estorno ou chargeback | transacional | Data do estorno, valor devolvido, receita líquida e frete cobrado revertidos. |
| `fct_leads` | lead | snapshot acumulado | Data de cada etapa do funil, do lead ao ganho ou perda, e valor do negócio. |
| `fct_deal_stage_changes` | mudança de etapa de um negócio | transacional | Etapa de origem e de destino. |
| `fct_activities` | atividade comercial | transacional | Tipo e resultado. |
| `fct_contracts` | contrato | transacional | Valor total, prazo, desconto e cancelamento, na data da assinatura. |
| `fct_contract_months` | item de contrato em um mês ativo | snapshot periódico | Valor faturado no mês. |
| `fct_marketing_spend` | campanha, dia e plataforma | transacional agregado | Investimento em BRL. |
| `fct_payroll` | área e mês | snapshot periódico | Pessoas, salários, comissões e encargos. |
| `fct_budget` | KPI, linha de negócio, canal, vendedor e mês | snapshot periódico | Meta do orçamento e do time comercial. |

## Dimensões

| Dimensão | Chave | O que é |
|---|---|---|
| `dim_date` | `date_day` | Um dia de 2023 a 2027, com mês, trimestre, fim de semana e data sazonal. |
| `dim_channel` | `channel_key` | Canal de venda ou de origem. Inclui pdv_fisico (venda no balcão de uma loja física, o pedido sem campanha paga), nao_informado e all (metas gerais). |
| `dim_geography` | `geography_key` | País e UF, com a região do Brasil. |
| `dim_campaign` | `campaign_key` | Campanha de mídia, com canal e linha de negócio. Inclui sem_campanha. |
| `dim_customer` | `customer_key` | Cliente do e-commerce (B2C). |
| `dim_account` | `account_key` | Conta lojista (B2B), identificada pelo CNPJ. Inclui sem_conta. |
| `dim_product_b2c` | `product_key` | Produto do catálogo do e-commerce, com preço de tabela e data de lançamento. |
| `dim_product_b2b` | `product_key` | Plano mensal vendido aos lojistas. |
| `dim_seller` | `seller_key` | Pessoa do time comercial (SDR, closer ou gerente). Inclui sem_vendedor. |

## Regras que valem em todo o modelo

- **Datas** no fuso America/Sao_Paulo. A chave de data é o próprio dia (`date_day`).
- **Chaves substitutas** nas demais dimensões. Quando o dado não existe, o fato aponta para um membro desconhecido (`sem_campanha`, `sem_conta`, `sem_vendedor`, `nao_informado`, `pdv_fisico`), nunca para nulo.
- **Câmbio:** vale a última PTAX publicada até o dia. Receita usa a taxa de compra; mídia, a de venda.
- **Receita líquida B2C** (`net_revenue_brl`): itens menos cupom e desconto de pagamento, sem frete.
- **Status do pedido:** `fct_orders` guarda todos. Receita vem de `paid` e `refunded`, menos `net_revenue_reversed_brl` de `fct_refunds`. Pedidos `canceled` não são receita.
- **Quando o estorno pesa:** na Aquisição (Receita Nova), ele abate a venda na data da compra (`order_date`); no Administrativo, entra no mês em que aconteceu (`date_day`).
- **Canal do pedido:** o canal da campanha do pedido; sem campanha, `pdv_fisico`.
- **Contratos B2B:** a venda conta na assinatura, pelo valor total; o faturamento mensal está em `fct_contract_months`, que só tem meses ativos. Contratos anteriores ao período não têm negócio no CRM.
- **Mídia:** comissão de afiliado entra só quando aprovada.

## Perguntas que o modelo responde

| Pergunta | Onde olhar |
|---|---|
| Quanto o e-commerce vendeu por dia, canal, UF ou produto? | `fct_orders`, `fct_order_items` |
| Quanto da venda voltou como estorno ou chargeback, e quando? | `fct_refunds` |
| Qual método de pagamento falha mais antes de aprovar? | `fct_payments` |
| Onde o funil B2B perde leads e quanto tempo cada etapa leva? | `fct_leads`, `int_deal_stage_periods` |
| Em que etapa cada negócio estava numa data passada? | `int_deal_stage_periods` |
| Que atividades antecedem um negócio ganho? | `fct_activities`, `fct_deal_stage_changes` |
| Quanto foi vendido em contratos e quanto é faturado por mês? | `fct_contracts`, `fct_contract_months` |
| Quanto custou cada canal e campanha? | `fct_marketing_spend` |
| Quanto custa o time, por área e mês? | `fct_payroll` |
| Quanto valor novo foi conquistado, e a que custo? | `mart_acquisition_monthly` |
| O negócio deu lucro no mês? | `mart_admin_monthly` |
| O realizado está acima ou abaixo da meta? | `mart_kpi_targets` |
| O time comercial bate a meta? | `mart_seller_targets` |
| O que se sabia de cada lead quando virou MQL? | `ml_lead_features` |
| Quanto da carteira B2B ainda falta faturar? | `ml_contract_portfolio` |
| Quanto a empresa deve faturar nos próximos meses? | `mart_forecast` |
| Em que dias o e-commerce saiu do esperado? | `mart_daily_alerts` |
| Quantos leads abertos há em cada faixa de score? | `mart_open_leads_score` |

## Regras da DRE

Em cascata: Receita, menos impostos (alíquota única de 34%), menos CMV e transporte (Lucro Bruto), menos marketing e time comercial (Margem de Contribuição), menos a folha das demais áreas (Lucro Operacional).

- **Aquisição** conta na data da venda ou da assinatura; o contrato B2B entra inteiro, receita e custos.
- **CMV** pelo custo do mês da venda. No contrato, o custo do mês da assinatura vale para todo o prazo.
- **Transporte do contrato:** estimado pelo frete médio por caixa já faturado na mesma UF, porque as entregas futuras ainda não aconteceram.
- **Pedido estornado:** a receita e o CMV saem (a mercadoria volta); o frete pago continua como custo.
- **Frete cobrado do cliente** não é receita: abate o custo de transporte. A linha de transporte da DRE é `shipping_net`; `shipping_cost` guarda o valor pago à transportadora.
- **ROI Mensal:** Lucro Operacional dividido por CMV, transporte, marketing e folha (sem impostos).
- **Status da meta:** verde a partir de 100%, amarelo de 90% a 100%, vermelho abaixo. No CAC, menor é melhor.

Um mês é recalculado à mão, a partir do staging, em `dbt/analyses/dre_check.sql` (`make dre-check`).

## Qualidade

- Cada fato tem teste de grão, e cada chave estrangeira, teste de relacionamento.
- Faixas e distribuições são testadas com `dbt_expectations`.
- Dois testes de reconciliação comparam os marts com o staging e com as fontes brutas.
- O GitHub Actions roda os testes a cada push, sem usar o banco nem a senha do Supabase.

## Como reproduzir

Com o `.env` preenchido (modelo em `.env.example`):

```
make setup      # ambiente Python
make generate   # gera os CSV em data/raw
make load       # carrega as fontes brutas no banco
make dbt-deps   # pacotes do dbt
make dbt-build  # seeds, modelos e testes
make dbt-docs   # catálogo e linhagem interativa em http://localhost:8080
```
