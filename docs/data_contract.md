# Contrato de dados das fontes brutas (subetapa 0.4)

<!-- Gerado por scripts/contract.py a partir de generator/contract.yaml. Não edite à mão: rode `make contract`. -->

O que cada sistema de origem entrega ao banco: tabelas, colunas, tipos, chaves, volume esperado e as sujeiras de cada coluna. O gerador (0.5 a 0.11) escreve exatamente isto, a carga (1.2) cria o DDL a partir daqui e as fontes do dbt (1.3) herdam as descrições.

> Projeto fictício. Os sistemas, as tabelas e os números descrevem uma Lattafa inventada e não representam a Lattafa Perfumes. O projeto não tem afiliação com a empresa.

**Regra de pronto:** toda coluna serve a uma métrica (**M**), a um cruzamento (**C**) ou a um teste (**T**).

## Convenções

- A camada `raw` não tem constraints: a chave de cada tabela é testada no staging, porque parte das sujeiras (duplicatas, por exemplo) precisa chegar ao banco.
- Cada sistema usa os próprios nomes de coluna, como na vida real (Meta `date_start`, Google `segments_date`, TikTok `stat_time_day`). O staging unifica.
- Datas e horas em `timestamptz`, exceto onde a sujeira exige texto. Valores em `numeric`, na moeda da própria linha, exceto onde a coluna diz a moeda.
- Moedas em ISO 4217 (`BRL`, `USD`, `EUR`). País em ISO 3166 alfa-2. UF com 2 letras depois da limpeza.
- Nenhum dado pessoal real e nenhum documento de pessoa física: clientes não têm CPF, telefone nem endereço completo. CNPJs são inventados, com dígitos verificadores válidos.
- **Uso:** M = alimenta uma métrica; C = chave entre tabelas ou entre fontes; T = sustenta um teste.
- **Sujeira:** número da tabela de sujeiras da 0.11 (lista no fim do documento).
- **Aponta para:** chave estrangeira dentro da mesma fonte ou entre fontes; vira teste `relationships` no dbt.

## Visão geral

| Schema | Sistema | Tabelas | Linhas estimadas |
|---|---|---|---|
| `raw_shop` | Plataforma do e-commerce | `customers`, `products`, `orders`, `order_items`, `payments`, `refunds`, `coupons` | ~544 mil |
| `raw_logistics` | Faturas da transportadora | `freight_charges`, `purchase_orders`, `inventory_counts` | ~136 mil |
| `raw_crm` | CRM | `users`, `leads`, `accounts`, `deals`, `deal_stage_changes`, `activities`, `sales_targets` | ~228 mil |
| `raw_billing` | Cobrança B2B | `b2b_products`, `contracts`, `contract_items`, `invoices` | ~18 mil |
| `raw_ads` | Plataformas de mídia e cadastro de campanhas | `campaigns`, `meta_ads_daily`, `google_ads_daily`, `tiktok_ads_daily`, `linkedin_ads_daily`, `influencer_payments`, `affiliate_commissions`, `trade_show_costs` | ~31 mil |
| `raw_finance` | ERP financeiro | `payroll_monthly`, `budget_monthly`, `product_costs` | ~2,8 mil |
| `raw_retail` | Sistema de estoque das lojas físicas (PDV) | `stock_moves` | ~17 mil |
| `raw_web` | Google Analytics 4 do site (exportação diária) | `ga4_daily` | ~14 mil |
| `raw_fx` | Banco Central (dado real) | `ptax_daily` | ~500 |
| **Total** | | **35 tabelas** | **~992 mil** |

Os volumes são a ordem de grandeza na escala 1.0. O modo amostra do CI (`--scale 0.05`) gera ~5% das linhas transacionais.

## Diagrama das fontes e das chaves de cruzamento

Cada caixa é um sistema de origem; cada linha é uma chave entre fontes (K1 a K11). As chaves dentro de uma mesma fonte estão nas tabelas de colunas, em "Aponta para".

```mermaid
flowchart LR
  subgraph raw_shop["raw_shop · Plataforma do e-commerce"]
    raw_shop__customers["customers"]
    raw_shop__products["products"]
    raw_shop__orders["orders"]
    raw_shop__order_items["order_items"]
    raw_shop__payments["payments"]
    raw_shop__refunds["refunds"]
    raw_shop__coupons["coupons"]
  end
  subgraph raw_logistics["raw_logistics · Faturas da transportadora"]
    raw_logistics__freight_charges["freight_charges"]
    raw_logistics__purchase_orders["purchase_orders"]
    raw_logistics__inventory_counts["inventory_counts"]
  end
  subgraph raw_crm["raw_crm · CRM"]
    raw_crm__users["users"]
    raw_crm__leads["leads"]
    raw_crm__accounts["accounts"]
    raw_crm__deals["deals"]
    raw_crm__deal_stage_changes["deal_stage_changes"]
    raw_crm__activities["activities"]
    raw_crm__sales_targets["sales_targets"]
  end
  subgraph raw_billing["raw_billing · Cobrança B2B"]
    raw_billing__b2b_products["b2b_products"]
    raw_billing__contracts["contracts"]
    raw_billing__contract_items["contract_items"]
    raw_billing__invoices["invoices"]
  end
  subgraph raw_ads["raw_ads · Plataformas de mídia e cadastro de campanhas"]
    raw_ads__campaigns["campaigns"]
    raw_ads__meta_ads_daily["meta_ads_daily"]
    raw_ads__google_ads_daily["google_ads_daily"]
    raw_ads__tiktok_ads_daily["tiktok_ads_daily"]
    raw_ads__linkedin_ads_daily["linkedin_ads_daily"]
    raw_ads__influencer_payments["influencer_payments"]
    raw_ads__affiliate_commissions["affiliate_commissions"]
    raw_ads__trade_show_costs["trade_show_costs"]
  end
  subgraph raw_finance["raw_finance · ERP financeiro"]
    raw_finance__payroll_monthly["payroll_monthly"]
    raw_finance__budget_monthly["budget_monthly"]
    raw_finance__product_costs["product_costs"]
  end
  subgraph raw_retail["raw_retail · Sistema de estoque das lojas físicas (PDV)"]
    raw_retail__stock_moves["stock_moves"]
  end
  subgraph raw_web["raw_web · Google Analytics 4 do site (exportação diária)"]
    raw_web__ga4_daily["ga4_daily"]
  end
  subgraph raw_fx["raw_fx · Banco Central (dado real)"]
    raw_fx__ptax_daily["ptax_daily"]
  end
  raw_shop__orders -- "K1 · pedido ↔ frete" --- raw_logistics__freight_charges
  raw_billing__invoices -- "K2 · fatura B2B ↔ frete" --- raw_logistics__freight_charges
  raw_crm__deals -- "K3 · negócio ↔ contrato" --- raw_billing__contracts
  raw_crm__accounts -- "K4 · conta ↔ contrato" --- raw_billing__contracts
  raw_shop__orders -- "K5 · campanha ↔ pedido" --- raw_ads__campaigns
  raw_crm__leads -- "K6 · campanha ↔ lead" --- raw_ads__campaigns
  raw_shop__orders -- "K7 · moeda estrangeira ↔ PTAX" --- raw_fx__ptax_daily
  raw_ads__meta_ads_daily -- "K7 · moeda estrangeira ↔ PTAX" --- raw_fx__ptax_daily
  raw_ads__google_ads_daily -- "K7 · moeda estrangeira ↔ PTAX" --- raw_fx__ptax_daily
  raw_ads__linkedin_ads_daily -- "K7 · moeda estrangeira ↔ PTAX" --- raw_fx__ptax_daily
  raw_finance__payroll_monthly -- "K8 · folha comercial ↔ contratos" --- raw_crm__users
  raw_finance__product_costs -- "K9 · custo ↔ produto" --- raw_shop__products
  raw_finance__product_costs -- "K9 · custo ↔ produto" --- raw_billing__b2b_products
  raw_finance__budget_monthly -- "K10 · metas ↔ realizado" --- raw_ads__campaigns
  raw_ads__affiliate_commissions -- "K11 · afiliado ↔ pedido" --- raw_shop__orders
```

