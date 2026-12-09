Lista de canais: azulejo com o logo, nome, barra e valor, em ordem decrescente.

- Classes `lt-bars` e `lt-bar-row`; o logo usa `lt-logo-tile` em 32px, com ícone Phosphor monocromático.
- A barra (`lt-bar-track`) é proporcional ao maior valor do grupo. Com duas partes (cliente novo e recorrente), ela empilha `data-1` e `data-2`, com 2px de folga e legenda acima.
- Grandezas diferentes (pedidos e contratos) nunca dividem a mesma escala: cada uma vira um grupo com subtítulo `caption-1`.
- O valor vai em `num-m`, alinhado à direita.
