# Lattafa Analytics

> **Projeto fictício de portfólio, apenas inspirado na Lattafa e sem afiliação com a Lattafa Perfumes.** Nomes e preços de referência dos produtos são públicos; vendas, clientes, pessoas, operação e números desta Lattafa são inventados e não representam a empresa real. O logo e as fotos de produto pertencem à Lattafa Perfumes e aparecem só como referência visual; os retratos da equipe foram gerados por IA.

[English version](README.en.md)

Pipeline de dados de ponta a ponta para uma casa de perfumaria com dois negócios. O primeiro é o e-commerce (B2C). O segundo são contratos mensais com lojistas (B2B).

O caminho dos dados é este:

1. Dados sintéticos, calibrados com o mercado real.
2. Banco Postgres no Supabase.
3. Modelagem no dbt, num modelo estrela.
4. Modelos preditivos.
5. Dashboard em HTML.

## Arquitetura

```mermaid
flowchart LR
    gen["Gerador em Python"] --> raw[("7 fontes brutas")]
    raw --> stg["staging<br/>limpeza"]
    stg --> int["intermediate<br/>cruzamento"]
    int --> marts[("esquema estrela<br/>9 dimensões, 12 fatos")]
    stg --> marts
    marts --> ml["modelos preditivos"]
    ml --> final[("marts finais")]
    marts -.-> dash["dashboard"]
    final -.-> dash
```

As setas tracejadas ainda não foram construídas. Linhagem, modelo estrela e matriz de barramento estão em [docs/architecture.md](docs/architecture.md), e as fórmulas das métricas, em [docs/metrics.md](docs/metrics.md). Métodos, resultados e limites dos três modelos estão em [docs/ml.md](docs/ml.md). O lead scoring está narrado em [notebooks/lead_scoring.ipynb](notebooks/lead_scoring.ipynb), a previsão de receita, em [notebooks/forecast.ipynb](notebooks/forecast.ipynb), e os alertas, em [notebooks/anomalies.ipynb](notebooks/anomalies.ipynb).

## Status

Em construção. O case completo chega com a v1.

| Etapa | Conteúdo | Situação |
|---|---|---|
| 0 | Geração dos dados sintéticos | concluída |
| 1 | Modelagem e arquitetura (Supabase, dbt) | concluída |
| 2 | Refinamento e modelos preditivos | em andamento |
| 3 | Design system e dashboard | a fazer |

## Estrutura

```
generator/   Etapa 0: config.yaml, simulação, choques, sujeiras, dados reais
loader/      Etapa 1: DDL e carga no Supabase
dbt/         Etapas 1 e 2: staging, intermediate, marts, testes
ml/          Etapa 2: lead scoring, previsão e alertas
design/      Etapa 3: tokens do design system
export/      Etapa 3: marts para o JSON do dashboard
dashboard/   Etapa 3: páginas do dashboard
docs/        premissas, auditoria, contrato de dados, limpeza, métricas
scripts/     utilitários do ambiente
```

## Como rodar

Requisitos: Python 3.13, Git e GNU Make. No Windows, o Make se instala com `winget install ezwinports.make`.

```
make setup   # cria o .venv e instala as dependências fixadas
make check   # confere o Python, os pacotes, o config do gerador e o contrato de dados
make contract  # refaz docs/data_contract.md a partir de generator/contract.yaml
make fetch-ptax  # atualiza a cópia da PTAX em generator/real_data/ (precisa de internet)
make test      # roda os testes do gerador em escala de amostra
```

Com um Postgres (Supabase) configurado no `.env`, a partir do modelo `.env.example`:

```
make all        # o caminho inteiro, do banco vazio: gera, carrega, dbt, modelos e marts finais
make generate   # só gera os dados em data/raw
make load       # só carrega as fontes brutas
make dbt-build  # seeds, modelos e testes (depois que os modelos já rodaram uma vez)
make dbt-docs   # catálogo e linhagem interativa
```

O projeto custa R$ 0: usa o Supabase Free, o GitHub Actions e o GitHub Pages.

## Licença

O código e os dados sintéticos estão sob a licença MIT. A marca Lattafa pertence à Lattafa Perfumes e não está coberta por essa licença.