## Chaves entre fontes

| # | Cruzamento | De | Para | Regra | Teste |
|---|---|---|---|---|---|
| K1 | pedido ↔ frete | `raw_shop.orders.order_id` | `raw_logistics.freight_charges.reference` | reference = 'PED-' + order_id com 6 dígitos (sujeira 7). | relationships frete → pedido, sem órfãos. |
| K2 | fatura B2B ↔ frete | `raw_billing.invoices.invoice_id` | `raw_logistics.freight_charges.reference` | reference = 'NF-' + invoice_id com 6 dígitos. | relationships frete → fatura; uma caixa por fatura. |
| K3 | negócio ↔ contrato | `raw_crm.deals.deal_id` | `raw_billing.contracts.deal_id` | Igualdade direta. Vazio nos contratos legados. | relationships; todo negócio won tem um contrato e todo contrato com deal_id vem de um won. |
| K4 | conta ↔ contrato | `raw_crm.accounts.cnpj` | `raw_billing.contracts.cnpj` | Só os dígitos dos dois lados (sujeira 6). | relationships contrato → conta; nos contratos com deal_id, a conta do CNPJ é a conta do negócio. |
| K5 | campanha ↔ pedido | `raw_shop.orders.utm_campaign` | `raw_ads.campaigns.campaign_name` | Igualdade direta. | relationships; campanha do pedido é b2c. |
| K6 | campanha ↔ lead | `raw_crm.leads.utm_campaign` | `raw_ads.campaigns.campaign_name` | Igualdade direta. | relationships; campanha do lead é b2b. |
| K7 | moeda estrangeira ↔ PTAX | `raw_shop.orders.currency`<br>`raw_ads.meta_ads_daily.account_currency`<br>`raw_ads.google_ads_daily.customer_currency_code`<br>`raw_ads.linkedin_ads_daily.cost_in_usd` | `raw_fx.ptax_daily.currency` | (data, moeda) → última PTAX publicada até a data. Receita pela taxa de compra; mídia pela taxa de venda. | toda linha fora de BRL encontra cotação. |
| K8 | folha comercial ↔ contratos | `raw_finance.payroll_monthly.employee_id` | `raw_crm.users.employee_id` | Matrícula. Comissão do closer = 4% do valor total dos contratos assinados no mês; do SDR = R$ 150 por contrato ganho de leads dele. | relationships; comissão da folha reconcilia com os contratos, centavo a centavo. |
| K9 | custo ↔ produto | `raw_finance.product_costs.product_code` | `raw_shop.products.sku`<br>`raw_billing.b2b_products.product_code` | Código do produto + mês da venda. | todo item vendido e todo item de contrato encontra custo no mês. |
| K10 | metas ↔ realizado | `raw_finance.budget_monthly.channel` | `raw_ads.campaigns.channel` | O orçamento usa o código limpo de canal; campanhas e origens chegam a ele pela seed de-para. | accepted_values: todo canal do orçamento existe no dim_channel. |
| K11 | afiliado ↔ pedido | `raw_ads.affiliate_commissions.order_id` | `raw_shop.orders.order_id` | Igualdade direta. | relationships; comissão reversed só em pedido estornado. |

## `raw_shop` · Plataforma do e-commerce

### `customers`

Clientes cadastrados na loja, no Brasil e no exterior.

- **Grão:** um cliente
- **Chave:** `customer_id`
- **Volume:** ~85 mil (≈65 mil novos no período, mais clientes anteriores que voltam a comprar)
- **Sujeira na tabela inteira:** 5. Pedidos de teste (e-mail @teste, valor 0,01)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `customer_id` | integer | não | C, T |  |  | Chave. Pedidos apontam para ela. |
| `email` | text | não | T | 9 |  | Único depois de lower e trim. O domínio @teste marca os clientes de teste (sujeira 5). |
| `full_name` | text | não | T | 9 |  | Entra só no gabarito da limpeza: nome padronizado bate com a contagem do gerador. |
| `created_at` | timestamptz | não | T |  |  | Cadastro antes ou no dia do primeiro pedido. |
| `country_code` | char(2) | não | M |  |  | dim_geography e participação do exterior (~10% dos pedidos). |
| `state` | text | sim | M, T | 1 |  | UF no Brasil, vazia no exterior. Mapa por UF; via seed UF → região, explica o custo de frete e bate com o destino do frete. |

### `products`

Catálogo B2C de 40 SKUs, com nomes e preços de referência públicos (docs/catalog_audit.md).

