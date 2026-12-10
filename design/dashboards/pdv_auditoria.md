# PDV físico: auditoria das lojas (3.3)

Data: 09/12/2026.

## O que mudou

- **A origem "sem custo" agora se chama PDV físico** (`pdv_fisico`). São os pedidos B2C sem campanha paga.
- **Esses pedidos passam a ser vendas no balcão**, na loja do estado do cliente ou, no exterior, do país dele.
- **Venda no balcão não tem frete.** O gerador zera a taxa de entrega cobrada do cliente e remove a linha da transportadora (`generator/pdv.py`).
  - Itens, descontos, forma de pagamento e resultado do pagamento ficam como estavam.
  - Nenhum sorteio muda, então os outros pedidos continuam idênticos.
- **Uma loja por lugar:** 27 no Brasil, uma por UF, e 7 no exterior (EUA, Portugal, Espanha, França, Alemanha, Itália e Irlanda). O banco só tem país e UF, sem cidade.
- **No painel, o PDV tem nome neutro**, como "PDV São Paulo · Jardins".
  - O nome do varejista real e a fonte ficam só aqui e em `ref.pdv_lojas`.
  - Assim nenhuma receita simulada é atribuída a uma empresa real.

## O que a pesquisa encontrou

- **Lojas próprias da Lattafa só existem nos Emirados Árabes** (Dubai e Sharjah), segundo o localizador oficial ([lattafa.com/store_locator](https://lattafa.com/store_locator/)).
- **No Brasil**, quem distribui a marca é a importadora Rebaj.
  - Em out/2025 houve uma pop-up de poucos dias no Shopping Morumbi.
  - A marca anunciou lojas-conceito para 2026 ([ANBA](https://anba.com.br/en/lattafa-plans-flagship-stores-in-brazil/)), sem endereços.
  - Em lojas físicas, a venda é por terceiros.
- **No exterior**, a venda é sobretudo online. Há três redes físicas com Lattafa no catálogo:
  - Primor, em Espanha e Portugal;
  - Marionnaud, na França;
  - Rossmann, na Alemanha.

## Regra de escolha do local

Cada PDV fica numa loja real de quem vende Lattafa. A loja é procurada na capital do estado ou na cidade principal do país, nesta ordem:

1. Uma perfumaria árabe confirmada.
2. Uma loja de uma rede que vende a marca.
3. Uma referência de local, quando não há varejista confirmado.

Os endereços e as coordenadas vêm do Google Maps.

| Nível | Significado |
|---|---|
| A | Loja física confirmada vendendo perfumes árabes ou Lattafa em fonte pública |
| B | Loja de uma rede que vende Lattafa (site da rede), sem estoque por loja confirmado |
| C | Sem varejista confirmado: o local é só referência geográfica |

## As lojas

| PDV | Lugar | Nível | Varejista de referência | Endereço | Lat, lon | Fonte |
|---|---|---|---|---|---|---|
| PDV Rio Branco · Bosque | AC | B | Pague Menos | Av. Ceará, 1862 - Bosque, Rio Branco - AC, 69900-379 | [-9.97059, -67.81303](https://www.google.com/maps/search/?api=1&query=-9.9705876%2C-67.8130262) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Maceió · Pajuçara | AL | B | Pague Menos | Av. Dr. Antônio Gouveia, 1185 - Pajuçara, Maceió - AL, 57030-170 | [-9.66478, -35.71016](https://www.google.com/maps/search/?api=1&query=-9.6647812%2C-35.7101631) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Macapá · Centro | AP | B | Pague Menos | R. Eliezer Levy, 1902 - Centro, Macapá - AP, 68900-083 | [0.03474, -51.05631](https://www.google.com/maps/search/?api=1&query=0.0347421%2C-51.0563110) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Manaus · Centro | AM | B | Pague Menos | Av. Joaquim Nabuco, 2305 - Centro, Manaus - AM, 69020-030 | [-3.12170, -60.02108](https://www.google.com/maps/search/?api=1&query=-3.1217010%2C-60.0210808) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Salvador · Brotas | BA | B | Pague Menos | Av. Dom João VI, 476 - Brotas, Salvador - BA, 40285-001 | [-12.98816, -38.48024](https://www.google.com/maps/search/?api=1&query=-12.9881623%2C-38.4802409) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Fortaleza · Henrique Jorge | CE | B | Pague Menos | Av. Senador Fernandes Távora, 1578 - Henrique Jorge, Fortaleza - CE, 60510-290 | [-3.75955, -38.58661](https://www.google.com/maps/search/?api=1&query=-3.7595457%2C-38.5866138) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Brasília · SIA | DF | A | Loja Lattafa da Feira dos Importados | Feira dos Importados, SIA Trecho 7, Brasília - DF, 71200-100 | [-15.79661, -47.94990](https://www.google.com/maps/search/?api=1&query=-15.7966072%2C-47.9499023) | [link](https://feirabrasilia.com.br/loja/lattafa/) |
| PDV Vitória · Jardim da Penha | ES | B | Pague Menos | Av. Alziro Zarur, 185 - Jardim da Penha, Vitória - ES, 29060-350 | [-20.27993, -40.29780](https://www.google.com/maps/search/?api=1&query=-20.2799251%2C-40.2977996) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Goiânia · Setor Oeste | GO | B | Drogarias Pacheco | Av. República do Líbano, 2576 - St. Oeste, Goiânia - GO, 74115-030 | [-16.68880, -49.26446](https://www.google.com/maps/search/?api=1&query=-16.6888041%2C-49.2644565) | [link](https://www.drogariaspacheco.com.br/perfume-unissex-khamrah-de-lattafa-eau-de-parfum-100ml-arabe-17701221dq7v2761/p) |
| PDV São Luís · São Francisco | MA | B | Pague Menos | Av. Ana Jansen, 1 - São Francisco, São Luís - MA, 65076-730 | [-2.50788, -44.30343](https://www.google.com/maps/search/?api=1&query=-2.5078838%2C-44.3034276) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Cuiabá · Centro Norte | MT | B | Pague Menos | Av. Isaac Póvoas, 807 - Centro Norte, Cuiabá - MT, 78005-000 | [-15.59520, -56.10192](https://www.google.com/maps/search/?api=1&query=-15.5952011%2C-56.1019185) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Campo Grande · Coronel Antonino | MS | B | Pague Menos | Av. Cel. Antonino, 1870 - Coronel Antonino, Campo Grande - MS | [-20.43236, -54.59263](https://www.google.com/maps/search/?api=1&query=-20.4323587%2C-54.5926316) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Belo Horizonte · Santo Agostinho | MG | B | Drogarias Pacheco | R. Gonçalves Dias, 2600 - Santo Agostinho, Belo Horizonte - MG, 30140-094 | [-19.92804, -43.94917](https://www.google.com/maps/search/?api=1&query=-19.9280412%2C-43.9491695) | [link](https://www.drogariaspacheco.com.br/perfume-unissex-khamrah-de-lattafa-eau-de-parfum-100ml-arabe-17701221dq7v2761/p) |
| PDV Belém · Parque Verde | PA | B | Pague Menos | Rod. Augusto Montenegro, S/N - Parque Verde, Belém - PA, 66635-110 | [-1.37146, -48.44356](https://www.google.com/maps/search/?api=1&query=-1.3714588%2C-48.4435644) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV João Pessoa · Manaíra | PB | B | Pague Menos | Av. Gov. Flávio Ribeiro Coutinho, 1179 - Manaíra, João Pessoa - PB, 58037-000 | [-7.09815, -34.84401](https://www.google.com/maps/search/?api=1&query=-7.0981480%2C-34.8440087) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Curitiba · Boqueirão | PR | B | Panvel | R. Coronel Luiz José dos Santos, 2506 - Boqueirão, Curitiba - PR, 81670-400 | [-25.50041, -49.25255](https://www.google.com/maps/search/?api=1&query=-25.5004078%2C-49.2525505) | [link](https://www.panvel.com/panvel/perfume-arabe-unissex-khamrah-lattafa-eau-de-parfum-100ml/p-10035417) |
| PDV Recife · Ipsep | PE | B | Pague Menos | R. Jean Emile Favre, 830 - Ipsep, Recife - PE, 51190-450 | [-8.10917, -34.91770](https://www.google.com/maps/search/?api=1&query=-8.1091656%2C-34.9177007) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Teresina · Centro | PI | B | Pague Menos | R. Des. Pires de Castro, 290 - Centro (Sul), Teresina - PI, 64001-390 | [-5.09028, -42.80472](https://www.google.com/maps/search/?api=1&query=-5.0902778%2C-42.8047222) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Rio de Janeiro · Catete | RJ | B | Drogarias Pacheco | Largo do Machado, 29 - loja C - Catete, Rio de Janeiro - RJ, 22221-020 | [-22.93149, -43.17877](https://www.google.com/maps/search/?api=1&query=-22.9314901%2C-43.1787724) | [link](https://www.drogariaspacheco.com.br/perfume-unissex-khamrah-de-lattafa-eau-de-parfum-100ml-arabe-17701221dq7v2761/p) |
| PDV Natal · Pitimbu | RN | B | Pague Menos | Av. dos Xavantes, 1228 - Pitimbu, Natal - RN, 59067-600 | [-5.85860, -35.23385](https://www.google.com/maps/search/?api=1&query=-5.8585988%2C-35.2338457) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Porto Alegre · Passo d'Areia | RS | B | Panvel | Av. Assis Brasil, 1983 - Passo d'Areia, Porto Alegre - RS, 91010-005 | [-30.01206, -51.16783](https://www.google.com/maps/search/?api=1&query=-30.0120620%2C-51.1678349) | [link](https://www.panvel.com/panvel/perfume-arabe-unissex-khamrah-lattafa-eau-de-parfum-100ml/p-10035417) |
| PDV Porto Velho · Embratel | RO | B | Pague Menos | Av. Calama, 4250 - Embratel, Porto Velho - RO, 76820-428 | [-8.74718, -63.87769](https://www.google.com/maps/search/?api=1&query=-8.7471805%2C-63.8776851) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Boa Vista · Aeroporto | RR | B | Pague Menos | Av. Brg. Eduardo Gomes, 4254 - Aeroporto, Boa Vista - RR, 69310-005 | [2.82825, -60.69626](https://www.google.com/maps/search/?api=1&query=2.8282472%2C-60.6962627) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Florianópolis · Coqueiros | SC | B | Panvel | Av. Eng. Max de Souza, 1410 - Coqueiros, Florianópolis - SC, 88080-000 | [-27.60772, -48.57882](https://www.google.com/maps/search/?api=1&query=-27.6077241%2C-48.5788195) | [link](https://www.panvel.com/panvel/perfume-arabe-unissex-khamrah-lattafa-eau-de-parfum-100ml/p-10035417) |
| PDV São Paulo · Jardins | SP | A | Al Ward (perfumaria árabe, R. Dr. Melo Alves, 490) | R. Dr. Melo Alves, 490 - Cerqueira César, São Paulo - SP, 01417-010 | [-23.56139, -46.67114](https://www.google.com/maps/search/?api=1&query=-23.5613935%2C-46.6711374) | [link](https://anba.com.br/en/arab-perfume-shop-undergoes-revamp/) |
| PDV Aracaju · Cirurgia | SE | B | Pague Menos | Av. Des. Maynard, 836 - Cirurgia, Aracaju - SE, 49055-210 | [-10.91851, -37.06502](https://www.google.com/maps/search/?api=1&query=-10.9185080%2C-37.0650211) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Palmas · Plano Diretor Sul | TO | B | Pague Menos | Quadra 101 Sul, Avenida LO 1, 11 - Plano Diretor Sul, Palmas - TO, 77015-595 | [-10.18885, -48.33633](https://www.google.com/maps/search/?api=1&query=-10.1888505%2C-48.3363265) | [link](https://www.paguemenos.com.br/lattafa%20perfumes) |
| PDV Nova York · Upper East Side | US | B | Ulta Beauty | 188 East 86th St, New York, NY 10028, Estados Unidos | [40.77877, -73.95440](https://www.google.com/maps/search/?api=1&query=40.7787740%2C-73.9543951) | [link](https://www.ulta.com/p/yara-moi-eau-de-perfume-natural-spray-mkt77007207) |
| PDV Madri · Gran Vía | ES | B | Primor | Gran Vía, 39, Centro, 28013 Madrid, Espanha | [40.42004, -3.70553](https://www.google.com/maps/search/?api=1&query=40.4200420%2C-3.7055255) | [link](https://www.primor.eu/es_es/lattafa-khamrah-eau-de-parfum-unisex-126179.html) |
| PDV Lisboa · Benfica | PT | B | Primor (Centro Colombo) | C.C. Colombo, Av. Lusíada 1, loja 1.037, 1500-392 Lisboa, Portugal | [38.75511, -9.18972](https://www.google.com/maps/search/?api=1&query=38.7551126%2C-9.1897235) | [link](https://www.primor.eu/es_es/tiendas/lisboa/centro-comercial-colombo) |
| PDV Paris · Champs-Élysées | FR | A | Marionnaud | 104 Av. des Champs-Élysées, 75008 Paris, França | [48.87195, 2.30206](https://www.google.com/maps/search/?api=1&query=48.8719472%2C2.3020639) | [link](https://www.paris-friendly.fr/lattafa-marionnaud-parfums-exclusifs.html) |
| PDV Berlim · Alexanderplatz | DE | B | Rossmann | Dircksenstraße 2, 10178 Berlin, Alemanha | [52.52139, 13.41172](https://www.google.com/maps/search/?api=1&query=52.5213880%2C13.4117181) | [link](https://www.rossmann.de/de/pflege-und-duft-lattafa-eclaire-pistache-edp-100-ml/p/6290362349129) |
| PDV Roma · Via del Corso | IT | C | Douglas (Lattafa não confirmada) | Via del Corso, 260, 00187 Roma RM, Itália | [41.89828, 12.48167](https://www.google.com/maps/search/?api=1&query=41.8982838%2C12.4816727) | [link](https://www.google.com/maps/search/?api=1&query=Profumeria+Douglas+Via+del+Corso+260+Roma) |
| PDV Dublin · Blanchardstown | IE | C | Dubai Perfume Shop (Blanchardstown Centre; Lattafa não confirmada) | Unit 186, Blanchardstown Shopping Centre, Dublin 15, Irlanda | [53.39214, -6.38852](https://www.google.com/maps/search/?api=1&query=53.3921409%2C-6.3885159) | [link](https://blanchardstowncentre.ie/?p=12299) |

**Coordenadas exatas da loja.**
- Vêm do Google Maps, conferido loja a loja em 09/12/2026: o ponto é o marcador do lugar no mapa.
- Ficam em `ref.pdv_lojas` e `marts.dim_pdv` com 7 casas decimais (cerca de 1 cm), junto com o endereço completo e um link do mapa (`maps_url`).
- A coluna `fonte_coordenada` diz de onde veio o ponto.
- A busca inicial pelo OpenStreetMap ficou só como checagem: os dois pontos ficaram a menos de 100 m na maioria das lojas.
- **Exceção:** em Brasília, a loja da Lattafa na Feira dos Importados não tem marcador próprio, então o ponto é o da feira.

## Limites

- **Nível B** quer dizer que a rede vende Lattafa no site. Não sabemos se aquela loja tem o perfume na prateleira.
- **Níveis A e C:**
  - As fontes do nível A são de 2025. A loja pode ter mudado.
  - O nível C (Roma e Dublin) é uma loja real, mas sem Lattafa confirmada.
- **Exterior:** Madri, Paris e Berlim ficam numa loja central da rede (Gran Vía, Champs-Élysées e Alexanderplatz), pensando no mapa.
- **O PDV recebe as vendas do estado inteiro.** Por exemplo, todo pedido de cliente paulista sem campanha paga vai para o PDV de São Paulo. O banco não tem cidade.

## Onde aparece

- `marts.dim_pdv`: a loja, com endereço, latitude e longitude exatas, link do mapa, nível e fonte. Tem geography_key para ligar aos pedidos.
- `marts.mart_pdv_monthly`: vendas, unidades, receita e o produto mais vendido, por PDV e mês.
- O painel mostra a origem "PDV físico" na aba Vendas.
- `raw_retail.stock_moves` (gerador): entradas de estoque por loja e produto: abertura, reposição semanal (cobertura de 6 semanas, prazo de 2 a 9 dias, 7 a 14 no exterior) e transferência de emergência.
- `marts.fct_pdv_daily`: por loja e dia, estoque inicial e final, recebido, vendido, devolvido, pedidos pagos e estornados. O teste `assert_pdv_stock_reconciles` confere que o estoque fecha.
- A aba **Lojas físicas** (`dashboard/lojas.js`, dados em `dashboard/data/pdv.json`) tem:
  - o mapa como palco, plano e genérico (só terra, água e fronteiras, zoom máximo 6,5), com os KPIs da rede em vidro: receita, vendas, estoque restante, sell-out e estorno;
  - sem clique, bolhas pela receita ou pelas vendas (filtro), desenhadas na GPU e presas ao mapa; um clique solto no mapa baixa a câmera (contra-plongée) e as bolhas sobem como colunas 3D; outro clique solto volta;
  - o clique numa loja abre o painel: loja 3D em estilo corporativo, receita, vendas, ticket, estoque com cobertura, sell-out, estorno, receita acumulada e estoque em dois gráficos separados, produto mais vendido e a referência do lugar;
  - o replay do período (1 dia, 1 semana ou 1 mês por segundo): os valores crescem de forma contínua entre os dias, cada venda solta uma onda fina na loja e o ranking troca de posição deslizando.
  - Filtros: métrica (receita, vendas), região (todas, Brasil, exterior) e período (mês, trimestre, ano, datas).
- Taxas: sell-out = unidades vendidas ÷ (estoque inicial + recebido); estorno = pedidos estornados ÷ (pagos + estornados).
- Desempenho: um único laço de animação, que para sozinho quando nada se move; somas acumuladas calculadas uma vez; mapa atualizado no máximo 30 vezes por segundo, textos 8 e ranking 3; a loja 3D só redesenha quando algo muda. Medido: 57 quadros por segundo no replay, nenhum quadro acima de 50 ms.
- Mapa: MapLibre GL sobre OpenFreeMap (dados OpenStreetMap), sem chave. Loja 3D: Three.js (provisória, até chegar a API de modelos 3D). Recorte de satélite: Esri World Imagery, com crédito.
