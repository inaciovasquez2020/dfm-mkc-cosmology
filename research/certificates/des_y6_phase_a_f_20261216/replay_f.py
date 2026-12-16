"""Reconstruct the Phase E point and repeat the two-scale Phase F test."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE = HERE.parent / "des_y6_nuisance_profile_20261213" / "profile.py"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def replay(model, out, point, match, names, warm, warm_objective):
    import numpy as np
    r = json.loads((HERE / "results.json").read_text())[model]
    check(abs(warm_objective - r["warm"]) < 1e-5, "warm replay")
    u = warm.copy()
    for move in r["E"]:
        u[names.index(tuple(move["coordinate"]))] += move["step"]
    check(len(names) == 40 and np.all((u > 1e-4) & (u < 1 - 1e-4)), "domain")
    cached = point(u)
    cold = point(u, cold=True)
    match(cached, cold)
    j = cold[0]["objective"]
    check(abs(j - r["F"]["objective"]) < 1e-5, "Phase E replay")
    rows = []
    for h in (5e-5, 2.5e-5):
        base = point(u)[0]["objective"]
        check(abs(base - j) < 1e-5, "base")
        for i, name in enumerate(names):
            v, w = u.copy(), u.copy()
            v[i] -= h
            w[i] += h
            m, p = point(v)[0], point(w)[0]
            left = (base - m["objective"]) / h
            right = (p["objective"] - base) / h
            rows.append(dict(name=name, h=h, left=left, right=right, g=(left + right) / 2))
    second = point(u, cold=True)
    match(cached, second)
    check(abs(j - second[0]["objective"]) < 1e-5, "cold repeat")
    a, b = rows[:40], rows[40:]
    norms = [max(abs(x["g"]) for x in part) for part in (a, b)]
    stability = max(abs(x["g"] - y["g"]) for x, y in zip(a, b))
    met = bool(max(norms) <= .5 and stability <= .1)
    v = u.copy()
    v[names.index(tuple(r["F"]["trial_coordinate"].split("/")))] += r["F"]["trial_step"]
    trial, trial_cold = point(v), point(v, cold=True)
    match(trial, trial_cold)
    summary = dict(model=model, objective=j, norms=norms, stability=stability,
                   thresholds_met=met, trial_change=trial_cold[0]["objective"] - j)
    (out / "replay_f.json").write_text(json.dumps(dict(summary=summary, rows=rows),
                                                  indent=2, allow_nan=False) + "\n")
    print(summary)
    check(met == r["F"]["met"], "threshold classification differs from report")


def instrument(raw):
    digest = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
    check(digest == "be637b03f41f6dde6adfd2f32650ed08bd6339c1", "profile blob")
    anchor = "    def objective(u):"
    src = raw.decode()
    check(src.count(anchor) == 1, "profile anchor")
    call = "    return replay(model, out, point, match, names, warm, warm_objective)\n"
    return compile(src.replace(anchor, call + anchor), str(PROFILE), "exec")


if __name__ == "__main__":
    check(__debug__, "profile requires Python assertions")
    check(sys.argv.count("--output") == 1, "specify fresh --output directory")
    dest = Path(sys.argv[sys.argv.index("--output") + 1]).resolve()
    dest.mkdir(exist_ok=False)
    exec(instrument(PROFILE.read_bytes()), dict(__name__="__main__", __file__=str(PROFILE), replay=replay))
