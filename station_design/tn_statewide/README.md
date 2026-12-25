# State-wide Tamil Nadu solar + battery charging hub: models, algorithms and 24 stress tests

A screening study for a roadside or perimeter micro-hub that serves electric two-wheelers and autos anywhere in Tamil Nadu. It uses state-average sun, not one city's. Every input is an assumption until it is measured (see [Inputs to verify](#inputs-to-verify)).

## What was asked (team chat, 25 Dec 2026)

1. Design for the average of the whole state, with solar and a battery (BESS).
2. Use the dynamic-tariff algorithms from the Paper 1 material, aiming for the shortest payback.
3. Build at least four base models: dynamic tariff, static tariff, busy area with less power, uncertain customers.
4. Run at least 20 situations: too little power even with storage, fewer customers, no customers, a gloomy sky, and so on.
5. Give the reasoning and a graph for each conclusion. Proceed only if the tests are good.
6. Use the dimension (negative-order) decomposition formula somewhere.

## How the model works

- **One year at 15-minute steps.** All 365 days are simulated side by side, with sun, demand and outages random but repeatable.
- **Sun.** State average 4.25 kWh/kWp/day: Chennai about 4.3, Coimbatore 4.2, Madurai 4.4, Trichy 4.3. The monthly shape dips to about 3.1 in November, and the day-to-day spread is wider in monsoon months.
- **Grid.** TNERC EV time-of-day tariff: ₹6.50 from 09:00 to 16:00, ₹9.75 from 06:00 to 09:00 and 18:00 to 22:00, and ₹8.10 otherwise. On top of that, 5% electricity tax, a fixed charge of ₹55/kW/month on sanctioned load, and ₹3.30/kWh credit for exported solar.
- **Customers.** At the reference price:
  - commuters 30 kWh/day on 260 days, paying ₹6;
  - flexible day users 60 kWh/day on 340 days, willing at ₹9.50;
  - evening and weekend public (delivery two-wheelers and autos) 95 kWh/day every day, willing at ₹11.50.
  - Demand falls 8% for every ₹1 above the reference price. Walk-ins leave after about 1.5 h of waiting.
- **Chargers.** A two-wheeler draws about **1.2 kW**, even from a 3.3 kW socket, and an auto draws 3 kW on AC. A 12 kW light-EV DC charger is optional. A controller keeps the total draw under the sanctioned load (dynamic load management), so there can be more sockets than sanctioned kW.
- **Battery.** LFP, half-C power, 95% efficiency each way, replaced at half cost in year 10.
- **Money.** Discounted payback at 9% over 15 years (10% where we compare with the WhatsApp figures). 2% payment fees, 1.5% of capex a year for O&M, ₹12,000/yr for software.

### Pricing algorithms (set every 15 minutes for day users and the public; commuters stay at ₹6)

| Algorithm | Rule |
|---|---|
| Lookup table | Picks ₹8–15 for the best expected margin, given the TNERC slot, spare sun, battery charge and queue |
| Learning bandit | Learns a price for each state (slot × sun × queue) offline on a separate year |
| Scarcity rule | Price rises as spare sun falls and the queue grows |
| Dimension decomposition | Price from the negative-order score (below) |
| Grid price + markup | TNERC price plus a fixed markup |
| Fixed ₹13 | One price all day |
| Fixed ₹10.5 / ₹12.5 | One price for day users, one for the public |

### Control rules (pilots' rules from Paper 1)

- **Bingo-fuel reserve.** Keep 20% of the battery for grid outages.
- **MacCready throttle.** Raise the price ₹1 when the queue outgrows supply.
- **Wind-triangle correction.** From 13:00 to 16:00, compare the day's solar with the forecast, and top up the battery from ₹6.50 grid power if the evening peak would otherwise run short.

### The dimension decomposition formula

