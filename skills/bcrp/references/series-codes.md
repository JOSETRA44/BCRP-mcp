<!-- GENERATED FILE — do not edit by hand.
     Regenerate with: uv run python scripts/gen_skill_refs.py -->

# BCRP series catalog

Curated codes verified active against the live BCRPData API.
All series in a single request must share the same frequency (max 10 codes).

## Exchange Rates Daily

`exchange_rates_daily` · daily · period format `DD-MM-YYYY` · 4 series

| Code | Name | Unit |
|------|------|------|
| `PD04637PD` | TC Interbancario (S/ por US$) - Compra | S/ por US$ |
| `PD04638PD` | TC Interbancario (S/ por US$) - Venta | S/ por US$ |
| `PD04700XD` | Dólar por Euro | Euros por US$ |
| `PD04647PD` | TC Euro (S/ por Euro) - Compra | S/ por Euro |

- **`PD04637PD`** — Tipo de cambio interbancario, precio de compra del dólar, en soles
- **`PD04638PD`** — Tipo de cambio interbancario, precio de venta del dólar, en soles
- **`PD04700XD`** — Cotización del dólar en euros: cuántos euros vale un dólar estadounidense (p. ej. 0.86)
- **`PD04647PD`** — Tipo de cambio del euro en soles, precio de compra

## Interest Rates Daily

`interest_rates_daily` · daily · period format `DD-MM-YYYY` · 3 series

| Code | Name | Unit |
|------|------|------|
| `PD12301MD` | Tasa de Referencia de la Política Monetaria | % anual |
| `PD04692MD` | Interbancaria, S/ | % anual |
| `PD04693MD` | Interbancaria, US$ | % anual |

- **`PD12301MD`** — Tasa de referencia de la política monetaria del BCRP
- **`PD04692MD`** — Tasa de interés interbancaria en moneda nacional (soles)
- **`PD04693MD`** — Tasa de interés interbancaria en dólares

## International Reserves Daily

`international_reserves_daily` · daily · period format `DD-MM-YYYY` · 2 series

| Code | Name | Unit |
|------|------|------|
| `PD04650MD` | Reservas internacionales netas | Millones US$ |
| `PD04649MD` | Posición de cambio | Millones US$ |

- **`PD04650MD`** — Reservas internacionales netas del BCRP, en millones de dólares
- **`PD04649MD`** — Posición de cambio del BCRP, en millones de dólares

## Financial Markets Daily

`financial_markets_daily` · daily · period format `DD-MM-YYYY` · 2 series

| Code | Name | Unit |
|------|------|------|
| `PD38026MD` | Índice General Bursátil BVL (índice) | Índice |
| `PD04721XD` | Dow Jones (var%) | Var. % diaria |

- **`PD38026MD`** — Índice General de la Bolsa de Valores de Lima, en nivel
- **`PD04721XD`** — Variación porcentual diaria del índice Dow Jones Industrial Average (no es el nivel del índice)

## Commodities Daily

`commodities_daily` · daily · period format `DD-MM-YYYY` · 4 series

| Code | Name | Unit |
|------|------|------|
| `PD04701XD` | Cobre (Londres, cUS$ por libras) | Centavos de US$ por libra |
| `PD04705XD` | Petróleo (West Texas Intermediate, US$ por barriles) | US$ por barril |
| `PD04704XD` | Oro (LBMA, US$ por onzas troy) | US$ por onza troy |
| `PD04703XD` | Zinc (Londres, cUS$ por libras) | Centavos de US$ por libra |

- **`PD04701XD`** — Cotización internacional del cobre en la Bolsa de Metales de Londres
- **`PD04705XD`** — Cotización internacional del petróleo crudo West Texas Intermediate
- **`PD04704XD`** — Cotización internacional del oro (London Bullion Market Association)
- **`PD04703XD`** — Cotización internacional del zinc en la Bolsa de Metales de Londres

## Monetary Accounts Monthly

`monetary_accounts_monthly` · monthly · period format `YYYY-M (e.g. 2024-1 = January)` · 4 series

| Code | Name | Unit |
|------|------|------|
| `PN00001MM` | Activos Externos Netos de Corto Plazo (millones S/) | Millones S/ |
| `PN00003MM` | Activos Externos Netos de Corto Plazo - Activos (millones US$) | Millones US$ |
| `PN00010MM` | Activos Internos Netos - Sector Público - ME (millones S/) | Millones S/ |
| `PN00050MM` | Obligaciones Monetarias - MN - Valores Emitidos (millones S/) | Millones S/ |

