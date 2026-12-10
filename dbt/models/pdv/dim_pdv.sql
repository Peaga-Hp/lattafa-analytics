-- One physical store (PDV) per Brazilian state and per country with customers (3.3). A PDV sale is a B2C order with no
-- paid campaign (channel pdv_fisico); it belongs to the PDV of the customer's state, or of the country abroad.
-- The location is a real store of a retailer that sells Lattafa (see design/dashboards/pdv_auditoria.md); the name shown
-- in the dashboard is neutral, so no simulated revenue is credited to a real company.
select
    {{ dbt_utils.generate_surrogate_key(["p.country_code", "coalesce(p.state, '--')"]) }} as geography_key,
    p.pdv_id,
    p.pdv_nome,
    p.country_code,
    p.state,
    p.cidade,
    p.bairro,
    p.endereco,
    p.latitude,
    p.longitude,
    p.fonte_coordenada,
    p.maps_url,
    p.nivel_confianca,
    p.varejista_ancora,
    p.fonte_url
from {{ ref('pdv_lojas') }} p
