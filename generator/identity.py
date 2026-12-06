"""Fake identities: person names, e-mails and CNPJs.

Names come from the name lists that ship with Faker (pinned version), drawn with numpy,
so the same seed always gives the same people. Every e-mail uses a domain under the
reserved ".example" top-level domain (RFC 2606): no address can belong to a real person
or company.
"""

from __future__ import annotations

import importlib

import numpy as np
import pandas as pd

from generator.geo import COUNTRY_LOCALE, TWO_SURNAMES

PERSONAL_DOMAINS = ["correio.example", "webmail.example", "caixapostal.example", "mail.example", "inbox.example"]
PERSONAL_DOMAIN_WEIGHTS = np.array([0.34, 0.26, 0.18, 0.12, 0.10])

STORE_PREFIXES = {
    "revenda": ["revenda", "distribuidora", "comercial", "variedades", "emporio"],
    "perfumaria": ["perfumaria", "perfumes", "essencias", "fragrancias", "aromas"],
    "concept_store": ["concept", "studio", "boutique", "atelie", "galeria"],
}


# --------------------------------------------------------------------------- names

def _pool(names) -> tuple[np.ndarray, np.ndarray | None]:
    """Faker keeps some name lists as plain tuples and others as {name: weight}."""
    if isinstance(names, dict):
        keys = np.array(list(names.keys()), dtype=object)
        weights = np.array(list(names.values()), dtype=float)
        return keys, weights / weights.sum()
    return np.array(names, dtype=object), None


def _provider(locale: str):
    return importlib.import_module(f"faker.providers.person.{locale}").Provider


def person_names(rng: np.random.Generator, countries: np.ndarray, female_share: float = 0.55) -> pd.DataFrame:
    """First name, surname(s) and full name for each country code in `countries`."""
    n = len(countries)
    first = np.empty(n, dtype=object)
    last = np.empty(n, dtype=object)
    for iso2, locale in COUNTRY_LOCALE.items():
        idx = np.flatnonzero(countries == iso2)
        if idx.size == 0:
            continue
        provider = _provider(locale)
        female, female_p = _pool(provider.first_names_female)
        male, male_p = _pool(provider.first_names_male)
        surnames, surname_p = _pool(provider.last_names)
        is_female = rng.random(idx.size) < female_share
        first[idx] = np.where(is_female,
                              rng.choice(female, size=idx.size, p=female_p),
                              rng.choice(male, size=idx.size, p=male_p))
        last1 = rng.choice(surnames, size=idx.size, p=surname_p)
        if iso2 in TWO_SURNAMES:
            last2 = rng.choice(surnames, size=idx.size, p=surname_p)
            two = (rng.random(idx.size) < 0.6) & (last1 != last2)
            last[idx] = np.where(two, last1 + " " + last2, last1)
        else:
            last[idx] = last1
    out = pd.DataFrame({"first": first, "last": last})
    out["full"] = out["first"] + " " + out["last"]
    return out


def ascii_slug(values: pd.Series, keep: str = "") -> pd.Series:
    """'João D'Ávila' -> 'joaodavila'. `keep` lists extra characters to keep (e.g. '.')."""
    folded = (values.str.normalize("NFKD").str.encode("ascii", "ignore").str.decode("ascii").str.lower())
    return folded.str.replace(f"[^a-z0-9{keep}]", "", regex=True)


# --------------------------------------------------------------------------- e-mails

def _dedupe(rng: np.random.Generator, local: pd.Series, domain: pd.Series) -> pd.Series:
    """Append digits to repeated addresses until every address is unique."""
    local = local.copy()
    for _ in range(20):
        email = local + "@" + domain
        dup = email.duplicated(keep="first")
        if not dup.any():
            return email
        local[dup] = local[dup] + pd.Series(rng.integers(1, 100, size=int(dup.sum())), index=local[dup].index).astype(str)
    raise RuntimeError("could not make the e-mails unique")


def personal_emails(rng: np.random.Generator, names: pd.DataFrame) -> pd.Series:
    """Personal addresses in a few common shapes: ana.souza, anasouza, ana_souza82, a.souza."""
    first = ascii_slug(names["first"])
    last = ascii_slug(names["last"].str.split(" ").str[-1])
    pattern = rng.choice(4, size=len(names), p=[0.45, 0.20, 0.20, 0.15])
    digits = pd.Series(rng.integers(10, 100, size=len(names)).astype(str), index=names.index)
    local = np.select(
        [pattern == 0, pattern == 1, pattern == 2],
        [first + "." + last, first + last, first + "_" + last + digits],
        default=first.str[0] + "." + last,
    )
    domain = pd.Series(rng.choice(PERSONAL_DOMAINS, size=len(names), p=PERSONAL_DOMAIN_WEIGHTS), index=names.index)
    return _dedupe(rng, pd.Series(local, index=names.index), domain)


def store_emails(rng: np.random.Generator, names: pd.DataFrame, company_type: pd.Series) -> pd.Series:
    """Business addresses of a store: compras@perfumariasouza.example, ana@boutiquelima.example."""
    n = len(names)
    prefix = pd.Series("", index=names.index, dtype=object)
    for kind, options in STORE_PREFIXES.items():
        mask = (company_type == kind).to_numpy()
        prefix[mask] = rng.choice(options, size=int(mask.sum()))
    surnames = _pool(_provider("pt_BR").last_names)[0]
    store = prefix + ascii_slug(pd.Series(rng.choice(surnames, size=n), index=names.index))
    local = pd.Series(rng.choice(["compras", "contato", "comercial", "@first"], size=n, p=[0.3, 0.3, 0.15, 0.25]),
                      index=names.index)
    local = local.where(local != "@first", ascii_slug(names["first"]))
    return _dedupe(rng, local, store + ".example")


# --------------------------------------------------------------------------- CNPJ

_W1 = np.array([5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
_W2 = np.array([6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])


def _check_digit(digits: np.ndarray, weights: np.ndarray) -> np.ndarray:
    rest = (digits * weights).sum(axis=1) % 11
    return np.where(rest < 2, 0, 11 - rest)


def cnpjs(rng: np.random.Generator, n: int) -> np.ndarray:
    """n distinct CNPJs, digits only, with valid check digits.

    Layout: 8-digit root + 0001 (head office) + 2 check digits (mod 11).
    """
    roots = rng.choice(np.arange(10_000_000, 100_000_000), size=n, replace=False)
    base = np.array([list(f"{r:08d}0001") for r in roots], dtype=int)
    d1 = _check_digit(base, _W1)
    d2 = _check_digit(np.column_stack([base, d1]), _W2)
    full = np.column_stack([base, d1, d2])
    return np.array(["".join(map(str, row)) for row in full], dtype=object)


def cnpj_is_valid(value: str) -> bool:
    digits = [int(c) for c in value if c.isdigit()]
    if len(digits) != 14 or len(set(digits)) == 1:
        return False
    base = np.array([digits[:12]])
    d1 = _check_digit(base, _W1)[0]
    d2 = _check_digit(np.array([digits[:12] + [d1]]), _W2)[0]
    return digits[12] == d1 and digits[13] == d2
