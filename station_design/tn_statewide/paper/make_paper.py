"""Builds the conference paper in two layouts from the results JSONs and paper/figs:
paper_one_column.docx and paper_two_column.docx (IEEE-style). Run from station_design/tn_statewide:
    python paper/figs.py && python paper/drawio_build.py && python paper/make_paper.py
Figure, table and reference numbers are assigned automatically in order of appearance."""
import json
import pathlib
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIG = ROOT / "paper" / "figs"
R = lambda n: json.loads((ROOT / "results" / n).read_text())
CAL = json.loads((ROOT / "data" / "calibration.json").read_text())
FJ, FC, FM = R("foundation.json"), R("foundation_calibrated.json"), R("foundation_market.json")
S, D, GP, AB = R("sizing_algorithms.json"), R("dynamic_layer.json"), R("grid_physics.json"), R("ablation.json")
T = GP["transformer"]
DEC = "Decay formula (lowest fragility)"


def rv(f):
    return f["rivals"][DEC]


# ------------------------------------------------------------------------------------------------
# Numbers used in the text
fin = S["final"]
ga, pso, sa, rnd = fin["Genetic algorithm"], fin["Particle swarm"], fin["Simulated annealing"], fin["Random search"]
cg, milp = fin["Exhaustive coarse grid"], fin["Deterministic MILP"]
q = GP["queue"]
qb = {r["sockets"]: r for r in q["curves"]["Base demand"]}
q30 = {r["sockets"]: r for r in q["curves"]["+30% customers"]}
lol = {k: T[k]["lol_h"] for k in T if not k.startswith("_")}
L_HOME, L_FIX, L_LK, L_CAP = (lol["Homes only"], lol["Hub, fixed ₹13, no battery"], lol["Hub, lookup pricing + 10 kWh"],
                              lol["Hub, lookup + 10 kWh, peak cap 8 kW"])
SW = GP["sweep"]
sm = lambda t, c: D["summary"][f"20|{t}|{c}"]["cash1"]
FIXB, TRUTH, DACL, RUNM = ("Lookup, assumed 0.08", "Lookup, told the truth", "DAC-L (decay-adaptive learner)",
                           "Running-mean learner")
gap = lambda t: (sm(t, DACL) - sm(t, FIXB)) / (sm(t, TRUTH) - sm(t, FIXB)) * 100
dr = lambda k, c: D["drift"][f"{k}|{c}"]["cash1"]
L = lambda x: f"₹{x / 1e5:.1f} L"
K = lambda x: f"₹{x / 1e3:.0f}k"
els = CAL["shenzhen"]
pr = CAL["tamil_nadu"]

TITLE = ("Size Once, Price Every Fifteen Minutes: Payback-Constrained Sizing and Online Price Learning "
         "for Solar–Battery Two-Wheeler Charging Hubs in Tamil Nadu")
AUTHORS = "V. S. Sai Siddardh, [Co-author names], and Dr. Anu [Surname]"
AFFIL = "[Department], [Institution], [City], Tamil Nadu, India · [email addresses]"

ABSTRACT = (
    "Small charging hubs for electric two- and three-wheelers are the cheapest way to electrify India's most common "
    "vehicles, yet investors ask a single question: will the money come back within seven years? This paper answers "
    "it for Tamil Nadu with a two-layer framework. Layer 1 fixes the hardware (sockets, rooftop PV, LFP battery and "
    "sanctioned load) by minimising a negative-dimension decay fragility score, in which thirteen uncertainties are "
    "ranked by their effect on payback and weighted by a halving series, plus a penalty for missing the seven-year "
    "target across random years. Layer 2 sets the charging price every 15 minutes and learns how customers respond "
    "to price with a decay-adaptive learner (DAC-L) that probes ±₹1. Inputs are calibrated to TNERC Tariff Order 6 of "
    "2025, NASA POWER irradiance for four cities, 18,061 Shenzhen chargers (price elasticity "
    f"{els['elasticity']:.2f}) and {pr['stations']:,} Tamil Nadu stations. Over a 292,144-kit design space, a genetic "
    f"algorithm finds a {L(ga['capex'])} kit with a median discounted payback of {ga['mc']['disc_p50']:.1f} years that "
    f"meets the target in {100 * ga['mc']['p_disc_7']:.0f}% of random years, against {milp['mc']['disc_p50']:.1f} years "
    f"and {100 * milp['mc']['p_disc_7']:.0f}% for a deterministic MILP. Dynamic pricing shortens payback from 7.6 to "
    f"6.4 years for the same kit, and DAC-L recovers {gap(0.018):.0f}–{gap(0.055):.0f}% of the value of knowing the "
    "true price response. Grid-side checks show that, on a shared 100 kVA transformer, a fixed-price hub doubles "
    f"insulation ageing ({L_HOME:.0f} to {L_FIX:.0f} equivalent hours per year), and that pricing with a 10 kWh "
    f"battery and an evening import cap brings it back to {L_CAP:.0f} hours.")
KEYWORDS = ("Electric two-wheeler charging, solar PV, battery storage, sizing, payback, dynamic pricing, "
            "online learning, metaheuristics, transformer ageing, Tamil Nadu.")

