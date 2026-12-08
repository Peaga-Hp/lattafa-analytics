# Premissas de produto (subetapa 0.1)

Aprovadas em 06/12/2026, em três rodadas de perguntas. Os números estão em `generator/config.yaml`. A auditoria com as fontes está em `docs/catalog_audit.md`.

> Projeto fictício, criado para portfólio. Os nomes de produtos e os preços de referência são públicos. Vendas, clientes, operação e números desta Lattafa são inventados e não representam a Lattafa Perfumes. O projeto não tem afiliação com a empresa.

## Catálogo B2C

- **Nomes reais.** Os 40 SKUs usam os nomes e os preços de referência da linha Lattafa vendida no Brasil (Magalu, 06/12/2026). Nenhum logo, frasco ou foto real entra no projeto.
- **Composição:**
  - 24 Eau de Parfum: 12 masculinos ou unissex e 12 femininos;
  - 4 premium: Lattafa Pride, Niche Emarati e topo de linha;
  - 6 body mist e spray;
  - 3 kits;
  - 3 decants de 2 ml.
- **Decants como porta de entrada.** O cliente faz a primeira compra barata e depois recompra o 100 ml, o que alimenta as coortes e o LTV.
- **Carros-chefe:** Khamrah, Yara, Asad, Fakhar Rose e Al Noble Ameer, com ~50% das unidades de EDP.
- **Lançamentos:**
  - Yara Elixir em 02/03/2026, para o Dia da Mulher;
  - Asad Elixir em 13/07/2026, antes do Dia dos Pais.

  Cada lançamento tem um pico nas duas primeiras semanas e se acomoda a partir da sétima.
- **Preços.** Mediana do EDP 100 ml em R$ 240. Premium vai de R$ 265 a R$ 1.100, body de R$ 65 a R$ 150, kits de R$ 160 a R$ 400 e decants custam R$ 29,90.
- **Condições de venda:**
  - Pix com ~10% de desconto (de 5% a 15%);
  - cartão em até 10x sem juros, com parcela mínima de R$ 70;
  - cupons de R$ 10 ou de 5% a 10%;
  - frete grátis acima de R$ 200.

  O ticket médio estimado fica em ~R$ 315.

## Exterior

- **Volume:** ~10% dos pedidos B2C, em USD e EUR, convertidos pela PTAX diária.
- **EUA:** 55%, em USD.
- **Zona do euro:** 45%, em EUR. Portugal 20%, Espanha 7%, França 6%, Alemanha 5%, Itália 4% e Irlanda 3%.

## Sazonalidade B2C

Peso de cada mês em relação à média:

- **Picos:**
  - Natal 1,8x;
  - Black Friday 1,7x;
  - Dia das Mães 1,35x;
  - Dia dos Namorados 1,25x;
  - Dia dos Pais 1,15x;
  - março 1,1x, com o Dia da Mulher e o Dia do Consumidor.
- **Vale:** janeiro e fevereiro, ~0,75x.

As datas de pico diário estão no config. Os benchmarks da 0.3 calibram esta forma.

## B2B

- **Três planos mensais.** Cada um é uma caixa fixa com EDP 100 ml, testers, body e material de vitrine:
  - Essencial, R$ 1.500;
  - Vitrine, R$ 2.500;
  - Premium, R$ 4.000.
- **Desconto.** O closer negocia de 0% a 15%. O desconto só existe na negociação, depois do momento do score (o MQL), então não entra no lead scoring (revisto na 2.4).
- **Contratos.** Duram de 6 a 12 meses e só podem ser cancelados antecipadamente. As contas ficam só no Brasil.
- **Tipos de conta.** Valor inicial: revendas 50%, perfumarias 35% e concept stores 15%.

## Time

- **Comercial:** 10 SDRs, 8 closers e 1 gerente. Isso dá ~13 contratos por closer e ~150 MQLs por SDR a cada mês.
- **Demais áreas na folha:** Marketing, Operações, Atendimento, Tecnologia, Financeiro/Adm e Diretoria.

## Mídia e origens

- **Mídia paga B2C:** Meta Ads, Google Search, Google Shopping, TikTok Ads, influenciadores e afiliados.
- **Mídia paga B2B:** Google Search, LinkedIn Ads e feiras do setor.
- **Origens sem custo de mídia:**
  - B2C: orgânico, direto, e-mail, WhatsApp e indicação;
  - B2B: outbound dos SDRs (o custo fica na folha comercial), indicação e inbound orgânico.

## Ficam para as próximas subetapas

Estes pontos já têm valor inicial no config:

| Ponto | Subetapa |
|---|---|
| Conteúdo e custo de cada caixa B2B | 0.7 |
| Mix de tipos de conta | 0.7 |
| Divisão da verba por canal | 0.8 |
| Folha por área | 0.8 |
| CMV por SKU | 0.8 |
