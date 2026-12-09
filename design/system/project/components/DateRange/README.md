Intervalo de datas: uma pílula de vidro que abre um calendário no estilo do iOS, ao lado do controle segmentado de período.

- **Pílula** `lt-date-range` com o botão `lt-date-range__btn lt-glass`: ícone `ph-calendar-blank`, o período em texto curto ("3 a 20 out 2026") e uma seta que gira ao abrir. Sem recorte personalizado, mostra "Escolher datas".
- `.is-on` quando o recorte personalizado vale: ícone rosa e texto em `ink` peso 600. `.is-open` enquanto o calendário está aberto.
- **Calendário** `lt-cal lt-material--thick`: cartão de 308 px, raio `radius-lg`, sombra `shadow-float`. Abre com uma mola curta (`ease-spring`).
  - Cabeçalho: mês e ano em 17 px peso 600, setas rosa para trocar de mês. As setas se apagam no limite dos dados.
  - Grade de 7 colunas, de domingo a sábado, com dias em círculos de 34 px. Os dias fora do período dos dados ficam apagados e não respondem.
  - Primeiro toque marca o início, o segundo o fim. Tocar num dia antes do início recomeça a escolha. Com o mouse, o intervalo se desenha enquanto você passa sobre os dias.
  - As pontas ficam em círculo `rose-600` com texto `on-rose`. Os dias entre elas ficam numa faixa `rose-100`, arredondada no começo e no fim de cada semana.
  - Rodapé: quantos dias foram escolhidos e o botão `lt-btn--primary lt-btn--small` "Aplicar". Clicar fora ou apertar Esc fecha o calendário sem aplicar.
- No painel: `App.dateRange(rótulo, ligado)` desenha a pílula e `App.bindDateRange(raiz, de, até, aoAplicar)` liga o calendário. Aplicar liga o segmento "Personalizado".

Rolagem (`lt-scroll`), no mesmo cartão: o indicador fino do iOS, uma pílula de 6 px na cor do texto a 30%, sem trilho. Ele aparece ao passar o mouse ou rolar e some depois. Vale para a página inteira, para listas HTML e, com o mesmo desenho, para o controle de rolagem dos gráficos ECharts.