REFS = {
    "li24": 'Y. Li, F. Qiu, Y. Chen, and Y. Hou, "Adaptive distributionally robust planning for renewable-powered fast '
            'charging stations under decision-dependent EV diffusion uncertainty," IEEE Trans. Smart Grid, vol. 15, '
            'no. 6, pp. 5853–5870, Nov. 2024, doi: 10.1109/TSG.2024.3410910.',
    "zeng24": 'H. Zeng, Y. Sheng, H. Sun, Y. Zhou, Y. Xue, and Q. Guo, "A conic relaxation approach for solving '
              'Stackelberg pricing game of electric vehicle charging station considering traffic equilibrium," IEEE '
              'Trans. Smart Grid, vol. 15, no. 3, pp. 3080–3097, May 2024, doi: 10.1109/TSG.2023.3329651.',
    "wang24": 'W. Wang, Y. Liu, W. Wei, and L. Wu, "A bilevel EV charging station and DC fast charger planning model '
              'for highway network considering dynamic traffic demand and user equilibrium," IEEE Trans. Smart Grid, '
              'vol. 15, no. 1, pp. 714–728, Jan. 2024, doi: 10.1109/TSG.2023.3275013.',
    "dim23": 'E. Dimanchev, S.-E. Fleten, D. MacKenzie, and M. Korpås, "Accelerating electric vehicle charging '
             'investments: A real options approach to policy design," Energy Policy, vol. 181, Art. 113703, 2023.',
    "tnerc": "Tamil Nadu Electricity Regulatory Commission, Tariff Order No. 6 of 2025 (retail supply tariff, "
             "LT-VII and HT-V EV charging categories), Chennai, 2025.",
    "nasa": "NASA Langley Research Center, POWER Project, Data Access Viewer and API (daily and climatology "
            "irradiance and temperature). [Online]. Available: https://power.larc.nasa.gov",
    "stevcdp": "Intelligent Systems Lab, Sun Yat-sen University, ST-EVCDP: Spatio-temporal EV charging demand and "
               "price dataset, Shenzhen. [Online]. Available: https://github.com/IntelligentSystemsLab/ST-EVCDP",
    "ferreira": 'K. J. Ferreira, D. Simchi-Levi, and H. Wang, "Online network revenue management using Thompson '
                'sampling," Operations Research, vol. 66, no. 6, pp. 1586–1602, 2018.',
    "holland": "J. H. Holland, Adaptation in Natural and Artificial Systems. Ann Arbor, MI, USA: Univ. Michigan "
               "Press, 1975.",
    "pso": 'J. Kennedy and R. Eberhart, "Particle swarm optimization," in Proc. IEEE ICNN, Perth, Australia, 1995, '
           'pp. 1942–1948.',
    "sa": 'S. Kirkpatrick, C. D. Gelatt, and M. P. Vecchi, "Optimization by simulated annealing," Science, vol. 220, '
          'no. 4598, pp. 671–680, 1983.',
    "highs": 'Q. Huangfu and J. A. J. Hall, "Parallelizing the dual revised simplex method," Math. Program. Comput., '
             'vol. 10, pp. 119–142, 2018.',
    "gross": "D. Gross, J. F. Shortle, J. M. Thompson, and C. M. Harris, Fundamentals of Queueing Theory, 4th ed. "
             "Hoboken, NJ, USA: Wiley, 2008.",
    "c5791": "IEEE Guide for Loading Mineral-Oil-Immersed Transformers and Step-Voltage Regulators, IEEE Std "
             "C57.91-2011.",
    "c57110": "IEEE Recommended Practice for Establishing Liquid-Immersed and Dry-Type Power and Distribution "
              "Transformer Capability When Supplying Nonsinusoidal Load Currents, IEEE Std C57.110-2018.",
    "ieee519": "IEEE Standard for Harmonic Control in Electric Power Systems, IEEE Std 519-2022.",
    "ieee1547": "IEEE Standard for Interconnection and Interoperability of Distributed Energy Resources with "
                "Associated Electric Power Systems Interfaces, IEEE Std 1547-2018.",
    "iec61851": "Electric Vehicle Conductive Charging System – Part 1: General Requirements, IEC 61851-1:2017.",
    "iso15118": "Road Vehicles – Vehicle to Grid Communication Interface, ISO 15118-20:2022.",
    "ocpp": "Open Charge Alliance, Open Charge Point Protocol (OCPP) 2.0.1, 2020.",
}

# ------------------------------------------------------------------------------------------------
# Content: ("h1", text) | ("h2", text) | ("p", text) | ("fig", key, caption) | ("tab", key, caption, rows)
# | ("eq", text) | ("list", [items])
C = []
h1 = lambda t: C.append(("h1", t))
h2 = lambda t: C.append(("h2", t))
p = lambda t: C.append(("p", t))
fig = lambda k, cap: C.append(("fig", k, cap))
eq = lambda t: C.append(("eq", t))
tab = lambda k, cap, rows: C.append(("tab", k, cap, rows))
lst = lambda items: C.append(("list", items))

h1("Introduction")
p("Two-wheelers and autorickshaws make up most of India's vehicle fleet, and in Tamil Nadu they carry commuters, "
  "students and a fast-growing fleet of delivery riders. Their batteries are small (2–6 kWh), so they can charge "
  "from ordinary AC sockets at a hub that costs a fraction of a car fast-charger. The barrier is commercial rather "
  "than technical: an owner who borrows ₹5–15 lakh wants the money back within about seven years, before the "
  "chargers and the battery need replacing. A design that pays back in a typical year can still fail in a monsoon "
  "year, in a year with fewer riders, or when a competitor opens next door.")
p("Recent planning work has moved towards rigorous uncertainty models: distributionally robust planning of "
  "renewable-powered fast-charging stations under decision-dependent EV diffusion {ref:li24}, Stackelberg pricing "
  "with traffic equilibrium solved by conic relaxation {ref:zeng24}, bilevel highway charger planning with user "
  "equilibrium {ref:wang24}, and real-options valuation showing that delayed, staged investment is often the "
  "rational response to demand risk {ref:dim23}. These methods target car fast-charging on large networks, assume "
  "that price response is known, and report a cost or a point estimate of payback. A small two-wheeler hub owner "
  "needs something different: a kit that keeps the seven-year promise across many plausible years, and a "
  "controller that keeps earning after the hardware is fixed, even when nobody knows how price-sensitive the "
  "local riders are.")
p("This paper separates the two decisions in time, as {fig:framework} shows. The hardware is sized once; the price "
  "is set every 15 minutes. The contributions are:")
lst(["A negative-dimension decay fragility score that ranks thirteen uncertainties by their effect on payback and "
     "weights them by a halving series, combined with a seven-year penalty over random years, used to size the "
     "hub (Section III-D).",
     "A head-to-head comparison of a genetic algorithm, particle swarm, simulated annealing and random search on a "
     "292,144-kit space against a deterministic mixed-integer linear program (MILP), under one evaluation budget.",
     "DAC-L, an online learner that probes prices by ±₹1 and remembers its weekly estimates through the same decay "
     "kernel, so that dynamic pricing keeps working when the true price response is unknown or drifts.",
     "Calibration to public data (TNERC tariff, NASA POWER, 18,061 Shenzhen chargers, Tamil Nadu station prices) and "
     "grid-side checks drawn from IEEE practice: an M/M/s/K queue for socket count and IEEE C57.91/C57.110 "
     "transformer ageing on a shared distribution transformer."])
p("Section II describes the system and data, Section III the methods, Section IV the results, and Sections V–VI "
  "discuss limitations and conclude.")

