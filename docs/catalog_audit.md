# 0.1 · Auditoria da linha e dos preços reais da Lattafa (Brasil)

Coleta em 06/12/2026. Preços em BRL, de vendedores terceiros no Magalu (busca pública). Serve só como **referência de calibragem**: vendas, clientes e números do projeto são inventados.

## Fontes

| Fonte | Situação |
|---|---|
| [lattafa.com](https://lattafa.com/) (site oficial) | Bloqueado: verificação anti-robô da Cloudflare. Não foi contornada. |
| [Mercado Livre](https://lista.mercadolivre.com.br/lattafa) | Bloqueado: pede login. Não foi feito login. |
| [Magalu: busca "lattafa"](https://www.magazineluiza.com.br/busca/lattafa/) | Lido (1ª página de 25). |
| [Magalu: busca "lattafa body spray"](https://www.magazineluiza.com.br/busca/lattafa+body+spray/) | Lido. |
| [Magalu: busca "maison alhambra"](https://www.magazineluiza.com.br/busca/maison+alhambra/) | Lido. |
| Pesquisas anteriores: [Promobit/Khamrah](https://www.promobit.com.br/oferta/perfume-lattafa-khamrah-edp-100ml-3215216/), [FragranceX](https://www.fragrancex.com/blog/best-lattafa-perfumes/), [Galaxus](https://www.galaxus.ch/en/page/this-is-the-most-popular-perfume-brand-on-galaxus-34647), [Intense Oud best sellers](https://www.intenseoud.com/collections/lattafa-best-sellers) | Ranking de mais vendidos e preços de referência. |

## Linhas encontradas

| Linha | Formato | Preço de lista (cartão) | Observação |
|---|---|---|---|
| Eau de Parfum, linha principal | 100 ml (alguns 60 e 80 ml) | R$ 149 a R$ 499. **Mediana R$ 240** (39 anúncios) | Concentração entre R$ 220 e R$ 290. |
| Premium (Lattafa Pride, Niche Emarati, topo de linha) | 100 ml | R$ 265 a R$ 1.234 | Queen of Arabia, Nebras, Tharwah Gold/Silver, Al Dana. |
| Body mist / body spray | 150 a 250 ml (até 450 ml) | R$ 50 a R$ 250. **Mediana ~R$ 140** | Yara, Eclaire, Haya, Angham, Khamrah. Desodorante 200 ml a R$ 64. |
| Kits / gift sets | 3 peças, 5×5 ml, 5×20 ml | R$ 160 a R$ 754 | Badee Al Oud 5×5 ml, Pride Gift Set, Al Qiam Gold, Queen of Arabia. |
| Decants / fracionados | 2 ml | R$ 18 a R$ 48 | Porta de entrada para conhecer a fragrância. |
| Maison Alhambra (casa associada) | 100 ml | R$ 127 a R$ 328 | Fora do escopo: linha de "inspirados" em perfumes de grife. |

## Mais vendidos (evidência)

- Khamrah e Yara lideram os rankings internacionais; Asad vem em seguida.
- No Magalu, Asad tem 1.126 avaliações, bem à frente dos outros (Asad Bourbon 173, Al Noble Ameer 150, Fakhar Rose 86, Yara 84, Wazeer 82, Khamrah 72).

## Condições comerciais observadas (regras para o gerador)

- **Pix**: desconto de 5% a 15%; 10% é o mais comum.
- **Cartão**: parcelamento sem juros de 1x a 10x, crescendo com o valor. A parcela mínima fica em torno de R$ 50 a R$ 90 (R$ 239 em 3x; R$ 399 em 5x; R$ 644 em 9x). No Mercado Livre, 12x sem juros é comum.
- **Cupons**: R$ 10 OFF ou 5% a 10% OFF.
- **Frete grátis** é frequente acima de ~R$ 200.

## Proposta de catálogo B2C (40 SKUs)

★ = carro-chefe · ▲ = lançamento no período

| Categoria | SKUs | Nº |
|---|---|---|
| EDP masculino / unissex | Khamrah ★, Khamrah Qahwa, Asad ★, Asad Bourbon, Asad Zanzibar, Asad Elixir ▲, Fakhar Black, Al Noble Ameer ★, Wazeer Al Noble, Oud for Glory, The Kingdom, Hayaati | 12 |
| EDP feminino | Yara ★, Yara Tous, Yara Elixir ▲, Fakhar Rose ★, Eclaire, Ameerat Al Arab, Musamam White Intense, Victoria, Raneen (80 ml), Afeef, Atheeri, Ana Abiyedh Rouge (60 ml) | 12 |
| Premium | Queen of Arabia (Pride), Nebras (Pride), Tharwah Gold, Al Dana (Niche Emarati) | 4 |
| Body | Body mist 250 ml: Yara, Eclaire, Haya, Angham · Khamrah body spray 200 ml · Asad Bourbon desodorante 200 ml | 6 |
| Kits | Badee Al Oud Collection 5×5 ml, Pride Gift Set 5×20 ml, Al Qiam Gold 3 peças | 3 |
| Decants 2 ml | Khamrah, Yara, Asad | 3 |

Lançamentos propostos (datas de entrada no catálogo fictício):
- Yara Elixir em março de 2026, no Dia da Mulher.
- Asad Elixir em julho de 2026, antes do Dia dos Pais (09/08/2026).

## Estimativa de ticket

Mix por item estimado: EDP 60% a ~R$ 230, body 15% a ~R$ 135, kits 7% a ~R$ 330, decants 12% a ~R$ 30, premium 6% a ~R$ 500. Isso dá **~R$ 215 por item**. Com 1,6 item por pedido e ~8% de desconto, o **ticket médio fica em ~R$ 315**. A Receita Nova B2C ficaria perto de **R$ 39 mi/ano** com ~125 mil pedidos. Esse número será calibrado na 0.3 (benchmarks) e na 0.6 (B2C).
