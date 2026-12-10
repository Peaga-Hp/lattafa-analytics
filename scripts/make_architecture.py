"""Renders docs/architecture.md (step 1.8): flow, layers, lineage, star schema and bus matrix.

Lineage comes from the ref() calls of the models and the star schema from scripts/make_marts.py, so the document cannot
drift from the code (tests/test_dbt_project.py checks it). It needs no database.

    python scripts/make_architecture.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import make_marts as marts  # noqa: E402
from loader import ddl  # noqa: E402

MODELS = ROOT / "dbt" / "models"
OUT = ROOT / "docs" / "architecture.md"

# area -> (facts, intermediate models that no mart reads yet)
AREAS = {
    "E-commerce (B2C)": (["fct_orders", "fct_order_items", "fct_payments", "fct_refunds"], []),
    "Comercial (B2B)": (["fct_leads", "fct_deal_stage_changes", "fct_activities", "fct_contracts", "fct_contract_months"], []),
    "Marketing e finanças": (["fct_marketing_spend", "fct_payroll", "fct_budget"], ["int_acquisition_costs"]),
}

DIM_LABELS = {
    "dim_date": "Data", "dim_channel": "Canal", "dim_geography": "Geografia", "dim_customer": "Cliente B2C",
    "dim_account": "Conta B2B", "dim_product_b2c": "Produto B2C", "dim_product_b2b": "Produto B2B",
    "dim_seller": "Vendedor", "dim_campaign": "Campanha",
}

QUESTIONS = [
    ("Quanto o e-commerce vendeu por dia, canal, UF ou produto?", "`fct_orders`, `fct_order_items`"),
    ("Quanto da venda voltou como estorno ou chargeback, e quando?", "`fct_refunds`"),
    ("Qual método de pagamento falha mais antes de aprovar?", "`fct_payments`"),
    ("Onde o funil B2B perde leads e quanto tempo cada etapa leva?", "`fct_leads`, `int_deal_stage_periods`"),
    ("Em que etapa cada negócio estava numa data passada?", "`int_deal_stage_periods`"),
    ("Que atividades antecedem um negócio ganho?", "`fct_activities`, `fct_deal_stage_changes`"),
    ("Quanto foi vendido em contratos e quanto é faturado por mês?", "`fct_contracts`, `fct_contract_months`"),
    ("Quanto custou cada canal e campanha?", "`fct_marketing_spend`"),
    ("Quanto custa o time, por área e mês?", "`fct_payroll`"),
    ("Quanto valor novo foi conquistado, e a que custo?", "`mart_acquisition_monthly`"),
    ("O negócio deu lucro no mês?", "`mart_admin_monthly`"),
    ("O realizado está acima ou abaixo da meta?", "`mart_kpi_targets`"),
    ("O time comercial bate a meta?", "`mart_seller_targets`"),
    ("O que se sabia de cada lead quando virou MQL?", "`ml_lead_features`"),
    ("Quanto da carteira B2B ainda falta faturar?", "`ml_contract_portfolio`"),
    ("Quanto a empresa deve faturar nos próximos meses?", "`mart_forecast`"),
    ("Em que dias o e-commerce saiu do esperado?", "`mart_daily_alerts`"),
    ("Quantos leads abertos há em cada faixa de score?", "`mart_open_leads_score`"),
]


def models() -> dict[str, list[str]]:
    """model name -> the models and seeds it reads with ref()."""
    return {p.stem: sorted(set(re.findall(r"ref\('([^']+)'\)", p.read_text(encoding="utf-8"))))
            for p in sorted(MODELS.rglob("*.sql"))}


def upstream(graph: dict, roots: list[str], closed: tuple = ()) -> list[tuple[str, str]]:
    edges, todo, seen = set(), list(roots), set()
    while todo:
        node = todo.pop()
        if node in seen or node in closed or node.startswith("stg_"):
            continue
        seen.add(node)
        for parent in graph.get(node, []):
            if parent.startswith(("stg_", "int_")):
                edges.add((parent, node))
                todo.append(parent)
    return sorted(edges)


def lineage(graph: dict, facts: list[str], extra: list[str]) -> list[str]:
    closed = ("int_orders_enriched", "int_deals_contracts") if extra else ()  # drawn in the other areas
    edges = upstream(graph, facts + extra, closed)
    return ["```mermaid", "flowchart LR", *[f"    {a} --> {b}" for a, b in edges], "```"]


def star(facts: list[str]) -> list[str]:
    lines = ["```mermaid", "erDiagram"]
    for fact in facts:
        for fk in marts.FACTS[fact][1]:
            lines.append(f'    {marts.dim_of(fact, fk)} ||--o{{ {fact} : "{fk}"')
    return lines + ["```"]


def metric_lineage(graph: dict, layer: str = "metrics") -> list[str]:
    marts_ = sorted(p.stem for p in (MODELS / layer).glob("*.sql"))
    edges = sorted((parent, m) for m in marts_ for parent in graph[m] if parent.startswith(("int_", "fct_", "mart_", "stg_")))
    return ["```mermaid", "flowchart LR", *[f"    {a} --> {b}" for a, b in edges], "```"]


def final_lineage(graph: dict) -> list[str]:
    """Final marts read the tables the Python models wrote (source ml) besides other models."""
    edges = set()
    for path in sorted(MODELS.rglob("*.sql")):
        tables = re.findall(r"source\('ml', '([^']+)'\)", path.read_text(encoding="utf-8"))
        edges |= {(f'ml_{t}["ml.{t}"]', path.stem) for t in tables}
        if tables:
            edges |= {(parent, path.stem) for parent in graph[path.stem] if parent.startswith(("mart_", "ml_"))}
    return ["```mermaid", "flowchart LR", *[f"    {a} --> {b}" for a, b in sorted(edges)], "```"]


def bus_matrix() -> list[str]:
    lines = ["| Fato | " + " | ".join(DIM_LABELS.values()) + " |", "|---|" + "---|" * len(DIM_LABELS)]
    for fact, (_, fks, _) in marts.FACTS.items():
        used = {marts.dim_of(fact, fk) for fk in fks}
        lines.append(f"| `{fact}` | " + " | ".join("✓" if d in used else "" for d in DIM_LABELS) + " |")
    return lines


def render() -> str:
    graph = models()
    tables = ddl.tables()
    sources = ddl.contract()["sources"]
    count = {layer: len(list((MODELS / layer).glob("*.sql"))) for layer in ("staging", "intermediate", "marts")}
    seeds = len(list((ROOT / "dbt" / "seeds").glob("*.csv")))

    out = [
        "# Arquitetura e modelo de dados (subetapa 1.8)",
        "",
        "<!-- Gerado por scripts/make_architecture.py. Não edite à mão: rode `make architecture`. -->",
        "",
        "> Projeto fictício, criado para portfólio. Os sistemas, os dados e os números descrevem uma Lattafa inventada "
        "e não representam a Lattafa Perfumes. O projeto não tem afiliação com a empresa.",
        "",
        "A empresa fictícia tem dois negócios: o e-commerce (B2C) e contratos mensais com lojistas (B2B). "
        "Os dados cobrem dezembro de 2025 a novembro de 2026.",
        "",
        "## O caminho dos dados",
        "",
        "```mermaid",
        "flowchart LR",
        '    gen["Gerador em Python<br/>dados sintéticos + PTAX real"] --> csv["CSV por tabela"]',
        '    csv -->|"loader: COPY"| raw[("raw_*<br/>como chegou")]',
        '    raw --> stg["staging<br/>limpeza"]',
        '    stg --> int["intermediate<br/>cruzamento das fontes"]',
        '    int --> marts[("marts<br/>esquema estrela")]',
        "    stg --> marts",
        '    seeds["seeds (ref)<br/>tabelas de apoio"] --> stg',
        "    seeds --> marts",
        '    marts --> mlin["entradas de ML"]',
        '    mlin --> ml[("ml<br/>lead scoring, previsão e alertas")]',
        '    ml --> final[("marts finais<br/>previsão, alertas, score")]',
        '    marts -.-> dash["Dashboard (Etapa 3)"]',
        "    final -.-> dash",
        "```",
        "",
        "As setas tracejadas ainda não foram construídas. O banco é um Postgres no Supabase; o CI repete o caminho num "
        "Postgres temporário do GitHub Actions, com 5% do volume.",
        "",
        "## Camadas",
        "",
        "| Camada | Onde | Objetos | Materialização | O que faz |",
        "|---|---|---|---|---|",
        f"| Fontes brutas | `raw_*` ({len(sources)} schemas) | {len(tables)} tabelas | tabela | Guarda o dado como o sistema de origem entregou, com as sujeiras |",
        f"| Apoio | `ref` | {seeds} seeds | tabela | UF e região, de-para, datas sazonais, alíquota |",
        f"| Staging | `staging` | {count['staging']} modelos | view | Um modelo por tabela: renomeia, tipa, padroniza o fuso e limpa |",
        f"| Intermediate | `intermediate` | {count['intermediate']} modelos | view | Cruza as fontes: câmbio, pedido, contrato, mídia, custo de aquisição |",
        f"| Marts | `marts` | {len(marts.DIMS)} dimensões e {len(marts.FACTS)} fatos | tabela | Esquema estrela para análise |",
        f"| Métricas | `marts` | {len(list((MODELS / 'metrics').glob('*.sql')))} marts | tabela | DRE de aquisição e administrativa, funil e metas; fórmulas em [metrics.md](metrics.md) |",
        f"| Entradas de ML | `marts` | {len(list((MODELS / 'ml').glob('*.sql')))} tabelas | tabela | Variáveis do lead scoring, receita diária e carteira a faturar |",
        f"| Marts finais | `marts` | {len(list((MODELS / 'final').glob('*.sql')))} marts | tabela | Previsão, alertas e leads por faixa, depois que os modelos gravam o schema `ml` |",
        "",
        "## Fontes",
        "",
        "| Schema | Sistema simulado | Tabelas |",
        "|---|---|---|",
        *[f"| `{name}` | {src['system']} | {len(src['tables'])} |" for name, src in sources.items()],
        "",
        "O detalhe de cada coluna está em [data_contract.md](data_contract.md) e o que o staging corrige, em "
        "[cleaning_log.md](cleaning_log.md).",
        "",
        "## Linhagem",
        "",
        "De qual modelo de staging cada fato vem. As dimensões ficam de fora para os desenhos serem legíveis.",
    ]
    for area, (facts, extra) in AREAS.items():
        out += ["", f"### {area}", "", *lineage(graph, facts, extra)]
    out += [
        "",
        "A origem de `int_orders_enriched` e `int_deals_contracts` está nos desenhos acima.",
        "",
        "### Marts de métricas",
        "",
        *metric_lineage(graph),
        "",
        "### Entradas de ML",
        "",
        "Cada variável do lead scoring usa só o que se sabia no momento do MQL; um teste confere.",
        "",
        *metric_lineage(graph, "ml"),
        "",
        "### Marts finais",
        "",
        "Leem as saídas dos modelos (schema `ml`) e por isso são construídos depois deles. `make all` faz o caminho inteiro.",
        "",
        *final_lineage(graph),
        "",
        "## Modelo estrela",
        "",
        "Cada fato guarda o que aconteceu; as dimensões dizem quem, onde, quando e por qual canal. As dimensões são "
        "compartilhadas, então canal ou data significam a mesma coisa em qualquer fato.",
    ]
    for area, (facts, _) in AREAS.items():
        out += ["", f"### {area}", "", *star(facts)]
    out += [
        "",
        "## Matriz de barramento",
        "",
        *bus_matrix(),
        "",
        "## Fatos",
        "",
        "| Fato | Uma linha por | Tipo | Conteúdo |",
        "|---|---|---|---|",
        *[f"| `{f}` | {g} | {k} | {c} |" for f, (g, k, c) in ((n, marts.FACT_DOCS[n]) for n in marts.FACTS)],
        "",
        "## Dimensões",
        "",
        "| Dimensão | Chave | O que é |",
        "|---|---|---|",
        *[f"| `{d}` | `{marts.DIMS[d][0]}` | {marts.DIM_DOCS[d]} |" for d in marts.DIMS],
        "",
        "## Regras que valem em todo o modelo",
        "",
        "- **Datas** no fuso America/Sao_Paulo. A chave de data é o próprio dia (`date_day`).",
        "- **Chaves substitutas** nas demais dimensões. Quando o dado não existe, o fato aponta para um membro "
        "desconhecido (`sem_campanha`, `sem_conta`, `sem_vendedor`, `nao_informado`, `pdv_fisico`), nunca para nulo.",
        "- **Câmbio:** vale a última PTAX publicada até o dia. Receita usa a taxa de compra; mídia, a de venda.",
        "- **Receita líquida B2C** (`net_revenue_brl`): itens menos cupom e desconto de pagamento, sem frete.",
        "- **Status do pedido:** `fct_orders` guarda todos. Receita vem de `paid` e `refunded`, menos "
        "`net_revenue_reversed_brl` de `fct_refunds`. Pedidos `canceled` não são receita.",
        "- **Quando o estorno pesa:** na Aquisição (Receita Nova), ele abate a venda na data da compra "
        "(`order_date`); no Administrativo, entra no mês em que aconteceu (`date_day`).",
        "- **Canal do pedido:** o canal da campanha do pedido; sem campanha, `pdv_fisico`.",
        "- **Contratos B2B:** a venda conta na assinatura, pelo valor total; o faturamento mensal está em "
        "`fct_contract_months`, que só tem meses ativos. Contratos anteriores ao período não têm negócio no CRM.",
        "- **Mídia:** comissão de afiliado entra só quando aprovada.",
        "",
        "## Perguntas que o modelo responde",
        "",
        "| Pergunta | Onde olhar |",
        "|---|---|",
        *[f"| {q} | {w} |" for q, w in QUESTIONS],
        "",
        "## Regras da DRE",
        "",
        "Em cascata: Receita, menos impostos (alíquota única de 34%), menos CMV e transporte (Lucro Bruto), menos "
        "marketing e time comercial (Margem de Contribuição), menos a folha das demais áreas (Lucro Operacional).",
        "",
        "- **Aquisição** conta na data da venda ou da assinatura; o contrato B2B entra inteiro, receita e custos.",
        "- **CMV** pelo custo do mês da venda. No contrato, o custo do mês da assinatura vale para todo o prazo.",
        "- **Transporte do contrato:** estimado pelo frete médio por caixa já faturado na mesma UF, porque as entregas "
        "futuras ainda não aconteceram.",
        "- **Pedido estornado:** a receita e o CMV saem (a mercadoria volta); o frete pago continua como custo.",
        "- **Frete cobrado do cliente** não é receita: abate o custo de transporte. A linha de transporte da DRE é "
        "`shipping_net`; `shipping_cost` guarda o valor pago à transportadora.",
        "- **ROI Mensal:** Lucro Operacional dividido por CMV, transporte, marketing e folha (sem impostos).",
        "- **Status da meta:** verde a partir de 100%, amarelo de 90% a 100%, vermelho abaixo. No CAC, menor é melhor.",
        "",
        "Um mês é recalculado à mão, a partir do staging, em `dbt/analyses/dre_check.sql` (`make dre-check`).",
        "",
        "## Qualidade",
        "",
        "- Cada fato tem teste de grão, e cada chave estrangeira, teste de relacionamento.",
        "- Faixas e distribuições são testadas com `dbt_expectations`.",
        "- Dois testes de reconciliação comparam os marts com o staging e com as fontes brutas.",
        "- O GitHub Actions roda os testes a cada push, sem usar o banco nem a senha do Supabase.",
        "",
        "## Como reproduzir",
        "",
        "Com o `.env` preenchido (modelo em `.env.example`):",
        "",
        "```",
        "make setup      # ambiente Python",
        "make generate   # gera os CSV em data/raw",
        "make load       # carrega as fontes brutas no banco",
        "make dbt-deps   # pacotes do dbt",
        "make dbt-build  # seeds, modelos e testes",
        "make dbt-docs   # catálogo e linhagem interativa em http://localhost:8080",
        "```",
        "",
    ]
    return "\n".join(out)


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8", newline="\n")
