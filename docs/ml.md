# Modelos preditivos (subetapa 2.9)

> Projeto fictício, criado para portfólio. Os dados e os números descrevem uma Lattafa inventada e não representam a Lattafa Perfumes. O projeto não tem afiliação com a empresa.

O projeto tem três modelos. Os três erram menos que métodos simples, com folgas diferentes e limites que este documento declara. Os números são da execução de 08/12/2026, com dados de 01/12/2025 a 30/11/2026.

| Modelo | Pergunta | Resultado | Contra o quê | Notebook |
|---|---|---|---|---|
| Lead scoring | Que lead atender primeiro? | AUC 0,647; os 20% do topo ganham 1,9x a média | Taxa de ganho por origem: AUC 0,558 | [lead_scoring](../notebooks/lead_scoring.ipynb) |
| Previsão | Quanto vamos faturar em 3 meses? | Erro de 8,7% no teste com meses passados | Repetir o último mês: 10,5% | [forecast](../notebooks/forecast.ipynb) |
| Alertas | Que dia do e-commerce saiu do normal? | Erro de 11,7% um dia à frente | Mediana de 28 dias: 17,6% | [anomalies](../notebooks/anomalies.ipynb) |

**Aviso que vale para os três:** os dados são sintéticos. Os padrões que os modelos encontram foram programados no gerador. O que o projeto demonstra é o método, e não uma descoberta sobre o mercado.

## 1. Lead scoring

**Pergunta:** quando um lead vira MQL, qual é a chance de fechar contrato em até 120 dias?

### Método

- **Uma linha por lead que virou MQL** (`ml_lead_features`). Há 17.723; 11.652 já têm os 120 dias completos, e 761 deles ganharam (6,5%).
- **Só o que se sabia no MQL:** origem, tipo e número de lojas, região, tempo até o MQL, primeiro contato, atividades e respostas. Desconto, valor e vendedor do negócio ficam de fora.
- **Separação no tempo:** 8.144 leads mais antigos treinam; os 3.508 mais recentes (23/05 a 03/08/2026) testam.
- **Escolha dentro do treino,** andando no tempo, pelo menor *log loss*. O teste serve só para relatar.
- **Escolhido:** gradient boosting com árvores rasas e probabilidades recalibradas (Platt).

### Resultados no teste

| Modelo | AUC | PR-AUC | Brier | Lift dos 20% do topo |
|---|---|---|---|---|
| Taxa média (baseline) | 0,500 | 0,066 | 0,0613 | 0,96x |
| Taxa por origem (baseline) | 0,558 | 0,076 | 0,0613 | 1,39x |
| Regressão logística | 0,643 | 0,115 | 0,0602 | 1,78x |
| Gradient boosting + Platt | 0,647 | 0,117 | 0,0601 | 1,94x |

- Intervalo de 95% da AUC escolhida: 0,605 a 0,684.
- A logística e o boosting empatam. A diferença entre eles é menor que a incerteza.
- A regra do próprio gerador, aplicada no teste, chega a uma AUC de cerca de 0,65. O resto é acaso.
- **Calibração:** em cinco grupos iguais, o previsto vai de 3,0% a 12,6% e o observado, de 3,0% a 12,7%.

### Limites

- Parte dos desfechos do treino ainda não seria conhecida no início do teste: não há intervalo de carência entre os dois. Em uso real, haveria menos dados recentes.
- Os hiperparâmetros são valores conservadores fixos; não houve busca sistemática.
- Atender primeiro o score alto muda os dados futuros. O modelo precisaria de revisão periódica.

## 2. Previsão da Receita Mensal

**Pergunta:** quanto a empresa fatura de dezembro de 2026 a fevereiro de 2027, e qual é a chance de bater a meta?

### Método

| Parte | Como é calculada |
|---|---|
| E-commerce, no teste | Modelos de série diária contra dois métodos ingênuos; o escolhido é o ETS (suavização exponencial) |
| E-commerce, à frente | Mesmo mês do ano anterior, com faixa de pelo menos ±15% |
| B2B: carteira | Mensalidades que faltam, com 2,47% de chance de cancelamento por mês |
| B2B: negócios abertos | Chance da etapa, ajustada pelo lead score, e mês provável de fechamento |
| B2B: negócios que ainda não existem | O que esse grupo faturou nos meses passados |

São 10.000 cenários. A **meta do trimestre** é uma premissa, aprovada em 08/12/2026: os mesmos meses do ano anterior mais 10%.

### Teste com meses passados (*backtest*)

Em seis meses de partida (abril a setembro de 2026), cada método prevê três meses usando só o que se sabia até ali.

| Recorte | Método usado (WAPE) | Melhor alternativa simples (WAPE) |
|---|---|---|
| E-commerce | ETS: 13,0% | Repetir a última semana: 13,3% |
| B2B | Contrato a contrato: 2,7% | Repetir o último mês: 11,0% |
| Total | 8,7% | Repetir o último mês: 10,5% |

- O erro do total cresce com a distância: 5,7% um mês à frente, 9,2% dois e 10,9% três.
- O Prophet errou 17,9% no e-commerce, mais que os métodos ingênuos.
- A faixa de 80% conteve o real em 72% de 18 casos.

### Próximos três meses (R$ milhões)

