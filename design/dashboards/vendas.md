# App Lattafa: Home e aba Vendas (decisões de 08/12/2026)

O BI é um app. A Home é a entrada; Vendas é a primeira aba. Administrativo, Comercial e E-commerce vêm depois e aparecem na Home como "em breve". Tudo usa só o design system de `design/system/project/`.

## Home

- Título "Bem-vindo à central Lattafa!" e o aviso de empresa fictícia logo abaixo.
- Um cartão por aba, com 1 ou 2 números-resumo.

## Vendas

**Filtros (uma linha no topo):** negócio (B2B, B2C ou Ambos) e período (mês, trimestre ou ano).

**Big numbers.** Os sete têm meta e semáforo vermelho, amarelo ou verde. A meta é o orçamento com variação de ±15%; as metas que faltam são criadas.

| Número | Definição |
|---|---|
| Receita Nova | Como no dbt |
| Receita Líquida Nova | Como no dbt |
| Receita mensal | Vendas B2C do mês mais as mensalidades B2B. Aparece também no Administrativo |
| Lucro Novo | Margem de contribuição da aquisição: receita nova menos impostos, custo do produto, frete e custo de aquisição |
| Lucro Mensal | Lucro operacional real do mês. Com filtro B2B ou B2C, vira a margem de contribuição mensal daquela linha |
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
| Vendas por produto | Rosca com os 5 maiores e "Outros". No filtro B2B, mostra os 3 planos de contrato |
| Situação das vendas | Rosca com aprovadas, canceladas e estornadas |
| Investimento e vendas | Dispersão: cada ponto é um canal pago num mês |

**Imagens.**

- Vendedores: retratos em `_local/images/sellers/`, ligados aos vendedores em `mapping.csv`.
- Produtos: fotos do site oficial (lattafabrasil.com) em `_local/images/products/`, fora do Git; 31 de 40 SKUs com foto, os outros 9 com ícone neutro.
