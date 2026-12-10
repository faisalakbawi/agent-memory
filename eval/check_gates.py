"""CI gate: the full variant must answer all scenario probes."""

import json
from pathlib import Path

res = json.loads((Path(__file__).resolve().parent.parent
                  / "results" / "scenario_eval.json").read_text())
full = res["full"]
assert full["accuracy"] == 1.0, full
print(f"gate ok: full variant {full['passed']}/{full['total']} probes")
