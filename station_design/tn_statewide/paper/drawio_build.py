"""Writes the paper's block diagrams and flowcharts as editable draw.io files (paper/drawio/*.drawio)
and exports PNGs with draw.io's own viewer in headless Chromium. Open the .drawio files at app.diagrams.net."""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "drawio"
FIG = ROOT / "figs"
FONT = "fontFamily=Times New Roman;fontSize=13;"
ST = {
    "box": "rounded=1;whiteSpace=wrap;html=1;arcSize=12;fillColor=#ffffff;strokeColor=#444444;" + FONT,
    "blue": "rounded=1;whiteSpace=wrap;html=1;arcSize=12;fillColor=#dae8fc;strokeColor=#6c8ebf;" + FONT,
    "green": "rounded=1;whiteSpace=wrap;html=1;arcSize=12;fillColor=#d5e8d4;strokeColor=#82b366;" + FONT,
    "orange": "rounded=1;whiteSpace=wrap;html=1;arcSize=12;fillColor=#ffe6cc;strokeColor=#d79b00;" + FONT,
    "grey": "rounded=1;whiteSpace=wrap;html=1;arcSize=12;fillColor=#f5f5f5;strokeColor=#666666;" + FONT,
    "yellow": "rounded=1;whiteSpace=wrap;html=1;arcSize=12;fillColor=#fff2cc;strokeColor=#d6b656;" + FONT,
    "term": "ellipse;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;" + FONT,
    "dec": "rhombus;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;" + FONT,
    "io": "shape=parallelogram;perimeter=parallelogramPerimeter;whiteSpace=wrap;html=1;size=0.12;fillColor=#dae8fc;strokeColor=#6c8ebf;" + FONT,
    "lane": "rounded=0;whiteSpace=wrap;html=1;fillColor=none;dashed=1;strokeColor=#999999;verticalAlign=top;align=left;spacingLeft=4;" + FONT + "fontStyle=2;",
    "text": "text;html=1;align=center;verticalAlign=middle;" + FONT,
}
EDGE = "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor=#333333;" + FONT + "fontSize=12;labelBackgroundColor=#ffffff;"


class D:
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 2

    def node(self, x, y, w, h, text, style="box"):
        i = f"n{self.n}"
        self.n += 1
        self.cells.append(f'<mxCell id="{i}" value="{html.escape(text)}" style="{ST.get(style, style)}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return i

    def edge(self, a, b, label="", extra="", pts=()):
        i = f"e{self.n}"
        self.n += 1
        p = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts)
        geo = f'<mxGeometry relative="1" as="geometry">{"<Array as=%spoints%s>%s</Array>" % (chr(34), chr(34), p) if pts else ""}</mxGeometry>'
        self.cells.append(f'<mxCell id="{i}" value="{html.escape(label)}" style="{EDGE}{extra}" edge="1" parent="1" source="{a}" target="{b}">{geo}</mxCell>')

    def xml(self):
        return ('<mxfile host="drawio"><diagram name="%s"><mxGraphModel dx="800" dy="800" grid="1" gridSize="10" page="0" '
                'background="#ffffff"><root><mxCell id="0"/><mxCell id="1" parent="0"/>%s</root></mxGraphModel></diagram></mxfile>'
                % (self.name, "".join(self.cells)))

    def save(self):
        (OUT / f"{self.name}.drawio").write_text(self.xml())
        return self


