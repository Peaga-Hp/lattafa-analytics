# Gabarito dos choques

> **Não divulgar antes do fim.** Este arquivo é a resposta: os modelos (lead scoring, previsão e alertas) não podem conhecê-lo. Ele só é revelado no README, depois que os modelos e o detector de alertas já rodaram. Projeto fictício, sem afiliação com a Lattafa Perfumes.

Quatro eventos entram na própria geração dos dados (`generator/shocks.py`, config `shocks`). Nenhuma coluna e nenhuma flag os marca, e nenhum deles é variável de modelo.

| # | Evento | Janela | O que acontece | Onde aparece |
|---|---|---|---|---|
| S1 | Instabilidade no pagamento | 10 e 11/02/2026 | A aprovação do cartão na 1ª tentativa cai de ~88% para ~40%, e a do Pix cai ~15% | Pedidos cancelados e pagamentos recusados; queda de receita B2C nesses dias |
| S2 | Campanha viral | 20 a 24/04/2026 | A demanda B2C chega a 3,0x, depois 2,4x, 1,8x, 1,4x e 1,2x | Pico na série diária de pedidos, sem gasto de mídia correspondente (orgânico) |
| S3 | Falta de um carro-chefe | 06 a 19/07/2026 | O Khamrah (LTF-EDP-001) não vende por 14 dias; a demanda migra para outros SKUs | Zero unidades do SKU na janela, mix de produtos diferente |
| S4 | Queda de qualidade numa fonte de leads | 27/04 a 26/05/2026 | Leads do LinkedIn Ads convertem em MQL a 30% da taxa normal | Menos MQLs e SQLs vindos do LinkedIn, com o mesmo gasto |

O que cada modelo deve mostrar:
- **Previsão de receita:** S1 e S2 são choques de curto prazo que o modelo não prevê; o backtest deve errar nessas semanas.
- **Alertas:** o detector de outliers sobre a receita B2C diária deve disparar em S1 (queda) e S2 (alta). S3 e S4 não aparecem no total diário e servem para a investigação.
- **Lead scoring:** S4 muda a taxa de conversão de uma origem, sem mudar as variáveis do lead.