h1("System and Data")
h2("Hub topology")
p("The reference hub ({fig:topology}) has ten 230 V AC sockets (1.2 kW for two-wheelers, 3 kW for autos), 10 kWp of "
  "rooftop PV, a 10 kWh LFP battery on a bidirectional inverter, and a 15 kW LT sanction from a 100 kVA distribution "
  "transformer shared with homes on the same feeder. The sockets follow IEC 61851 {ref:iec61851} and report to an "
  "OCPP 2.0.1 back end {ref:ocpp}; the inverters follow IEEE 1547 {ref:ieee1547}. An AC-coupled bus is assumed "
  "because the loads are AC sockets. A DC-coupled bus would save one conversion stage for battery-to-vehicle energy "
  "but needs DC chargers, which two-wheelers rarely accept.")
fig("topology", "Reference hub. PV and battery share a 415 V AC bus with the sockets; the grid connection is a 15 kW "
    "sanction from a 100 kVA transformer that also supplies nearby homes. The controller sends a price signal every "
    "15 minutes.")
h2("Grid tariff")
p("TNERC Tariff Order 6 of 2025 {ref:tnerc} prices EV charging by time of day ({fig:tariff}): ₹6.50/kWh from 09:00 to "
  "16:00, ₹9.75/kWh from 06:00 to 09:00 and 18:00 to 22:00, and ₹8.10/kWh otherwise, plus 5% electricity tax, a "
  "fixed charge of ₹55/kW/month on sanctioned load, and ₹3.30/kWh for exported solar. The cheap solar window "
  "overlaps the PV peak, so the evening peak is where storage and pricing can earn money.")
fig("tariff", "TNERC time-of-day tariff for EV charging (Order 6 of 2025). Shaded bands mark the solar window and "
    "the evening peak.")
h2("Demand shape and price response")
p("Riders are split into commuters parked all day (30 kWh/day at a flat ₹6), flexible users (60 kWh/day) and public "
  "walk-ins such as delivery riders and autos (95 kWh/day). Each class buys less as price rises:")
eq("d(p) = clip[1 − b (p − p_ref), 0, 1.3]")
p("where b is the price sensitivity per rupee and p_ref the class reference price (₹9.5 flexible, ₹11.5 public). "
  f"From the ST-EVCDP dataset {{ref:stevcdp}} of 18,061 Shenzhen chargers, a two-way fixed-effects regression on the "
  f"zone × hour panel with zone-bootstrap confidence intervals gives an elasticity of {els['elasticity']:.2f} "
  f"(95% CI {els['elasticity_ci'][0]:.2f} to {els['elasticity_ci'][1]:.2f}), i.e. b ≈ 0.035 per rupee, less than "
  "half the 0.08 assumed at the start. The measured hourly shape ({fig:demand_profile}) is flatter than the assumed "
  f"public profile: {100 * sum(els['hourly_profile'][i] for i in list(range(0, 6)) + list(range(22, 24))):.0f}% of "
  "energy is drawn at night. Day-to-day spread is σ = 0.20 (log scale) and within-day noise follows AR(1) with "
  f"σ = {els['intraday_sigma']:.2f} and φ = {els['intraday_phi']:.2f}.")
fig("demand_profile", "Hourly share of daily charging energy: assumed public-rider profile versus the measured profile "
    "of 18,061 Shenzhen chargers.")
h2("Solar resource and market prices")
p("NASA POWER irradiance {ref:nasa} for Chennai, Coimbatore, Madurai and Tiruchirappalli, with a performance ratio of "
  f"0.77 and a 3% tilt gain, gives {CAL['solar']['state_annual_kwh_per_kwp']:,.0f} kWh/kWp/yr against 1,497 assumed "
  "({fig:solar}). Coimbatore's south-west monsoon dip is the deepest. Of the "
  f"{pr['stations']:,} Tamil Nadu stations in a public directory, {pr['priced']} list a price ({{fig:tn_prices}}); the "
  f"median is ₹{pr['ac_price_p10_p50_p90'][1]:.1f}/kWh for AC and ₹{pr['dc_price_p10_p50_p90'][1]:.0f}/kWh for DC, "
  "far above the ₹13 assumed in our base case ({tab:params}). The model price is therefore conservative.")
fig("solar", "Monthly PV yield from NASA POWER for four Tamil Nadu cities against the model assumption.")
fig("tn_prices", "Advertised charging prices of Tamil Nadu stations, AC (≤22 kW) and DC (>22 kW). The dashed line is "
    "the base-case model price.")
tab("params", "Main Model Parameters", [
    ("Item", "Value"),
    ("Time grid", "365 days × 96 steps of 15 min, vectorised over days"),
    ("Tariff", "₹6.50 / 8.10 / 9.75 per kWh, +5% tax, ₹55/kW/month, export ₹3.30"),
    ("Demand", "Commuters 30, flexible 60, public 95 kWh/day; patience 1.5 h"),
    ("Price response", "b = 0.08/₹ (assumed), 0.035/₹ (measured, range 0.018–0.055)"),
    ("Battery", "LFP, round-trip η = 0.95, 20% reserve, half replaced in year 10"),
    ("Capex", "AC socket ₹18k, DC ₹2 L, PV ₹40k/kWp, BESS ₹28k/kWh, fixed ₹2.2 L"),
    ("Finance", "9% discount rate, 15 years, O&M 1.5%/yr, fees 2%"),
    ("Target", "Discounted payback ≤ 7 years"),
])

h1("Methodology")
h2("Two-layer framework")
p("{fig:framework} summarises the method. The real-data layer feeds a year simulator that is shared by both layers. "
  "Layer 1 searches the hardware space once; Layer 2 runs inside every simulated year, so each candidate kit is "
  "judged with the controller it will actually have. Validation covers random years, 24 named stress tests, a queue "
  "check and transformer ageing.")
fig("framework", "Two-layer framework. Hardware is sized once against the decay fragility score; price and battery "
    "are controlled every 15 minutes; both are validated on the same year simulator.")
h2("Year simulator and dispatch")
p("Each 15-minute step follows {fig:dispatch_flow}. The controller first picks the price, riders arrive and queue "
  "for up to 1.5 h, and the load is served from PV first. The battery may discharge above a 20% reserve outside the "
  "solar window (the 'bingo' rule); the grid supplies the rest up to the sanction, optionally capped in the evening "
  "peak. During the solar window a low battery is topped up at ₹6.50 for the evening (the 'triangle' rule), and any "
  "unserved demand is throttled by priority so that commuters keep a share (the 'MacCready' rule). Revenue, grid "
  "bill, export and state of charge are logged for every step.")