F = Σ cₘ x⁻ᵐ for m = 1–4, with cₘ ∝ (½)ᵐ⁻¹ normalised so Σcₘ² = 1. The score Σ(cₘ x⁻ᵐ)² is 1 when x = 1 and falls towards 0 as x grows. Here x = 1 + spare sun. It is used twice:
1. **Price.** Score from solar ÷ load each step: a high score means scarce sun, so a dearer price.
2. **Battery reserve (new).** Score from tomorrow's forecast ÷ clear sky sets the reserve at 10% + 30% × score, and sizes the evening top-up. A sunny outlook means a small reserve, so the battery is sold; a gloomy outlook means the battery is held.

## Results

### Conclusion 1: the lookup table prices best. The bandit ties it; fixed prices lag.

![Pricing algorithms](charts/1_pricing_algorithms.png)

These runs use the same kit (12 sockets, 15 kWp, 15 kWh), median of 5 simulated years.

| Algorithm | Discounted payback | Average price |
|---|---:|---:|
| Lookup table | 6.4 y | ₹13.25 |
| Learning bandit | 6.4 y | ₹13.29 |
| Scarcity rule | 7.1 y | ₹12.10 |
| Fixed ₹13 | 7.6 y | ₹11.88 |
| Dimension-decomposition price | 7.8 y | ₹11.57 |
| Grid price + markup | 7.8 y | ₹11.60 |
| Fixed ₹10.5 / ₹12.5 | 10.0 y | ₹10.99 |

**Why.** The lookup table knows three things at once: when grid power is cheap (₹6.50 at midday), when sun is spare, and when the queue is long. It charges more only where customers still come. This is the same order as the earlier Paper 1 benchmark: lookup 71%, bandit 69%, negative-order 52%, fixed ₹13 43%. On its own, the decomposition price is too generous on sunny afternoons.

### Conclusion 2: a battery is insurance, not profit. Keep it small (about 15 kWh).

![Battery trade-off](charts/2_battery_tradeoff.png)

On a 12-socket, 15 kWp kit:

| Battery | Discounted payback | Customers served during 4 h daily outages |
|---|---:|---:|
| 0 kWh | 4.6 y | 87% |
| 15 kWh | 6.4 y | 91% |
| 25 kWh | 7.7 y | 93% |
| 50 kWh | over 15 y | 95% |

**Why.** A kWh shifted from midday to the evening peak earns at most ₹9.75 − ₹6.50 = ₹3.25 before losses. At ₹28,000/kWh that never repays the battery. What the battery does buy is service when the grid fails, and the solar-hour grid already covers cloudy days. So the battery is there for **grid outages, not for solar uncertainty**, and 15 kWh is where the service gain per rupee flattens. A **fastest** kit with no solar and no battery would pay back in 3.5 years. We keep solar and a battery because the team asked for resilience; it costs about 3 years of payback.

### Conclusion 3: five models, and which to build

![Five models](charts/3_five_models.png)

| Model | Fastest kit | Best solar + battery kit | Discounted payback | Capex | Stress tests passed |
|---|---|---|---:|---:|---:|
| M1 Dynamic tariff (45 kW sanction) | 12 sockets, grid only, 3.5 y | 12 sockets, 15 kWp, 15 kWh | 6.4 y | ₹14.6 L | **19/24** |
| M2 Static tariff (₹13) | 12 sockets, grid only, 5.1 y | 16 sockets, 20 kWp, 15 kWh | 7.5 y | ₹17.3 L | 15/24 |
| M3 Busy area (1.6× customers), weak grid (15 kW) | 20 sockets, 10 kWp, 3.1 y | 20 sockets, 15 kWp, 15 kWh | 4.5 y | ₹16.0 L | 19/24 |
| M4 Uncertain customers (−20%, wild swings, 10% empty days) | 10 sockets, 10 kWp, 6.5 y | 12 sockets, 20 kWp, 15 kWh | 10.8 y | ₹16.6 L | 3/24 |
| M5 Robust staged hub (20 kW sanction, swap-kiosk lease) | — | Stage 1: 10 sockets, 5 kWp, 15 kWh; stage 2 (if sockets >35% busy): 20 sockets, 10 kWp | 5.4 y | ₹10.2 L, then +₹6.5 L | 19/24 (15/24 without the lease) |

