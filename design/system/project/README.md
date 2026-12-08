Vidro claro sobre luz quente. O painel da Lattafa Analytics segue a linguagem do iOS (materiais translúcidos, Liquid Glass na navegação, cantos concêntricos, tipografia San Francisco) sobre um branco corporativo com toques de rosa. O modo escuro, Espresso, traduz a paleta marrom e âmbar das referências.

## Princípios

1. **Um número responde à página.** Cada tela abre com uma pergunta, uma conclusão escrita com verbo e número (`body`) e um número herói (`num-hero` ou `num-xl`). Todo o resto é contexto.
2. **Duas camadas, como na Apple.** Conteúdo fica em materiais (`material-regular`, `material-thick`). Navegação e controles flutuam em Liquid Glass (`glass-regular`, `glass-clear`, `chrome`). Nunca ponha Liquid Glass num cartão de conteúdo.
3. **Branco primeiro, rosa com moderação.** O chão é `canvas` com três manchas de luz (`glow-rose`, `glow-peach`, `glow-sand`). O rosa sólido (`rose-500`, `rose-600`) aparece no máximo em três lugares por tela: item ativo, destaque do gráfico e um selo.
4. **Uma âncora escura.** O trilho de navegação é `chrome`, escuro mesmo no tema claro. É ali que mora o logo da Lattafa, no dourado `brand-gold`.
5. **Imagem real é protagonista.** Produto, pessoa e canal aparecem com foto ou logo, nunca com ilustração genérica. Enquanto a imagem não existe, use `lt-slot` dizendo o que entra.
6. **Cor tem papel, não enfeite.** Cada cor tem um uso escrito no token. Status nunca vai em gráfico; dourado nunca vai em dado.

## Cor

- Fundo da página: `canvas` com a classe `lt-ambient` (manchas desfocadas a 90px). Não ponha texto direto no `canvas`: sempre sobre um material.
- Texto: `ink` para títulos e números, `ink-secondary` para rótulos, eixos e frases de apoio. `ink-tertiary` só para texto não essencial com 15px ou mais.
- Ênfase: `rose-600` em texto e no botão de ênfase (`on-rose` por cima); `rose-500` em pontos, linhas e barras em destaque; `rose-100` e `rose-50` em fundos de seleção.
- Botão principal e pílula de valor: `inverse` com `on-inverse`.
- Status de meta: `status-good`, `status-warn`, `status-bad` com os fundos `-bg`. Sempre com ícone e palavra (classe `lt-badge`). O vermelho fica perto do rosa: por isso nunca aparece sem o ícone de X e a palavra.
- Logo: `brand-gold` só no logo, sobre `chrome`. Nada mais usa dourado.
- Tema escuro Espresso: os mesmos nomes de token; o `chrome` vira um vidro claro sobre o marrom.

## Tipografia

- Família: San Francisco nos aparelhos Apple (`-apple-system`), Inter em todos os outros, carregada do Google Fonts com eixo de tamanho óptico. SF Pro não pode ser servida pela web, então a pilha `display` e `text` cai em Inter no Windows e no Android.
- Escala: a de Dynamic Type do iOS, no tamanho padrão. `large-title` 34/41 para o título da página, `title-1` a `title-3` para cartões, `headline` e `body` 17/22, `subhead` 15/20 como texto padrão do painel no desktop, `footnote` 13/18 para rótulos, `caption-1` 12/16 para eixos e `caption-2` 11/13 como mínimo absoluto.
- Números: `num-hero`, `num-xl`, `num-l`, `num-m`, sempre com a classe `lt-num` (algarismos tabulares e alinhados). Valores em lista alinham à direita.
- Pesos: 400, 500, 600 e 700. Nada de pesos finos em texto (regra da Apple); o 300 só no wordmark.
- Formato de número: português, R$ antes do valor, "mi" e "mil" por extenso curto (R$ 58,2 mi, R$ 392 mil), vírgula decimal, uma casa em milhões.

## Forma e espaço

- Raios concêntricos: o raio de dentro é o de fora menos o respiro. Janela `radius-xl` (34) com respiro de 8 guarda cartões `radius-lg` (26), que guardam peças `radius-md` (18). Miniaturas e logos usam `radius-sm` (12); selos `radius-xs` (8); botões e controles `radius-pill`.
- Grade de 12 colunas, vão `space-4` (16). Cartão comum com padding `space-5` (20); cartão principal com `space-6` (24). Janela a `space-10` (40) da borda no desktop.
- Área de toque mínima de 44px em todo botão e item do trilho.