fig("dispatch_flow", "Dispatch and pricing in one 15-minute step: lookup pricing, PV first, battery above the "
    "reserve, grid up to the sanction, solar-window top-up, and priority throttling.")
h2("Pricing algorithms")
p("Seven price rules were compared on the same kit: a fixed ₹13; a fixed two-tier price; a grid-tariff markup; a "
  "scarcity rule; a decay-weighted price; an offline bandit; and lookup pricing. Lookup pricing evaluates every menu "
  "price (₹8–15, or ₹8–20 in the market case), predicts demand with (1) and the believed b, and picks the price "
  "that maximises expected margin:")
eq("p*_j = argmax_p (p − c_j) · min[Q_j + E_j d(p), S_j]")
p("where c_j is the marginal energy cost in step j, Q_j the queue, E_j the expected demand and S_j the socket "
  "capacity. The bandit learns the same table offline from simulated experience, as in Thompson-sampling revenue "
  "management {ref:ferreira}.")
h2("Negative-dimension decay fragility")
p("For each kit, every factor m is moved to its worse end with the others at base, and the payback is recorded. "
  "The tolerance τ_m is the share of the factor's bad range the kit absorbs before payback crosses seven years, "
  "and x_m = 1 + τ_m. The factors are ranked by payback swing (order m = 1 for the largest) and weighted by a "
  "halving series normalised to unit energy:")
eq("c_m ∝ (1/2)^(m−1),   Σ c_m² = 1")
eq("F = Σ_m (c_m x_m^(−m))²")
p("A factor with a high order (small effect) is raised to a large negative power, so it fades from F quickly, just "
  "as higher-order terms of a series fade. With c₁² = 0.75, c₂² = 0.19, c₃² = 0.05 and c₄² = 0.01, F is decided by "
  "the four factors that matter. The sizing objective adds a penalty for random years:")
eq("J = F + max(0, P50_disc − 7) + max(0, P90_simple − 7)")
p("where P50_disc is the median discounted payback and P90_simple the 90th-percentile simple payback over 20 random "
  "years drawn from triangular distributions on all thirteen factors. Kits that miss the target in the base year, "
  "serve fewer than 90% of riders or fewer than 95% of commuters receive J ≥ 2.")
h2("Sizing search")
p("The design space has 19 AC socket counts (6–24), 0 or 1 DC charger, PV of 0–30 kWp, battery of 0–30 kWh and "
  "eight sanction levels from 10 to 45 kW: 292,144 kits, each costing about 30 s to score with 20 random years. "
  "{fig:sizing_flow} shows the common loop. A genetic algorithm {ref:holland} (population 20, elitist crossover and "
  "mutation), particle swarm {ref:pso} (inertia 0.6, c₁ = c₂ = 1.5, 15% turbulence to avoid swarm collapse), "
  "simulated annealing {ref:sa} (8 chains, T ← 0.85T) and random search each get 200 unique kits, with three seeds. "
  "A cache makes repeat visits free. As a classical benchmark, a MILP solved with HiGHS {ref:highs} sizes the kit "
  "on three representative days with a fixed ₹13 price and known demand.")
fig("sizing_flow", "Sizing loop shared by the metaheuristics. Each candidate is simulated over random years and "
    "scored with the decay fragility objective; the best kit is then validated on 300 random years and 24 stress "
    "tests.")
h2("DAC-L: decay-adaptive price-response learner")
p("Once the kit is fixed, the price controller still needs b. DAC-L ({fig:dacl_flow}) charges the lookup price ±₹1 "
  "on alternate 15-minute steps, daily for the first three weeks and then on one day a week. At the end of week w "
  "it estimates b̂_w by grid search over pairs of neighbouring steps, which share demand conditions but differ in "
  "price. The belief combines the last four weekly estimates with the decay kernel used for sizing:")
eq("b_w = Σ c_m b̂_(w−m+1) / Σ c_m,   m = 1…4")
p("Recent weeks dominate, so the learner follows drift, while older weeks still damp noise. DAC-L is compared with "
  "a fixed belief b = 0.08, a running-mean learner, and an oracle that is told the true b.")
fig("dacl_flow", "DAC-L. Probe days nudge the price by ±₹1; each week's slope estimate enters a four-week decay "
    "kernel that feeds the lookup pricing.")
h2("Grid-side checks")
p("Queue: at the busiest hour, walk-in sessions arrive at rate λ with mean service time 1/μ (2 kWh at 1.2 kW for "
  "two-wheelers, 6 kWh at 3 kW for autos). An M/M/s/K queue {ref:gross} with s sockets and K = s + 4 waiting places "
  "gives the blocking probability P_K and mean wait W_q:")
eq("P_n = P_0 a^n / n!,   n ≤ s,   a = λ/μ")
eq("P_n = P_0 a^s (a/s)^(n−s) / s!,   s < n ≤ K")
p("Transformer: the hub's 15-minute grid import (at power factor 0.98) is added to an assumed residential feeder "
  "profile with an evening peak of 1.0 p.u. on a 100 kVA ONAN transformer. Top-oil and hot-spot rises follow IEEE "
  "C57.91 {ref:c5791} (Δθ_TO,R = 55 °C, Δθ_H,R = 25 °C, R = 4.5, n = m = 0.8, τ_TO = 180 min) with NASA POWER "
  "Chennai ambient temperatures. Charger harmonics enter through the C57.110 harmonic loss factor F_HL {ref:c57110}. "
  "Ageing is")
eq("F_AA = exp[15000/383 − 15000/(θ_H + 273)]")
eq("LOL = Σ F_AA Δt,   %LOL = 100 · LOL / 180,000 h")

h1("Results")
h2("Dynamic pricing")
p("{fig:pricing} compares the seven price rules on the same 12-socket, 15 kWp, 15 kWh kit. Lookup pricing with the "
  "pilot rules and the offline bandit both reach 6.4 years, against 7.6 years for a fixed ₹13 and 10.0 years for a "
  "two-tier fixed price. The dynamic rules alone move the kit from failing the seven-year target to passing it, "
  "with no extra hardware. Lookup pricing needs no training, so it is used in all later results.")
fig("pricing", "Discounted payback of seven pricing algorithms on the same kit (median of five seeds). Darker bars "
    "are the dynamic rules that meet the 7-year target.")