**Why.**
- Dynamic pricing beats static by about 1 year on the same kind of kit.
- The busy site pays fastest, even with a weak grid: the battery and load management stretch a 15 kW connection across 20 sockets.
- Uncertain demand is the real enemy: no hardware choice fixes it.
- Running the M1 kit on a **20 kW sanction instead of 45 kW** cuts the fixed charge by ₹16,500 a year and gives **5.9 y discounted (4.4 y simple)** with no loss of service.

### Conclusion 4: the stress tests. M1, M3 and M5 pass 19 of 24; the WhatsApp design passes 2.

![Stress tests](charts/4_stress_tests.png)

Pass means simple payback ≤ 7 y, discounted payback ≤ 10 y, and at least 85% of customers served.

- **What the solar + battery hubs survive:**
  - monsoon year (−25% sun) and 30% overcast days;
  - evening and random outages, a 20 kW grid, and a weak grid with outages;
  - an aged or failed battery, grid tariff +20%, no export credit;
  - price-sensitive customers, a competitor, a semester break, a heatwave, capex +25%.
- **What M1 fails:**
  - solar panels down all year (simple payback 10.5 y);
  - half the customers (discounted 13.7 y);
  - no customers at all (never pays);
  - the delivery fleet lost (discounted 11.0 y);
  - wild demand swings, where fewer than 85% of customers get served.
- **Pattern.** Every failure is either demand disappearing or the panels being dead all year, and money can't fix either. M3 and M5 fail "Busier" and "Wild swings" only because too many customers are turned away. That is a good problem, solved by stage 2.
- **"Less power, it has to compensate" (tests 12–13).** When grid power is short, the controller compensates in three ways: it cuts flexible users first, raises the price (MacCready), and spends the battery reserve during outages. Commuters stay served, and payback holds at 5.8–5.9 y.

### Conclusion 5: where each kWh comes from

![Day in the life](charts/5_day_in_the_life.png)

On a sunny day, solar covers midday, the battery covers the start of the evening peak, and the grid supplies the rest of the evening. On a cloudy November day, the grid carries midday at the cheap ₹6.50 rate, and the battery still covers part of the evening peak, thanks to the wind-triangle top-up.

### Conclusion 6: the WhatsApp design needs fixing before we proceed

![Team design check](charts/6_team_design_check.png)

| | Claimed | Simulated |
|---|---:|---:|
| kWh sold per year | 67,281 | 38,900 |
| Simple payback | 5.04 y | 6.2 y |
| Discounted payback at 10% | 7.36 y | 11.5 y |
| Stress tests passed | — | 2/24 |

**Why.**
- **Throughput.** 8 sockets with two-wheelers at about 1.2 kW cannot deliver 67,000 kWh a year; queues turn 13% of customers away.
- **DC charger.** The 12 kW DC unit (₹2 L) is never chosen by the search: autos charge well enough on AC sockets.
- **Battery.** At 25 kWh it is too big: 15 kWh gives most of the outage protection at ₹2.8 L less.
- **Fix.** 12 managed sockets, no DC, 15 kWp, 15 kWh, 20 kW sanction.

### Conclusion 7: the dimension decomposition reserve works, but its effect is small

![Dimension decomposition](charts/7_dimension_decomposition.png)

Against a fixed 20% reserve, the decomposition reserve changes yearly cash by −₹352 to +₹704 across six weather and outage scenarios: base +₹704, random outages +₹306, weak grid with outages +₹349, gloomy −₹218, evening outages −₹352. It is a working control law, roughly neutral in money, that adapts the reserve to the forecast instead of fixing it. It is worth testing with real forecasts and outage logs, where a fixed reserve is either wasted or too small.

