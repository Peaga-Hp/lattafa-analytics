Mapa das lojas físicas: um cartão `lt-map` com o mapa (MapLibre GL sobre OpenFreeMap, sem chave) ocupando tudo.

- O estilo do mapa é recolorido com os tokens: terra `surface-solid`, parques `surface-sunken`, ruas `glow-sand`, água `data-2` a 22% e textos `ink-tertiary`. Segue o tema.
- Cada loja é um `lt-map-pin`: círculo `rose-600` com anel `surface-solid`. O diâmetro vai de 10 a 26px pela raiz da receita do período.
- A loja escolhida (`is-on`) fica `inverse`, com anel `rose-500` e um pulso; o rótulo de vidro aparece no hover e na escolhida.
- Ao escolher, o mapa voa até a loja (zoom 16,6, inclinação 62°) e os prédios sobem em 3D (`fill-extrusion` em `glow-sand`). "Ver todas" volta ao enquadramento de todos os pinos.
- Legenda e botões flutuam em vidro (`lt-glass`); os controles de zoom usam `material-thick`. O crédito do mapa fica sempre visível.
