"""Render and check the data contract of the raw sources (step 0.4).

generator/contract.yaml is the single source of truth. This script has two commands:

    python scripts/contract.py render   # writes docs/data_contract.md from the YAML
    python scripts/contract.py check    # validates the YAML and fails if the .md is stale

What "check" enforces (the "done" rule of step 0.4 and the basic integrity of the contract):
  - every column has a type, a reason ("why") and at least one use: M (metric),
    C (cross-table or cross-source key) or T (test);
  - every key, reference ("ref") and cross-source key points to a column that exists;
  - every dirt number exists, and each of the 10 dirt types lands somewhere;
  - each cross-source key really links two different sources;
  - docs/data_contract.md matches what "render" would write now.

Exit code 0 when everything is fine, 1 otherwise, so CI can run it.
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTRACT = ROOT / "generator" / "contract.yaml"
DOC = ROOT / "docs" / "data_contract.md"

USE_CODES = {"M": "métrica", "C": "cruzamento", "T": "teste"}
COLUMN_FIELDS = {"name", "type", "nullable", "use", "dirt", "ref", "why"}


# --------------------------------------------------------------------------- helpers

def load_contract() -> dict:
    with CONTRACT.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def iter_tables(contract: dict):
    """Yield (schema, table_name, table) for every table, in file order."""
    for schema, source in contract["sources"].items():
        for name, table in source["tables"].items():
            yield schema, name, table


def column_paths(contract: dict) -> set[str]:
    """All columns as 'schema.table.column'."""
    return {
        f"{schema}.{name}.{col['name']}"
        for schema, name, table in iter_tables(contract)
        for col in table["columns"]
    }


def as_list(value) -> list:
    return value if isinstance(value, list) else [value]


def table_of(path: str) -> str:
    """'raw_shop.orders.order_id' -> 'raw_shop.orders'."""
    return path.rsplit(".", 1)[0]


def fmt_rows(n: int, exact: bool = False) -> str:
    """Row counts in Brazilian style: 516, ~2,1 mil, ~125 mil."""
    if exact or n < 100:
        return f"{n:,}".replace(",", ".")
    if n >= 10_000:
        return f"~{round(n / 1000):,} mil".replace(",", ".")
    if n >= 1_000:
        return f"~{n / 1000:.1f} mil".replace(".", ",")
    return f"~{n}"


def code(text: str) -> str:
    return f"`{text}`"


# --------------------------------------------------------------------------- check

def validate(contract: dict) -> list[str]:
    errors: list[str] = []
    paths = column_paths(contract)
    dirt_ids = set(contract["dirt"])
    dirt_used: set[int] = set()

    for schema, name, table in iter_tables(contract):
        where = f"{schema}.{name}"
        for field in ("description", "grain", "key", "rows", "columns"):
            if not table.get(field):
                errors.append(f"{where}: falta '{field}'")
        names = [col.get("name") for col in table.get("columns", [])]
        if len(names) != len(set(names)):
            errors.append(f"{where}: coluna repetida")
        for key_col in table.get("key", []):
            if key_col not in names:
                errors.append(f"{where}: a chave '{key_col}' não é coluna da tabela")
        for d in table.get("table_dirt", []):
            if d not in dirt_ids:
                errors.append(f"{where}: sujeira {d} não existe")
            dirt_used.add(d)

        for col in table.get("columns", []):
            cwhere = f"{where}.{col.get('name')}"
            if not col.get("type"):
                errors.append(f"{cwhere}: falta o tipo")
            unknown = set(col) - COLUMN_FIELDS
            if unknown:
                errors.append(f"{cwhere}: campo desconhecido {sorted(map(str, unknown))}")
            if not str(col.get("why", "")).strip():
                errors.append(f"{cwhere}: falta o 'why'")
            uses = col.get("use") or []
            if not uses:
                errors.append(f"{cwhere}: coluna sem uso (precisa de M, C ou T)")
            for u in uses:
                if u not in USE_CODES:
                    errors.append(f"{cwhere}: uso '{u}' inválido")
            if "dirt" in col:
                if col["dirt"] not in dirt_ids:
                    errors.append(f"{cwhere}: sujeira {col['dirt']} não existe")
                dirt_used.add(col["dirt"])
            if "ref" in col and col["ref"] not in paths:
                errors.append(f"{cwhere}: ref '{col['ref']}' não existe")

    for d in sorted(dirt_ids - dirt_used):
        errors.append(f"sujeira {d} não cai em nenhuma coluna ou tabela")

    seen_ids: set[str] = set()
    for key in contract["cross_source_keys"]:
        kid = key["id"]
        if kid in seen_ids:
            errors.append(f"{kid}: id repetido")
        seen_ids.add(kid)
        ends = as_list(key["left"]) + as_list(key["right"])
        for path in ends:
            if path not in paths:
                errors.append(f"{kid}: coluna '{path}' não existe")
        schemas = {path.split(".")[0] for path in ends}
        if len(schemas) < 2:
            errors.append(f"{kid}: liga uma fonte a ela mesma; não é cruzamento entre fontes")

    return errors


# --------------------------------------------------------------------------- render

def render_overview(contract: dict) -> list[str]:
    out = ["## Visão geral", "",
           "| Schema | Sistema | Tabelas | Linhas estimadas |",
           "|---|---|---|---|"]
    total_tables = total_rows = 0
    for schema, source in contract["sources"].items():
        tables = source["tables"]
        rows = sum(t["rows"] for t in tables.values())
        total_tables += len(tables)
        total_rows += rows
        names = ", ".join(code(n) for n in tables)
        out.append(f"| {code(schema)} | {source['system']} | {names} | {fmt_rows(rows)} |")
    out.append(f"| **Total** | | **{total_tables} tabelas** | **{fmt_rows(total_rows)}** |")
    out += ["", "Os volumes são a ordem de grandeza na escala 1.0. O modo amostra do CI (`--scale 0.05`) gera ~5% das linhas transacionais.", ""]
    return out


def render_diagram(contract: dict) -> list[str]:
    def node(path_or_table: str) -> str:
        return path_or_table.replace(".", "__")

    out = ["## Diagrama das fontes e das chaves de cruzamento", "",
           "Cada caixa é um sistema de origem; cada linha é uma chave entre fontes (K1 a K11). "
           "As chaves dentro de uma mesma fonte estão nas tabelas de colunas, em \"Aponta para\".", "",
           "```mermaid", "flowchart LR"]
    for schema, source in contract["sources"].items():
        out.append(f'  subgraph {schema}["{schema} · {source["system"]}"]')
        for name in source["tables"]:
            out.append(f'    {node(schema + "." + name)}["{name}"]')
        out.append("  end")
    for key in contract["cross_source_keys"]:
        label = f'{key["id"]} · {key["label"]}'
        for left in as_list(key["left"]):
            for right in as_list(key["right"]):
                out.append(f'  {node(table_of(left))} -- "{label}" --- {node(table_of(right))}')
    out += ["```", ""]
    return out


def render_keys(contract: dict) -> list[str]:
    out = ["## Chaves entre fontes", "",
           "| # | Cruzamento | De | Para | Regra | Teste |",
           "|---|---|---|---|---|---|"]
    for key in contract["cross_source_keys"]:
        left = "<br>".join(code(p) for p in as_list(key["left"]))
        right = "<br>".join(code(p) for p in as_list(key["right"]))
        out.append(f"| {key['id']} | {key['label']} | {left} | {right} | {key['rule']} | {key['test']} |")
    out.append("")
    return out


def render_table(schema: str, name: str, table: dict, dirt: dict) -> list[str]:
    key = ", ".join(code(k) for k in table["key"])
    volume = fmt_rows(table["rows"], table.get("exact", False))
    if table.get("rows_note"):
        volume += f" ({table['rows_note']})"
    out = [f"### {code(name)}", "", table["description"], "",
           f"- **Grão:** {table['grain']}",
           f"- **Chave:** {key}",
           f"- **Volume:** {volume}"]
    for d in table.get("table_dirt", []):
        out.append(f"- **Sujeira na tabela inteira:** {d}. {dirt[d]['label']}")
    for note in table.get("notes", []):
        out.append(f"- {note}")
    out += ["", "| Coluna | Tipo | Nulo | Uso | Sujeira | Aponta para | Para quê |",
            "|---|---|---|---|---|---|---|"]
    for col in table["columns"]:
        uses = ", ".join(col["use"])
        nullable = "sim" if col.get("nullable") else "não"
        dirt_cell = str(col.get("dirt", ""))
        ref = code(col["ref"]) if col.get("ref") else ""
        out.append(f"| {code(col['name'])} | {col['type']} | {nullable} | {uses} | {dirt_cell} | {ref} | {col['why']} |")
    out.append("")
    return out


def render_dirt(contract: dict) -> list[str]:
    where: dict[int, list[str]] = {d: [] for d in contract["dirt"]}
    for schema, name, table in iter_tables(contract):
        for d in table.get("table_dirt", []):
            where[d].append(code(f"{schema}.{name}") + " (linhas)")
        for col in table["columns"]:
            if "dirt" in col:
                where[col["dirt"]].append(code(f"{schema}.{name}.{col['name']}"))
    out = ["## Onde cada sujeira cai", "",
           "Cada sujeira tem chave liga/desliga e taxa no gerador (0.11). O gerador conta as linhas que sujou; essa contagem é o gabarito da limpeza na Etapa 1.", "",
           "| # | Sujeira | Onde | Correção no staging | Teste que prova |",
           "|---|---|---|---|---|"]
    for d, info in contract["dirt"].items():
        out.append(f"| {d} | {info['label']} | {'<br>'.join(where[d])} | {info['fix']} | {info['test']} |")
    out.append("")
    return out


def render_check(contract: dict) -> list[str]:
    counts = {u: 0 for u in USE_CODES}
    n_cols = n_tables = 0
    for _, _, table in iter_tables(contract):
        n_tables += 1
        for col in table["columns"]:
            n_cols += 1
            for u in col["use"]:
                counts[u] += 1
    return ["## Conferência", "",
            f"- {n_cols} colunas em {n_tables} tabelas, todas com pelo menos um uso.",
            f"- Usos: {counts['M']} alimentam métricas, {counts['C']} são chaves e {counts['T']} sustentam testes (uma coluna pode ter mais de um uso).",
            f"- {len(contract['cross_source_keys'])} chaves entre fontes e as 10 sujeiras mapeadas em colunas.",
            "- `make contract` refaz este documento e roda a conferência; o CI falha se o documento ficar desatualizado.", ""]


def render(contract: dict) -> str:
    out = ["# Contrato de dados das fontes brutas (subetapa 0.4)", "",
           "<!-- Gerado por scripts/contract.py a partir de generator/contract.yaml. Não edite à mão: rode `make contract`. -->", "",
           "O que cada sistema de origem entrega ao banco: tabelas, colunas, tipos, chaves, volume esperado e as sujeiras de cada coluna. "
           "O gerador (0.5 a 0.11) escreve exatamente isto, a carga (1.2) cria o DDL a partir daqui e as fontes do dbt (1.3) herdam as descrições.", "",
           "> Projeto fictício. Os sistemas, as tabelas e os números descrevem uma Lattafa inventada e não representam a Lattafa Perfumes. O projeto não tem afiliação com a empresa.", "",
           "**Regra de pronto:** toda coluna serve a uma métrica (**M**), a um cruzamento (**C**) ou a um teste (**T**).", "",
           "## Convenções", ""]
    out += [f"- {c}" for c in contract["conventions"]]
    out += ["- **Uso:** M = alimenta uma métrica; C = chave entre tabelas ou entre fontes; T = sustenta um teste.",
            "- **Sujeira:** número da tabela de sujeiras da 0.11 (lista no fim do documento).",
            "- **Aponta para:** chave estrangeira dentro da mesma fonte ou entre fontes; vira teste `relationships` no dbt.", ""]
    out += render_overview(contract)
    out += render_diagram(contract)
    out += render_keys(contract)
    for schema, source in contract["sources"].items():
        out += [f"## {code(schema)} · {source['system']}", ""]
        for note in source.get("notes", []):
            out.append(f"- {note}")
        if source.get("notes"):
            out.append("")
        for name, table in source["tables"].items():
            out += render_table(schema, name, table, contract["dirt"])
    out += render_dirt(contract)
    out += ["## Seeds do dbt (fora das fontes brutas)", "",
            "| Seed | Para quê |", "|---|---|"]
    out += [f"| {code(s['name'])} | {s['why']} |" for s in contract["seeds"]]
    out += ["", "## Ficou de fora", "",
            "Colunas e tabelas que um sistema real teria, mas que não servem a nenhuma métrica, cruzamento ou teste deste projeto.", "",
            "| Item | Por quê |", "|---|---|"]
    out += [f"| {i['item']} | {i['why']} |" for i in contract["left_out"]]
    out.append("")
    out += render_check(contract)
    return "\n".join(out)


# --------------------------------------------------------------------------- main

def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    command = argv[1] if len(argv) > 1 else "check"
    contract = load_contract()
    errors = validate(contract)

    if command == "render":
        if errors:
            print("Contrato inválido; nada foi gravado:")
            print("\n".join(f"  - {e}" for e in errors))
            return 1
        DOC.write_text(render(contract), encoding="utf-8", newline="\n")
        print(f"Gravado: {DOC.relative_to(ROOT)}")
        return 0

    if command == "check":
        if DOC.exists():
            current = DOC.read_text(encoding="utf-8")
            if current != render(contract):
                errors.append("docs/data_contract.md está desatualizado: rode 'make contract'")
        else:
            errors.append("docs/data_contract.md não existe: rode 'make contract'")
        if errors:
            print("Contrato com problemas:")
            print("\n".join(f"  - {e}" for e in errors))
            return 1
        n_cols = sum(len(t["columns"]) for _, _, t in iter_tables(contract))
        print(f"Contrato OK: {n_cols} colunas, todas com uso; chaves e sujeiras conferidas.")
        return 0

    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
