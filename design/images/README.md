# Imagens do painel

Três tipos de imagem, cada um com uma origem e um responsável. Os arquivos recebidos ficam em `_local/images/` (fora do Git) até a decisão da publicação.

| Tipo | Origem | Quem faz |
|---|---|---|
| Produtos | fotos reais dos frascos | o dono do projeto envia; o Claude audita e trata |
| Vendedores | retratos fotorrealistas gerados por IA | o dono do projeto gera com os roteiros abaixo; o Claude audita e trata |
| Canais, pagamentos e marketplaces | ícones da biblioteca Phosphor (licença MIT) | o Claude, sem precisar de arquivo |

## 1. Produtos

**Como enviar**

- Um arquivo por produto, com o SKU no nome: `LTF-EDP-001.png`.
- De preferência PNG sem fundo. Fundo branco liso também serve: o recorte é feito aqui.
- Vista de frente, frasco inteiro, sem mão, sem marca-d'água, sem texto por cima.
- No mínimo 1000px de altura.
- Fotos do site oficial têm direito autoral da marca. Por isso ficam fora do repositório público até a decisão da publicação, como o logo.

**O que a auditoria confere**, foto por foto:

1. É o produto certo (rótulo e frasco batem com o nome do SKU).
2. Resolução, enquadramento e se o frasco está inteiro.
3. Fundo transparente ou branco liso; marca-d'água ou texto.
4. Coerência entre as fotos: mesma vista, luz parecida, proporção.

Depois da auditoria, as fotos aprovadas são recortadas, alinhadas pela base, redimensionadas e convertidas para WebP. Fundo branco liso sai com Pillow, que já está instalado. Fundo complexo pede uma ferramenta de recorte por IA rodando no computador (cerca de 170 MB); isso só é instalado com a sua autorização.

**Lista** (ordem de receita no ano; os 10 primeiros são os mínimos para os destaques):

| # | SKU | Produto | Observação |
|---|---|---|---|
| 1 | LTF-EDP-001 | Khamrah | destaque |
| 2 | LTF-EDP-013 | Yara | destaque |
| 3 | LTF-EDP-003 | Asad | destaque |
| 4 | LTF-PRM-001 | Queen of Arabia | destaque |
| 5 | LTF-EDP-016 | Fakhar Rose | destaque |
| 6 | LTF-EDP-008 | Al Noble Ameer | destaque |
| 7 | LTF-KIT-003 | Al Qiam Gold Set 3 pieces | kit: foto do conjunto |
| 8 | LTF-EDP-023 | Atheeri | |
| 9 | LTF-EDP-022 | Afeef | |
| 10 | LTF-EDP-019 | Musamam White Intense | |
| 11 | LTF-KIT-002 | Pride Gift Set 5x20 ml | kit: foto do conjunto |
| 12 | LTF-EDP-017 | Eclaire | |
| 13 | LTF-EDP-014 | Yara Tous | |
| 14 | LTF-EDP-004 | Asad Bourbon | |
| 15 | LTF-PRM-003 | Tharwah Gold | |
| 16 | LTF-EDP-021 | Raneen | |
| 17 | LTF-EDP-015 | Yara Elixir | |
| 18 | LTF-EDP-007 | Fakhar Black | |
| 19 | LTF-EDP-005 | Asad Zanzibar | |
| 20 | LTF-PRM-004 | Al Dana | |
| 21 | LTF-EDP-011 | The Kingdom | |
| 22 | LTF-EDP-009 | Wazeer Al Noble | |
| 23 | LTF-EDP-012 | Hayaati | |
| 24 | LTF-EDP-018 | Ameerat Al Arab | |
| 25 | LTF-BDY-001 | Yara Body Mist | |
| 26 | LTF-BDY-004 | Angham Body Mist | |
| 27 | LTF-KIT-001 | Badee Al Oud Collection 5x5 ml | kit: foto do conjunto |
| 28 | LTF-BDY-005 | Khamrah Body Spray | |
| 29 | LTF-EDP-020 | Victoria | |
| 30 | LTF-BDY-002 | Eclaire Body Mist | |
| 31 | LTF-EDP-024 | Ana Abiyedh Rouge | |
| 32 | LTF-EDP-002 | Khamrah Qahwa | |
| 33 | LTF-BDY-003 | Haya Body Mist | |
| 34 | LTF-EDP-010 | Oud for Glory | |
| 35 | LTF-PRM-002 | Nebras | |
| 36 | LTF-EDP-006 | Asad Elixir | |
| 37 | LTF-BDY-006 | Asad Bourbon Deodorant | |
| 38 | LTF-DEC-001 | Khamrah Decant 2 ml | decant: usa a foto do Khamrah |
| 39 | LTF-DEC-003 | Asad Decant 2 ml | decant: usa a foto do Asad |
| 40 | LTF-DEC-002 | Yara Decant 2 ml | decant: usa a foto da Yara |

## 2. Vendedores (retratos gerados por IA)

São 21 pessoas, porque duas saíram durante o ano e continuam nos dados. Todas são fictícias. O painel diz que os retratos foram gerados por IA.

**Ferramenta.** Qualquer gerador de imagem com cota gratuita e qualidade fotorrealista, como o Gemini ou o Microsoft Designer (as cotas mudam com o tempo). Você cria a conta e gera; o Claude não entra em contas.

**Como manter todos coerentes**

1. Use sempre o mesmo texto-base, trocando só a linha da pessoa.
2. Gere a primeira pessoa, escolha a melhor e, nas seguintes, anexe essa imagem pedindo "same lighting, background, framing and photo style as the reference" (se a ferramenta aceitar imagem de referência).
3. Gere de 2 a 4 opções por pessoa e salve só a escolhida, com o nome do arquivo da tabela.

