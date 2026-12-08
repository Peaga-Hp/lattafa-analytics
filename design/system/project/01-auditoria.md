# Auditoria das referências

Cores medidas nas imagens (agrupamento de pixels em 10 tons, depois os pixels mais saturados), formas e medidas estimadas pela proporção da tela. As imagens ficam guardadas fora do repositório.

## 1. Channel Analytics (cinza grafite com brilho laranja)

| O que tem | Medida | O que levamos |
|---|---|---|
| Fundo | grafite `#1C1B1D` e taupe `#766765`, com luz laranja `#C75319` (4% da tela) vindo de trás da foto | As manchas de luz ambiente (`glow-peach`, `glow-rose`) |
| Janela | flutua sobre um fundo mais escuro, cantos de ~32px | `lt-window`, `radius-xl` |
| Trilho | preto, estreito (~60px), marca no topo, sino e ajustes embaixo | Trilho `chrome` com o logo no topo |
| Cartão principal | foto recortada que vaza a borda de cima; título grande | Foto do frasco vazando o cartão |
| Faixa de KPIs | vidro claro sobre a foto, 4 números grandes e leves, rótulo com ícone | `lt-glass--clear` com quatro KPIs |
| Gráfico | duas linhas suaves, cápsula vertical no mês em foco, pílula preta com o valor | Cápsula e `lt-pill-value` |
| Lista | cada linha é um azulejo arredondado com miniatura | `lt-row` |

**Deixamos de fora:** texto cinza sobre cinza (não passa contraste), linha amarelo-limão, quatro cores de bolinha sem significado.

## 2. Finanças âmbar (espresso com laranja)

| O que tem | Medida | O que levamos |
|---|---|---|
| Fundo | espresso `#120B07` a `#392618` | O tema escuro Espresso (`canvas` escuro `#120C09`) |
| Destaque | laranja `#D87830`, um só, num cartão e no botão principal | Um único tom de ênfase por tela (no nosso caso, rosa) |
| Positivo | verde em variação e na barra destacada | `status-good` só em variação e status |
| Gráfico de área | linha com preenchimento em degradê até transparente | Área de 28% a 0% |
| Tooltip | pílula branca com data e valor | `lt-tip` |
| Barras | escuras, uma em destaque com valor numa pílula | Barras em `data-muted` e uma em `rose-500` |
| Período | controle segmentado em pílula (1 ano, 6 meses...) | `lt-seg` |

**Deixamos de fora:** brilho forte na barra destacada, verde e laranja disputando atenção, cartão de "convite" sem dado.

## 3. Aura Bank (azul-marinho)

| O que tem | Medida | O que levamos |
|---|---|---|
| Fundo | marinho `#0B0C18` a `#272D4C`, brilho azul `#4878D8` | Só a estrutura: o azul não entra |
| Janela | contorno fino e claro, como borda de vidro | Brilho de 1px (`glass-rim`) |
| Menu | lateral com rótulos, item ativo numa pílula de vidro | Item ativo destacado no trilho |
| Número | saldo grande e pesado no topo | `num-hero` |
| Lista | logo de cada marca num quadrado arredondado | `lt-logo-tile` para canal de mídia e pagamento |
| Ações | pílulas, só uma preenchida | Um botão principal por tela |

**Deixamos de fora:** o azul como cor da marca e os logos coloridos lado a lado.

## 4. Tela no estilo ChatGPT (roxo)

| O que tem | O que levamos |
|---|---|
| Liquid Glass literal: borda clara grossa, brilho interno, pílulas | O anel especular do `lt-glass` e o brilho em cima e embaixo de `shadow-glass` |
| Raio generoso em tudo | Os raios de 26 e 34px |
| Campo de busca em pílula | Busca como botão de vidro circular |

**Deixamos de fora:** roxo e azul (é o visual que mais parece feito por IA), vidro em todos os elementos (some a hierarquia) e o objeto 3D de banco de imagens.

## Lattafa: logo e site

- Logo: caligrafia árabe em forma de chama com o nome "Lattafa" em letra geométrica fina. Versões em preto e em dourado.
- Site (lattafabrasil.com, visto em 08/12/2026): fundo branco, creme `#F2E5CA`, dourado `#D1A647`, marrom `#594416`, quase preto `#171A1C`; fonte Avenir; títulos em caixa alta espaçada; fotos de frasco com âmbar, vinho, fumaça e pedra; botões em pílula.
- Levamos: o dourado só no logo (`brand-gold`), o calor âmbar nas luzes e no tema escuro, a letra fina e espaçada no wordmark, a fotografia de frasco como protagonista.
- Logo no painel: no topo do trilho escuro, em dourado. Enquanto não houver o arquivo vetorial, o nome aparece em letra (wordmark), sem redesenhar o símbolo.

## A cor pedida: branco com rosa, seguindo as três primeiras

As três primeiras referências dividem uma estrutura: base neutra, uma luz colorida difusa atrás do vidro, um único tom de ênfase e verde para o positivo. A tradução para o branco corporativo é:

- base `canvas` quase branca e quente;
- luz difusa rosa e pêssego (o laranja das referências 1 e 2, clareado);
- ênfase única em rosa (`rose-500`);
- verde só para status;
- o espresso da referência 2 como tema escuro.