# 1. system topology ----------------------------------------------------------------------------
d = D("topology")
pv = d.node(0, 0, 110, 44, "<b>Rooftop PV</b><br>10 kWp", "yellow")
mp = d.node(0, 80, 110, 40, "MPPT inverter", "box")
bs = d.node(250, 0, 110, 44, "<b>LFP battery</b><br>10 kWh, η = 0.95", "green")
bi = d.node(250, 80, 110, 40, "Bidirectional<br>inverter", "box")
bus = d.node(0, 160, 360, 26, "415 V AC bus (hub panel, energy meter)", "grey")
tx = d.node(250, 225, 110, 54, "<b>Shared 100 kVA</b><br>distribution<br>transformer", "orange")
homes = d.node(250, 315, 110, 40, "Homes on the<br>same feeder", "box")
grid = d.node(250, 390, 110, 40, "TANGEDCO grid<br>ToD tariff", "blue")
ch = d.node(0, 225, 150, 54, "<b>10 AC sockets</b><br>1.2 kW (2W), 3 kW (autos)<br>IEC 61851 / OCPP", "blue")
ev = d.node(0, 315, 150, 40, "2W commuters, delivery<br>riders, autos", "box")
ctl = d.node(0, 390, 150, 40, "<b>Controller</b> (15 min):<br>price, reserve, throttle", "orange")
d.edge(pv, mp); d.edge(mp, bus); d.edge(bs, bi, extra="startArrow=block;startFill=1;"); d.edge(bi, bus, extra="startArrow=block;startFill=1;")
d.edge(bus, ch); d.edge(ch, ev)
d.edge(tx, bus, "≤ 15 kW sanction", "startArrow=block;startFill=1;")
d.edge(homes, tx, extra="endArrow=none;"); d.edge(grid, homes, extra="endArrow=none;")
d.edge(ctl, ev, "price signal", "dashed=1;")
d.save()

# 2. framework ----------------------------------------------------------------------------------
d = D("framework")
data = d.node(0, 0, 380, 56, "<b>Real-data layer</b><br>TNERC ToD tariff (Order 6/2025) · NASA POWER sun, 4 cities<br>"
              "ST-EVCDP demand shape and price response · 2,631 TN station prices", "blue")
l1 = d.node(0, 90, 180, 58, "<b>Layer 1: hardware</b> (fixed once)<br>sockets, kWp, kWh, sanctioned kW", "green")
l2 = d.node(200, 90, 180, 58, "<b>Layer 2: operation</b> (every 15 min)<br>price, reserve, throttle, top-up", "orange")
m1 = d.node(0, 180, 180, 70, "Decay fragility F = Σ(c<sub>m</sub>x<sub>m</sub><sup>−m</sup>)²<br>+ 7-year payback penalty<br>GA · PSO · SA vs MILP", "box")
m2 = d.node(200, 180, 180, 70, "Lookup pricing + pilot rules<br>DAC-L: ±₹1 probes and<br>decay-kernel memory", "box")
sim = d.node(0, 282, 380, 40, "<b>Year simulator</b>: 365 days × 96 steps, three rider classes, LFP battery, TNERC bill", "yellow")
val = d.node(0, 354, 380, 74, "<b>Validation</b><br>300 random years · 24 stress tests · M/M/s/K queue<br>"
             "IEEE C57.91 transformer ageing, C57.110 harmonics<br>HT-V demand charge", "grey")
d.edge(data, l1); d.edge(data, l2); d.edge(l1, l2, "kit")
d.edge(l1, m1); d.edge(l2, m2); d.edge(m1, sim); d.edge(m2, sim); d.edge(sim, val)
d.save()

# 3. sizing flowchart ---------------------------------------------------------------------------
d = D("sizing_flow")
s = d.node(95, 0, 170, 36, "Start", "term")
a = d.node(40, 60, 280, 52, "Search space: AC 6–24, DC 0/1, PV 0–30 kWp,<br>BESS 0–30 kWh, 8 sanction levels<br>(292,144 kits)", "io")
b = d.node(70, 132, 220, 40, "Initialise population / swarm / chains<br>(GA 20, PSO 20, SA 8 chains)", "box")
c = d.node(70, 196, 220, 52, "Simulate each kit over 20 random years<br>(15-min grid, lookup pricing)", "yellow")
e = d.node(40, 268, 280, 54, "J = F + max(0, P50<sub>d</sub> − 7) + max(0, P90<sub>s</sub> − 7)<br>infeasible kits: J ≥ 2; cached", "box")
f = d.node(100, 342, 160, 80, "Budget of 200<br>kits used?", "dec")
g = d.node(70, 450, 220, 52, "Update: GA crossover + mutation<br>PSO velocity + 15% turbulence<br>SA neighbour, T ← 0.85T", "orange")
h = d.node(320, 352, 150, 60, "Best kit → 300 random<br>years + 24 stress tests", "green")
t = d.node(335, 450, 120, 36, "End", "term")
d.edge(s, a); d.edge(a, b); d.edge(b, c); d.edge(c, e); d.edge(e, f)
d.edge(f, g, "No"); d.edge(g, c, "", "exitX=0;exitY=0.5;entryX=0;entryY=0.5;", pts=[(40, 476), (40, 222)])
d.edge(f, h, "Yes"); d.edge(h, t)
d.save()