h2("Which uncertainties matter")
sw = FJ["swings"]
p(f"{{fig:factors}} ranks the thirteen factors. Overall customer numbers swing payback from {sw['Overall customer numbers']['high']:.1f} to "
  f"{sw['Overall customer numbers']['low']:.1f} years, capex by {sw['Capex (x quotes)']['swing']:.1f} years and price "
  f"sensitivity by {sw['Price sensitivity (%/₹)']['swing']:.1f} years, whereas export credit, auto share and customer "
  "patience move it by less than 0.2 years. With the decay weights, the first four factors carry 99% of the weight "
  "energy, which is why the sizing objective is dominated by demand risk and cost risk, not by solar or tariff "
  "details. In the measured-input world the order changes only slightly (customers, capex, public riders, charger "
  "power, tariff).")
fig("factors", "Payback range when each factor is moved across its plausible range (others at base). Factors are "
    "ranked by swing; numbers above the first five bars are the decay weights c_m.")
h2("Sizing race")
p(f"{{fig:convergence}} shows the best objective found against the number of kits evaluated. The genetic algorithm and "
  f"particle swarm fall below the exhaustive coarse-grid optimum (J = {S['exhaustive_coarse']['J']:.3f} over 680 "
  f"kits) within about 20 evaluations and end near J = {ga['J']:.3f}. The MILP kit scores J = {milp['J']:.3f}: "
  "optimal for its three known days but fragile across random years. {tab:sizing} and {fig:methods} show why. The "
  f"MILP buys {milp['kit'][0]} sockets, {milp['kit'][2]} kWp and a 30 kW sanction for {L(milp['capex'])}, earns well "
  f"in its design days and passes the most stress tests (21 of 24), but its median payback over 300 random years is "
  f"{milp['mc']['disc_p50']:.1f} years and only {100 * milp['mc']['p_disc_7']:.0f}% of years meet the target. The GA "
  f"kit (10 sockets, 4 kWp, no battery, 12.5 kW) costs {L(ga['capex'])} and meets the target in "
  f"{100 * ga['mc']['p_disc_7']:.0f}% of years with a median of {ga['mc']['disc_p50']:.1f} years. A lean kit is robust "
  "because the dominant risk is fewer customers, and a small kit has less money to recover when they do not come.")
fig("convergence", "Best sizing objective J (log scale) against kits evaluated, mean of three seeds. Horizontal lines: "
    "exhaustive coarse-grid optimum and the deterministic MILP kit.")
rows = [("Method", "Kit", "Capex", "J", "P50 (y)", "≤7 y", "Stress")]
for n, r in (("GA", ga), ("PSO", pso), ("Random", rnd), ("SA", sa), ("Coarse grid", cg), ("MILP", milp)):
    k = r["kit"]
    rows.append((n, f"{k[0]}/{k[2]}/{k[3]}, {r['kw']:g}", L(r["capex"]), f"{r['J']:.3f}", f"{r['mc']['disc_p50']:.1f}",
                 f"{100 * r['mc']['p_disc_7']:.0f}%", f"{r['stress_pass']}/24"))
tab("sizing", "Best Kit of Each Sizing Method (300 Random Years; Kit = Sockets/kWp/kWh, Sanction kW)", rows)
fig("methods", "Distribution of discounted payback over 300 random years for the best kit of each method (box: "
    "quartiles; whiskers: 10th–90th percentile). Labels: kit and share of years meeting the target.")
h2("Measured inputs")
p(f"{{fig:worlds}} repeats the decay-formula selection in three input worlds. With measured sun and the measured price "
  f"response, the selected kit ({'/'.join(map(str, [rv(FC)['kit'][0], rv(FC)['kit'][2], rv(FC)['kit'][3]]))}, "
  f"{rv(FC)['kw']:g} kW) has a median payback of {rv(FC)['final']['disc_p50']:.1f} years and meets the target in "
  f"{100 * rv(FC)['final']['p_disc_7']:.0f}% of years, against {rv(FJ)['final']['disc_p50']:.1f} years and "
  f"{100 * rv(FJ)['final']['p_disc_7']:.0f}% with the assumed inputs. Riders who are less price-sensitive than "
  "assumed let the controller hold prices up. If prices up to ₹20, still below the Tamil Nadu AC median, are allowed, "
  f"the median falls to {rv(FM)['final']['disc_p50']:.1f} years and every random year meets the target. The assumed "
  "inputs were therefore pessimistic, and the conclusions drawn from them are on the safe side.")
fig("worlds", "Payback over 300 random years for the decay-formula kit in three input worlds: assumed inputs, "
    "measured sun and price response, and measured inputs with prices up to ₹20.")
h2("Battery and resilience")
rs = FJ["resilience"]
g = lambda b_, o: next(r for r in rs if r["bess"] == b_ and r["outage_h"] == o)
p(f"Each 5 kWh of battery adds about 0.7 years of payback ({{fig:battery_payback}}): {g(0, 0)['disc']:.1f} years with "
  f"none, {g(10, 0)['disc']:.1f} with 10 kWh, and beyond seven years from about 22 kWh. What the battery buys is "
  f"service during outages ({{fig:battery_served}}). With a daily 2 h outage, the share of riders served rises from "
  f"{100 * g(0, 2)['served']:.1f}% to {100 * g(10, 2)['served']:.1f}% with 10 kWh. With 6 h outages it rises from "
  f"{100 * g(0, 6)['served']:.1f}% to {100 * g(25, 6)['served']:.1f}% with 25 kWh. The battery is therefore an "
  "insurance decision, worth buying only where the feeder is unreliable or the evening tariff gap widens.")
fig("battery_payback", "Discounted payback against battery size (10 sockets, 10 kWp, 15 kW). The 50 kWh point does "
    "not pay back within 15 years and is drawn at the top of the axis.")
fig("battery_served", "Share of riders served against battery size for daily grid outages of 0–6 hours.")
h2("Ablation")
rows = [("Case", "Kit, pricing", "Capex", "P50 (y)", "P90 (y)", "≤7 y")]
for n, r in AB.items():
    k = r["kit"]
    rows.append((n.split(" ", 1)[0], f"{k[0]}/{k[2]}/{k[3]}, {r['kw']:g} kW, {'lookup' if r['algo'] == 'lookup' else 'fixed ₹13'}",
                 L(r["capex"]), f"{r['p50']:.1f}", f"{r['p90']:.1f}", f"{100 * r['p_le7']:.0f}%"))
