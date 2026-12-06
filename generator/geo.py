"""Geography reference: Brazilian states and the locale of each country.

The state names are here for the dirt step (0.11), which writes some states in full
("São Paulo") instead of the 2-letter code. The region drives the shipping cost (B12).
"""

STATES = {
    # uf: (name, region)
    "AC": ("Acre", "N"), "AL": ("Alagoas", "NE"), "AP": ("Amapá", "N"),
    "AM": ("Amazonas", "N"), "BA": ("Bahia", "NE"), "CE": ("Ceará", "NE"),
    "DF": ("Distrito Federal", "CO"), "ES": ("Espírito Santo", "SE"), "GO": ("Goiás", "CO"),
    "MA": ("Maranhão", "NE"), "MT": ("Mato Grosso", "CO"), "MS": ("Mato Grosso do Sul", "CO"),
    "MG": ("Minas Gerais", "SE"), "PA": ("Pará", "N"), "PB": ("Paraíba", "NE"),
    "PR": ("Paraná", "S"), "PE": ("Pernambuco", "NE"), "PI": ("Piauí", "NE"),
    "RJ": ("Rio de Janeiro", "SE"), "RN": ("Rio Grande do Norte", "NE"), "RS": ("Rio Grande do Sul", "S"),
    "RO": ("Rondônia", "N"), "RR": ("Roraima", "N"), "SC": ("Santa Catarina", "S"),
    "SP": ("São Paulo", "SE"), "SE": ("Sergipe", "NE"), "TO": ("Tocantins", "N"),
}

# Faker locale used for the names of people from each country.
COUNTRY_LOCALE = {
    "BR": "pt_BR", "US": "en_US", "PT": "pt_PT", "ES": "es_ES",
    "FR": "fr_FR", "DE": "de_DE", "IT": "it_IT", "IE": "en_IE",
}

# Countries where people usually carry two surnames.
TWO_SURNAMES = {"BR", "PT", "ES"}
