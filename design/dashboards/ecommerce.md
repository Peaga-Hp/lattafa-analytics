# Aba E-commerce (etapa 3.4)

A aba reaproveita a aba Vendas com a linha fixada em B2C (`App.salesKit`) e acrescenta estoque, mídia e funil.

## Fontes
- `data/vendas.json`: KPIs, mídia por canal, status dos pedidos (linha `b2c`).
- `data/ecommerce.json`: estoque do CD por SKU e dia (`marts.fct_ecom_stock_daily`), funil por canal e dia
  (`marts.mart_ecom_funnel_daily`) e as partes do ROI por canal (`marts.mart_acquisition_monthly`, espalhadas por dia).

## Decisões
- **Big numbers:** os da aba Vendas (B2C), sem os de lucro (não servem nesta aba), e mais três: ROAS da mídia paga (referência 4×), Estoque no CD com selo de
  status (vermelho se algum produto entra em ruptura, amarelo se algum está baixo) e Próxima chegada
  ("em X dias · N produtos zeram antes").
- **Status do estoque** (fim do período, ritmo das últimas 4 semanas): ruptura se a cobertura acaba antes da próxima
  chegada (ou menos de 2 semanas sem pedido a caminho); baixo abaixo de 3 semanas; excesso acima de 4 meses; saudável
  no meio. Cores de status reservadas, sempre com rótulo; excesso usa `--data-2` (não é um estado de alerta).
- **Estoque por produto e reposição:** listas HTML (`lt-prodlist`) em vez de ECharts, para a rolagem nativa ser lisa.
  Barras em pílula na cor da situação, alertas primeiro. Passar o mouse mostra a prévia com a foto (`lt-peek`, como na
  aba Vendas); clicar abre a ficha do produto (`lt-prodsheet`), com a foto voando da miniatura, os números e o estoque
  no período com as chegadas.
- **Sell-out:** termômetro deitado (`lt-thermo`): unidades vendidas sobre estoque inicial mais recebido no período.
- **Degradê:** discreto, no estilo iOS: a cor plena com leve clareamento na ponta, misturado em oklab, brilho de meio
  pixel e sombra difusa da própria cor. Vale para as barras de produto, o termômetro e o funil.
- **Reposição:** "Contagem por produto": a barra é a cobertura em dias (até 90+), o traço é o dia da próxima chegada.
- **ROAS × ROI:** duas listas lado a lado (`lt-bar-row`), cada uma ordenada pelo seu próprio valor.
- **ROAS e receita:** dois gráficos empilhados que dividem o eixo de canais (receita em cima, ROAS embaixo). Nunca dois
  eixos no mesmo gráfico.
- **Funil:** impressões, cliques, carrinho, checkout, venda; barras em escala logarítmica (`lt-funnel`), selo de
  conversão por passo contra uma referência de varejo online e "Ponto de atrito" no passo mais abaixo da referência.
  Filtro por canal (Search, Shopping, Meta, TikTok).
- **Cancelamento:** linha da taxa de cancelamento com a média tracejada, ao lado da rosca de status da aba Vendas.
