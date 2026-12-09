Como os gráficos se comportam: um destaque em rosa, o resto em tom neutro, zero marcado e o valor em foco numa pílula.

- Barras até 24px, ponta arredondada de 6px, base reta no zero; valores negativos descem do zero com a ponta arredondada embaixo.
- Linha de 2,5px com área em degradê (ver a tela-exemplo).
- Passar o mouse muda o destaque; a pílula `lt-pill-value` segue o mês.
- Mais de uma série: `data-1` a `data-6` em ordem fixa, com legenda.
- **Não faça:** dois eixos verticais, status dentro do gráfico, dourado em dado.
- Os gráficos finais serão em ECharts, com tema gerado destes tokens.
- Lista longa de barras (mais de 12 itens): todos os itens aparecem, sem "Outros". O gráfico mostra 12 por vez e rola com a roda do mouse ou arrastando, com o indicador de rolagem do iOS à direita: uma pílula de 6 px na cor do texto a 30%, sem trilho nem alças, que aparece ao passar o mouse ou rolar e some 1,2 s depois (o mesmo desenho do `lt-scroll`). A escala fica fixa durante a rolagem.
- Rótulo com miniatura: nome à esquerda e a foto de 28 px colada nas barras, numa coluna alinhada. A miniatura é quadrada, recortada do centro, com os cantos de 6 px já na imagem (`make thumbs`). Sem foto, um quadrado `rose-100` do mesmo tamanho.