- **Grão:** um SKU
- **Chave:** `product_id`
- **Volume:** 40

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `product_id` | integer | não | C, T |  |  | Chave. Itens de pedido apontam para ela. |
| `sku` | text | não | C, T |  |  | Código comum com o ERP (K9). Único. |
| `product_name` | text | não | M |  |  | Rótulo do produto nas métricas por SKU. |
| `category` | text | não | M, T |  |  | edp, premium, body, kit ou decant. Mix por categoria; accepted_values. |
| `list_price_brl` | numeric(10,2) | não | T |  |  | Preço cheio no cartão. Nos pedidos em BRL, o preço do item nunca passa dele. |
| `launched_on` | date | não | M, T |  |  | Curva de lançamento (Yara Elixir, Asad Elixir). Nenhuma venda antes dessa data. |

### `orders`

Pedidos feitos no site, pagos ou não. Pedido sem pagamento aprovado termina cancelado.

- **Grão:** um pedido
- **Chave:** `order_id`
- **Volume:** ~125 mil (config volumes.b2c_orders, mais ~0,1% de pedidos de teste)
- **Sujeira na tabela inteira:** 5. Pedidos de teste (e-mail @teste, valor 0,01)
- Total = itens − desconto do cupom − desconto do Pix + frete cobrado. Os descontos ficam no pedido; o rateio por item é feito no dbt, com teste de soma.
- Fuso (sujeira 3): parte das linhas chega em ISO 8601 com `Z` (UTC) e parte sem fuso (hora de Brasília). O staging converte tudo para America/Sao_Paulo.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `order_id` | integer | não | C, T |  |  | Chave. Vira PED-000123 no frete (K1) e aparece nas comissões de afiliados (K11). |
| `customer_id` | integer | não | C |  | `raw_shop.customers.customer_id` | Cliente do pedido: primeira compra, recompra, coortes e LTV. |
| `created_at` | text | não | M, T | 3 |  | Data da venda: Receita Nova B2C, série diária do forecast e dos alertas. |
| `status` | text | não | M, T |  |  | paid, canceled ou refunded. Bate com os pagamentos aprovados e os estornos. |
| `currency` | char(3) | não | M, C |  |  | BRL, USD ou EUR. Pedido do exterior converte pela PTAX de compra do dia (K7). |
| `items_amount` | numeric(12,2) | não | M, T |  |  | Soma dos itens. Bate com order_items. |
| `coupon_discount` | numeric(12,2) | não | M, T |  |  | Desconto do cupom. Bate com a regra do cupom. |
| `payment_discount` | numeric(12,2) | não | M, T |  |  | Desconto do Pix (5% a 15%). Zero em cartão e boleto. |
| `shipping_fee` | numeric(12,2) | não | M, T |  |  | Frete cobrado do cliente, linha separada da receita. Zero acima de R$ 200. |
| `total_amount` | numeric(12,2) | não | T | 5 |  | Fecha a conta do pedido e bate com o pagamento aprovado. Vale 0,01 nos pedidos de teste. |
| `coupon_code` | text | sim | C |  | `raw_shop.coupons.coupon_code` | Cupom usado no pedido. |
| `utm_source` | text | sim | M, C | 10 |  | Com utm_medium, define o canal de origem pela seed de-para. Vazia no tráfego direto. |
| `utm_medium` | text | sim | M, C |  |  | Separa pago, orgânico, e-mail, WhatsApp e indicação na seed de-para. |
| `utm_campaign` | text | sim | C |  | `raw_ads.campaigns.campaign_name` | Campanha do pedido (K5): ROAS e CAC por campanha. |

### `order_items`

Itens de cada pedido, com o preço praticado na moeda do pedido.

- **Grão:** item de pedido
- **Chave:** `order_id`, `line_number`
- **Volume:** ~200 mil (config volumes.b2c_order_items (~1,6 item por pedido))

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `order_id` | integer | não | C |  | `raw_shop.orders.order_id` | Pedido do item. |
| `line_number` | smallint | não | T |  |  | Fecha o grão: unique_combination_of_columns com order_id. |
| `product_id` | integer | não | C |  | `raw_shop.products.product_id` | Produto vendido: mix, CMV por SKU (via sku, K9) e lançamentos. |
| `quantity` | smallint | não | M |  |  | Unidades vendidas. |
| `unit_price` | numeric(12,2) | não | M |  |  | Preço unitário antes dos descontos do pedido. Receita bruta do item. |

### `payments`

Tentativas de pagamento. Cartão recusado pode ganhar nova tentativa; Pix e boleto não pagos expiram.

- **Grão:** tentativa de pagamento
- **Chave:** `payment_id`
- **Volume:** ~130 mil (um pouco mais que os pedidos, por causa das novas tentativas e das duplicatas)
- **Sujeira na tabela inteira:** 4. Linha duplicada por reenvio de exportação
- Duplicata (sujeira 4): a exportação reenviada repete a linha inteira com `exported_at` maior. O dedupe fica com a última.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `payment_id` | integer | não | T |  |  | Chave. Única depois do dedupe. |
| `order_id` | integer | não | C |  | `raw_shop.orders.order_id` | Pedido pago. |
| `attempt_number` | smallint | não | M, T |  |  | Novas tentativas depois da recusa. (order_id, attempt_number) é único. |
| `method` | text | não | M, T |  |  | pix, credit_card ou boleto. Mix de pagamento (B4). |
| `installments` | smallint | não | M, T |  |  | 1 a 10 no cartão, 1 em Pix e boleto. Parcela mínima de R$ 70. |
| `amount` | numeric(12,2) | não | T |  |  | Bate com o total do pedido na tentativa aprovada. |
| `status` | text | não | M, T |  |  | approved, declined ou expired. Taxas de aprovação (B5, B6). |
| `created_at` | timestamptz | não | M |  |  | Dia da tentativa. A série de aprovação mostra o choque de instabilidade no pagamento. |
| `exported_at` | timestamptz | não | T |  |  | Ordena as duplicatas: fica a exportação mais recente. |

### `refunds`

Estornos e chargebacks de pedidos pagos.

- **Grão:** um estorno
- **Chave:** `refund_id`
- **Volume:** ~4,3 mil (~3% de reembolsos e ~0,4% de chargebacks (B7))

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `refund_id` | integer | não | T |  |  | Chave. |
| `order_id` | integer | não | C |  | `raw_shop.orders.order_id` | Pedido estornado. Pedido com estorno total fica refunded. |
| `refund_type` | text | não | M, T |  |  | refund ou chargeback. |
| `amount` | numeric(12,2) | não | M, T |  |  | Valor na moeda do pedido; nunca passa do total. Entra como estorno na Receita Nova B2C. |
| `refunded_at` | timestamptz | não | M |  |  | Mês do estorno na visão mensal (Administrativo). |

### `coupons`

Cupons de desconto da loja.