c1, c2, c3, c4, c5 = AB.values()
p(f"{{tab:ablation}} adds one element at a time over the same 100 random years. Dynamic pricing on the MILP kit "
  f"raises the share of years meeting the target from {100 * c1['p_le7']:.0f}% to {100 * c2['p_le7']:.0f}% (C1→C2). "
  f"Sizing for robustness on the coarse grid lifts it to {100 * c3['p_le7']:.0f}% at "
  f"{L(c3['capex'])} (C3), and the GA's fine-grid search to {100 * c4['p_le7']:.0f}% at {L(c4['capex'])} (C4). Adding "
  f"a 10 kWh battery back to the GA kit drops it to {100 * c5['p_le7']:.0f}% (C5), consistent with "
  "{fig:battery_payback}. Each layer of the method contributes, and the largest single step is the sizing.")
tab("ablation", "Ablation: Contribution of Each Layer (100 Random Years)", rows)
h2("Queue check")
p(f"At the busiest hour the walk-in arrival rate is {q['peak_lambda']:.1f} sessions/h with a mean session of "
  f"{q['service_h'] * 60:.0f} min. With ten sockets, {100 * qb[10]['p_block']:.0f}% of walk-ins find the queue full and "
  f"the rest wait {qb[10]['wq_min']:.0f} min on average ({{fig:queue_block}}, {{fig:queue_wait}}); twelve sockets cut "
  f"this to {100 * qb[12]['p_block']:.0f}% and {qb[12]['wq_min']:.0f} min. With 30% more customers, twelve sockets "
  f"still turn away {100 * q30[12]['p_block']:.0f}%. This agrees with the simulator: the ten-socket kit serves about "
  "90% of demand in a base year, and the stress tests that fail ('Busier', 'Wild swings') fail on service, not on "
  "money. The queue result therefore motivates staged expansion: start with ten sockets and add more when "
  "occupancy exceeds about 35%.")
fig("queue_block", "Share of walk-in riders turned away at the busiest hour against socket count (M/M/s/K, K = s + 4).")
fig("queue_wait", "Mean wait in the queue at the busiest hour against socket count.")
h2("Transformer ageing")
p(f"{{fig:hotspot}} shows the hot-spot temperature on a mean May day. Homes alone peak at about 88 °C after 21:00. A "
  "fixed-price hub with no battery adds its own evening draw to the household peak and lifts the hot-spot by about "
  f"9 °C, so annual insulation ageing rises from {L_HOME:.0f} to {L_FIX:.0f} equivalent hours. Lookup pricing with "
  f"10 kWh moves charging out of the peak and cuts this to {L_LK:.0f} hours; capping grid import at 8 kW in the "
  f"evening peak cuts it to {L_CAP:.0f} hours, removing {100 * (L_FIX - L_CAP) / (L_FIX - L_HOME):.0f}% of the hub's "
  f"added ageing for {K(T['Hub, lookup pricing + 10 kWh']['cash1'] - T['Hub, lookup + 10 kWh, peak cap 8 kW']['cash1'])} a "
  f"year of lost margin. {{fig:ageing}} shows that the effect grows steeply with how loaded the transformer already "
  f"is. At 1.2 p.u. the fixed-price hub ages it {SW['1.2']['Hub, fixed ₹13, no battery']['lol_h']:.0f} h/yr, against "
  f"{SW['1.2']['Hub, lookup + 10 kWh, peak cap 8 kW']['lol_h']:.0f} with pricing, battery and cap. Low-cost chargers "
  f"with about 30% current distortion raise F_HL from {GP['transformer']['_f_hl']['AFE / PFC chargers (THDi ≈ 5%)']:.2f} "
  f"to {GP['transformer']['_f_hl']['Low-cost chargers (THDi ≈ 30%)']:.2f}, but the hub is a small share of the "
  "transformer load, so ageing barely changes; the harmonic limit that binds is IEEE 519 {ref:ieee519} at the point "
  "of common coupling. These results rest on an assumed residential profile and should be read as illustrative.")
fig("hotspot", "Transformer hot-spot temperature on a mean May day (Chennai ambient) for homes alone and three hub "
    "designs.")
fig("ageing", "Annual insulation ageing against how loaded the transformer already is (homes' evening peak in p.u. "
    "of 100 kVA), log scale.")
h2("Online price learning")
rows = [("True b", "Fixed 0.08", "Told truth", "DAC-L", "Run. mean", "Gap closed")]
for t in (0.018, 0.035, 0.055):
    rows.append((f"{t}", K(sm(t, FIXB)), K(sm(t, TRUTH)), K(sm(t, DACL)), K(sm(t, RUNM)), f"{gap(t):.0f}%"))
p(f"{{fig:dacl_cash}} and {{tab:dacl}} report year-one cash with prices up to ₹20. When riders are less price-sensitive "
  f"than assumed (b = 0.018 or 0.035), a controller stuck at b = 0.08 under-prices and loses "
  f"{K(sm(0.035, TRUTH) - sm(0.035, FIXB))}–{K(sm(0.018, TRUTH) - sm(0.018, FIXB))} a year. DAC-L recovers "
  f"{gap(0.018):.0f}–{gap(0.055):.0f}% of that gap, and the running mean does as well when nothing changes. The "
  "difference appears under drift ({fig:dacl_drift}): when the true b jumps from 0.035 to 0.08 at week 26, DAC-L "
  "re-learns within about three weeks, while the running mean is still averaging old weeks at year end. DAC-L earns "
  f"{K(dr('0.035->0.08', DACL))} against {K(dr('0.035->0.08', TRUTH))} for the oracle and "
  f"{K(dr('0.035->0.08', RUNM))} for the running mean. With the price menu capped at ₹15, learning gains nothing and "
  "the probes cost about ₹3k a year. The learner is worth running only when the menu leaves room to act on what it "
  "learns.")
fig("dacl_cash", "Year-one cash for four price controllers against the true price sensitivity (prices up to ₹20).")
tab("dacl", "Year-One Cash with Prices up to ₹20", rows)
fig("dacl_drift", "Believed price sensitivity week by week when the true value jumps from 0.035 to 0.08 at week 26. "
    "Legend: year-one cash.")

