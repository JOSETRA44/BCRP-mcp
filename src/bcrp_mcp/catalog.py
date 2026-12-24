"""Curated catalog of important BCRP series codes.

Every ``name`` is the series name the BCRPData API itself returns, minus the
table title it is prefixed with (checked against the live API on 2026-12-24;
``tests/fixtures/catalog_api_names.json`` holds that answer and
``tests/test_catalog_search.py`` keeps the two in step). Units and
descriptions are read off that official name, never guessed from the code.
"""

import unicodedata
from typing import Any

CATALOG: dict[str, list[dict[str, str]]] = {
    "exchange_rates_daily": [
        {
            "code": "PD04637PD",
            "name": "TC Interbancario (S/ por US$) - Compra",
            "description": "Tipo de cambio interbancario, precio de compra del dólar, en soles",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "S/ por US$",
        },
        {
            "code": "PD04638PD",
            "name": "TC Interbancario (S/ por US$) - Venta",
            "description": "Tipo de cambio interbancario, precio de venta del dólar, en soles",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "S/ por US$",
        },
        {
            "code": "PD04700XD",
            "name": "Dólar por Euro",
            "description": (
                "Cotización del dólar en euros: cuántos euros vale un dólar estadounidense (p. ej. 0.86)"
            ),
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Euros por US$",
        },
        {
            "code": "PD04647PD",
            "name": "TC Euro (S/ por Euro) - Compra",
            "description": "Tipo de cambio del euro en soles, precio de compra",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "S/ por Euro",
        },
    ],
    "interest_rates_daily": [
        {
            "code": "PD12301MD",
            "name": "Tasa de Referencia de la Política Monetaria",
            "description": "Tasa de referencia de la política monetaria del BCRP",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "% anual",
        },
        {
            "code": "PD04692MD",
            "name": "Interbancaria, S/",
            "description": "Tasa de interés interbancaria en moneda nacional (soles)",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "% anual",
        },
        {
            "code": "PD04693MD",
            "name": "Interbancaria, US$",
            "description": "Tasa de interés interbancaria en dólares",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "% anual",
        },
    ],
    "international_reserves_daily": [
        {
            "code": "PD04650MD",
            "name": "Reservas internacionales netas",
            "description": "Reservas internacionales netas del BCRP, en millones de dólares",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Millones US$",
        },
        {
            "code": "PD04649MD",
            "name": "Posición de cambio",
            "description": "Posición de cambio del BCRP, en millones de dólares",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Millones US$",
        },
    ],
    "financial_markets_daily": [
        {
            "code": "PD38026MD",
            "name": "Índice General Bursátil BVL (índice)",
            "description": "Índice General de la Bolsa de Valores de Lima, en nivel",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Índice",
        },
        {
            "code": "PD04721XD",
            "name": "Dow Jones (var%)",
            "description": (
                "Variación porcentual diaria del índice Dow Jones Industrial Average (no es el nivel del índice)"
            ),
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Var. % diaria",
        },
    ],
    "commodities_daily": [
        {
            "code": "PD04701XD",
            "name": "Cobre (Londres, cUS$ por libras)",
            "description": "Cotización internacional del cobre en la Bolsa de Metales de Londres",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Centavos de US$ por libra",
        },
        {
            "code": "PD04705XD",
            "name": "Petróleo (West Texas Intermediate, US$ por barriles)",
            "description": "Cotización internacional del petróleo crudo West Texas Intermediate",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "US$ por barril",
        },
        {
            "code": "PD04704XD",
            "name": "Oro (LBMA, US$ por onzas troy)",
            "description": "Cotización internacional del oro (London Bullion Market Association)",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "US$ por onza troy",
        },
        {
            "code": "PD04703XD",
            "name": "Zinc (Londres, cUS$ por libras)",
            "description": "Cotización internacional del zinc en la Bolsa de Metales de Londres",
            "frequency": "daily",
            "period_format": "DD-MM-YYYY",
            "unit": "Centavos de US$ por libra",
        },
    ],
    "monetary_accounts_monthly": [
        {
            "code": "PN00001MM",
            "name": "Activos Externos Netos de Corto Plazo (millones S/)",
            "description": (
                "Activos externos netos de corto plazo de las sociedades creadoras de depósito, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M (e.g. 2024-1 = January)",
            "unit": "Millones S/",
        },
        {
            "code": "PN00003MM",
            "name": "Activos Externos Netos de Corto Plazo - Activos (millones US$)",
            "description": (
                "Activos (componente bruto) de los activos externos netos de corto plazo de las sociedades creadoras de depósito, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones US$",
        },
        {
            "code": "PN00010MM",
            "name": "Activos Internos Netos - Sector Público - ME (millones S/)",
            "description": (
                "Activos internos netos de las sociedades creadoras de depósito frente al sector público, en moneda extranjera, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
        {
            "code": "PN00050MM",
            "name": "Obligaciones Monetarias - MN - Valores Emitidos (millones S/)",
            "description": (
                "Valores emitidos en moneda nacional dentro de las obligaciones monetarias del BCRP (cuentas monetarias del Banco Central)"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
    ],
    "liquidity_monthly": [
        {
            "code": "PN00178MM",
            "name": "Circulante (millones S/)",
            "description": (
                "Billetes y monedas en circulación (circulante) de las sociedades creadoras de depósito, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
        {
            "code": "PN00190MM",
            "name": "Liquidez en Dólares (millones US$)",
            "description": (
                "Liquidez en moneda extranjera de las sociedades creadoras de depósito, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones US$",
        },
        {
            "code": "PN00196MM",
            "name": "Liquidez Total a Tipo de Cambio Constante (millones S/)",
            "description": (
                "Liquidez total (moneda nacional y extranjera) de las sociedades creadoras de depósito, valorada a tipo de cambio constante, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
        {
            "code": "PN00180MM",
            "name": "Circulante",
            "description": (
                "Variación porcentual en 12 meses del circulante de las sociedades creadoras de depósito, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Var. % 12 meses",
        },
        {
            "code": "PN00185MM",
            "name": "Cuasidinero MN",
            "description": (
                "Variación porcentual mensual del cuasidinero en moneda nacional de las sociedades creadoras de depósito, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Var. % mensual",
        },
        {
            "code": "PN00100MM",
            "name": "Liquidez - MN - Dinero - Depósitos a la Vista (millones S/)",
            "description": (
                "Depósitos a la vista en moneda nacional dentro de la liquidez del sistema bancario, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
        {
            "code": "PN00200MM",
            "name": "Dinero",
            "description": (
                "Variación porcentual mensual del dinero en la liquidez del sistema financiero, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Var. % mensual",
        },
    ],
    "credit_monthly": [
        {
            "code": "PN00496MM",
            "name": "Crédito MN (millones S/)",
            "description": (
                "Crédito de las sociedades creadoras de depósito al sector privado en moneda nacional (soles), fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
        {
            "code": "PN00500MM",
            "name": "Crédito ME",
            "description": (
                "Variación porcentual mensual del crédito de las sociedades creadoras de depósito al sector privado en moneda extranjera (dólares), fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Var. % mensual",
        },
        {
            "code": "PN00505MM",
            "name": "Total a Tipo de Cambio Constante (millones S/)",
            "description": (
                "Crédito total (moneda nacional y extranjera) de las sociedades creadoras de depósito al sector privado, a tipo de cambio constante, fin de periodo"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Millones S/",
        },
        {
            "code": "PN00550MM",
            "name": "Tasas de Crecimiento Anual (%) - ME - Consumo",
            "description": (
                "Tasa de crecimiento anual del crédito de consumo en moneda extranjera de las sociedades creadoras de depósito al sector privado"
            ),
            "frequency": "monthly",
            "period_format": "YYYY-M",
            "unit": "Var. % anual",
        },
    ],
    "money_and_gdp_quarterly": [
        {
            "code": "PN03503MQ",
            "name": "PBI Nominal",
            "description": "Variación porcentual promedio del PBI nominal",
            "frequency": "quarterly",
            "period_format": "YYYY-Q (e.g. 2024-1 = Q1)",
            "unit": "Var. % promedio",
        },
        {
            "code": "PN03501MQ",
            "name": "Sociedades de depósito - Liquidez MN - Promedio",
            "description": (
                "Variación porcentual promedio de la liquidez en moneda nacional de las sociedades de depósito"
            ),
            "frequency": "quarterly",
            "period_format": "YYYY-Q",
            "unit": "Var. % promedio",
        },
        {
            "code": "PN03502MQ",
            "name": "Sociedades de depósito - Liquidez MN - Velocidad",
            "description": (
                "Variación porcentual de la velocidad de circulación de la liquidez en moneda nacional de las sociedades de depósito"
            ),
            "frequency": "quarterly",
            "period_format": "YYYY-Q",
            "unit": "Var. %",
        },
        {
            "code": "PN03504MQ",
            "name": "Circulante Promedio",
            "description": "Variación porcentual promedio del circulante",
            "frequency": "quarterly",
            "period_format": "YYYY-Q",
            "unit": "Var. % promedio",
        },
        {
            "code": "PN03505MQ",
            "name": "Emisión Primaria Promedio",
            "description": "Variación porcentual promedio de la emisión primaria",
            "frequency": "quarterly",
            "period_format": "YYYY-Q",
            "unit": "Var. % promedio",
        },
    ],
}

# Key macroeconomic snapshot series (confirmed active)
MACRO_SNAPSHOT_SERIES: dict[str, list[str]] = {
    "daily": [
        "PD04637PD",  # Exchange rate
        "PD12301MD",  # Policy rate
        "PD04650MD",  # International reserves
        "PD04701XD",  # Copper price
        "PD38026MD",  # BVL index
    ],
    "monthly": [
        "PN00196MM",  # Total liquidity
        "PN00496MM",  # Private-sector credit, soles
        "PN00178MM",  # Currency in circulation
        "PN00500MM",  # Private-sector credit, US$, monthly % change
    ],
}


# Words that carry no meaning in a search; without this, "tipo de cambio"
# matched every series whose description contains "de".
_FILLER_WORDS = {
    "de", "del", "la", "las", "el", "los", "en", "y", "e", "a", "al", "por", "para", "con",
    "of", "the", "and", "in", "for", "to",
}


def _fold(text: str) -> str:
    """Lower-case and strip accents, so 'credito' finds 'Crédito'."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def search_catalog(
    query: str,
    category: str | None = None,
    frequency: str | None = None,
) -> list[dict[str, Any]]:
    """Search the catalog by keyword, optional category, and optional frequency.

    Matching ignores case and accents, and every meaningful word of the query
    must appear (in the name, description, code or category), so adding words
    narrows the results.
    """
    words = [w for w in _fold(query).split() if w not in _FILLER_WORDS]
    if not words:
        return []
    results: list[dict[str, Any]] = []

    for cat_key, series_list in CATALOG.items():
        if category and category.lower() not in cat_key.lower():
            continue

        for s in series_list:
            if frequency and frequency.lower() not in s.get("frequency", "").lower():
                continue

            searchable = _fold(
                " ".join((s.get("name", ""), s.get("description", ""), s.get("code", ""), cat_key))
            )
            if all(word in searchable for word in words):
                results.append({**s, "category": cat_key})

    return results


def list_categories() -> list[dict[str, str]]:
    """Return all available catalog categories."""
    return [
        {
            "id": key,
            "series_count": str(len(val)),
            "frequency": val[0].get("frequency", "unknown") if val else "unknown",
        }
        for key, val in CATALOG.items()
    ]