- **Grão:** um cupom
- **Chave:** `coupon_code`
- **Volume:** 30

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `coupon_code` | text | não | C, T |  |  | Chave. Pedidos apontam para ela. |
| `discount_type` | text | não | T |  |  | fixed ou percent. |
| `discount_value` | numeric(6,2) | não | T |  |  | R$ 10 ou 5% a 10%. Recalcula o desconto de cada pedido. |
| `valid_from` | date | não | T |  |  | Nenhum pedido usa o cupom antes da vigência. |
| `valid_to` | date | não | T |  |  | Nenhum pedido usa o cupom depois da vigência. |

## `raw_logistics` · Faturas da transportadora

### `freight_charges`

Linhas das faturas da transportadora, uma por envio. O envio B2C cita o pedido; a entrega mensal B2B cita a nota fiscal.

- **Grão:** um envio
- **Chave:** `shipment_id`
- **Volume:** ~134 mil (≈120 mil pedidos B2C enviados + ≈14 mil caixas mensais B2B)
- A transportadora fatura sempre em BRL, inclusive os envios ao exterior.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `shipment_id` | text | não | T |  |  | Código de rastreio. Único. |
| `reference` | text | não | C | 7 |  | PED-000123 no B2C (K1) ou NF-000456 no B2B (K2). O staging separa o tipo e extrai o número. |
| `shipped_on` | date | não | M |  |  | Mês do custo de transporte. |
| `destination_country` | char(2) | não | T |  |  | Bate com o país do cliente. |
| `destination_state` | char(2) | sim | M, T |  |  | UF limpa. Custo por região; bate com a UF do cliente ou da conta. |
| `freight_cost_brl` | numeric(10,2) | não | M |  |  | Transporte no Lucro Bruto (B12). |

### `purchase_orders`

Pedidos de compra do centro de distribuição (CD) do e-commerce à marca: importação marítima semanal e pedidos de emergência por avião.

- **Grão:** um pedido de compra de um SKU
- **Chave:** `po_id`
- **Volume:** ~1,5 mil (≈40 SKUs × ~30 pedidos no ano, mais as emergências)
- Pedido ainda a caminho no fim do período: received_on vazio e expected_on depois do fim. É o que alimenta o tempo até a próxima chegada.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `po_id` | text | não | T |  |  | Chave (PC-00001). |
| `sku` | text | não | C |  | `raw_shop.products.sku` | Produto pedido. |
| `po_type` | text | não | M, T |  |  | importacao ou emergencia. accepted_values. |
| `ordered_on` | date | não | M, T |  |  | Dia do pedido. Nunca depois da chegada. |
| `expected_on` | date | não | M |  |  | Chegada prevista: o timer de reposição. |
| `received_on` | date | sim | M, T |  |  | Chegada ao CD. Vazio se ainda a caminho. Entrada do estoque. |
| `quantity` | integer | não | M, T |  |  | Unidades pedidas. Sempre maior que zero. |

### `inventory_counts`

Contagem de inventário do CD no primeiro dia do período: o estoque de partida de cada SKU já lançado.

- **Grão:** um SKU contado
- **Chave:** `count_id`
- **Volume:** 40

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `count_id` | integer | não | T |  |  | Chave. |
| `sku` | text | não | C |  | `raw_shop.products.sku` | Produto contado. |
| `counted_on` | date | não | M |  |  | Dia da contagem. |
| `quantity` | integer | não | M, T |  |  | Unidades na prateleira. Estoque de abertura. |

## `raw_crm` · CRM

### `users`

Usuários do CRM: SDRs, closers e o gerente comercial.

- **Grão:** um usuário
- **Chave:** `user_id`
- **Volume:** 21 (19 vagas, mais substituições de quem saiu)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `user_id` | integer | não | C, T |  |  | Chave. Leads, negócios, atividades e metas apontam para ela. |
| `employee_id` | text | não | C |  |  | Matrícula no ERP: liga o vendedor à folha (K8). |
| `full_name` | text | não | M |  |  | Rótulo do vendedor nas metas e no ranking comercial. |
| `role` | text | não | M, T |  |  | sdr, closer ou sales_manager. Bate com o cargo na folha. |
| `hired_on` | date | não | T |  |  | Nenhuma atividade ou meta antes da contratação. |
| `terminated_on` | date | sim | T |  |  | Nenhuma atividade ou meta depois do desligamento. |

### `leads`

Leads B2B: uma pessoa numa loja. O CRM carimba a data em que o lead vira MQL e SQL; na reunião realizada, o lead vira conta e negócio.

- **Grão:** um lead
- **Chave:** `lead_id`
- **Volume:** ~45 mil (config volumes.leads)
- Etapas: Lead → MQL → SQL (reunião marcada) → Oportunidade (reunião realizada, nasce o negócio). As datas ficam aqui; o que vem depois fica no negócio.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `lead_id` | integer | não | C, T |  |  | Chave. Negócios e atividades apontam para ela. |
| `created_at` | timestamptz | não | M |  |  | Entrada no funil: leads por dia, canal e campanha. |
| `contact_name` | text | não | T | 9 |  | Entra só no gabarito da limpeza. |
| `email` | text | não | T | 9 |  | Único depois de lower e trim: o mesmo contato não entra duas vezes. |
| `company_type` | text | não | M, T |  |  | revenda, perfumaria ou concept_store. Variável do lead scoring. |
| `store_count` | smallint | não | M |  |  | Número de lojas. Variável do lead scoring; redes viram contratos com mais de uma caixa. |
| `state` | text | não | M | 1 |  | UF da loja. Variável do lead scoring e mapa B2B. |
| `lead_source` | text | não | M, C | 10 |  | Origem do lead, digitada de vários jeitos. Vira canal pela seed de-para. |
| `utm_campaign` | text | sim | C |  | `raw_ads.campaigns.campaign_name` | Campanha do lead (K6). Vazia em outbound, indicação e orgânico. |
| `owner_user_id` | integer | não | C |  | `raw_crm.users.user_id` | SDR dono do lead: metas e comissão do SDR (K8). |
| `status` | text | não | M, T |  |  | new, mql, sql, converted ou disqualified. Bate com as datas preenchidas. |
| `mql_at` | timestamptz | sim | M, T |  |  | Data de MQL no fct_leads. As datas seguem a ordem das etapas. |
| `sql_at` | timestamptz | sim | M, T |  |  | Reunião marcada. Início do ciclo de vendas (B17). |
| `converted_at` | timestamptz | sim | M, T |  |  | Reunião realizada: nasce o negócio no mesmo instante. |
| `disqualified_at` | timestamptz | sim | M, T |  |  | Fim do lead sem negócio. Define quem estava aberto na data do score. |

