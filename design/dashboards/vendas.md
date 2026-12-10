# App Lattafa: Home e aba Vendas (decisões de 08/12/2026)

O BI é um app. A Home é a entrada; Vendas é a primeira aba. Administrativo, Comercial e E-commerce vêm depois e aparecem na Home como "em breve". Tudo usa só o design system de `design/system/project/`.

## Home

- Título "Bem-vindo à central Lattafa!" e o aviso de empresa fictícia logo abaixo.
- Um cartão por aba, com 1 ou 2 números-resumo.

## Vendas

**Filtros (uma linha no topo):** negócio (B2B, B2C ou Ambos) e período (mês, trimestre, ano ou personalizado, de um dia a outro).

**Recorte personalizado (09/12/2026).** Os dados do painel vêm por dia. O que só existe por mês (metas, folha, despesas fixas, faturamento e custo do produto B2B) entra proporcional aos dias do recorte: 10 de 31 dias levam 10/31 do mês. Metas de razão (ROI e CAC) são a média dos dias do recorte. Gráficos de linha: um ponto por dia até 3 meses, um por mês acima disso. As datas se escolhem num calendário próprio, no estilo do iOS (DateRange do design system), no lugar do campo de data do navegador.

**Big numbers.** Os sete têm meta e semáforo vermelho, amarelo ou verde. A meta é o orçamento com variação de ±15%; as metas que faltam são criadas.

| Número | Definição |
|---|---|
| Receita Nova | Como no dbt |
| Receita Líquida Nova | Como no dbt |
| Receita mensal | Vendas B2C do mês mais as mensalidades B2B. Aparece também no Administrativo |
| Lucro Novo | Margem de contribuição da aquisição: receita nova menos impostos, custo do produto, frete e custo de aquisição |
| Lucro mensal | O que entrou no período (pedidos B2C menos estornos, mensalidades B2B faturadas) menos os custos da própria linha: impostos sobre a venda, custo do produto, frete, mídia e, no B2B, a equipe comercial. Não desconta a folha das outras áreas. No Ambos, soma B2C e B2B. O mesmo nome nos três filtros (09/12/2026) |
| ROI | Como no dbt |
| CAC | No filtro Ambos, CAC B2C e CAC B2B lado a lado no mesmo cartão |

**Destaques.**

- B2C: produto destaque, com a foto do frasco.
- B2B: vendedor destaque, com o retrato.
- Ambos: os dois.
- Um destaque é por quantidade de vendas (pedidos ou contratos) e outro por receita em R$.

**Gráficos.**

| Gráfico | Como fica |
|---|---|
| Ticket médio mensal | Dois gráficos pequenos lado a lado, cada um com sua escala. B2B usa o valor total do contrato |
| Receita Nova e Receita Líquida | Linhas no tempo |
| Lucro Novo | Linha no tempo |
| Origem de mídia: vendas e receita | Barras empilhadas entre cliente novo e recorrente. No filtro B2B, sem divisão (todo contrato é de loja nova) |
| Origem de mídia: clientes novos | Barras |
| Receita por origem | No filtro Ambos, quebrada em E-commerce e Comercial, como as vendas; as duas partes dividem a mesma escala em R$ |
| Receita por produto | Barras deitadas, empilhadas pela origem da venda: todos os produtos, do maior para o menor, 12 por vez com rolagem pelo indicador fino do iOS (09/12/2026, no lugar de "10 maiores e Outros"), com a miniatura da foto ao lado do nome; cores para as 5 maiores origens e "Outras origens". No Ambos, os 3 planos B2B entram no mesmo ranking. A origem do produto B2C é o mix do mês |
| Receita x investimento por origem | Barras de receita e linha de investimento, num só eixo em R$, só para origens com investimento: mídia, feiras e, na Prospecção SDR, a folha dos SDRs |
| Vendas por produto | Rosca com os 5 maiores e "Outros". No filtro B2B, mostra os 3 planos de contrato |
| Situação das vendas | Rosca com aprovadas, canceladas e estornadas |
| Investimento e vendas | Dispersão: cada ponto é um canal pago num mês (mantida ao lado do gráfico de receita x investimento) |

**Imagens.**

- Vendedores: retratos em `_local/images/sellers/`, ligados aos vendedores em `mapping.csv`.
- Produtos: fotos do site oficial (lattafabrasil.com) em `_local/images/products/`, fora do Git; 31 de 40 SKUs com foto, os outros 9 com ícone neutro.

**Taxonomia do lucro (09/12/2026).**

- **Lucro Novo:** o que foi vendido no período, pelo valor cheio (no B2B, o contrato inteiro na assinatura), menos o custo de vender.
- **Lucro mensal** (aba Vendas): o que entrou no período, antes da folha das outras áreas.
- **Lucro operacional mensal** (aba Administrativo, depois): o Lucro mensal menos a folha das outras áreas. É o KPI `lucro_mensal` da linha `total` em `mart_kpi_targets`. Um nome diferente porque tem um desconto a mais.
- Se um dia o IRPJ e a CSLL entrarem, o resultado depois deles se chama Lucro líquido.

**Layout.** Cada linha junta dois cartões da mesma altura, sem vazio: vendas e receita por origem; clientes novos e receita por produto; receita x investimento e dispersão; as duas roscas.

**PDV físico (09/12/2026).** A origem "sem custo" virou "PDV físico": venda no balcão, sem frete, numa loja por UF ou país. Auditoria das lojas em `pdv_auditoria.md`. O mapa vem depois.
