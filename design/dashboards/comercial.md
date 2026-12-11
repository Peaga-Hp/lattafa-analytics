# Aba Comercial (etapa 3.5)

A aba reaproveita a aba Vendas com a linha fixada em B2B (`App.salesKit`) e acrescenta o funil e os closers.

## Fontes
- `data/vendas.json`: KPIs, origens, planos e status da linha `b2b`.
- `data/comercial.json`: funil B2B por dia, origem e campanha (`marts.mart_b2b_funnel_daily`) e cada closer por dia
  (`marts.mart_closer_daily`).

## Decisões
- **SAL** é o estágio SQL do CRM: o lead aceito pelo comercial, com a reunião com um closer agendada. "Reuniões
  agendadas" conta os SALs.
- **Big numbers de conversão** (`lt-kpi--step`, ligados por seta): clique para lead e lead para MQL (taxa de conversão
  de marketing, em rose), MQL para SAL (taxa de conversão de SDR, em data-4) e SAL para fechamento (taxa de conversão
  comercial, em data-2). Cada passo
  conta os leads no dia em que chegaram a ele. Cliques só existem no Google Search B2B e no LinkedIn: a taxa de clique
  para lead usa só os leads dessas origens.
- **Reuniões agendadas:** barras por dia ou por mês, logo abaixo dos big numbers.
- **Funil comercial:** o mesmo `lt-funnel` do E-commerce, com o filtro de origem (`lt-menu`): todas as origens que
  existem nos dados e, dentro de cada uma, as suas campanhas. Origem sem anúncio começa no lead. Referências do B2B
  (ordem de grandeza): clique para lead 5%, lead para MQL 35%, MQL para SAL 40%, SAL para fechamento 30%.
- **Conversão comercial por closer:** lista `lt-prodlist` com o rosto e o nome, barra da receita fechada (LTV).
  Passar o mouse mostra o retrato grande (`lt-peek`); clicar abre a ficha (`lt-prodsheet`): contratos fechados,
  receita LTV, receita mensal gerada, receita mensal média por contrato, tempo médio de contrato e conversão comercial
  (contratos sobre negócios recebidos), com os contratos do período.
- **Reuniões marcadas por SDR:** abaixo dos closers, a mesma lista com o rosto de cada SDR e a barra das reuniões
  agendadas (SAL, `marts.mart_sdr_daily`). A ficha mostra reuniões, leads recebidos, MQLs, conversão de SDR (MQL para
  SAL), contratos dos seus leads e quanto das reuniões vira contrato. O funil ocupa a altura dos dois cartões.
- O resto replica a aba Vendas na linha B2B.