## Recommended station specification

| Item | Specification |
|---|---|
| Site | Roadside or perimeter semi-public hub, open 365 days including evenings and weekends |
| Sanctioned load | 20 kW (LT EV tariff, well under the 50 kW tier); controller caps the draw |
| Chargers | 12 × 3.3 kW smart AC sockets with OCPP and load management; autos use the same sockets at 3 kW |
| DC charger | None at the start; add a 12 kW light-EV DC unit only with a signed auto or delivery fleet contract |
| Solar | 15 kWp rooftop or canopy, grid-tied, about 22,500 kWh/yr at state-average sun |
| Battery | 15 kWh LFP (12 kWh usable); reserve set by the dimension-decomposition rule (10–40%) |
| Pricing | Lookup table every 15 min: commuters ₹6; others ₹8–15 by TNERC slot, spare sun, battery and queue (averages about ₹13); MacCready +₹1 when queues build |
| Battery control | Charge from spare sun; discharge from 06:00 to 09:00 and 16:00 to 22:00; wind-triangle top-up from 13:00 to 16:00 on gloomy days |
| Capex | About ₹14.6 lakh before subsidy |
| Payback (simulated) | 4.4 y simple, 5.9 y discounted (9%) |
| If demand is uncertain | Build in stages (M5): 10 sockets, 5 kWp, 15 kWh first (₹10.2 L), and expand when sockets are more than 35% busy |

## Foundation: best kit by the negative-dimension decay formula ([foundation.py](foundation.py))

Asked: decide the best station with our decay formula so the money is back within 7 years, and test it hard before building anything else on it.

**Method.**
1. **Rank the charging factors.** Each of 13 factors is moved from its low to its high value on the reference kit. The bigger the payback swing, the higher the rank.
2. **Turn ranks into orders.** Rank 1 becomes order m = 1, and so on. Weights cₘ ∝ (½)ᵐ⁻¹, normalised so Σcₘ² = 1.
3. **Score each kit.** For factor m, xₘ = 1 + tolerance, where tolerance is the share of the factor's bad range the kit absorbs before payback crosses 7 years (above 1 means it survives the whole range with slack). Fragility F = Σ(cₘ xₘ⁻ᵐ)². F = 1 means it breaks on everything; F near 0 means a safe margin on the factors that matter.
4. **Keep only kits with money in pocket by 7 years.** 680 kits were tried. 195 pay back within 7 years on the base case; 10 still do across random years (median discounted ≤ 7 and 90th-percentile simple ≤ 7, over 40 random years each). The lowest-F kit among those 10 wins.
5. **Test the winner hard.** 300 random years with all 13 factors varied together, the 24 stress tests, a resilience curve (8 battery sizes × 4 outage lengths) and 5 vehicle mixes.

**Which factors matter.** Customer numbers come first (m = 1, swing 4.4 y), then capex (3.2 y), price sensitivity (2.8 y) and delivery/public customers (2.5 y). Sun, outages, patience, auto share and the export credit each move payback by under a year. The halving weights mean the top four set almost all of the score.

![Factor orders](charts/F1_factor_orders.png)

**Best model: 10 sockets, 10 kWp, 10 kWh, 15 kW sanction, no DC, lookup pricing. About ₹10.8 lakh; 4.0 y simple and 5.3 y discounted on the base case.** It has the lowest fragility (0.26) and is also the cheapest kit that keeps the 7-year promise. Shortest payback picks 12 sockets on the same kit (F 0.28); highest NPV picks 20 kWp on a 20 kW sanction (F 0.35, money back later).

![Decay selection](charts/F2_decay_selection.png)