**Texto-base** (em inglês, que os geradores entendem melhor):

```
Photorealistic corporate headshot photograph of [PESSOA].
Shoulders-up portrait, centered, looking at the camera with a calm, friendly expression.
Soft natural window light from the left, gentle shadows, warm neutral beige seamless studio background.
Shot on an 85mm lens at f/2.8, shallow depth of field, natural skin texture, true-to-life colors.
Square 1:1 image. No text, no logos, no watermark, no hands in frame, no jewelry with brand marks.
```

**Linha de cada pessoa** (troque `[PESSOA]` por ela):

| Arquivo | Nome | Cargo | [PESSOA] |
|---|---|---|---|
| seller-01.jpg | Vitor Hugo Correia Sampaio | gerente | a 44-year-old Brazilian man with light brown skin, short salt-and-pepper hair and a trimmed beard, wearing a navy blazer over a white shirt |
| seller-02.jpg | Isabelly Pires | closer (saiu) | a 31-year-old Brazilian woman with fair skin and long straight dark brown hair, wearing a cream silk blouse |
| seller-03.jpg | Rael da Mota Pereira | SDR | a 27-year-old Brazilian man with dark brown skin and short black curly hair, wearing a light gray knit polo |
| seller-04.jpg | Diego da Paz Costela | closer | a 36-year-old Brazilian man with olive skin, short dark wavy hair and stubble, wearing a charcoal blazer over a black t-shirt |
| seller-05.jpg | Rhavi Fonseca da Cruz | closer | a 33-year-old Brazilian man with medium brown skin and a short fade haircut, wearing a white oxford shirt |
| seller-06.jpg | Maria Vitória Costa Aragão | SDR (saiu) | a 25-year-old Brazilian woman with light brown skin and shoulder-length wavy dark hair, wearing a dusty pink blouse |
| seller-07.jpg | Ana Laura da Luz | SDR | a 26-year-old Brazilian woman with fair skin, freckles and a light brown ponytail, wearing a beige blazer |
| seller-08.jpg | Aylla Barbosa Sampaio | SDR | a 28-year-old Brazilian woman with dark brown skin and voluminous natural curly hair, wearing a white blouse |
| seller-09.jpg | Sarah Gonçalves Casa Grande | closer | a 34-year-old Brazilian woman with medium skin and a sleek dark bob haircut, wearing a black blazer |
| seller-10.jpg | Rebeca Fonseca | closer | a 32-year-old Brazilian woman with light brown skin and long dark wavy hair, wearing a camel-colored blazer |
| seller-11.jpg | Cauã Sales Teixeira | SDR | a 24-year-old Brazilian man with tan skin and short straight black hair, wearing a navy crew-neck sweater |
| seller-12.jpg | Yuri da Luz Leão | closer | a 35-year-old Brazilian man with fair skin, short light brown hair and glasses, wearing a light blue shirt |
| seller-13.jpg | Bento Souza Vargas | SDR | a 26-year-old Brazilian man with fair skin and medium-length blond wavy hair, wearing an olive overshirt |
| seller-14.jpg | Ravy Mendonça Pacheco | SDR | a 25-year-old Brazilian man with dark brown skin and short twists, wearing a white t-shirt under a gray blazer |
| seller-15.jpg | Clarice Costela Pires | SDR | a 27-year-old Brazilian woman with olive skin and dark straight hair tied in a low bun, wearing a sage green blouse |
| seller-16.jpg | Clarice Lopes | closer | a 38-year-old Brazilian woman with medium brown skin and short curly dark hair, wearing a burgundy blazer |
| seller-17.jpg | Hellena Costela | SDR | a 24-year-old Brazilian woman with fair skin and long straight auburn hair, wearing a white knit top |
| seller-18.jpg | Zoe Lopes Silveira | SDR | a 23-year-old Brazilian woman with light brown skin and curly shoulder-length hair, wearing a lilac blouse |
| seller-19.jpg | Lucca Almeida Nunes | closer | a 30-year-old Brazilian man with tan skin, short dark hair and a neat beard, wearing a dark green blazer |
| seller-20.jpg | Fernanda Pires da Rosa | SDR | a 29-year-old Brazilian woman with dark brown skin and long box braids, wearing a cream blazer |
| seller-21.jpg | Davi Miguel Nunes | closer | a 28-year-old Brazilian man with fair skin and short curly brown hair, wearing a navy shirt |

**O que a auditoria confere:** rosto natural (olhos, dentes, orelhas, cabelo sem defeito), mesma luz e mesmo fundo em todos, enquadramento igual, nada de texto ou logo, e nenhuma semelhança evidente com pessoa real. Depois: recorte quadrado centrado no rosto, 512 x 512, WebP.

## 3. Ícones

Feitos aqui, com a biblioteca Phosphor em traço regular e na cor `ink`, dentro do quadrado arredondado `lt-logo-tile`.

| Grupo | Itens da base | Ícone |
|---|---|---|
| Mídia paga | Google Search, Google Shopping, Google Search B2B | logo do Google |
| | Meta Ads | logo da Meta |
| | TikTok Ads | logo do TikTok |
| | LinkedIn Ads | logo do LinkedIn |
| | Afiliados | ícone de rede |
| | Influenciadores | ícone de estrela com pessoa |
| | Feiras | ícone de estande |
| PDV físico | Venda no balcão de uma loja física (pedido sem campanha paga) | ícone de alfinete de mapa (`ph-map-pin`) |
| Pagamento | Cartão, Pix, boleto | cartão, logo do Pix, código de barras |
| Marketplaces | não existem nos dados hoje | entram se o documento de conteúdo pedir, o que muda o gerador e o dbt |
