# Paper 2 — Economic Consequences of Tamil Nadu's 200-Unit Free Power Scheme

> CONFIDENTIAL WORKING DRAFT. Do not push to the public repo.

## Working title
**"Free Units, Real Costs: A Multi-Channel Assessment of Tamil Nadu's 2026 Expansion of Free Domestic Electricity (100 → 200 units)"**

## The policy (verify each line against the official G.O.)
- Free allowance raised from **100 → 200 units per bi-monthly bill**, reportedly effective **10 May 2026**.
- Applies to domestic consumers using **≤ 500 units per bill**; those above 500 keep only 100 free units.
- Reported cost: **₹1,730 crore/yr** (state ledger). A **₹4,248 crore** "budget impact" figure also circulates. **Reconciling these is Task 2.2.**
- Note: it's **200 units (kWh)** per bill, not 200 MW.

## Core research question
What does moving free power from 100 to 200 units do to (a) state finances, (b) DISCOM (TNPDCL) health, (c) electricity demand and the grid, (d) who benefits, and (e) the wider economy? And can the same money do more if it's routed into assets (links to Recommendation 3: PM Surya Ghar convergence)?

## Channels to analyse (each maps to one paper section)
| # | Channel | Key question | Method |
|---|---|---|---|
| 1 | **Fiscal** | True annual cost and its trajectory; what spending it crowds out | Bottom-up slab model (`model/`), budget documents |
| 2 | **DISCOM finances** | Does the state pay subsidy on time? Effect on TNPDCL losses, debt, payables to generators | Tariff orders, TNERC true-ups, PFC report data |
| 3 | **Demand rebound** | Do households consume more when marginal units become free? Bunching just under the 500-unit cliff? | Elasticity scenarios; bunching analysis |
| 4 | **Gaming / meter splitting** | Do households split connections to stay ≤500? (Punjab saw this) | New-connection data, comparison with Punjab |
| 5 | **Distribution / equity** | Share of benefit going to the bottom 40% vs the middle class | Consumption bands × income proxies (HCES) |
| 6 | **Grid & peak load** | Evening residential peak growth; extra power purchased at marginal, not average, cost | Load curves, power-purchase cost |
| 7 | **Rooftop solar crowd-out** | Free 200 units erodes rooftop-solar payback at ~2 kW, so PM Surya Ghar uptake may fall | Payback model before/after |
| 8 | **Macro / household welfare** | Disposable income freed per household → consumption multiplier | Simple multiplier / input-output |
| 9 | **Climate** | Extra kWh × grid emission factor | CEA CO2 baseline |

## Comparators (natural experiments)
- **Karnataka – Gruha Jyothi** (200 units/month free, 2023): closest twin.
- **Telangana – Gruha Jyothi** (200 units/month free, 2024).
- **Punjab** (300 units/month free, 2022): domestic demand up ~20% in 2022-23; meter splitting.
- **Delhi** (200 units/month free): Brookings found it generous and poorly targeted.

Identification idea: difference-in-differences comparing TN domestic consumption with neighbouring states that made no such change, before vs after May 2026.

## Hypotheses
- H1: Incremental cost will exceed the official estimate within 2–3 years because of demand rebound and bunching.
- H2: Within the eligible group, larger households near 500 units gain the most (regressive tilt).
- H3: The scheme lowers rooftop-solar uptake among households using < 400 units per bill.
- H4: Routing part of the subsidy into rooftop-solar capital beats the recurring subsidy on 10-year NPV (bridge to Paper 1 / Rec. 3).

## Deliverables
1. Policy brief (4–6 pages), fast, for circulation.
2. Full paper: *Economic & Political Weekly* style article or *Energy Policy*.

See `TRACKER.md` for tasks and owners, `data_sources.md` for sources, `model/` for the cost model.