### `accounts`

Contas B2B: lojas que chegaram à oportunidade, mais as ~800 contas da carteira anterior ao período.

- **Grão:** uma conta
- **Chave:** `account_id`
- **Volume:** ~6,5 mil (≈5,7 mil oportunidades do período + ≈800 contas da carteira)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `account_id` | integer | não | C, T |  |  | Chave. Negócios apontam para ela. |
| `cnpj` | text | não | C, T | 6 |  | Liga a conta ao contrato (K4). Só dígitos depois da limpeza; único e com dígitos verificadores válidos. |
| `account_type` | text | não | M, T |  |  | revenda, perfumaria ou concept_store. Receita e contratos por tipo de conta. |
| `state` | text | não | M, T | 1 |  | UF da conta. Mapa B2B; bate com o destino do frete B2B. |
| `created_at` | timestamptz | não | T |  |  | Igual à conversão do lead, ou anterior ao período nas contas da carteira. |

### `deals`

Negócios (oportunidades): nascem na reunião realizada e terminam ganhos ou perdidos.

- **Grão:** um negócio
- **Chave:** `deal_id`
- **Volume:** ~6,0 mil (config volumes.deals)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `deal_id` | integer | não | C, T |  |  | Chave. O contrato aponta para ela (K3). |
| `lead_id` | integer | não | C |  | `raw_crm.leads.lead_id` | Lead de origem: liga o funil inteiro, do lead ao contrato. |
| `account_id` | integer | não | C |  | `raw_crm.accounts.account_id` | Conta do negócio. |
| `owner_user_id` | integer | não | C |  | `raw_crm.users.user_id` | Closer dono do negócio: metas e comissão do closer (K8). |
| `created_at` | timestamptz | não | M |  |  | Data da oportunidade no funil. |
| `stage` | text | não | M, T |  |  | opportunity, proposal, negotiation, won ou lost. Bate com a última mudança do log. |
| `monthly_amount` | numeric(12,2) | não | M |  |  | Mensalidade proposta, já com desconto. Valor do pipeline na previsão. |
| `term_months` | smallint | não | M, T |  |  | Prazo proposto, de 6 a 12 meses. Valor total do pipeline. |
| `discount_pct` | numeric(4,3) | não | M, T |  |  | Desconto negociado, de 0 a 0,15. Bate com o contrato. Fica fora do lead scoring: só existe depois do momento do score. |
| `closed_at` | timestamptz | sim | M, T |  |  | Ganho ou perda. Ciclo de vendas; vazio só nos negócios abertos. |
| `lost_reason` | text | sim | M, T |  |  | Motivo de perda. Preenchido só em lost. |

### `deal_stage_changes`

Log de mudanças de etapa dos negócios. É a base do SCD2 (int_deal_stage_periods).

- **Grão:** uma mudança de etapa
- **Chave:** `change_id`
- **Volume:** ~20 mil (~3,5 mudanças por negócio)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `change_id` | integer | não | T |  |  | Chave. |
| `deal_id` | integer | não | C |  | `raw_crm.deals.deal_id` | Negócio que mudou. |
| `from_stage` | text | sim | T |  |  | Vazia na criação. Encadeia com o to_stage anterior. |
| `to_stage` | text | não | M, T |  |  | Etapa nova: um período do SCD2. |
| `changed_at` | timestamptz | não | M, T |  |  | Início do período. Os períodos não se sobrepõem nem deixam buracos. |

### `activities`

Atividades comerciais: ligações, e-mails, WhatsApp e reuniões.

- **Grão:** uma atividade
- **Chave:** `activity_id`
- **Volume:** ~150 mil (~3 toques por lead e ~5 por negócio)
- Fuso (sujeira 3): mesma regra de orders.created_at.
- As variáveis do lead scoring só usam atividades anteriores ao momento do score.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `activity_id` | integer | não | T |  |  | Chave. |
| `lead_id` | integer | não | C |  | `raw_crm.leads.lead_id` | Toda atividade tem lead, inclusive as do negócio. |
| `deal_id` | integer | sim | C |  | `raw_crm.deals.deal_id` | Preenchida nas atividades depois da conversão. |
| `user_id` | integer | não | C |  | `raw_crm.users.user_id` | SDR ou closer que fez a atividade. |
| `activity_type` | text | não | M, T |  |  | call, email, whatsapp ou meeting. Contagens por tipo no scoring. |
| `outcome` | text | não | M, T |  |  | connected ou no_answer, sent ou replied, held ou no_show, conforme o tipo. |
| `occurred_at` | text | não | M, T | 3 |  | Tempo de primeira resposta e contagem até a data do score. |

### `sales_targets`

Metas mensais de cada vendedor.

- **Grão:** vendedor × mês × KPI
- **Chave:** `user_id`, `target_month`, `kpi`
- **Volume:** ~460

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `user_id` | integer | não | C |  | `raw_crm.users.user_id` | Vendedor da meta. |
| `target_month` | date | não | M |  |  | Primeiro dia do mês da meta. |
| `kpi` | text | não | M, T |  |  | sqls para SDR; contracts_won (fechamentos) e new_revenue (valor total dos contratos ganhos) para closer. |
| `target_value` | numeric(12,2) | não | M |  |  | Meta. Status verde, amarelo ou vermelho contra o realizado. |

## `raw_billing` · Cobrança B2B

- O sistema de cobrança exporta todo valor como texto (sujeira 2): parte das linhas no formato brasileiro, R$ 1.234,56, e parte como 1234.56.

### `b2b_products`

Os três planos mensais B2B. Cada plano é uma caixa fixa.

- **Grão:** um plano
- **Chave:** `product_id`
- **Volume:** 3

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `product_id` | integer | não | C, T |  |  | Chave. Itens de contrato apontam para ela. |
| `product_code` | text | não | C, T |  |  | B2B-ESS, B2B-VIT ou B2B-PRE. Código comum com o ERP (K9). |
| `product_name` | text | não | M |  |  | Essencial, Vitrine ou Premium: rótulo do plano. |
| `list_monthly_price` | text | não | T | 2 |  | R$ 1.500, R$ 2.500 ou R$ 4.000. A mensalidade do item nunca passa dela. |

### `contracts`

Contratos B2B. Os legados, migrados antes do CRM, não têm deal_id.

