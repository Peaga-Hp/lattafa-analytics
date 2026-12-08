{#- Single tax rate of the seed in force in the given month. -#}
{% macro tax_rate(month) -%}
(select t.aliquota from {{ ref('aliquotas') }} t where t.vigencia_inicio <= {{ month }} order by t.vigencia_inicio desc limit 1)
{%- endmacro %}
