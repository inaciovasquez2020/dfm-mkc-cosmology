"""Offline checks of reported Mac results. No likelihood calls."""
import json
import math
from pathlib import Path

def require(ok, label):
    if not ok:
        raise ValueError(label)

def close(x, y):
    require(math.isclose(x, y, rel_tol=0, abs_tol=1e-9), (x, y))

def check(data):
    passed = []
    for model in ("lcdm", "scalar_fixed_mass"):
        r = data[model]
        require(abs(r["historical"] - r["historical_reference"]) < 1e-5, model)
        rows = r["D"]
        require(len(rows) == 80, model)
        unstable = []
        for i, (a, b) in enumerate(zip(rows[:40], rows[40:])):
            require(a["index"] == b["index"] == i and a["coordinate"] == b["coordinate"], i)
            require((a["h"], b["h"]) == (5e-5, 2.5e-5), i)
            for x in (a, b):
                total = sum(x[k] for k in ("prediction", "precision", "normalization", "prior"))
                require(abs(total - x["native"]) < 1e-5, i)
            if abs(a["native"] - b["native"]) > .1:
                unstable.append(a["coordinate"][1])
        require(unstable == r["D_unstable"], unstable)
        value = r["warm"]
        for step in r["E"]:
            close(value, step["before"])
            require(step["after"] < value, step)
            close(value - step["after"], step["improvement"])
            value = step["after"]
        f = r["F"]
        close(value, f["objective"])
        close(sum(r[k] for k in ("chi2", "logdet", "prior")), value)
        close(f["trial_objective"] - value, f["trial_change"])
        require(f["trial_change"] < 0 and f["cold_repeat_error"] == 0, model)
        require(f["records"] == 80 and f["evaluations"] == 167 and 0 <= f["closure"] < 1e-5, model)
        met = max(f["coarse"], f["fine"]) <= .5 and f["stability"] <= .1
        require(met == f["met"], model)
        passed.append(met)
        print(model, "D unstable", unstable, "E accepted", len(r["E"]), "F thresholds met", met)
    require(passed == [False, True], passed)
    delta = data["scalar_fixed_mass"]["F"]["objective"] - data["lcdm"]["F"]["objective"]
    close(delta, -1.6633500657844706)
    print("DFM minus LCDM", delta, "paired thresholds NOT_MET")

if __name__ == "__main__":
    check(json.loads(Path(__file__).with_name("results.json").read_text()))