- **Grão:** um contrato
- **Chave:** `contract_id`
- **Volume:** ~2,0 mil (≈1.250 novos (config volumes.b2b_new_contracts) + ≈800 da carteira)
- Cancelamento antecipado encerra o faturamento no fim do mês. Não altera a Receita Nova, que conta o contrato inteiro na data de fechamento.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `contract_id` | integer | não | C, T |  |  | Chave. Itens e faturas apontam para ela. |
| `deal_id` | integer | sim | C |  | `raw_crm.deals.deal_id` | Negócio que gerou o contrato (K3). Vazio nos legados. |
| `cnpj` | text | não | C | 6 |  | Liga o contrato à conta (K4). É o único caminho dos legados até o CRM. |
| `signed_on` | date | não | M, T |  |  | Data de fechamento: Receita Nova B2B, CAC e comissão. Igual ao dia do ganho do negócio. |
| `start_month` | date | não | M, T |  |  | Primeiro mês de competência. |
| `term_months` | smallint | não | M, T |  |  | Prazo de 6 a 12 meses. Define os meses do fct_contract_months. |
| `discount_pct` | numeric(4,3) | não | M, T |  |  | Desconto do contrato. Bate com o negócio. |
| `total_value` | text | não | M, T | 2 |  | Valor total do contrato = Receita Nova B2B. Igual à soma das mensalidades × prazo. |
| `canceled_on` | date | sim | M, T |  |  | Cancelamento antecipado (B18). Nenhuma fatura depois do mês do cancelamento. |

### `contract_items`

Planos de cada contrato. Redes com mais de uma loja recebem mais de uma caixa por mês.

- **Grão:** item de contrato
- **Chave:** `contract_id`, `line_number`
- **Volume:** ~2,3 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `contract_id` | integer | não | C |  | `raw_billing.contracts.contract_id` | Contrato do item. |
| `line_number` | smallint | não | T |  |  | Fecha o grão com contract_id. |
| `product_id` | integer | não | C |  | `raw_billing.b2b_products.product_id` | Plano do item: receita e CMV por plano. |
| `quantity` | smallint | não | M |  |  | Caixas por mês. |
| `monthly_amount` | text | não | M, T | 2 |  | Mensalidade do item, já com desconto. Base do fct_contract_months. |

### `invoices`

Faturas mensais dos contratos ativos. Não há inadimplência: toda fatura é paga.

- **Grão:** contrato × mês de competência
- **Chave:** `invoice_id`
- **Volume:** ~14 mil (~1.200 contratos ativos por mês × 12)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `invoice_id` | integer | não | C, T |  |  | Chave. Vira NF-000456 no frete da caixa (K2). |
| `contract_id` | integer | não | C |  | `raw_billing.contracts.contract_id` | Contrato faturado. (contract_id, competence_month) é único. |
| `competence_month` | date | não | M, T |  |  | Mensalidade do mês na Receita Mensal. |
| `amount` | text | não | M, T | 2 |  | Bate com a soma das mensalidades dos itens no mês. |

## `raw_ads` · Plataformas de mídia e cadastro de campanhas

- Cada plataforma entrega no próprio formato e com os próprios nomes de coluna. Impressões e cliques entraram na etapa 3.4, para o funil do e-commerce.

### `campaigns`

Cadastro de campanhas do marketing, mantido numa planilha. O nome da campanha é o valor da UTM e o nome nas plataformas.

- **Grão:** uma campanha
- **Chave:** `campaign_name`
- **Volume:** ~150

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `campaign_name` | text | não | C, T |  |  | Chave. Pedidos e leads (K5, K6) e as plataformas apontam para ela. |
| `channel` | text | não | M, C | 10 |  | Canal digitado à mão. Vira o canal do dim_channel pela seed de-para. |
| `business_line` | text | não | M, T |  |  | b2c ou b2b: separa CAC e ROAS por negócio. |
| `start_date` | date | não | T |  |  | Nenhum gasto antes do início. |
| `end_date` | date | sim | T |  |  | Nenhum gasto depois do fim. Vazia nas campanhas sempre ativas. |

### `meta_ads_daily`

Relatório diário do Meta Ads, por campanha. Duas contas: Brasil em BRL e internacional em USD.

- **Grão:** campanha × dia
- **Chave:** `date_start`, `campaign_name`
- **Volume:** ~9,0 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `date_start` | date | não | M |  |  | Dia do gasto. |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha do gasto. |
| `account_currency` | char(3) | não | M, C |  |  | BRL ou USD. Gasto em USD converte pela PTAX de venda (K7). |
| `spend` | numeric(12,2) | não | M |  |  | Investimento na moeda da conta. |
| `impressions` | bigint | não | M |  |  | Impressões do dia. Topo do funil da mídia paga (3.4). |
| `clicks` | bigint | não | M |  |  | Cliques do dia: CTR e custo por clique; segundo passo do funil (3.4). |

### `google_ads_daily`

Relatório diário do Google Ads (Search, Shopping e Search B2B), por campanha.

- **Grão:** campanha × dia
- **Chave:** `segments_date`, `campaign_name`
- **Volume:** ~8,0 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `segments_date` | date | não | M |  |  | Dia do gasto. |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha do gasto. |
| `customer_currency_code` | char(3) | não | M, C |  |  | BRL ou USD (K7). |
| `metrics_cost_micros` | bigint | não | M | 8 |  | Custo em micros da moeda: dividir por 1.000.000. |
| `metrics_impressions` | bigint | não | M |  |  | Impressões do dia. Topo do funil da mídia paga (3.4). |
| `metrics_clicks` | bigint | não | M |  |  | Cliques do dia: CTR e custo por clique; segundo passo do funil (3.4). |

### `tiktok_ads_daily`

Relatório diário do TikTok Ads, por campanha. Conta em BRL.

- **Grão:** campanha × dia
- **Chave:** `stat_time_day`, `campaign_name`
- **Volume:** ~3,0 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `stat_time_day` | timestamp | não | M |  |  | Meia-noite do dia, como a API entrega. |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha do gasto. |
| `spend` | numeric(12,2) | não | M |  |  | Investimento em BRL. |
| `impressions` | bigint | não | M |  |  | Impressões do dia. Topo do funil da mídia paga (3.4). |
| `clicks` | bigint | não | M |  |  | Cliques do dia: CTR e custo por clique; segundo passo do funil (3.4). |

### `linkedin_ads_daily`

Relatório diário do LinkedIn Ads (B2B), por campanha. Conta faturada em USD.

