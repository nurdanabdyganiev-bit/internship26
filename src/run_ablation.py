import sys
from pathlib import Path
import pandas as pd
import a3lib as A

cfg = A.load_config()
mode = sys.argv[1] if len(sys.argv) > 1 else cfg["weather_mode"]
Path("results").mkdir(exist_ok=True)

df = A.load_data(cfg)
X, W, y = A.build_xy(df, cfg, mode)
train, sets, thr = A.make_masks(df, X, y, cfg)
print(f"mode={mode} | train rows={int(train.sum())} | episode threshold={thr:.1f} | episode hours={int(sets['episode'].sum())}")

groups = list(cfg["groups"])
configs = {"full": groups, "base": []}
for g in groups:
    configs[f"minus_{g}"] = [x for x in groups if x != g]
    configs[f"plus_{g}"] = [g]

rows = []
for seed in cfg["seeds"]:
    for name, gs in configs.items():
        pred, _, _ = A.fit_predict(X, W, y, train, gs, cfg, seed)
        A.evaluate(name, y, pred, sets, seed, rows, verbose=False)
    print("seed", seed, "done", flush=True)

res = pd.DataFrame(rows, columns=["task", "model", "metric", "value", "seed"])
res["mode"] = mode
res.to_csv(f"results/ablation_{mode}.csv", index=False)

mae = res[res["metric"].str.startswith("MAE")].pivot_table(index=["seed", "model"], columns="metric", values="value")
cols = ["MAE_all", "MAE_winter", "MAE_episode"]
out = []
for g in groups:
    for seed in cfg["seeds"]:
        d_minus = mae.loc[(seed, f"minus_{g}"), cols] - mae.loc[(seed, "full"), cols]
        d_plus = mae.loc[(seed, "base"), cols] - mae.loc[(seed, f"plus_{g}"), cols]
        out.append({"group": g, "seed": seed, "kind": "leave_out (MAE up = important)", **d_minus.to_dict()})
        out.append({"group": g, "seed": seed, "kind": "add_in (MAE down = useful)", **d_plus.to_dict()})
d = pd.DataFrame(out)
s = d.groupby(["kind", "group"])[cols].agg(["mean", "std"]).round(2)
print("\nDelta-MAE, mean and std over seeds (ug/m3):")
print(s.to_string())
print("\nMAE by model, mean over seeds:")
print(mae.groupby("model")[cols].mean().round(1).to_string())
d.to_csv(f"results/delta_mae_{mode}.csv", index=False)
print(f"\nSaved results/ablation_{mode}.csv and results/delta_mae_{mode}.csv")