import sys
from pathlib import Path
import pandas as pd
import a3lib as A

cfg = A.load_config()
n_seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
seeds = cfg["seeds"][:n_seeds]
Path("results").mkdir(exist_ok=True)

# name, ERA5 cell, weather shift in hours (diagnostic mode)
scenarios = [("main", "43.00_74.50", 0),
             ("shift_-1h", "43.00_74.50", -1),
             ("shift_+1h", "43.00_74.50", 1),
             ("cell_42.75", "42.75_74.50", 0)]
groups = list(cfg["groups"])
configs = {"full": groups, "base": []}
for g in groups:
    configs[f"minus_{g}"] = [x for x in groups if x != g]
    configs[f"plus_{g}"] = [g]

rows = []
for name, cell, shift in scenarios:
    df = A.load_data(cfg, cell)
    X, W, y = A.build_xy(df, cfg, "diagnostic", shift)
    train, sets, thr = A.make_masks(df, X, y, cfg)
    print(f"{name}: cell={cell} shift={shift} | train rows={int(train.sum())} | episode hours={int(sets['episode'].sum())}", flush=True)
    for seed in seeds:
        for cname, gs in configs.items():
            pred, _, _ = A.fit_predict(X, W, y, train, gs, cfg, seed)
            r = A.evaluate(cname, y, pred, sets, seed, verbose=False)
            rows += [(t, f"{cname}", m, v, s, name) for (t, _m, m, v, s) in [(a, b, c, d, e) for a, b, c, d, e in r]]

res = pd.DataFrame(rows, columns=["task", "model", "metric", "value", "seed", "scenario"])
res.to_csv("results/robustness.csv", index=False)

mae = res[res["metric"].str.startswith("MAE")].groupby(["scenario", "model", "metric"])["value"].mean().unstack("metric")
cols = ["MAE_all", "MAE_winter", "MAE_episode"]
items = ["MAE full", "gain full vs base"]
items += [f"leave_out {g}" for g in groups] + [f"add_in {g}" for g in groups]
long = []
for sc, _, _ in scenarios:
    m = mae.loc[sc]
    for c in cols:
        long.append((sc, c, "MAE full", m.loc["full", c]))
        long.append((sc, c, "gain full vs base", m.loc["base", c] - m.loc["full", c]))
        for g in groups:
            long.append((sc, c, f"leave_out {g}", m.loc[f"minus_{g}", c] - m.loc["full", c]))
            long.append((sc, c, f"add_in {g}", m.loc["base", c] - m.loc[f"plus_{g}", c]))
L = pd.DataFrame(long, columns=["scenario", "set", "item", "value"])
order = [s[0] for s in scenarios]
for c in cols:
    print(f"\n=== {c} (ug/m3, mean over {len(seeds)} seeds; leave_out>0 or add_in>0 = group matters) ===")
    t = L[L["set"] == c].pivot(index="item", columns="scenario", values="value").loc[items, order]
    print(t.round(2).to_string())
print("\nSaved results/robustness.csv")