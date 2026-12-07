{# The ten fixes of the export dirt (Via Sacra 1.4). One macro per fix; docs/cleaning_log.md records each. #}

{# 1. UF written in many ways -> two-letter code, through the seed ref.uf_depara #}
{% macro clean_uf(col) -%}
    coalesce((select d.uf from {{ ref('uf_depara') }} d where d.valor = lower(btrim({{ col }}))), nullif(upper(btrim({{ col }})), ''))
{%- endmacro %}

{# 2. Money as text ("R$ 1.234,56" or "1234.56") -> numeric #}
{% macro parse_brl(col) -%}
    case when {{ col }} like 'R$%'
         then replace(replace(btrim(substr({{ col }}, 3)), '.', ''), ',', '.')::numeric(14,2)
         else {{ col }}::numeric(14,2) end
{%- endmacro %}

{# 3. Mixed time zones as text (Brasilia without zone, or UTC with Z) -> timestamptz, local day in America/Sao_Paulo #}
{% macro to_sao_paulo(col) -%}
    case when {{ col }} like '%Z' then {{ col }}::timestamptz
         else ({{ col }}::timestamp at time zone 'America/Sao_Paulo') end
{%- endmacro %}

{# 6. CNPJ with or without punctuation -> digits only #}
{% macro only_digits(col) -%}
    regexp_replace({{ col }}, '[^0-9]', '', 'g')
{%- endmacro %}

{# 7. Freight reference PED-000123 -> order number #}
{% macro order_number(col) -%}
    case when {{ col }} like 'PED-%' then substring({{ col }} from '[0-9]+')::integer end
{%- endmacro %}

{# Freight reference NF-000123 (B2B box) -> invoice number #}
{% macro invoice_number(col) -%}
    case when {{ col }} like 'NF-%' then substring({{ col }} from '[0-9]+')::integer end
{%- endmacro %}

{# 8. Google Ads cost in micros -> currency units #}
{% macro from_micros(col) -%}
    ({{ col }} / 1000000.0)::numeric(14,2)
{%- endmacro %}

{# 9. E-mail lower and trim; names with single spaces #}
{% macro clean_email(col) -%}lower(btrim({{ col }})){%- endmacro %}
{% macro clean_name(col) -%}regexp_replace(btrim({{ col }}), '\s+', ' ', 'g'){%- endmacro %}

{# 10. Channel spellings -> clean code, through the seed ref.canais_depara (kind: canal or utm_source) #}
{% macro clean_channel(col, kind) -%}
    coalesce((select c.canal from {{ ref('canais_depara') }} c where c.tipo = '{{ kind }}' and c.valor = lower(btrim({{ col }}))), {{ col }})
{%- endmacro %}
