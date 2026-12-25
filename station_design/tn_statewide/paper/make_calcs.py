"""Calculation workbook behind every number and graph in the paper.
Writes paper/calculations.xlsx: live Excel formulas for the worked example, demand/pricing, fragility,
queue, transformer and DAC-L; the exact plotted numbers of every figure; the paper's tables.
Run from station_design/tn_statewide after python paper/figs.py:  python paper/make_calcs.py"""
import json
import pathlib
import sys

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as CL

PAPER = pathlib.Path(__file__).resolve().parent
ROOT = PAPER.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PAPER))
import foundation as fdn  # noqa: E402
import grid_physics as gp  # noqa: E402
import make_paper as mp  # noqa: E402
import tn_station as tn  # noqa: E402

R = lambda n: json.loads((ROOT / "results" / n).read_text())
FD = json.loads((PAPER / "figs" / "figure_data.json").read_text())
_, FN, TN, _, ROMAN = mp.resolve()
CAPTION = {b[1]: b[2] for b in mp.C if b[0] == "fig"}
H = Font(bold=True)
T = Font(bold=True, size=12)
NOTE = Font(italic=True, color="555555")
FILL = PatternFill("solid", fgColor="DCE6F5")
INP = PatternFill("solid", fgColor="FFF2CC")
wb = Workbook()
INDEX = []                                   # (sheet, what, paper ref)


def sheet(name, title, what, ref=""):
    ws = wb.create_sheet(name[:31])
    ws["A1"], ws["A1"].font = title, T
    INDEX.append((ws.title, what, ref))
    return ws


def put(ws, r, c, v, font=None, fill=None, fmt=None):
    cell = ws.cell(r, c, v)
    if font:
        cell.font = font
    if fill:
        cell.fill = fill
    if fmt:
        cell.number_format = fmt
    return cell


def header(ws, r, cols, c0=1):
    for i, h in enumerate(cols):
        put(ws, r, c0 + i, h, H, FILL).alignment = Alignment(wrap_text=True, vertical="top")