h1("Discussion")
p("Practical design. For a typical Tamil Nadu campus or market site, the results point to ten AC sockets, a small "
  "PV array, no battery unless the feeder has daily outages, a 12.5–15 kW sanction rather than 45 kW (the larger "
  "sanction costs ₹16,500 a year in fixed charges for no extra service), and lookup pricing with DAC-L once prices "
  "may exceed ₹15. Demand charges strengthen this conclusion: under the HT-V category the fixed charge is ₹304/kVA "
  "per month, so a 15 kVA peak would cost about ₹54,700 a year against ₹9,900 under LT. An evening import cap then "
  "saves money as well as transformer life.")
p("Staged investment. The dominant uncertainty is demand, and the queue results show where the service limit lies. "
  "Building ten sockets first and adding a second stage when occupancy exceeds 35% is a real option in the sense of "
  "{ref:dim23}: it delays the irreversible part of the investment until demand is observed. In our earlier staged "
  "design, the first stage costs ₹10.2 lakh and passes 19 of 24 stress tests.")
p("Comparison with an annual closed-form model. An earlier spreadsheet-style study of a larger hub (8 AC sockets, "
  "1 DC charger, 20 kWp, 25 kWh, 45 kW) reported a 6.67-year discounted payback at 8% with lookup pricing and a "
  "25 kWh battery optimum. Running that kit through our simulator at the same 8% rate gives 8.95 years (11.9 years "
  "at a fixed ₹13). The gap has four sources: (i) the annual model sells all demanded energy, about 67,300 kWh a "
  "year, unless a daily energy cap binds, whereas socket and queue limits with price response cut sales to 38,900 "
  "kWh; (ii) the gains of each pricing rule are set by hand rather than produced by the dispatch; (iii) any battery "
  "earns a flat reliability bonus of about ₹15k a year and is never replaced; and (iv) the discount rate and running "
  "costs are lower. Extending that model's own battery sweep shows payback rising with every kilowatt-hour (4.7 "
  "years with no battery, 6.7 at 25 kWh, 7.3 at 30 kWh), so 25 kWh is the largest battery that stays under seven "
  "years rather than an optimum. Both models therefore agree on the direction found in {fig:battery_payback}: storage "
  "buys resilience, not payback. The comparison also shows why time-step simulation matters for small hubs, where "
  "socket occupancy, not energy, limits sales.")
p("Limitations. Demand shape and price response are measured in Shenzhen, not Tamil Nadu; the residential "
  "transformer profile is assumed; capex values are desk quotes; the 25% state subsidy is not counted; and the queue "
  "is a single-hour Markov approximation. Session-level data from a Tamil Nadu operator would remove the largest of "
  "these gaps.")

h1("Conclusion and Future Work")
p("Separating what is fixed once from what can change every 15 minutes gives a hub that pays back within seven "
  "years in most plausible futures. A decay-weighted fragility score steers the search towards lean kits that "
  "survive demand risk; metaheuristics find them in about 200 evaluations where a deterministic MILP picks a "
  "fragile, oversized kit; dynamic pricing turns a failing kit into a passing one; and DAC-L keeps the pricing "
  "correct when the price response is unknown or drifts. Grid-side checks show that the same price and battery "
  "levers relieve a shared distribution transformer.")
p("Future work will (i) replace the transformer profile with feeder measurements and embed LinDistFlow voltage "
  "limits, (ii) extend sizing to distributionally robust and decision-dependent formulations "
  "{ref:li24}, (iii) couple several hubs through a bilevel model with rider route choice {ref:zeng24}, {ref:wang24}, "
  "(iv) add ISO 15118 {ref:iso15118} plug-and-charge sessions for vehicle-side flexibility, and (v) validate DAC-L "
  "with a live price experiment at a Tamil Nadu hub.")


# ------------------------------------------------------------------------------------------------
def resolve():
    figs = [b[1] for b in C if b[0] == "fig"]
    tabs = [b[1] for b in C if b[0] == "tab"]
    fn = {k: i + 1 for i, k in enumerate(figs)}
    tn_ = {k: i + 1 for i, k in enumerate(tabs)}
    refs = []
    for b in C:
        for t in ([b[1]] if b[0] == "p" else b[1] if b[0] == "list" else []):
            for m in re.findall(r"\{ref:(\w+)\}", t):
                if m not in refs:
                    refs.append(m)
    rn = {k: i + 1 for i, k in enumerate(refs)}
    roman = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

    def sub(t):
        t = re.sub(r"\{fig:(\w+)\}", lambda m: f"Fig. {fn[m.group(1)]}", t)
        t = re.sub(r"\{tab:(\w+)\}", lambda m: f"Table {roman[tn_[m.group(1)]]}", t)
        t = re.sub(r"\{ref:(\w+)\}", lambda m: f"[{rn[m.group(1)]}]", t)
        return t
    # every figure and table must be referred to in the text
    text = " ".join(b[1] if b[0] == "p" else " ".join(b[1]) for b in C if b[0] in ("p", "list"))
    for k in figs:
        assert f"{{fig:{k}}}" in text, f"figure {k} never referenced"
    for k in tabs:
        assert f"{{tab:{k}}}" in text, f"table {k} never referenced"
    return sub, fn, tn_, refs, roman


def font(run, size, bold=False, italic=False, name="Times New Roman"):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold, run.italic = bold, italic
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), name)


def set_cols(section, n, space_twips=360):
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        section._sectPr.append(cols)
    cols.set(qn("w:num"), str(n))
    cols.set(qn("w:space"), str(space_twips))


def para(doc, text, size, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, space_after=2, bold=False, italic=False):
    pg = doc.add_paragraph()
    pg.alignment = align
    pf = pg.paragraph_format
    pf.space_after, pf.space_before = Pt(space_after), Pt(0)
    pf.first_line_indent = Inches(0.17) if indent else None
    pf.line_spacing = 1.0
    if text:
        font(pg.add_run(text), size, bold, italic)
    return pg


