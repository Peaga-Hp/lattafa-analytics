# Aba Administrativo (etapa 3.6)

## Fontes
- `data/vendas.json`: KPIs da empresa toda (linha `total`): Receita Nova, Receita Líquida Nova, Lucro Novo, receita e
  lucro mensais com as metas.
- `data/admin.json`: cada gasto por dia aberto em partes (`marts.mart_admin_costs_monthly`), as áreas da empresa, o DRE
  de aquisição de cada origem, a liquidez de cada mês (`marts.mart_admin_liquidity_monthly`) e o quadro de pessoas.

## Decisões
- **Big numbers em três linhas.** Aquisição: Receita Nova, Receita Líquida Nova, Lucro Novo e Taxa de liquidez.
  Operação: Receita real, Receita líquida real, Margem real, Lucro real e ROI real, todos com meta e status. Auditoria:
  margem bruta, ponto de equilíbrio (com a margem de segurança), folha sobre receita e receita por funcionário, com a
  referência do setor no lugar da meta (ordem de grandeza, não alvo).
- **Lucro real** é o lucro operacional: receita menos impostos, CMV, frete líquido, marketing e toda a folha. A cascata
  termina exatamente nele (a exportação confere dia a dia).
- **Metas derivadas:** receita líquida real = meta de receita sem a alíquota; margem = meta de lucro ÷ meta de receita;
  ROI real = meta de lucro ÷ (meta de receita líquida − meta de lucro). Liquidez: meta do financeiro de 1,5.
- **Tudo que é gasto abre em partes ao clicar.** Impostos por tributo, CMV por linha de produto e plano B2B, frete por
  destino, marketing por canal, folha por área; cada área por salários, encargos, comissões, mídia, feiras e frete.
  - `lt-drill` (novo no DS): a barra fechada tem uma cor; aberta, os mesmos segmentos ganham as cores categóricas com
    2 px de espaço e a linha desdobra a legenda com valor e participação.
  - Cascata: clicar num gasto empilha as suas partes no mesmo degrau; clicar numa parte, ou em Fechar, fecha.
  - Investimentos: clicar numa barra empilha todas por investimento; Juntar volta.
  - Cores seguem a parte, não a posição: a ordem é a do ano inteiro. Até seis partes usam as seis cores; acima disso as
    cinco maiores mantêm a cor e o resto vai para "Outros", na tinta terciária (a legenda lista cada uma).
- **ROI real × origem + lucro:** sem eixo duplo. Dois painéis no mesmo eixo de categorias: ROI em cima, lucro da
  origem (R$) embaixo. Regime de aquisição (o mesmo do Lucro Novo); o time comercial é rateado pelos contratos de cada
  origem e os SDRs vão para a prospecção.
- **Liquidez** sempre mostra os doze meses (saldo é um retrato), com o período em destaque.

## Premissas (o gerador não tem balanço nem tributos separados)
- Impostos: alíquota única de `aliquotas`, repartida pelo seed `impostos_composicao` (ICMS, COFINS, IPI, DIFAL, PIS).
- Balanço: seed `balanco_abertura` (caixa inicial R$ 1,8 mi e empréstimo de curto prazo R$ 1,2 mi). Caixa = inicial +
  lucro acumulado; recebíveis = parcelas de cartão a cair + faturas B2B do mês; estoque do CD ao custo; passivo =
  fornecedores (importações recebidas), impostos, folha, mídia e frete do mês, mais o empréstimo.
