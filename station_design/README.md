# Minimum-payback EV charging station for Indian conditions

Follow-up: [state-wide Tamil Nadu solar + battery hub, 5 models and 24 stress tests](tn_statewide/README.md).

A screening study. Every input is an assumption until it is replaced with measured data (see [What to measure next](#what-to-measure-next)).

## The question

Which mix of chargers, solar and battery, run by which operating rule, pays back fastest for a given **vehicle mix** (two-wheelers, three-wheelers, cars) and **daily volume**, while still serving people?

**Service rules** (a design must meet both):
- Employees get at least 90% of the energy they need.
- At most 10% of walk-in customers are turned away.

## What was searched

| Dimension | Values |
|---|---|
| Vehicle mix (2W / 3W / car) | 5 named mixes, plus all 66 mixes in 10% steps |
| Vehicles per weekday | 60, 120, 240 (the 66-mix sweep at 120) |
| LEV points (3.3 kW, for 2W and 3W) | 0–96 |
| Car AC points (7.4 kW) | 0–16 |
| DC fast chargers (30 kW) | 0–3 |
| Solar | 0–300 kWp, capped at the station's connected charger kW (the usual Indian net-metering cap) |
| Battery | 0, 30, 60 kWh |
| Operation | No agent · Agent manages the queue · Queue plus daily "chase the sun" mode |

That is about **10,000 designs per scenario** and 81 scenarios, each simulated over 40 sample days (28 weekdays, 12 weekends) at 15-minute steps. The weather is the same Coimbatore-like model used in Paper 1.

## Results

### Best design per scenario (shortest discounted payback that meets service)

| Vehicle mix (2W/3W/car) | Vehicles/day | LEV | Car AC | DC | Solar kWp | Capex | Discounted payback | Simple payback |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| India EV sales 2025 (57/35/8) | 60 | 16 | 2 | 0 | 40 | ₹20.7 L | 9.8 y | 6.3 y |
| India EV sales 2025 | **120** | **32** | **2** | **0** | **60** | **₹31.5 L** | **8.4 y** | **5.7 y** |
| India EV sales 2025 | 240 | 64 | 6 | 1 | 150 | ₹85.1 L | 7.7 y | 5.4 y |
| Urban public hub (50/30/20) | 120 | 24 | 6 | 1 | 100 | ₹58.1 L | 7.7 y | 5.4 y |
| Car-heavy 2030 (45/15/40) | 120 | 24 | 8 | 2 | 100 | ₹68.1 L | 7.2 y | 5.1 y |
| Two-wheeler city (80/15/5) | 120 | 48 | 2 | 0 | 100 | ₹50.7 L | 14.0 y | 7.8 y |
| Workplace today (85/0/15) | 120 | 48 | 4 | 1 | 100 | ₹60.7 L | >15 y | 8.1 y |

The best designs use **no battery** in any scenario, and the agent-run queue in every scenario. Full results are in [results/best_designs.json](results/best_designs.json), and all designs in `results/all_designs.csv.gz`.

![Payback for every vehicle mix](charts/1_mix_heatmap.png)
![Payback by mix and volume](charts/2_payback_by_scenario.png)
![Value of the agent](charts/3_agent_value.png)

### Findings

1. **Payback is set by the vehicle mix.** At 120 vehicles a day, payback rises from 4.5 years (mostly cars) to more than 15 years (90% or more two-wheelers). An employee two-wheeler buys about 1.5 kWh at ₹6, roughly ₹9 a visit. A walk-in car on DC buys about 15 kWh at ₹20, roughly ₹300.
2. **Busier is faster.** For the India 2025 mix, payback goes from 9.8 y (60/day) to 8.4 y (120/day) to 7.7 y (240/day), because fixed costs are spread over more customers.
3. **An agent running the queue is the biggest single win.** It tells employees when their vehicle is full, and plugs in the next parked one. Without it, vehicles stay plugged in all day: the station needs about twice the sockets, and payback goes from 8.4 y to 12.3 y (India mix) or past 15 y (car-heavy, urban).
4. **"Chase the sun" mode makes payback worse** (8.4 y → 9.8 y on the India mix). Indian office arrivals around 9:15 already line up with solar hours, so delaying charging only holds sockets that walk-in customers need. This is a useful negative result.
5. **Batteries do not pay**, even at half price (₹11,000/kWh). The charging load already sits under the solar curve.
6. **DC fast chargers enter the best design once cars are about 10–20% of arrivals.** Below that, two car AC points are enough.
7. **Rules of thumb from the best designs:** 1 LEV point for every 3–4 two- and three-wheelers a day, 1 car charging point (AC or DC) for every 4–6 cars a day, and solar of about 0.5–0.65 of the connected charger kW.

### How fragile is the India 2025 answer? (120 vehicles/day, one input changed at a time)

| Change | Discounted payback | Design change |
|---|---:|---|
| Base case | 8.4 y | — |
| Walk-in prices −20% | 13.0 y | more solar |
| Walk-in prices +20% | 5.5 y | less solar |
| Employee price ₹8 (not ₹6) | 7.3 y | none |
| Employee price ₹4 | 9.8 y | more solar |
| Solar cost −20% | 6.6 y | none |
| LEV point cost doubled | 10.1 y | +2 car AC, more solar |
| Grid tariff +20% | 9.5 y | more solar |
| No export credit | 9.4 y | none |
| Battery cost halved | 8.4 y | still no battery |

The layout of **32 LEV points and 2 car AC points survives every case**. Walk-in prices are the biggest risk to payback. The full output is in [results/sensitivity.txt](results/sensitivity.txt).

## Where the LLM agents fit ([agents.py](agents.py))

| Agent | Decides | Bounded by | If it fails |
|---|---|---|---|
| Queue manager | When to tell employees their vehicle is full; which parked vehicle is plugged in next | Fixed first-come order and grace time | No notifications, which is the "no agent" case above |
| Operator | Each morning: first-come or solar-following mode, from the forecast and bookings | Must pick one of two modes | Forecast threshold rule |
| Scout | Vehicle-mix scenarios for a described site | Shares in 0–1 summing to 1; 20–400 vehicles/day | Preset scenarios |
| Advisor | A recommendation, a risk and the next measurement | Three short text fields; cannot approve spending or set prices | Template |

No agent can change prices, buy equipment or move money. Every reply is checked against a schema, and on any failure the station falls back to a rule. The simulation runs offline with the rule stand-ins. Live mode calls Claude (Opus 5.6) through the Anthropic SDK with structured outputs. The guardrails are covered by [test_agents.py](test_agents.py) (9 tests, mocked replies). Live mode has not been run against the real API from here.

## The design in analogies

- **Biological: the heart's valves.** The queue agent works like heart valves. Without valves, blood sloshes back and the heart must be twice as big to move the same flow. Without the agent, a full bike sits on a socket all day, and the station needs twice the sockets. Valves cost almost nothing next to the muscle they save.
- **Environmental: a pollinator mix.** A meadow with only one kind of flower supports few pollinators. A station with only employee two-wheelers is a monoculture: steady but low-value visits. Adding cars and autos is biodiversity, and the station's "ecosystem income" rises.
- **Physical: impedance matching.** Solar sized to the charging load, like a load matched to its source, transfers the most energy usefully. Oversized solar reflects power back to the grid at ₹3.3 instead of using it at ₹8. The net-metering cap enforces the match.
- **Universal: the Goldilocks zone.** Too few sockets turn customers away; too many sit idle and stretch payback. Each vehicle mix has a narrow band of socket counts where payback is shortest, much as a planet's orbit has a narrow band where water stays liquid.
- **Body: ATP on demand.** Muscles do not store much ATP; they make it as they need it. The station likewise does better making solar energy as vehicles need it than storing it in a battery, which is why batteries never pay here.

## Assumptions and sources

| Input | Value used | Basis |
|---|---|---|
| India EV sales mix 2025 | 57% 2W, 35% 3W, 8% car | [Vahan via AIR News](https://newsonair.gov.in/indias-electric-vehicle-market-accounts-for-8-of-new-vehicle-registrations-in-2025-vahan-portal-data/), [Autocar Pro CY2025](https://www.autocarpro.in/analysis/ev-sales-in-india-hit-record-227-million-in-cy2025-all-4-segments-scale-new-highs-130452) |
| LEV point 3.3 kW installed | ₹15,000 | Bolt.Earth gives ₹10,000–40,000+ ([guide](https://bolt.earth/blog/ev-charging-station-cost-in-india)) |
| Car AC 7.4 kW installed | ₹50,000 | ₹27,000–80,000 hardware ([Bolt.Earth](https://bolt.earth/blog/ev-charging-station-cost-in-india), [IndiaMART](https://m.indiamart.com/impcat/ev-charging-station.html)) |
| DC 30 kW installed | ₹9 lakh | ₹3–15 lakh hardware plus ₹2–4 lakh installation ([Bolt.Earth](https://bolt.earth/blog/how-much-is-an-ev-fast-charger-in-india-2026-price-and-roi-guide), [Pulse Energy](https://pulseenergy.io/blog/ev-charger-financing-in-india)) |
| Rooftop solar | ₹42,000/kWp | Assumption; get commercial quotes |
| Battery (LFP with converter) | ₹22,000/kWh | Assumption |
| Prices | Employees ₹6; walk-in 2W ₹12, 3W ₹10, car AC ₹14, DC ₹20 per kWh | Assumptions; Indian public DC is typically ₹18–25 |
| Grid | ₹8/kWh, +25% from 18:00 to 22:00, ₹150/kW/month on high draw, export ₹3.3 | Assumptions; check the 2026-27 TNERC tariff order |
| Vehicles | 2W draws 0.75 kW, needs 1–2.5 kWh; 3W 2.5 kW, 4–7 kWh; car 7.2 kW AC or 30 kW DC, 8–20 kWh | Typical onboard chargers and batteries |
| Customers | 60% of 2W and cars are employees (9:15 to 17:45); walk-ins peak around midday and evening; autos midday and early morning | Assumption |
| Money | 9% discount rate, 15 years, 2% payment fees, battery replaced at 50% cost in year 10 | Same discount rate as Paper 1 |

## Limitations

- Demand is fixed: no growth over time, and no customers lost to higher prices (Paper 1's `sim/` models both).
- No land, staff or transformer upgrade costs beyond the ₹9 lakh DC allowance.
- The net-metering cap uses charger kW as the sanctioned load. Verify the actual TNERC rule.
- Battery-swapping for autos, and vehicle-to-grid, are not modelled.
- The "agent" in the simulation is its rule stand-in. A live LLM operator is wired up and tested with mocked replies only.

## What to measure next

1. Count arrivals by vehicle type and hour at the candidate site for four weeks.
2. Survey walk-in willingness to pay (the biggest payback risk).
3. Get quotes for solar per kWp and for LEV points.
4. Confirm the TNERC net-metering cap and the commercial EV tariff.

## Run it

```bash
pip install numpy pandas matplotlib
python station.py        # about 3 minutes on 4 cores; writes results/
python make_charts.py    # writes charts/
python -m unittest test_agents
```

Live agents (optional): `pip install anthropic`, then `ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`, then `python agents.py --live`. Opus 5.6 needs 30-day data retention; use `claude-opus-5-5` under zero data retention.