**Uncertainty bands.** Over 300 random years, discounted payback is 5.4 / 6.9 / 10.2 years (10th / 50th / 90th percentile). Money is back within 7 years in **97% of years on simple payback, but only 53% at a 9% discount rate**. The chat design (8 sockets + DC, 20 kWp, 25 kWh, 45 kW) has a median of 14 years and never makes 7 discounted.

![Uncertainty bands](charts/F3_uncertainty_bands.png)
![Winner robustness](charts/F5_winner_robustness.png)

**Price of resilience.** Each 5 kWh of battery adds about 0.7 years of discounted payback. With a 4-hour daily outage it buys roughly 1.2 points of customers served. The 7-year line is crossed between 20 and 25 kWh. Up to 20 kWh is affordable insurance; past 25 kWh the curve turns steep: 35 kWh costs 11 years for under 2 more points. Without outages the battery buys no service at all, only peak-tariff savings.

![Resilience curve](charts/F4_resilience_curve.png)

**Stress tests: 18 of 24 pass.** The failures:
- Zero solar: 11.6 y discounted.
- No customers.
- Three where money is fine but service drops below 85%:
  - 30% busier: 82% served, payback 4.7 y.
  - 2–4 h daily outages: 84% served.
  - Wild demand swings: 78% served.

Adding sockets fixes the service failures. A 12-socket, 15 kWh version passes 19 of 24, but its median discounted payback rises to 7.9 years. So the base kit is right for an unknown site, and sockets should be added when queues show up.

**Which vehicles to target.** All five mixes pay back within 7 years discounted:
- Delivery two-wheeler hub: 5.3 y.
- Auto stand: 5.3 y, 95% served.
- Balanced: 5.2 y.
- Quiet small town: 6.6 y.
- Commuter-heavy campus: 7.0 y, because commuters pay the ₹6 rate.

Paying public riders carry the station; commuters fill the sockets but not the pocket.

![Vehicle mixes](charts/F6_vehicle_mixes.png)

**What this foundation says.** "Money back in 7 years" holds as simple payback for almost any year. As discounted payback it is a coin flip, and customer numbers decide which side it lands on. Before building anything bigger, count real arrivals at the site.

**Conference readiness.** The technical checks pass 22/22: reproducibility, physics, statistics, robustness of the decay pick and fair comparison. Only 2 of 7 data and validation checks pass, because demand, tariff and solar are still assumed. See [CONFERENCE_CHECK.md](CONFERENCE_CHECK.md) for the verdict by venue and the fixes that turn it to accept.

**Chart convention.** In every chart, inputs (designs, scenarios, factors, time) are on x and outputs (payback, cash, service) are on y. Long category lists use wide layouts.

## Inputs to verify

- **TNERC.** Confirm the EV ToD rates, fixed charge, electricity tax and the net-metering cap in the current tariff order.
- **Sun.** State-average monthly yields (PVGIS or NIWE data for the four cities).
- **Real two-wheeler charger draw.** It decides how many sockets are needed.
- **Demand and willingness to pay.** Count arrivals by hour at a candidate site for four weeks, and survey prices.
- **Costs.** Get quotes for sockets, solar per kWp and LFP per kWh. Check the TN EV Policy 2023 subsidy (25%) and the swap-kiosk lease (₹4,000/month). The subsidy is not counted anywhere; the lease is counted only in M5.

## Limitations

- Demand is synthetic, and it is the same each year apart from 0.5% a year degradation. There is no growth path.
- Arrivals are modelled as a flow of energy, not as individual vehicles.
- The bandit trains offline. A live one would lose money while it learns.
- Grid outage patterns are assumed, not taken from TANGEDCO logs.
- Land rent, staff and security are not included.

## Run it

```bash
pip install numpy matplotlib pandas
python tn_station.py     # about 30 s on 4 cores; writes results/tn_results.json
python make_charts.py    # writes charts/
python foundation.py     # about 3 min on 4 cores; writes results/foundation.json
python foundation_charts.py
python conference_check.py  # reviewer-style checks; writes results/conference_check.json
```
