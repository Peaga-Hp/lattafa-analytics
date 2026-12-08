# Fundamentos Apple

O que a Apple documenta e como cada regra vira token ou classe aqui. Lido nas diretrizes de interface da Apple em 08/12/2026.

## Liquid Glass e materiais

| Regra da Apple | Como aplicamos |
|---|---|
| Liquid Glass é a camada de navegação e controles, que flutua sobre o conteúdo | `lt-glass` no trilho, no cabeçalho, no controle segmentado e em popovers |
| Não usar Liquid Glass na camada de conteúdo; lá entram os materiais padrão | Cartões usam `lt-material` |
| Quatro materiais padrão: ultrafino, fino, regular e grosso; quanto mais grosso, melhor para texto miúdo | Dois bastam no painel: `material-regular` e `material-thick` |
| Variante regular para a maioria; variante clara só sobre fundo visualmente rico | `glass-regular` em geral; `glass-clear` só sobre foto |
| Sobre conteúdo claro, uma camada escura de 35% atrás do vidro claro | `glass-dim` |
| Usar o efeito com moderação; cor no vidro com moderação; cor de ação no fundo, não no ícone | No máximo um controle colorido por grupo (botão `lt-btn--rose`) |
| Formas concêntricas ao contêiner | Raios 34, 26, 18 e 12, cada um o de fora menos o respiro |
| Respeitar Reduzir Transparência, Aumentar Contraste e Reduzir Movimento | `prefers-reduced-transparency`, `prefers-contrast` e `prefers-reduced-motion` em `bundle.css` |

## Tipografia

Escala de Dynamic Type do iOS no tamanho padrão (peso, tamanho e entrelinha em pontos):

| Estilo | Peso | Tamanho | Entrelinha | Token |
|---|---|---|---|---|
| Large Title | Regular | 34 | 41 | `large-title` (em 700, versão enfatizada) |
| Title 1 | Regular | 28 | 34 | `title-1` |
| Title 2 | Regular | 22 | 28 | `title-2` |
| Title 3 | Regular | 20 | 25 | `title-3` |
| Headline | Semibold | 17 | 22 | `headline` |
| Body | Regular | 17 | 22 | `body` |
| Callout | Regular | 16 | 21 | `callout` |
| Subhead | Regular | 15 | 20 | `subhead` |
| Footnote | Regular | 13 | 18 | `footnote` |
| Caption 1 | Regular | 12 | 16 | `caption-1` |
| Caption 2 | Regular | 11 | 13 | `caption-2` |

- Mínimo de 11pt no iOS; evitar pesos finos.
- Os títulos aqui usam a versão enfatizada (negrito), como os painéis das referências.
- San Francisco não pode ser embutida fora das plataformas Apple. Por isso a pilha pede a fonte do sistema primeiro e cai em Inter, a alternativa gratuita mais próxima.

## Cores do sistema

As cores do iOS serviram de régua, não de paleta: o rosa da Apple (`#FF2D55`) é quente e saturado demais para texto em fundo branco. O nosso `rose-600` (`#C2325F`) mantém o tom e passa 5,4:1. Verde, laranja e vermelho de status também foram escurecidos para passar 4,5:1 como texto.

## Fontes

- [Materiais](https://developer.apple.com/design/human-interface-guidelines/materials)
- [Adotando o Liquid Glass](https://developer.apple.com/documentation/technologyoverviews/adopting-liquid-glass)
- [Tipografia](https://developer.apple.com/design/human-interface-guidelines/typography)
- [Cor](https://developer.apple.com/design/human-interface-guidelines/color)