# 4. dispatch / pricing flowchart ---------------------------------------------------------------
d = D("dispatch_flow")
s = d.node(110, 0, 160, 34, "Step j (15 min)", "term")
a = d.node(80, 56, 220, 48, "Lookup pricing: for each menu price<br>₹8…₹15 (₹20) predict demand, pick<br>max (price − cost) × kWh", "orange")
b = d.node(80, 126, 220, 36, "Riders arrive; queue with patience 1.5 h", "box")
c = d.node(80, 184, 220, 36, "Serve from PV first", "yellow")
q1 = d.node(110, 242, 160, 76, "Load left and<br>battery allowed?", "dec")
bat = d.node(330, 252, 150, 56, "Discharge battery<br>above 20% reserve<br>(bingo rule)", "green")
g = d.node(80, 340, 220, 40, "Grid import ≤ sanction<br>(≤ 8 kW in peak slot if capped)", "blue")
q2 = d.node(110, 402, 160, 76, "Solar slot and<br>SOC low?", "dec")
top = d.node(330, 412, 150, 56, "Triangle top-up:<br>charge battery at<br>₹6.50 for the evening", "green")
th = d.node(80, 500, 220, 40, "Throttle the rest by priority<br>(MacCready: commuters keep a share)", "box")
lg = d.node(80, 562, 220, 34, "Log revenue, bill, SOC → step j+1", "grey")
d.edge(s, a); d.edge(a, b); d.edge(b, c); d.edge(c, q1)
d.edge(q1, bat, "Yes"); d.edge(q1, g, "No"); d.edge(bat, g, "", "exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
d.edge(g, q2); d.edge(q2, top, "Yes"); d.edge(q2, th, "No"); d.edge(top, th, "", "exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
d.edge(th, lg)
d.edge(lg, a, "", "exitX=0;exitY=0.5;entryX=0;entryY=0.5;", pts=[(50, 579), (50, 80)])
d.save()

# 5. DAC-L flowchart ----------------------------------------------------------------------------
d = D("dacl_flow")
s = d.node(110, 0, 160, 34, "Day d of operation", "term")
q = d.node(110, 54, 160, 76, "Probe day?<br>(daily in weeks 1–3,<br>then 1 day/week)", "dec")
p = d.node(330, 66, 150, 52, "Price ±₹1 on alternate<br>15-min steps", "orange")
n = d.node(80, 152, 220, 40, "Charge the lookup price from current belief", "box")
o = d.node(80, 214, 220, 36, "Record arrivals and price of every step", "grey")
w = d.node(110, 272, 160, 66, "End of week?", "dec")
e = d.node(70, 362, 240, 58, "Weekly slope b̂<sub>w</sub>: grid search on<br>neighbouring-step pairs (high vs low price)", "yellow")
k = d.node(70, 440, 240, 52, "Belief = Σ c<sub>m</sub> b̂<sub>w−m+1</sub> over last 4 weeks<br>c<sub>m</sub> ∝ ½<sup>m−1</sup>, Σc<sub>m</sub>² = 1 (decay kernel)", "blue")
u = d.node(80, 514, 220, 36, "Lookup pricing uses the new belief", "green")
d.edge(s, q); d.edge(q, p, "Yes"); d.edge(q, n, "No"); d.edge(p, o, "", "exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
d.edge(n, o); d.edge(o, w); d.edge(w, e, "Yes")
d.edge(w, s, "No", "exitX=0;exitY=0.5;entryX=0;entryY=0.5;", pts=[(50, 305), (50, 17)])
d.edge(e, k); d.edge(k, u)
d.edge(u, s, "", "exitX=1;exitY=0.5;entryX=1;entryY=0.5;", pts=[(500, 532), (500, 17)])
d.save()

# export: node + Playwright (paper/drawio_export.js) renders each file with draw.io's viewer ---------
if __name__ == "__main__":
    import subprocess
    subprocess.run(["node", str(ROOT / "drawio_export.js")], check=True)