def widths(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[CL(i)].width = x


# ================================================================== worked example (simulation)
KIT, KW = (10, 0, 10, 10), 15.0
CFG = dict(algo="lookup", grid_kw=KW, world={}, log=True)
W_ = tn.world(seed=1)
TOT = tn.simulate(KIT, W_, CFG)
FIN = tn.finance(KIT, TOT, CFG)
LOG = TOT["log"]
assert FIN["disc"] == 5.25, FIN
PV = W_["pv1"] * KIT[2]
GRID_KWH = LOG["grid_kw"] * tn.DT
EXP_KWH = LOG["export_kw"] * tn.DT

# ------------------------------------------------------------------ Inputs
ws = sheet("Inputs", "Model inputs (tn_station.py); yellow value = assumption",
           "Every parameter of the simulator and its source", "Table I, Sec. II")
header(ws, 3, ["Group", "Parameter", "Value", "Unit", "Source / note"])
rows = [
    ("Time", "Step length", tn.DT, "h", "365 days x 96 steps"),
    ("Tariff", "Solar slot 09:00-16:00", 6.50, "₹/kWh", "TNERC Order 6 of 2025, EV ToD"),
    ("Tariff", "Peak slots 06-09, 18-22", 9.75, "₹/kWh", "TNERC Order 6 of 2025"),
    ("Tariff", "Normal (other hours)", 8.10, "₹/kWh", "TNERC Order 6 of 2025"),
    ("Tariff", "Electricity tax on imports", round(tn.TAX - 1, 3), "fraction", "TNERC"),
    ("Tariff", "Fixed charge", tn.FIXED, "₹/kW/month", "TNERC LT, 0-50 kW"),
    ("Tariff", "Export credit", tn.EXPORT, "₹/kWh", "assumed"),
    ("Equipment", "Two-wheeler charger draw", tn.P2W, "kW", "assumed"),
    ("Equipment", "Auto (3W) AC draw", tn.P3W_AC, "kW", "assumed"),
    ("Equipment", "Socket utilisation (plug-swap losses)", tn.UTIL, "fraction", "assumed"),
    ("Equipment", "DC charger power", tn.DC_KW, "kW", "assumed"),
    ("Equipment", "Battery one-way efficiency", tn.ETA, "fraction", "LFP datasheets"),
    ("Capex", "AC socket", tn.C_AC, "₹ each", "desk quote, assumed"),
    ("Capex", "DC charger", tn.C_DC, "₹ each", "desk quote, assumed"),
    ("Capex", "Solar PV", tn.C_PV, "₹/kWp", "desk quote, assumed"),
    ("Capex", "Battery (LFP)", tn.C_BESS, "₹/kWh", "desk quote, assumed"),
    ("Capex", "Fixed (grid tie, DB, cabling, canopy, OCPP, CEIG)", tn.C_FIXED, "₹", "desk quote, assumed"),
    ("Opex", "Software / OCPP", tn.SOFTWARE, "₹/yr", "assumed"),
    ("Opex", "O&M", tn.OM, "x capex per yr", "assumed"),
    ("Opex", "Payment fees", tn.FEES, "x revenue", "assumed"),
    ("Finance", "Life", tn.YEARS, "years", ""),
    ("Finance", "Discount rate", tn.RATE, "per yr", "assumed"),
    ("Finance", "Demand decline", 0.005, "per yr", "margin x 0.995^(y-1), assumed"),
    ("Finance", "Battery replacement", 0.5, "x battery capex in year 10", "assumed"),
    ("Demand", "Commuters (reg) daily energy", tn.DAILY["reg"], "kWh/day", "260 weekdays, flat ₹6, assumed"),
    ("Demand", "Day users (flex) daily energy", tn.DAILY["flex"], "kWh/day", "340 days, assumed"),
    ("Demand", "Public riders (pub) daily energy", tn.DAILY["pub"], "kWh/day", "every day, 40% autos, assumed"),
    ("Demand", "Reference price, flex", tn.REF["flex"], "₹/kWh", "willing price, assumed"),
    ("Demand", "Reference price, pub", tn.REF["pub"], "₹/kWh", "willing price, assumed"),
    ("Demand", "Price slope b (assumed world)", tn.SLOPE, "share lost per ₹", "assumed"),
    ("Demand", "Price slope b (calibrated world)", 0.035, "share lost per ₹", "ST-EVCDP Shenzhen, elasticity -0.40"),
    ("Demand", "Commuter price", tn.REG_PRICE, "₹/kWh", ""),
    ("Demand", "Patience", tn.PATIENCE, "h", "assumed"),
    ("Demand", "Day-to-day spread sigma", 0.25, "lognormal", "0.20 in calibrated world (Shenzhen)"),
]
for i, (g, n, v, u, s) in enumerate(rows, 4):
    for c, x in enumerate((g, n, v, u, s), 1):
        put(ws, i, c, x, fill=INP if c == 3 and "assumed" in s else None)
r = len(rows) + 6
put(ws, r, 1, "Monthly PV yield (kWh/kWp/day): model vs NASA POWER state mean", H)
header(ws, r + 1, ["Month", "Model", "NASA state mean", "Day-to-day sigma"])
cal = json.loads((ROOT / "data" / "calibration.json").read_text())
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
for m in range(12):
    put(ws, r + 2 + m, 1, MONTHS[m])
    put(ws, r + 2 + m, 2, round(float(tn.MONTH_YIELD[m]), 3))
    put(ws, r + 2 + m, 3, round(float(cal["solar"]["state_month_yield"][m]), 3))
    put(ws, r + 2 + m, 4, float(tn.MONTH_SIGMA[m]))
r += 16
put(ws, r, 1, "Uncertain factors (Monte Carlo draws each from a triangular distribution low-base-high)", H)
header(ws, r + 1, ["Factor", "Key", "Low", "Base", "High"])
for i, (n, (k, lo, b, hi, _)) in enumerate(fdn.FACTORS.items(), r + 2):
    for c, x in enumerate((n, k, lo, b, hi), 1):
        put(ws, i, c, x)
widths(ws, [14, 46, 12, 22, 40])

# ------------------------------------------------------------------ Worked example
ws = sheet("Worked_Example", "Worked example: 10 AC sockets, 10 kWp PV, 10 kWh battery, 15 kW sanction, lookup pricing",
           "Capex, annual energy balance, opex, 15-year cash flow and payback with live formulas (5.25 y)",
           f"Figs. {FN['battery_payback']}, {FN['worlds']}; Table {ROMAN[TN['ablation']]} C3")
put(ws, 2, 1, "Simulated year: tn_station.simulate(kit, world(seed=1), lookup). Yellow cells are inputs; "
              "everything else is an Excel formula.", NOTE)
header(ws, 4, ["A. Capex", "Quantity", "Unit cost (₹)", "Cost (₹)"])
cap = [("AC sockets", KIT[0], tn.C_AC), ("DC chargers", KIT[1], tn.C_DC), ("Solar PV (kWp)", KIT[2], tn.C_PV),
       ("Battery (kWh)", KIT[3], tn.C_BESS), ("Fixed works", 1, tn.C_FIXED)]
for i, (n, qq, u) in enumerate(cap, 5):
    put(ws, i, 1, n), put(ws, i, 2, qq, fill=INP), put(ws, i, 3, u, fill=INP)
    put(ws, i, 4, f"=B{i}*C{i}", fmt="#,##0")
put(ws, 10, 1, "Total capex", H), put(ws, 10, 4, "=SUM(D5:D9)", H, fmt="#,##0")
put(ws, 10, 5, FIN["capex"], NOTE, fmt="#,##0"), put(ws, 10, 6, "← simulator value", NOTE)

header(ws, 12, ["B. Annual energy balance (simulated)", "kWh / year", "Note"])
eb = [("Energy riders wanted (after price response)", TOT["wanted"], "day users + public + commuters"),
      ("Energy served (sold)", TOT["served"], ""),
      ("Energy lost (riders left the queue)", TOT["lost"], "patience 1.5 h"),
      ("Commuter energy wanted", TOT["reg_wanted"], ""), ("Commuter energy served", TOT["reg_served"], ""),
      ("PV generated", TOT["pv_all"], "10 kWp x yield shape"), ("PV used on site", TOT["pv_used"], ""),
      ("Battery discharge", TOT["dis"], ""), ("Grid import", float(GRID_KWH.sum()), ""),
      ("Solar export", float(EXP_KWH.sum()), "")]
for i, (n, v, note) in enumerate(eb, 13):
    put(ws, i, 1, n), put(ws, i, 2, round(float(v), 1), fill=INP, fmt="#,##0"), put(ws, i, 3, note, NOTE)
put(ws, 23, 1, "Share served"), put(ws, 23, 2, "=B14/B13", fmt="0.0%")
put(ws, 24, 1, "Solar share of energy sold"), put(ws, 24, 2, "=B19/B14", fmt="0.0%")
put(ws, 25, 1, "PV self-use"), put(ws, 25, 2, "=B19/B18", fmt="0.0%")

header(ws, 27, ["C. Annual money (simulated)", "₹ / year", "Note"])
put(ws, 28, 1, "Charging revenue (net of 2% payment fees)"), put(ws, 28, 2, round(TOT["rev"]), fill=INP, fmt="#,##0")
put(ws, 29, 1, "Export credit"), put(ws, 29, 2, round(TOT["export"]), fill=INP, fmt="#,##0")
put(ws, 30, 1, "Grid energy cost (ToD tariff + 5% tax)"), put(ws, 30, 2, round(TOT["grid_cost"]), fill=INP, fmt="#,##0")
put(ws, 31, 1, "Average selling price (₹/kWh)"), put(ws, 31, 2, "=B28/B14/(1-0.02)", fmt="0.00")
put(ws, 32, 1, "Average grid price paid (₹/kWh, incl. tax)"), put(ws, 32, 2, "=B30/B21", fmt="0.00")
put(ws, 33, 1, "Energy margin M = revenue + export − grid cost", H), put(ws, 33, 2, "=B28+B29-B30", H, fmt="#,##0")

header(ws, 35, ["D. Annual opex", "₹ / year", "Simulator"])
put(ws, 36, 1, "O&M (1.5% of capex)"), put(ws, 36, 2, f"={tn.OM}*D10", fmt="#,##0")
put(ws, 37, 1, "Software / OCPP"), put(ws, 37, 2, tn.SOFTWARE, fill=INP, fmt="#,##0")
put(ws, 38, 1, "Fixed charge (₹55/kW/month x 15 kW x 12)"), put(ws, 38, 2, f"={tn.FIXED}*{KW}*12", fmt="#,##0")
put(ws, 39, 1, "Total opex", H), put(ws, 39, 2, "=SUM(B36:B38)", H, fmt="#,##0")
put(ws, 39, 3, FIN["opex"], NOTE, fmt="#,##0")
put(ws, 40, 1, "Discount rate r"), put(ws, 40, 2, tn.RATE, fill=INP)

header(ws, 42, ["E. Year", "Cash = M·0.995^(y−1) − opex (− battery replacement in y10)", "Discount factor 1/(1+r)^y",
                "Discounted cash", "Cumulative simple", "Cumulative discounted", "Simple payback part",
                "Discounted payback part"])
put(ws, 43, 1, 0), put(ws, 43, 5, "=-D10", fmt="#,##0"), put(ws, 43, 6, "=-D10", fmt="#,##0")
for y in range(1, tn.YEARS + 1):
    r = 43 + y
    rep = "-0.5*B8*C8" if y == 10 else ""
    put(ws, r, 1, y)
    put(ws, r, 2, f"=$B$33*0.995^(A{r}-1)-$B$39{rep}", fmt="#,##0")
    put(ws, r, 3, f"=1/(1+$B$40)^A{r}", fmt="0.0000")
    put(ws, r, 4, f"=B{r}*C{r}", fmt="#,##0")
    put(ws, r, 5, f"=E{r - 1}+B{r}", fmt="#,##0")
    put(ws, r, 6, f"=F{r - 1}+D{r}", fmt="#,##0")
    put(ws, r, 7, f"=IF(AND(E{r - 1}<0,E{r}>=0),A{r}-1-E{r - 1}/B{r},0)", fmt="0.00")
    put(ws, r, 8, f"=IF(AND(F{r - 1}<0,F{r}>=0),A{r}-1-F{r - 1}/D{r},0)", fmt="0.00")
last = 43 + tn.YEARS
put(ws, last + 2, 1, "Simple payback (years)", H), put(ws, last + 2, 2, f"=SUM(G44:G{last})", H, fmt="0.00")
put(ws, last + 2, 3, FIN["simple"], NOTE), put(ws, last + 2, 4, "← simulator value", NOTE)
put(ws, last + 3, 1, "Discounted payback (years)", H), put(ws, last + 3, 2, f"=SUM(H44:H{last})", H, fmt="0.00")
put(ws, last + 3, 3, FIN["disc"], NOTE), put(ws, last + 3, 4, "← simulator value", NOTE)
put(ws, last + 4, 1, "NPV over 15 years (₹)", H), put(ws, last + 4, 2, f"=F{last}", H, fmt="#,##0")
put(ws, last + 4, 3, FIN["npv"], NOTE, fmt="#,##0"), put(ws, last + 4, 4, "← simulator value", NOTE)
put(ws, last + 6, 1, "Payback rule: in the year the cumulative line crosses zero, payback = (year − 1) + "
                     "|cumulative at the start of that year| / cash of that year.", NOTE)
widths(ws, [46, 22, 16, 16, 18, 20, 14, 14])

# ------------------------------------------------------------------ Hourly and monthly profile of the worked example
ws = sheet("Worked_Hourly", "Worked example: mean day, hour by hour (kWh in each hour; prices averaged)",
           "Demand, PV, grid import, export and dynamic prices by hour, and by month",
           f"Figs. {FN['tariff']}, {FN['demand_profile']}, {FN['dispatch_flow']}")
hr = lambda x: x.mean(0).reshape(24, 4).sum(1)
hm = lambda x: x.mean(0).reshape(24, 4).mean(1)
cols = [("Hour", np.arange(24)), ("Grid tariff (₹/kWh)", tn.TARIFF.reshape(24, 4).mean(1)),
        ("Day-user demand after price (kWh)", hr(LOG["arr_flex"])), ("Public demand after price (kWh)", hr(LOG["arr_pub"])),
        ("Commuter demand (kWh)", hr(W_["base"]["reg"])), ("PV generated (kWh)", hr(PV)),
        ("Grid import (kWh)", hr(GRID_KWH)), ("Solar export (kWh)", hr(EXP_KWH)),
        ("Day-user price (₹/kWh)", hm(LOG["p_flex"])), ("Public price (₹/kWh)", hm(LOG["p_pub"]))]
header(ws, 3, [c[0] for c in cols])
for i in range(24):
    for c, (_, v) in enumerate(cols, 1):
        put(ws, 4 + i, c, round(float(v[i]), 3))
put(ws, 28, 1, "Day total", H)
for c in range(3, 9):
    put(ws, 28, c, f"=SUM({CL(c)}4:{CL(c)}27)", H, fmt="0.0")
put(ws, 31, 1, "By month (kWh in the month)", H)
header(ws, 32, ["Month", "PV generated", "Grid import", "Solar export", "Demand after price (day users + public)"])
for m in range(12):
    sel = tn.MONTH_OF_DAY == m
    vals = [MONTHS[m], PV[sel].sum(), GRID_KWH[sel].sum(), EXP_KWH[sel].sum(), (LOG["arr_flex"] + LOG["arr_pub"])[sel].sum()]
    for c, v in enumerate(vals, 1):
        put(ws, 33 + m, c, v if c == 1 else round(float(v), 1))
put(ws, 45, 1, "Year", H)
for c in range(2, 6):
    put(ws, 45, c, f"=SUM({CL(c)}33:{CL(c)}44)", H, fmt="#,##0")
widths(ws, [8] + [16] * 9)

# ------------------------------------------------------------------ Demand and pricing equations
ws = sheet("Demand_Pricing", "Demand response and the lookup price rule (Eqs. 1-2)",
           "d(p) for each class and price; the profit-maximising price for a sample 15-min state", "Eqs. (1)-(2)")
put(ws, 2, 1, "d(p) = min{max[1 − b(p − p_ref), 0], 1.3}. Change b in B4 (0.08 assumed, 0.035 measured).", NOTE)
put(ws, 4, 1, "b (share of demand lost per ₹)"), put(ws, 4, 2, tn.SLOPE, fill=INP)
put(ws, 5, 1, "p_ref day users"), put(ws, 5, 2, tn.REF["flex"], fill=INP)
put(ws, 6, 1, "p_ref public"), put(ws, 6, 2, tn.REF["pub"], fill=INP)
header(ws, 8, ["Price p (₹/kWh)", "d(p) day users", "d(p) public"])
for i, p in enumerate(range(6, 21), 9):
    put(ws, i, 1, p)
    put(ws, i, 2, f"=MIN(MAX(1-$B$4*(A{i}-$B$5),0),1.3)", fmt="0.000")
    put(ws, i, 3, f"=MIN(MAX(1-$B$4*(A{i}-$B$6),0),1.3)", fmt="0.000")
put(ws, 26, 1, "Lookup rule example: p* = argmax over the menu of (p − c)·min[Q + E·d(p), S]", H)
put(ws, 27, 1, "Marginal cost c (₹/kWh, grid at peak incl. tax)"), put(ws, 27, 2, round(9.75 * 1.05, 4), fill=INP)
put(ws, 28, 1, "Queue already waiting Q (kWh)"), put(ws, 28, 2, 1.0, fill=INP)
put(ws, 29, 1, "Expected new arrivals at p_ref, E (kWh)"), put(ws, 29, 2, 6.0, fill=INP)
put(ws, 30, 1, "Capacity this step S (kWh)"), put(ws, 30, 2, 6.4, fill=INP)
header(ws, 32, ["p", "d(p) public", "kWh sold", "Profit (₹)"])
for i, p in enumerate(range(8, 16), 33):
    put(ws, i, 1, p), put(ws, i, 2, f"=MIN(MAX(1-$B$4*(A{i}-$B$6),0),1.3)", fmt="0.000")
    put(ws, i, 3, f"=MIN($B$28+$B$29*B{i},$B$30)", fmt="0.00"), put(ws, i, 4, f"=(A{i}-$B$27)*C{i}", fmt="0.00")
put(ws, 42, 1, "Best price p* (menu ₹8-15)", H), put(ws, 42, 2, "=INDEX(A33:A40,MATCH(MAX(D33:D40),D33:D40,0))", H)
put(ws, 43, 1, "Q, E and S are illustrative. The simulator evaluates this every 15 minutes for each class "
               "(menu ₹8-15; ₹8-20 in the market world).", NOTE)
widths(ws, [46, 16, 16, 14])

# ------------------------------------------------------------------ Fragility
fj = R("foundation.json")
win = fj["winner"]
ws = sheet("Fragility", "Negative-dimension decay fragility F for the 10/10/10, 15 kW kit (Eqs. 3-4)",
           "Tolerance, x_m, weights c_m and F with formulas", f"Eqs. (3)-(4), Fig. {FN['factors']}")
put(ws, 2, 1, "tolerance = 1 + (7 − worst)/7 if worst ≤ 7, else max(0, (7 − base)/(worst − base)); x = 1 + tolerance; "
              "term = (c_m · x^(−m))²; F = Σ terms.", NOTE)
put(ws, 3, 1, "Base discounted payback (y)"), put(ws, 3, 2, win["base"], fill=INP)
put(ws, 4, 1, "Target (y)"), put(ws, 4, 2, 7, fill=INP)
header(ws, 6, ["Factor", "Order m", "Weight c_m", "Payback at worse end (y)", "Tolerance", "x_m", "Term (c_m x_m^-m)²"])
names = sorted(fj["orders"], key=lambda k: fj["orders"][k]["order"])
for i, n in enumerate(names, 7):
    put(ws, i, 1, n), put(ws, i, 2, fj["orders"][n]["order"]), put(ws, i, 3, fj["orders"][n]["weight"], fill=INP)
    put(ws, i, 4, win["adverse"][n], fill=INP)
    put(ws, i, 5, f"=IF(D{i}<=$B$4,1+($B$4-D{i})/$B$4,MAX(0,($B$4-$B$3)/MAX(D{i}-$B$3,1E-9)))", fmt="0.000")
    put(ws, i, 6, f"=1+E{i}", fmt="0.000"), put(ws, i, 7, f"=(C{i}*F{i}^(-B{i}))^2", fmt="0.00000")
e = 6 + len(names)
put(ws, e + 1, 1, "F = Σ terms", H), put(ws, e + 1, 7, f"=SUM(G7:G{e})", H, fmt="0.0000")
put(ws, e + 2, 1, "Simulator value"), put(ws, e + 2, 7, win["fragility"], NOTE)
put(ws, e + 4, 1, "Weights: c_m ∝ (1/2)^(m−1), scaled so Σ c_m² = 1 over the 13 factors; order m = rank of the "
                  "factor's payback swing (see the factor-ranking figure).", NOTE)
widths(ws, [36, 9, 11, 20, 11, 9, 18])

# ------------------------------------------------------------------ Sizing objective
S = R("sizing_algorithms.json")
ws = sheet("Sizing_J", "Sizing objective J = F + max(0, P50_disc − 7) + max(0, P90_simple − 7) (Eq. 5)",
           "J of each method's best kit, split into fragility and payback penalties",
           f"Eq. (5), Table {ROMAN[TN['sizing']]}, Figs. {FN['convergence']}-{FN['methods']}")
put(ws, 2, 1, "J was computed on 20 random years during the search; P50/P90 here come from the 300-year final check, "
              "so F = J − penalties is indicative.", NOTE)
header(ws, 3, ["Method", "Kit (AC, DC, kWp, kWh)", "Sanction kW", "Capex (₹)", "P50 discounted (y)",
               "P90 simple (y)", "Penalty P50", "Penalty P90", "J (search)", "F = J − penalties",
               "Share ≤ 7 y (300 years)", "Stress tests passed"])
for i, (k, v) in enumerate(S["final"].items(), 4):
    mc = v["mc"]
    for c, x in enumerate([k, str(tuple(v["kit"])), v["kw"], v["capex"], round(mc["disc_p50"], 2),
                           round(mc["simple_p90"], 2)], 1):
        put(ws, i, c, x)
    put(ws, i, 7, f"=MAX(0,E{i}-7)", fmt="0.00"), put(ws, i, 8, f"=MAX(0,F{i}-7)", fmt="0.00")
    put(ws, i, 9, round(v["J"], 4)), put(ws, i, 10, f"=I{i}-G{i}-H{i}", fmt="0.000")
    put(ws, i, 11, mc["p_disc_7"], fmt="0%"), put(ws, i, 12, str(v["stress_pass"]))
put(ws, 4 + len(S["final"]) + 1, 1, f"Search space {S['space']:,} kits; budget {S['budget']} kits per run; "
                                    f"seeds {S['seeds']}.", NOTE)
widths(ws, [26, 18, 10, 12, 12, 12, 10, 10, 12, 12, 12, 12])

# ------------------------------------------------------------------ Queue
G = R("grid_physics.json")
q = G["queue"]
ws = sheet("Queue_MMsK", "M/M/s/K queue at the busiest hour (Eq. 7), worked for s = 10 sockets",
           "Erlang finite-queue formulas: blocking probability and wait", f"Eq. (7), Figs. {FN['queue_block']}-{FN['queue_wait']}")
put(ws, 3, 1, "Peak arrival rate λ (sessions/h)"), put(ws, 3, 2, round(q["peak_lambda"], 4), fill=INP)
put(ws, 4, 1, "Mean service time (h)"), put(ws, 4, 2, round(q["service_h"], 4), fill=INP)
put(ws, 5, 1, "Service rate μ = 1/time"), put(ws, 5, 2, "=1/B4", fmt="0.0000")
put(ws, 6, 1, "Offered load a = λ/μ"), put(ws, 6, 2, "=B3/B5", fmt="0.000")
put(ws, 7, 1, "Sockets s"), put(ws, 7, 2, 10, fill=INP)
put(ws, 8, 1, "Waiting bays (K = s + 4)"), put(ws, 8, 2, gp.WAIT_BAYS, fill=INP)
put(ws, 9, 1, "Demand multiplier (1, 1.3, 1.6)"), put(ws, 9, 2, 1.0, fill=INP)
put(ws, 10, 1, "λ used = λ × multiplier"), put(ws, 10, 2, "=B3*B9", fmt="0.000")
put(ws, 11, 1, "a used"), put(ws, 11, 2, "=B10/B5", fmt="0.000")
header(ws, 13, ["n (riders in system)", "Unnormalised P_n", "P_n", "(n − s)·P_n for n > s"])
for n in range(0, 25):
    r = 14 + n
    put(ws, r, 1, n)
    put(ws, r, 2, f"=IF(A{r}>$B$7+$B$8,0,IF(A{r}<=$B$7,$B$11^A{r}/FACT(A{r}),"
                  f"$B$11^$B$7/FACT($B$7)*($B$11/$B$7)^(A{r}-$B$7)))", fmt="0.0000")
    put(ws, r, 3, f"=B{r}/SUM($B$14:$B$38)", fmt="0.0000")
    put(ws, r, 4, f"=IF(A{r}>$B$7,(A{r}-$B$7)*C{r},0)", fmt="0.0000")
put(ws, 40, 1, "P_block = P_K", H), put(ws, 40, 2, "=INDEX(C14:C38,$B$7+$B$8+1)", H, fmt="0.0%")
put(ws, 41, 1, "L_q = Σ (n − s) P_n"), put(ws, 41, 2, "=SUM(D14:D38)", fmt="0.000")
put(ws, 42, 1, "λ_eff = λ (1 − P_K)"), put(ws, 42, 2, "=B10*(1-B40)", fmt="0.000")
put(ws, 43, 1, "W_q = L_q / λ_eff (minutes)", H), put(ws, 43, 2, "=B41/B42*60", H, fmt="0.0")
base10 = next(x for x in q["curves"]["Base demand"] if x["sockets"] == 10)
put(ws, 44, 1, "Simulator (s = 10, base): P_block and W_q (min)"), put(ws, 44, 2, round(base10["p_block"], 4), NOTE)
put(ws, 44, 3, round(base10["wq_min"], 2), NOTE)
put(ws, 46, 1, "Sessions per hour on the mean day (walk-ins: day users + public; 2W 2 kWh @1.2 kW, auto 6 kWh @3 kW)", H)
header(ws, 47, ["Hour", "Sessions/h"])
for h, v in enumerate(q["hourly_sessions"]):
    put(ws, 48 + h, 1, h), put(ws, 48 + h, 2, v)
put(ws, 72, 1, "Total sessions/day"), put(ws, 72, 2, "=SUM(B48:B71)", fmt="0.0")
widths(ws, [46, 18, 12, 18])

# ------------------------------------------------------------------ Transformer
Tr = G["transformer"]
ws = sheet("Transformer", "IEEE C57.91 hot spot and ageing (Eqs. 8-9), mean May day, lookup + 10 kWh case",
           "Top-oil recursion, hot spot, ageing factor F_AA and loss of life", f"Eqs. (8)-(9), Figs. {FN['hotspot']}-{FN['ageing']}")
consts = [("Rated kVA", gp.S_RATED), ("Δθ_TO,R top-oil rise (°C)", gp.D_TO_R), ("Δθ_H,R hot-spot gradient (°C)", gp.D_H_R),
          ("R = load/no-load loss ratio", gp.R_LOSS), ("n exponent", gp.N_EXP), ("m exponent", gp.M_EXP),
          ("τ_TO top-oil time constant (min)", gp.TAU_TO), ("Step (min)", 15), ("Normal life (h)", gp.L_NORM)]
for i, (n, v) in enumerate(consts, 3):
    put(ws, i, 1, n), put(ws, i, 2, v, fill=INP)
put(ws, 13, 1, "Recomputed on the mean May day (loads and ambient averaged first), so it differs slightly from the "
               "simulator's mean of 31 daily hot-spot curves (column J).", NOTE)
amb = gp.ambient(tn.DAYS)[tn.MONTH_OF_DAY == 4].mean(0)
st = Tr["_station_may_kva"]["Hub, lookup pricing + 10 kWh"]
res = Tr["_res_may_kva"]
header(ws, 15, ["Hour", "Ambient (°C)", "Homes kVA", "Hub kVA", "K = S/rated", "Ultimate top-oil rise (°C)",
                "Top-oil rise (°C)", "Hot spot (°C)", "F_AA", "Simulator mean hot spot (°C)"])
for i in range(96):
    r = 16 + i
    put(ws, r, 1, i / 4), put(ws, r, 2, round(float(amb[i]), 2)), put(ws, r, 3, res[i]), put(ws, r, 4, st[i])
    put(ws, r, 5, f"=(C{r}+D{r})/$B$3", fmt="0.000")
    put(ws, r, 6, f"=$B$4*((E{r}^2*$B$6+1)/($B$6+1))^$B$7", fmt="0.00")
    prev = "(J16-B16-$B$5*(E16^2)^$B$8)" if i == 0 else f"G{r - 1}"   # start from the simulator's 00:00 state
    put(ws, r, 7, f"=F{r}+({prev}-F{r})*EXP(-$B$10/$B$9)", fmt="0.00")
    put(ws, r, 8, f"=B{r}+G{r}+$B$5*(E{r}^2)^$B$8", fmt="0.00")
    put(ws, r, 9, f"=EXP(15000/383-15000/(H{r}+273))", fmt="0.0000")
    put(ws, r, 10, Tr["Hub, lookup pricing + 10 kWh"]["hs_may_day"][i])
put(ws, 113, 1, "Equivalent ageing hours in this day = Σ F_AA × 0.25 h", H)
put(ws, 113, 9, "=SUM(I16:I111)*0.25", H, fmt="0.000")
put(ws, 115, 1, "Annual results (simulator, all 365 days)", H)
header(ws, 116, ["Case", "Loss of life (equiv. h/yr)", "% of normal life per yr", "Peak hot spot (°C)", "Year-1 cash (₹)"])
cases = [k for k in Tr if not k.startswith("_")]
for i, n in enumerate(cases, 117):
    c = Tr[n]
    for col, v in enumerate((n, round(c["lol_h"], 1), round(c["pct_lol"], 4), round(c["peak_hs"], 1), c["cash1"]), 1):
        put(ws, i, col, v)
r = 118 + len(cases)
put(ws, r, 1, "Harmonic loss factor F_HL (C57.110) = Σ h² (I_h/I_1)² / Σ (I_h/I_1)²", H)
for i, (n, v) in enumerate(Tr["_f_hl"].items(), r + 1):
    put(ws, i, 1, n), put(ws, i, 2, round(v, 3))
r += 4
put(ws, r, 1, "Loss of life vs existing transformer loading (homes' peak, p.u.)", H)
header(ws, r + 1, ["Loading (p.u.)"] + cases[:4])
for i, (ld, row) in enumerate(G["sweep"].items(), r + 2):
    put(ws, i, 1, float(ld))
    for c, n in enumerate(cases[:4], 2):
        put(ws, i, c, round(row[n]["lol_h"], 1))
widths(ws, [46, 13, 11, 11, 11, 14, 13, 12, 10, 14])

# ------------------------------------------------------------------ DAC-L
D = R("dynamic_layer.json")
ws = sheet("DACL", "DAC-L online price learning (Eq. 6) and year-1 cash of four controllers",
           "Decay-weighted slope estimate; every run; gap closed",
           f"Eq. (6), Table {ROMAN[TN['dacl']]}, Figs. {FN['dacl_cash']}-{FN['dacl_drift']}")
put(ws, 3, 1, "b_w = Σ c_m b̂_(w−m+1) / Σ c_m over the last 4 weekly estimates; c_m = 1, 0.5, 0.25, 0.125. "
              "Weekly b̂ is the slope that best fits the ±₹1 dither pairs (grid search).", NOTE)
header(ws, 4, ["m (weeks back + 1)", "c_m", "Weekly estimate b̂ (example)", "c_m × b̂"])
ex = [0.041, 0.037, 0.030, 0.033]
for i in range(4):
    r = 5 + i
    put(ws, r, 1, i + 1), put(ws, r, 2, f"=0.5^(A{r}-1)"), put(ws, r, 3, ex[i], fill=INP)
    put(ws, r, 4, f"=B{r}*C{r}", fmt="0.0000")
put(ws, 9, 1, "Belief b_w", H), put(ws, 9, 4, "=SUM(D5:D8)/SUM(B5:B8)", H, fmt="0.0000")
put(ws, 11, 1, f"Kit {tuple(D['kit'])}, {D['kw']} kW; prior belief {D['prior']}; true slopes tested {D['truths']}", NOTE)
header(ws, 12, ["Price cap (₹)", "True b", "Controller", "Year-1 cash (₹)", "Discounted payback (y)", "Served", "Mean price (₹/kWh)"])
for i, (k, v) in enumerate(D["summary"].items(), 13):
    cap_, tb, ctl = k.split("|")
    for c, x in enumerate((float(cap_), float(tb), ctl, round(v["cash1"]), v["disc"], v["served"], v["price"]), 1):
        put(ws, i, c, x)
r = 14 + len(D["summary"])
put(ws, r, 1, "Gap closed = (DAC-L − fixed belief) / (told the truth − fixed belief)", H)
for i, (k, v) in enumerate(D["gap_closed"].items(), r + 1):
    put(ws, i, 1, k), put(ws, i, 2, v if not isinstance(v, (dict, list)) else json.dumps(v))
widths(ws, [16, 10, 34, 16, 18, 10, 16])

# ------------------------------------------------------------------ Ablation and reconciliation
A = R("ablation.json")
ws = sheet("Ablation", "Ablation: contribution of each layer (100 random years each)", "Five cases C1-C5",
           f"Table {ROMAN[TN['ablation']]}")
header(ws, 3, ["Case", "Kit", "kW", "Pricing", "Capex (₹)", "Base discounted (y)", "P50 (y)", "P90 (y)", "Share ≤ 7 y", "Served P10"])
for i, (k, v) in enumerate(A.items(), 4):
    for c, x in enumerate((k, str(tuple(v["kit"])), v["kw"], v["algo"], v["capex"], v["base_disc"], round(v["p50"], 2),
                           round(v["p90"], 2), v["p_le7"], round(v["served_p10"], 3)), 1):
        put(ws, i, c, x, fmt="0%" if c == 9 else None)
widths(ws, [40, 16, 7, 10, 12, 14, 9, 9, 11, 11])

ws = sheet("Reconcile_4Model", "Reconciliation with the annual closed-form 4-model study (Discussion)",
           "Same kit in both models; that model's own battery sweep", "Sec. V, Discussion")
header(ws, 3, ["Quantity (kit 8 AC + 1 DC + 20 kWp + 25 kWh, 45 kW, 8%)", "4-model study", "This simulator"])
for i, row in enumerate([("Energy sold (kWh/yr)", 67281, 38936), ("Discounted payback, lookup pricing (y)", 6.67, 8.95),
                         ("Discounted payback, fixed ₹13 (y)", 7.81, 11.9),
                         ("Discounted payback, same hardware, no battery (y)", 4.68, 6.10),
                         ("Discounted payback, 15 kWh battery (y)", 5.75, 7.74)], 4):
    for c, x in enumerate(row, 1):
        put(ws, i, c, x)
put(ws, 10, 1, "4-model study battery sweep (its own formulas, M2 hardware)", H)
header(ws, 11, ["Battery (kWh)", "Simple payback (y)", "Discounted payback at 8% (y)"])
for i, row in enumerate([(0, 3.78, 4.68), (5, 3.87, 4.81), (10, 4.17, 5.28), (15, 4.46, 5.75), (20, 4.75, 6.21),
                         (25, 5.02, 6.67), (30, 5.34, 7.25), (35, 5.66, 7.84), (40, 5.98, 8.47), (50, 6.62, 9.80)], 12):
    for c, x in enumerate(row, 1):
        put(ws, i, c, x)
put(ws, 23, 1, "Why they differ: the annual model sells all demanded energy; pricing-rule gains are set by hand; any battery "
               "earns a flat ₹15k/yr reliability bonus and is never replaced; 8% rate and lower running costs.", NOTE)
widths(ws, [58, 18, 22])


# ================================================================== one sheet per figure (exact plotted numbers)
def nearest_label(a, x):
    labs = a["xticklabels"]
    if not labs or not any(labs) or not a["xticks"]:
        return x
    ticks = np.array(a["xticks"])
    j = int(np.argmin(abs(ticks - x)))
    lab = labs[j] if j < len(labs) else ""
    numeric = lab.replace(".", "").replace("−", "").replace("-", "").isdigit()
    return lab if abs(ticks[j] - x) < 0.45 and lab and not numeric else x


def box_block(ws, r, box):
    names = list(box)
    header(ws, r, ["Year #"] + [f"{n} {tuple(box[n]['kit'])}" for n in names])
    n = max(len(box[k]["values"]) for k in names)
    for i in range(n):
        put(ws, r + 1 + i, 1, i + 1)
        for c, k in enumerate(names, 2):
            if i < len(box[k]["values"]):
                put(ws, r + 1 + i, c, box[k]["values"][i])
    e = r + n
    stats = [("P10 (whisker)", "PERCENTILE({0},0.1)"), ("P25 (box)", "PERCENTILE({0},0.25)"),
             ("Median", "MEDIAN({0})"), ("P75 (box)", "PERCENTILE({0},0.75)"),
             ("P90 (whisker)", "PERCENTILE({0},0.9)"), ("Share ≤ 7 y", 'COUNTIF({0},"<=7")/COUNT({0})')]
    for j, (lab, f) in enumerate(stats):
        rr = e + 2 + j
        put(ws, rr, 1, lab, H)
        for c in range(2, 2 + len(names)):
            rng = f"{CL(c)}{r + 1}:{CL(c)}{e}"
            put(ws, rr, c, "=" + f.format(rng), H, fmt="0%" if "Share" in lab else "0.00")
    return e + 9


for key in sorted(FD, key=lambda k: FN[k]):
    fd = FD[key]
    ws = sheet(f"Fig{FN[key]:02d}_{key}", f"Fig. {FN[key]}: {CAPTION[key]}", "Exact numbers plotted", f"Fig. {FN[key]}")
    a = fd["axes"][0]
    put(ws, 2, 1, f"x axis: {a['xlabel']}   |   y axis: {a['ylabel']}", NOTE)
    r = 4
    if "table" in fd:                                   # factor ranking
        header(ws, r, ["Order m", "Factor", "Weight c_m", "Payback at low end (y)", "Payback at high end (y)", "Swing (y)"])
        for i, t in enumerate(fd["table"], r + 1):
            put(ws, i, 1, t["order"]), put(ws, i, 2, t["factor"]), put(ws, i, 3, t["weight"])
            put(ws, i, 4, t["low"]), put(ws, i, 5, t["high"]), put(ws, i, 6, f"=ABS(E{i}-D{i})", fmt="0.00")
        r += len(fd["table"]) + 3
    elif "box" in fd:
        put(ws, 3, 1, "Box: 25th-75th percentile; whiskers: 10th-90th; line: median. Values capped at 20 y "
                      "(20 = no payback within 15 y).", NOTE)
        r = box_block(ws, r, fd["box"])
    else:
        lines = [ln for ln in a["lines"] if ln["x"]]
        if lines and all(ln["x"] == lines[0]["x"] for ln in lines):
            header(ws, r, [a["xlabel"] or "x"] + [ln["label"] if not ln["label"].startswith("_") else f"series {i + 1}"
                                                  for i, ln in enumerate(lines)])
            for i, x in enumerate(lines[0]["x"]):
                put(ws, r + 1 + i, 1, nearest_label(a, x))
                for c, ln in enumerate(lines, 2):
                    put(ws, r + 1 + i, c, ln["y"][i])
            r += len(lines[0]["x"]) + 3
        else:
            for ln in lines:
                put(ws, r, 1, ln["label"], H)
                header(ws, r + 1, [a["xlabel"] or "x", a["ylabel"] or "y"])
                for i, (x, y) in enumerate(zip(ln["x"], ln["y"])):
                    put(ws, r + 2 + i, 1, x), put(ws, r + 2 + i, 2, y)
                r += len(ln["x"]) + 4
        if a["bars"]:
            bars = a["bars"]
            same = all(len(b["x"]) == len(bars[0]["x"]) for b in bars)
            if same and len(bars) > 1:
                header(ws, r, [a["xlabel"] or "x"] + [b["label"] for b in bars])
                for i in range(len(bars[0]["x"])):
                    put(ws, r + 1 + i, 1, nearest_label(a, bars[0]["x"][i]))
                    for c, b in enumerate(bars, 2):
                        put(ws, r + 1 + i, c, b["height"][i])
                r += len(bars[0]["x"]) + 3
            else:
                for b in bars:
                    put(ws, r, 1, b["label"] if not b["label"].startswith("_") else "Bars", H)
                    header(ws, r + 1, [a["xlabel"] or "x", a["ylabel"] or "height"])
                    for i, (x, hgt) in enumerate(zip(b["x"], b["height"])):
                        put(ws, r + 2 + i, 1, nearest_label(a, x)), put(ws, r + 2 + i, 2, hgt)
                    r += len(b["x"]) + 4
    if "per_seed" in fd:
        put(ws, r, 1, "Discounted payback in each random year (bar = median; 20 = no payback within 15 y)", H)
        ks = list(fd["per_seed"])
        header(ws, r + 1, ["Year #"] + ks)
        n = max(len(v) for v in fd["per_seed"].values())
        for i in range(n):
            put(ws, r + 2 + i, 1, i + 1)
            for c, k in enumerate(ks, 2):
                if i < len(fd["per_seed"][k]):
                    put(ws, r + 2 + i, c, fd["per_seed"][k][i])
        put(ws, r + 3 + n, 1, "Median", H)
        for c in range(2, 2 + len(ks)):
            put(ws, r + 3 + n, c, f"=MEDIAN({CL(c)}{r + 2}:{CL(c)}{r + 1 + n})", H, fmt="0.00")
        r += n + 6
    if a["refs"]:
        put(ws, r, 1, "Reference lines", H)
        for i, x in enumerate(a["refs"], r + 1):
            put(ws, i, 1, x["label"] if not x["label"].startswith("_") else "line")
            put(ws, i, 2, f"{x['axis']} = {x['value']:g}")
    ws.column_dimensions["A"].width = 30
    for c in range(2, 14):
        ws.column_dimensions[CL(c)].width = 18

# ------------------------------------------------------------------ paper tables
ws = sheet("Paper_Tables", "Tables I-IV of the paper", "The four tables as printed", "Tables I-IV")
r = 3
for b in mp.C:
    if b[0] == "tab":
        put(ws, r, 1, f"Table {ROMAN[TN[b[1]]]}: {b[2]}", H)
        header(ws, r + 1, b[3][0])
        for i, row in enumerate(b[3][1:], r + 2):
            for c, x in enumerate(row, 1):
                put(ws, i, c, x)
        r += len(b[3]) + 3
widths(ws, [24, 34, 14, 12, 12, 12, 12])

# ------------------------------------------------------------------ Index first
ws = wb.active
ws.title = "Index"
ws["A1"], ws["A1"].font = "Calculations behind the paper: workbook map", T
ws["A2"] = ("Generated by paper/make_calcs.py from the simulator and results/*.json. Yellow cells are inputs you can "
            "change; grey italic numbers are the simulator's values to check the formulas against.")
ws["A2"].font = NOTE
header(ws, 4, ["Sheet", "What it contains", "Where in the paper"])
for i, (s, w, ref) in enumerate(INDEX, 5):
    c = put(ws, i, 1, s)
    c.hyperlink, c.font = f"#'{s}'!A1", Font(color="1F4E99", underline="single")
    put(ws, i, 2, w), put(ws, i, 3, ref)
flows = ", ".join(f"Fig. {FN[k]}" for k in ("topology", "framework", "sizing_flow", "dispatch_flow", "dacl_flow"))
put(ws, 6 + len(INDEX), 1, f"{flows} are draw.io diagrams (no numbers); their logic is in the Worked_Example, "
                           "Sizing_J and DACL sheets.", NOTE)
widths(ws, [30, 92, 34])
xlsx = PAPER / "calculations.xlsx"
wb.save(xlsx)
print("wrote", xlsx.name, len(wb.sheetnames), "sheets")