## Materiais e elevação

- `lt-material` (com `material-regular`, `backdrop-regular` e `shadow-card`) em todo cartão de conteúdo. `lt-material--thick` quando houver tabela ou texto miúdo.
- `lt-glass` (com `glass-regular` e `shadow-glass`) no trilho, na barra do topo, no controle segmentado do cabeçalho e em popovers. A borda especular vem de um anel em gradiente na própria classe.
- `lt-glass--clear` só sobre foto. Se a foto for clara e o texto branco, ponha `glass-dim` (35%) por baixo.
- `lt-window` com `shadow-window` envolve a tela inteira, flutuando sobre o `canvas`.
- Com menos transparência pedida pelo sistema, todo material vira `surface-solid`. Com mais contraste, todo material ganha contorno de 1px em `ink-secondary`.

## Imagens e ícones

- Produto: foto do frasco em PNG sem fundo, que pode vazar a borda de cima do cartão principal (como a pessoa da referência 1). Nas listas, miniatura de 48 x 56 com `radius-sm`.
- Pessoas (SDRs e closers): retrato realista gerado por IA, recortado em círculo de 48px (`lt-avatar`) com anel `surface-solid`. Todas com a mesma luz e o mesmo fundo neutro. A legenda da página diz que são retratos gerados.
- Canais de mídia e formas de pagamento: logo da plataforma num quadrado arredondado (`lt-logo-tile`), em monocromático `ink`. Nunca o logo colorido de várias marcas lado a lado.
- Ícones: Phosphor, traço regular, 20 a 24px; preenchido só no selo de status. SF Symbols só pode ser usado em apps das plataformas Apple, por isso fica fora.
- Nenhuma imagem decorativa: sem render 3D, sem foto de banco de imagem, sem emoji.

## Gráficos

- Um destaque por gráfico em `rose-500`; o resto em `data-muted`. Mais de uma série: `data-1` a `data-6`, em ordem fixa, validadas para daltonismo e contraste nos dois temas.
- Linha de 2,5px com área em degradê de 28% a 0% da mesma cor. Barras com até 24px, ponta arredondada de 6px e base reta no zero.
- Grade horizontal em `separator`, zero em `ink-tertiary`, sem grade vertical em série de tempo. Eixos em `caption-1` com `ink-secondary`.
- O valor em foco vai numa pílula `lt-pill-value` (`inverse`). Hover mostra uma cápsula vertical suave sobre o mês (referência 1).
- Nunca dois eixos verticais. Nunca status dentro do gráfico.

## Movimento

- Curva `ease-ios` em tudo; `ease-spring` só no polegar do controle segmentado e na pílula de valor.
- `duration-fast` para hover, `duration-base` para troca de filtro, `duration-slow` para a entrada dos cartões e o desenho das linhas.
- Com movimento reduzido pedido pelo sistema, nada anima.

## Texto

- Português do Brasil, inglês como segunda língua. Frase curta com verbo e número: "O ano fechou com R$ 58,2 mi de receita e margem de 2,9%."
- Títulos em caixa normal, sem ponto final. Nada de "insights poderosos", "visão 360" ou exclamação.
- A linha de ficção aparece em toda página, no cabeçalho: "Lattafa fictícia, sem afiliação com a Lattafa Perfumes".

## Faça e não faça

| Faça | Não faça |
|---|---|
| Um número herói por tela | Uma grade de cartões iguais |
| Vidro na navegação, material no conteúdo | Vidro em tudo |
| Rosa em até três pontos | Rosa de fundo em cartões inteiros |
| Foto real do frasco e retrato gerado com a mesma luz | Ícone genérico no lugar do produto |
| Status com ícone, palavra e cor | Bolinha colorida sem texto |
| Dourado só no logo | Dourado em barra, linha ou número |
| Degradê só na luz ambiente e na área do gráfico | Degradê roxo e azul, brilho neon |

## Acessibilidade

- Texto com contraste mínimo de 4,5:1 sobre o material em que está, nos dois temas; números de 24px ou mais, 3:1. As notas de cada token dizem os pares conferidos.
- Foco visível: anel sólido de 2px em `focus`, afastado 2px.
- Nada depende só de cor: status com palavra, séries com legenda ou rótulo direto, e tabela equivalente para cada gráfico.
- Respeitar menos transparência, mais contraste e menos movimento do sistema (já previsto em `bundle.css`).