- **Grão:** campanha × dia
- **Chave:** `date_range_start`, `campaign_name`
- **Volume:** ~1,5 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `date_range_start` | date | não | M |  |  | Dia do gasto. |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha do gasto. |
| `cost_in_usd` | numeric(12,2) | não | M, C |  |  | Investimento em USD: converte pela PTAX de venda (K7). |
| `impressions` | bigint | não | M |  |  | Impressões do dia. Topo do funil da mídia paga (3.4). |
| `clicks` | bigint | não | M |  |  | Cliques do dia: CTR e custo por clique; segundo passo do funil (3.4). |

### `influencer_payments`

Pagamentos a influenciadores, lançados pelo marketing. O gasto cai no dia do pagamento.

- **Grão:** um pagamento
- **Chave:** `payment_id`
- **Volume:** ~600

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `payment_id` | integer | não | T |  |  | Chave. |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha do influenciador. |
| `paid_on` | date | não | M |  |  | Dia do gasto. |
| `amount_brl` | numeric(12,2) | não | M |  |  | Valor pago. |

### `affiliate_commissions`

Relatório da rede de afiliados: uma linha por venda atribuída, com a comissão de ~12%.

- **Grão:** uma venda atribuída
- **Chave:** `commission_id`
- **Volume:** ~9,0 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `commission_id` | integer | não | T |  |  | Chave. |
| `order_id` | integer | não | C |  | `raw_shop.orders.order_id` | Pedido atribuído ao afiliado (K11). |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha de afiliados. |
| `sale_date` | date | não | M, T |  |  | Dia do gasto. Igual ao dia do pedido. |
| `sale_amount_brl` | numeric(12,2) | não | T |  |  | Base da comissão. Bate com o pedido. |
| `commission_brl` | numeric(12,2) | não | M |  |  | Custo do canal afiliados. |
| `status` | text | não | M, T |  |  | approved ou reversed. reversed só em pedido estornado. |

### `trade_show_costs`

Custos de feiras do setor (B2B). Os leads da feira entram no CRM com a campanha da feira.

- **Grão:** uma feira
- **Chave:** `event_id`
- **Volume:** 8

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `event_id` | integer | não | T |  |  | Chave. |
| `campaign_name` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha da feira: liga custo e leads. |
| `event_date` | date | não | M |  |  | Dia do gasto. |
| `cost_brl` | numeric(12,2) | não | M |  |  | Custo total da feira. |

## `raw_finance` · ERP financeiro

### `payroll_monthly`

Folha mensal por funcionário, de todas as áreas.

- **Grão:** funcionário × mês
- **Chave:** `employee_id`, `payroll_month`
- **Volume:** ~800 (~65 funcionários × 12 meses)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `employee_id` | text | não | C |  |  | Matrícula. Liga o time comercial ao CRM (K8). |
| `payroll_month` | date | não | M |  |  | Mês da folha. |
| `area` | text | não | M, T |  |  | commercial, marketing, operations, customer_service, technology, finance_admin ou executive. Separa time comercial e demais áreas na DRE. |
| `job_title` | text | não | T |  |  | Cargo. No time comercial, bate com o papel no CRM. |
| `base_salary` | numeric(10,2) | não | M |  |  | Salário base. |
| `commission` | numeric(10,2) | não | M, T |  |  | Comissão do mês. Reconcilia com os contratos assinados (K8). |
| `employer_charges` | numeric(10,2) | não | M |  |  | Encargos (~75% do salário, B19). |

### `budget_monthly`

Orçamento e metas por KPI, canal e mês, aprovados pela diretoria.

- **Grão:** KPI × canal × mês
- **Chave:** `budget_month`, `kpi`, `business_line`, `channel`
- **Volume:** ~1,5 mil
- A lista fechada de KPIs sai na 0.8. O orçamento usa os códigos limpos de canal, com all para o total.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `budget_month` | date | não | M |  |  | Mês da meta. |
| `kpi` | text | não | M, T |  |  | KPI da meta (Receita Nova, CAC, ROAS, contratos…). accepted_values. |
| `business_line` | text | não | M, T |  |  | b2c, b2b ou total. |
| `channel` | text | não | M, C |  |  | Código limpo do canal ou all. Bate com o canal mapeado de campanhas e origens (K10). |
| `target_value` | numeric(14,2) | não | M |  |  | Meta. Status contra o realizado e a previsão. |

### `product_costs`

Custo unitário de cada produto por mês (CMV), para B2C e B2B.

- **Grão:** produto × mês
- **Chave:** `product_code`, `cost_month`
- **Volume:** 516 (43 produtos × 12 meses)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `product_code` | text | não | C |  |  | SKU B2C ou código do plano B2B (K9). |
| `cost_month` | date | não | C, M |  |  | Mês do custo: o item vendido usa o custo do mês da venda. |
| `unit_cost_brl` | numeric(10,2) | não | M |  |  | CMV por unidade, ou por caixa no B2B. |

## `raw_retail` · Sistema de estoque das lojas físicas (PDV)

- Registra só o que entra na loja. A saída são as vendas do balcão (pedidos pagos ou estornados, na data do pedido) e a volta são os reembolsos totais (o frasco volta à prateleira; chargeback não volta). O dbt refaz o estoque do dia com as três fontes.

### `stock_moves`

Entradas de estoque de cada loja física: estoque de abertura, reposição semanal e transferência de emergência do centro de distribuição.

- **Grão:** loja × SKU × dia × tipo de entrada
- **Chave:** `move_id`
- **Volume:** ~17 mil (≈1.350 pares loja × SKU: abertura, ~11 reposições por par no ano e poucas transferências)

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `move_id` | integer | não | T |  |  | Chave. |
| `store_code` | text | não | C, T |  |  | Código da loja (PDV01 a PDV34), o mesmo da seed pdv_lojas. Liga a entrada à loja do mapa. |
| `sku` | text | não | C |  | `raw_shop.products.sku` | Produto que entrou. |
| `moved_on` | date | não | M |  |  | Dia em que a mercadoria chegou à loja. |
| `move_type` | text | não | M, T |  |  | abertura, reposicao ou transferencia. accepted_values. |
| `quantity` | integer | não | M, T |  |  | Unidades que entraram. Sempre maior que zero. Base do estoque restante e da taxa de sell-out. |

## `raw_web` · Google Analytics 4 do site (exportação diária)

- Exportação filtrada para as campanhas de mídia paga do e-commerce (Google, Meta e TikTok). purchase conta os pedidos feitos no dia, de qualquer situação; os aprovados vêm dos pedidos.

### `ga4_daily`