- **`PN00001MM`** — Activos externos netos de corto plazo de las sociedades creadoras de depósito, fin de periodo
- **`PN00003MM`** — Activos (componente bruto) de los activos externos netos de corto plazo de las sociedades creadoras de depósito, fin de periodo
- **`PN00010MM`** — Activos internos netos de las sociedades creadoras de depósito frente al sector público, en moneda extranjera, fin de periodo
- **`PN00050MM`** — Valores emitidos en moneda nacional dentro de las obligaciones monetarias del BCRP (cuentas monetarias del Banco Central)

## Liquidity Monthly

`liquidity_monthly` · monthly · period format `YYYY-M` · 7 series

| Code | Name | Unit |
|------|------|------|
| `PN00178MM` | Circulante (millones S/) | Millones S/ |
| `PN00190MM` | Liquidez en Dólares (millones US$) | Millones US$ |
| `PN00196MM` | Liquidez Total a Tipo de Cambio Constante (millones S/) | Millones S/ |
| `PN00180MM` | Circulante | Var. % 12 meses |
| `PN00185MM` | Cuasidinero MN | Var. % mensual |
| `PN00100MM` | Liquidez - MN - Dinero - Depósitos a la Vista (millones S/) | Millones S/ |
| `PN00200MM` | Dinero | Var. % mensual |

- **`PN00178MM`** — Billetes y monedas en circulación (circulante) de las sociedades creadoras de depósito, fin de periodo
- **`PN00190MM`** — Liquidez en moneda extranjera de las sociedades creadoras de depósito, fin de periodo
- **`PN00196MM`** — Liquidez total (moneda nacional y extranjera) de las sociedades creadoras de depósito, valorada a tipo de cambio constante, fin de periodo
- **`PN00180MM`** — Variación porcentual en 12 meses del circulante de las sociedades creadoras de depósito, fin de periodo
- **`PN00185MM`** — Variación porcentual mensual del cuasidinero en moneda nacional de las sociedades creadoras de depósito, fin de periodo
- **`PN00100MM`** — Depósitos a la vista en moneda nacional dentro de la liquidez del sistema bancario, fin de periodo
- **`PN00200MM`** — Variación porcentual mensual del dinero en la liquidez del sistema financiero, fin de periodo

## Credit Monthly

`credit_monthly` · monthly · period format `YYYY-M` · 4 series

| Code | Name | Unit |
|------|------|------|
| `PN00496MM` | Crédito MN (millones S/) | Millones S/ |
| `PN00500MM` | Crédito ME | Var. % mensual |
| `PN00505MM` | Total a Tipo de Cambio Constante (millones S/) | Millones S/ |
| `PN00550MM` | Tasas de Crecimiento Anual (%) - ME - Consumo | Var. % anual |

- **`PN00496MM`** — Crédito de las sociedades creadoras de depósito al sector privado en moneda nacional (soles), fin de periodo
- **`PN00500MM`** — Variación porcentual mensual del crédito de las sociedades creadoras de depósito al sector privado en moneda extranjera (dólares), fin de periodo
- **`PN00505MM`** — Crédito total (moneda nacional y extranjera) de las sociedades creadoras de depósito al sector privado, a tipo de cambio constante, fin de periodo
- **`PN00550MM`** — Tasa de crecimiento anual del crédito de consumo en moneda extranjera de las sociedades creadoras de depósito al sector privado

## Money And Gdp Quarterly

`money_and_gdp_quarterly` · quarterly · period format `YYYY-Q (e.g. 2024-1 = Q1)` · 5 series

| Code | Name | Unit |
|------|------|------|
| `PN03503MQ` | PBI Nominal | Var. % promedio |
| `PN03501MQ` | Sociedades de depósito - Liquidez MN - Promedio | Var. % promedio |
| `PN03502MQ` | Sociedades de depósito - Liquidez MN - Velocidad | Var. % |
| `PN03504MQ` | Circulante Promedio | Var. % promedio |
| `PN03505MQ` | Emisión Primaria Promedio | Var. % promedio |

- **`PN03503MQ`** — Variación porcentual promedio del PBI nominal
- **`PN03501MQ`** — Variación porcentual promedio de la liquidez en moneda nacional de las sociedades de depósito
- **`PN03502MQ`** — Variación porcentual de la velocidad de circulación de la liquidez en moneda nacional de las sociedades de depósito
- **`PN03504MQ`** — Variación porcentual promedio del circulante
- **`PN03505MQ`** — Variación porcentual promedio de la emisión primaria

---

## Beyond this catalog

This covers the most commonly used series. The full BCRPData database holds
8,000+ monthly, 2,700+ quarterly and 800+ daily series. Browse them at
<https://estadisticas.bcrp.gob.pe/estadisticas/series/>, then verify any code
you find with `bcrp_describe_series` / `bcrp series describe` before relying on it.