def build(two_col):
    sub, fn, tn_, refs, roman = resolve()
    size = 10 if two_col else 11
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(size)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    if two_col:
        sec.left_margin = sec.right_margin = Inches(0.625)
        sec.top_margin, sec.bottom_margin = Inches(0.75), Inches(1.0)
        col_w, fig_w, flow_w = 3.5, 3.4, 3.3
    else:
        sec.left_margin = sec.right_margin = Inches(1.0)
        sec.top_margin = sec.bottom_margin = Inches(1.0)
        col_w, fig_w, flow_w = 6.5, 4.6, 4.2

    para(doc, TITLE, 22 if two_col else 18, WD_ALIGN_PARAGRAPH.CENTER, False, 8)
    para(doc, AUTHORS, 11, WD_ALIGN_PARAGRAPH.CENTER, False, 1)
    para(doc, AFFIL, 9, WD_ALIGN_PARAGRAPH.CENTER, False, 10, italic=True)
    if two_col:
        s2 = doc.add_section(WD_SECTION.CONTINUOUS)
        set_cols(s2, 2)
    pg = para(doc, "", 9, indent=False, space_after=4)
    font(pg.add_run("Abstract—"), 9, bold=True, italic=True)
    font(pg.add_run(ABSTRACT), 9, bold=True)
    pg = para(doc, "", 9, indent=False, space_after=8)
    font(pg.add_run("Index Terms—"), 9, bold=True, italic=True)
    font(pg.add_run(KEYWORDS), 9, bold=True)

    h1n = h2n = eqn = 0
    first_after_head = True
    for b in C:
        kind = b[0]
        if kind == "h1":
            h1n += 1
            h2n = 0
            pg = para(doc, f"{roman[h1n]}. {b[1].upper()}", size, WD_ALIGN_PARAGRAPH.CENTER, False, 3)
            pg.paragraph_format.space_before = Pt(8)
            pg.paragraph_format.keep_with_next = True
            first_after_head = True
        elif kind == "h2":
            h2n += 1
            pg = para(doc, f"{chr(64 + h2n)}. {b[1]}", size, WD_ALIGN_PARAGRAPH.LEFT, False, 2, italic=True)
            pg.paragraph_format.space_before = Pt(4)
            pg.paragraph_format.keep_with_next = True
            first_after_head = True
        elif kind == "p":
            para(doc, sub(b[1]), size, indent=not first_after_head)
            first_after_head = False
        elif kind == "list":
            for i, it in enumerate(b[1]):
                pg = para(doc, f"{i + 1})  {sub(it)}", size, indent=False)
                pg.paragraph_format.left_indent = Inches(0.25)
                pg.paragraph_format.first_line_indent = Inches(-0.2)
        elif kind == "eq":
            eqn += 1
            pg = doc.add_paragraph()
            pf = pg.paragraph_format
            pf.space_before = pf.space_after = Pt(4)
            pf.tab_stops.add_tab_stop(Inches(col_w / 2), WD_TAB_ALIGNMENT.CENTER)
            pf.tab_stops.add_tab_stop(Inches(col_w - 0.02), WD_TAB_ALIGNMENT.RIGHT)
            font(pg.add_run("\t" + b[1]), size - 1 if two_col else size, italic=True)
            font(pg.add_run(f"\t({eqn})"), size)
        elif kind == "fig":
            k = b[1]
            flow = k in ("topology", "framework", "sizing_flow", "dispatch_flow", "dacl_flow")
            w = flow_w if flow else fig_w
            if k == "framework" and not two_col:
                w = 4.8
            pg = doc.add_paragraph()
            pg.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pg.paragraph_format.space_before = Pt(6)
            pg.paragraph_format.keep_with_next = True
            pg.add_run().add_picture(str(FIG / f"{k}.png"), width=Inches(w))
            cap = para(doc, "", 8, WD_ALIGN_PARAGRAPH.JUSTIFY if two_col else WD_ALIGN_PARAGRAPH.CENTER, False, 8)
            font(cap.add_run(f"Fig. {fn[k]}. "), 8)
            font(cap.add_run(sub(b[2])), 8)
        elif kind == "tab":
            k, cap_t, rows = b[1], b[2], b[3]
            c1 = para(doc, f"TABLE {roman[tn_[k]]}", 8, WD_ALIGN_PARAGRAPH.CENTER, False, 0)
            c1.paragraph_format.space_before = Pt(6)
            c1.paragraph_format.keep_with_next = True
            c2 = para(doc, cap_t.upper(), 8, WD_ALIGN_PARAGRAPH.CENTER, False, 3)
            c2.paragraph_format.keep_with_next = True
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.style = "Table Grid"
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            tw = col_w - 0.1 if two_col else min(6.3, col_w)
            lens = [max(7, max(len(str(r[j])) for r in rows[1:]) + 2, len(str(rows[0][j])) + 1) for j in range(len(rows[0]))]
            if k == "params":
                lens = [14, 60]
            widths = [tw * x / sum(lens) for x in lens]
            tblPr = t._tbl.tblPr
            lay = OxmlElement("w:tblLayout")
            lay.set(qn("w:type"), "fixed")
            tblPr.append(lay)
            tblW = tblPr.find(qn("w:tblW"))
            if tblW is None:
                tblW = OxmlElement("w:tblW")
                tblPr.append(tblW)
            tblW.set(qn("w:w"), str(int(tw * 1440)))
            tblW.set(qn("w:type"), "dxa")
            for j, col in enumerate(t.columns):
                col.width = Inches(widths[j])
                for cell in col.cells:
                    cell.width = Inches(widths[j])
            for i, r in enumerate(rows):
                for j, v in enumerate(r):
                    cell = t.cell(i, j)
                    cell.text = ""
                    cp = cell.paragraphs[0]
                    cp.alignment = WD_ALIGN_PARAGRAPH.LEFT if (j == 0 or k == "params") else WD_ALIGN_PARAGRAPH.CENTER
                    cp.paragraph_format.space_after = Pt(0)
                    font(cp.add_run(str(v)), 7 if two_col else 9, bold=(i == 0))
            doc.add_paragraph().paragraph_format.space_after = Pt(2)

    pg = para(doc, "REFERENCES", size, WD_ALIGN_PARAGRAPH.CENTER, False, 3)
    pg.paragraph_format.space_before = Pt(8)
    for i, k in enumerate(refs):
        pg = para(doc, f"[{i + 1}]\t{REFS[k]}", 8, WD_ALIGN_PARAGRAPH.JUSTIFY, False, 1)
        pg.paragraph_format.left_indent = Inches(0.3)
        pg.paragraph_format.first_line_indent = Inches(-0.3)
        pg.paragraph_format.tab_stops.add_tab_stop(Inches(0.3))
    out = ROOT / "paper" / ("paper_two_column.docx" if two_col else "paper_one_column.docx")
    doc.save(out)
    print("wrote", out.name, "figures", len(fn), "tables", len(tn_), "refs", len(refs))


if __name__ == "__main__":
    build(False)
    build(True)