Eventos do funil do site por campanha e dia: sessões, adicionar ao carrinho, iniciar checkout e compra.

- **Grão:** campanha × dia
- **Chave:** `event_date`, `utm_campaign`
- **Volume:** ~14 mil

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `event_date` | date | não | M |  |  | Dia dos eventos. |
| `utm_campaign` | text | não | C |  | `raw_ads.campaigns.campaign_name` | Campanha da sessão (UTM). Liga ao canal. |
| `sessions` | integer | não | M, T |  |  | Sessões vindas da campanha. Nunca mais que os cliques do dia, com folga de rastreio. |
| `add_to_cart` | integer | não | M, T |  |  | Sessões que adicionaram ao carrinho. Terceiro passo do funil. |
| `begin_checkout` | integer | não | M, T |  |  | Sessões que iniciaram o checkout. Quarto passo do funil. |
| `purchase` | integer | não | M, T |  |  | Pedidos feitos (qualquer situação). Bate com os pedidos da campanha no dia. |

## `raw_fx` · Banco Central (dado real)

- Cópia versionada da API pública da PTAX, com a data da extração no manifesto de generator/real_data/. O projeto roda sem internet.

### `ptax_daily`

PTAX de fechamento de USD e EUR por dia útil.

- **Grão:** moeda × dia útil
- **Chave:** `quote_date`, `currency`
- **Volume:** ~500 (~250 dias úteis × 2 moedas)
- Em fim de semana e feriado não há PTAX: vale a última cotação publicada antes da data.

| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |
|---|---|---|---|---|---|---|
| `quote_date` | date | não | C |  |  | Dia da cotação. |
| `currency` | char(3) | não | C, T |  |  | USD ou EUR. |
| `buy_rate` | numeric(10,4) | não | M |  |  | Converte a receita em moeda estrangeira: a empresa vende a moeda que recebe. |
| `sell_rate` | numeric(10,4) | não | M |  |  | Converte a mídia paga em USD: a empresa compra a moeda que paga. |

## Onde cada sujeira cai

Cada sujeira tem chave liga/desliga e taxa no gerador (0.11). O gerador conta as linhas que sujou; essa contagem é o gabarito da limpeza na Etapa 1.

| # | Sujeira | Onde | Correção no staging | Teste que prova |
|---|---|---|---|---|
| 1 | UF escrita de vários jeitos: "SP", "sp", " São Paulo " | `raw_shop.customers.state`<br>`raw_crm.leads.state`<br>`raw_crm.accounts.state` | seed de-para de UF | accepted_values |
| 2 | Valor em texto: "R$ 1.234,56" | `raw_billing.b2b_products.list_monthly_price`<br>`raw_billing.contracts.total_value`<br>`raw_billing.contract_items.monthly_amount`<br>`raw_billing.invoices.amount` | macro de parse de moeda | valor ≥ 0 e reconciliação |
| 3 | Fusos misturados (UTC e Brasília sem fuso) | `raw_shop.orders.created_at`<br>`raw_crm.activities.occurred_at` | padronizar em America/Sao_Paulo | faixa de datas |
| 4 | Linha duplicada por reenvio de exportação | `raw_shop.payments` (linhas) | dedupe pela chave, fica o último registro | unique |
| 5 | Pedidos de teste (e-mail @teste, valor 0,01) | `raw_shop.customers` (linhas)<br>`raw_shop.orders` (linhas)<br>`raw_shop.orders.total_amount` | filtrar pedidos de teste | nenhum pedido de teste nos marts |
| 6 | CNPJ com e sem pontuação | `raw_crm.accounts.cnpj`<br>`raw_billing.contracts.cnpj` | manter só os dígitos | relationships contrato ↔ conta |
| 7 | Pedido no frete como PED-000123 | `raw_logistics.freight_charges.reference` | extrair o número do pedido | relationships frete ↔ pedido |
| 8 | Custo do Google Ads em micros | `raw_ads.google_ads_daily.metrics_cost_micros` | dividir por 1.000.000 | soma reconciliada |
| 9 | E-mail e nome com caixa e espaços misturados | `raw_shop.customers.email`<br>`raw_shop.customers.full_name`<br>`raw_crm.leads.contact_name`<br>`raw_crm.leads.email` | lower e trim | unique no e-mail |
| 10 | Canal com nomes divergentes: "facebook", "FB", "meta" | `raw_shop.orders.utm_source`<br>`raw_crm.leads.lead_source`<br>`raw_ads.campaigns.channel` | seed de-para de canais | accepted_values |

## Seeds do dbt (fora das fontes brutas)

| Seed | Para quê |
|---|---|
| `uf_region` | De-para de UF (sujeira 1) e região do frete. |
| `channel_mapping` | De-para de canais (sujeira 10): utm_source + utm_medium, lead_source e o canal das campanhas viram um código do dim_channel. |
| `strong_dates` | Datas fortes do varejo, usadas no dim_date, no forecast e nos alertas. |
| `br_holidays` | Feriados nacionais reais, da biblioteca holidays (0.9). |
| `tax_rate` | Alíquota única de 34% (B10). |
| `pdv_lojas` | As 34 lojas físicas auditadas (3.3): endereço, coordenadas do Google Maps e nível de confiança. |

## Ficou de fora

Colunas e tabelas que um sistema real teria, mas que não servem a nenhuma métrica, cruzamento ou teste deste projeto.

| Item | Por quê |
|---|---|
| Tabela contacts do CRM | Nenhuma métrica usa o contato depois da conversão. O nome e o e-mail do lead cobrem a sujeira 9 no CRM. |
| Impressões e cliques das plataformas | Nenhuma métrica do projeto usa; o funil B2C começa no pedido. |
| Nome da conta B2B | O CNPJ identifica a conta e nenhuma página mostra conta por nome. |
| CPF, telefone e endereço do cliente | Dado pessoal sem uso. A UF basta para o mapa e o frete. |
| Gênero e tamanho do frasco | Nenhuma métrica separa por eles; a categoria cobre o decant. |
| Motivo de recusa do cartão | O choque de instabilidade aparece na taxa de aprovação. |
| Data de pagamento da fatura B2B | Não há inadimplência nas premissas. |

## Conferência

- 215 colunas em 35 tabelas, todas com pelo menos um uso.
- Usos: 123 alimentam métricas, 66 são chaves e 116 sustentam testes (uma coluna pode ter mais de um uso).
- 11 chaves entre fontes e as 10 sujeiras mapeadas em colunas.
- `make contract` refaz este documento e roda a conferência; o CI falha se o documento ficar desatualizado.
