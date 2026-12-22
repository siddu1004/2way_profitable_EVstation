"""LLM agents that give the charging station autonomy in three bounded places.

1. operator  - every morning, reads the solar forecast and bookings and picks the
               day's operating mode: "first_come" or "solar_follow".
2. scout     - proposes vehicle-mix and volume scenarios for a described site.
3. advisor   - reads the optimizer's results and writes a short recommendation.

Guardrails: agents choose only from fixed menus or bounded numbers, every reply
is validated, and any failure falls back to a deterministic rule. No agent can
change prices, buy equipment or touch money.

Offline (default) uses the rule stand-ins below, so the study runs with no API
key. Live mode calls Claude through the Anthropic SDK:
    pip install anthropic
    ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
    python agents.py --live
"""
import json
import sys

MODEL = "claude-opus-5-6"       # needs 30-day data retention; use claude-opus-5-5 under zero data retention
MODES = ("first_come", "solar_follow")
SOLAR_THRESHOLD = 0.45          # forecast clearness above which shifting to solar pays


# ---------------- offline stand-ins ----------------
def operator_offline(forecast, bookings=None):
    """Rule the agent is benchmarked against: follow the sun only on reasonably clear days."""
    return "solar_follow" if forecast >= SOLAR_THRESHOLD else "first_come"


SCOUT_OFFLINE = [
    {"name": "Workplace today", "share_2w": 0.85, "share_3w": 0.0, "share_car": 0.15, "vehicles_per_day": 120},
    {"name": "India EV sales 2025", "share_2w": 0.57, "share_3w": 0.35, "share_car": 0.08, "vehicles_per_day": 120},
    {"name": "Car-heavy 2030", "share_2w": 0.45, "share_3w": 0.15, "share_car": 0.40, "vehicles_per_day": 120},
]


# ---------------- validation ----------------
def check_operator(d):
    if not isinstance(d, dict) or d.get("mode") not in MODES:
        raise ValueError("mode must be one of " + ", ".join(MODES))
    return d["mode"]


def check_scout(d):
    cases = d.get("scenarios") if isinstance(d, dict) else None
    if not isinstance(cases, list) or not 2 <= len(cases) <= 6:
        raise ValueError("need 2-6 scenarios")
    for c in cases:
        shares = [c.get(k) for k in ("share_2w", "share_3w", "share_car")]
        if not all(isinstance(s, (int, float)) and 0 <= s <= 1 for s in shares) or abs(sum(shares) - 1) > 0.02:
            raise ValueError("shares must be in [0,1] and sum to 1")
        if not isinstance(c.get("vehicles_per_day"), int) or not 20 <= c["vehicles_per_day"] <= 400:
            raise ValueError("vehicles_per_day must be an integer 20-400")
        if not isinstance(c.get("name"), str) or len(c["name"]) > 40:
            raise ValueError("bad name")
    return cases


def check_advice(d):
    keys = ("recommendation", "main_risk", "next_measurement")
    if not isinstance(d, dict) or not all(isinstance(d.get(k), str) and 0 < len(d[k]) < 600 for k in keys):
        raise ValueError("advice needs three short strings")
    return {k: d[k] for k in keys}


# ---------------- live calls ----------------
SCHEMAS = {
    "operator": {"type": "object", "properties": {"mode": {"type": "string", "enum": list(MODES)},
                                                  "reason": {"type": "string"}},
                 "required": ["mode", "reason"], "additionalProperties": False},
    "scout": {"type": "object", "properties": {"scenarios": {"type": "array", "items": {
        "type": "object", "properties": {"name": {"type": "string"}, "share_2w": {"type": "number"},
                                         "share_3w": {"type": "number"}, "share_car": {"type": "number"},
                                         "vehicles_per_day": {"type": "integer"}},
        "required": ["name", "share_2w", "share_3w", "share_car", "vehicles_per_day"],
        "additionalProperties": False}}}, "required": ["scenarios"], "additionalProperties": False},
    "advisor": {"type": "object", "properties": {"recommendation": {"type": "string"},
                                                 "main_risk": {"type": "string"},
                                                 "next_measurement": {"type": "string"}},
                "required": ["recommendation", "main_risk", "next_measurement"], "additionalProperties": False},
}
SYSTEM = {
    "operator": ("You run a solar-backed EV charging station in Tamil Nadu. Each morning choose the day's mode. "
                 "solar_follow delays parked employee vehicles until about 10:30 so they charge from the panels, "
                 "but holds their sockets longer. first_come charges everyone at once. Prefer solar_follow on "
                 "clear days and first_come on cloudy days or when many walk-in customers are booked."),
    "scout": ("Propose 2-6 vehicle-mix scenarios for an Indian charging site: shares of two-wheelers, "
              "three-wheelers (e-autos, e-rickshaws) and cars that sum to 1, and weekday arrivals (20-400). "
              "Base them on the site description. Label any guess as a guess in the name."),
    "advisor": ("Advise a planner from these charging-station simulation results. Give one recommendation, "
                "the main risk and the next thing to measure. Results are simulated with assumed prices; "
                "say so. Do not approve spending or set tariffs."),
}


def ask_claude(role, payload, effort="low"):
    import anthropic  # optional dependency, only needed in live mode
    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model=MODEL, max_tokens=4000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        system=SYSTEM[role],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": SCHEMAS[role]}},
        messages=[{"role": "user", "content": json.dumps(payload)}],
    )
    if response.stop_reason != "end_turn":     # refusal, max_tokens, schema_enforcement_failed
        raise RuntimeError(f"no usable output: {response.stop_reason}")
    return json.loads(next(b.text for b in reversed(response.content) if b.type == "text"))


def operator(forecast, bookings, live=False):
    """Returns (mode, source). Falls back to the rule on any failure."""
    if live:
        try:
            return check_operator(ask_claude("operator", {"forecast_clearness_0_to_1": round(forecast, 2),
                                                          "walk_in_bookings": bookings})), "claude"
        except Exception as e:  # noqa: BLE001  any failure -> deterministic rule
            print("operator fallback:", e, file=sys.stderr)
    return operator_offline(forecast, bookings), "rule"


def scout(site, live=False):
    if live:
        try:
            return check_scout(ask_claude("scout", {"site": site}, effort="medium")), "claude"
        except Exception as e:  # noqa: BLE001
            print("scout fallback:", e, file=sys.stderr)
    return SCOUT_OFFLINE, "preset"


def advise(summary, live=False):
    if live:
        try:
            return check_advice(ask_claude("advisor", summary, effort="medium")), "claude"
        except Exception as e:  # noqa: BLE001
            print("advisor fallback:", e, file=sys.stderr)
    b = summary.get("best") or {}
    return {"recommendation": (f"Start with {b.get('lev')} LEV points, {b.get('ac')} car AC points, "
                               f"{b.get('dc')} DC chargers and {b.get('pv_kwp')} kWp solar "
                               f"(simulated payback {b.get('payback')} years)."),
            "main_risk": "Walk-in demand and prices are assumed; real utilisation may be lower.",
            "next_measurement": "Count arrivals by vehicle type and hour for four weeks before buying DC chargers."
            }, "template"


if __name__ == "__main__":
    live = "--live" in sys.argv
    print(operator(0.72, 5, live))
    print(operator(0.25, 5, live))
    print(scout("Engineering college campus in Coimbatore, 3,000 students, near a bus stand", live))