| Período | Pessimista (p10) | Base (p50) | Otimista (p90) | Meta | Chance de bater |
|---|---|---|---|---|---|
| Dez/2026 | 5,84 | 6,58 | 7,49 | 7,08 | 24% |
| Jan/2027 | 4,03 | 4,38 | 4,81 | 4,01 | 91% |
| Fev/2027 | 3,96 | 4,39 | 4,91 | 3,81 | 97% |
| Trimestre | 14,09 | 15,37 | 16,89 | 14,89 | 67% |

A chance do trimestre depende da meta: 97% sem crescimento, 87% com 5%, 67% com 10% e 43% com 15%.

### Limites

- **O erro de 8,7% não mede a previsão de dezembro a fevereiro.** O e-commerce desses meses usa o mesmo mês do ano anterior, e com um ano de dados essa escolha não pode ser testada.
- O modelo diário sozinho daria R$ 3,6 milhões de e-commerce em janeiro, contra R$ 1,9 milhão do ano anterior: ele nunca viu um ano virar.
- O ETS foi escolhido no mesmo backtest que relata o erro, o que favorece um pouco o resultado.
- A largura da faixa no backtest usa os erros dos outros meses de partida, inclusive posteriores.
- A chance de cancelamento é igual para todo contrato, e não há dados de inadimplência.
- O backtest do B2B não usa o lead score, que não existiria naquelas datas.

## 3. Alertas na receita diária do e-commerce

**Pergunta:** em que dias a receita saiu do que se esperava na véspera?

### Método

- Cada dia é previsto um dia antes, com o calendário e a receita dos dias anteriores.
- O modelo é treinado de novo a cada 7 dias, com histórico crescente. As primeiras 8 semanas só ensinam.
- A previsão soma o nível dos últimos 14 dias, o efeito do calendário e parte do erro de ontem.
- A faixa é de 95%, medida pelos erros anteriores àquele dia.
- Severidade pelo desvio: baixa (acima de 1,96 desvio-padrão), média (acima de 3) e alta (acima de 4).

### Resultados

| Método | WAPE um dia à frente |
|---|---|
| Mesmo dia da semana anterior (baseline) | 19,6% |
| Mediana dos últimos 28 dias (baseline) | 17,6% |
| Calendário e nível recente | 13,9% |
| Calendário, nível recente e erro de ontem | 11,7% |

- 309 dias julgados; 22 alertas em 18 episódios: 13 baixos, 5 médios e 4 altos.
- A faixa conteve 92,9% dos dias, um pouco menos que os 95% prometidos.
- Faixa típica: de 23% abaixo a 30% acima do esperado.

### Limites

- **O erro de ontem entrou depois de ver o resultado.** A primeira versão não apontava a falha de pagamento. A mudança foi mantida porque reduz o erro em todos os dias.
- O método foi escolhido pelo erro nos mesmos dias que ele julga.
- Só quedas grandes passam da faixa.
- Uma piora lenta, ao longo de semanas, não é detectada.

## 4. Os eventos escondidos nos dados

O gerador colocou quatro eventos que nenhum modelo conhece. Não há coluna nem marcação que os identifique ([shocks.md](shocks.md)). A conferência abaixo foi feita depois de os modelos rodarem.

| Evento | Quando | O que se viu |
|---|---|---|
| Instabilidade no pagamento | 10 e 11/02/2026 | Alerta médio no dia 10; o dia 11 não alerta. Na soma dos dois dias, receita 15% abaixo do esperado |
| Campanha viral | 20 a 24/04/2026 | Alerta alto no dia 20 (+173%), o maior desvio do ano; depois o modelo se ajusta |
| Falta do perfume mais vendido | 06 a 19/07/2026 | Sem alerta: os clientes compraram outros e o total quase não mudou (+1%) |
| Queda de qualidade dos leads do LinkedIn | 27/04 a 26/05/2026 | Nenhum modelo alerta. Na investigação, a taxa de lead para MQL cai de 40,6% para 9,7%, com as outras origens estáveis em 40% |

O que isso ensina:

- **Receita diária é um termômetro fraco para falha de pagamento.** A taxa de aprovação seria mais direta; hoje ela não é monitorada.
- **Total estável pode esconder problema.** A falta de um produto e a queda de uma fonte de leads só aparecem no recorte certo.
- Em meses, um choque de poucos dias se dilui: a previsão feita no começo de abril errou só 4% o total daquele mês, apesar da campanha viral.

## 5. A Black Friday sem histórico

Os dados começam em dezembro de 2025, depois da Black Friday daquele ano. Os modelos viram uma única Black Friday, a de 27/11/2026, no último mês.

- **Previsão:** partindo de setembro, o e-commerce de novembro saiu 27% abaixo do real, e o total, 18% abaixo.
- **Alertas:** a semana inteira dispara (24 a 27/11), marcada como "sem histórico". O dia 28 aparece como queda forte, porque o modelo ainda esperava o embalo da véspera.
- **Como usar:** um evento sem histórico precisa entrar por premissa do negócio. Fingir que o modelo o prevê seria o erro.

## 6. Como reproduzir

```
make setup
make all
make notebooks
```

`make all` gera os dados, carrega, roda o dbt, treina os três modelos e monta as tabelas finais. As métricas de cada execução ficam em `ml.model_runs`.
