import sys
from pathlib import Path
import numpy as np
import pandas as pd
import a3lib as A

cfg = A.load_config()
mode = sys.argv[1] if len(sys.argv) > 1 else cfg["weather_mode"]
B = 2000
rng = np.random.default_rng(0)
Path("results").mkdir(exist_ok=True)

df = A.load_data(cfg)
X, W, y = A.build_xy(df, cfg, mode)
train, sets, thr = A.make_masks(df, X, y, cfg)
groups = list(cfg["groups"])
configs = {"full": groups, "base": []}
for g in groups:
    configs[f"minus_{g}"] = [x for x in groups if x != g]
    configs[f"plus_{g}"] = [g]

preds = {}
for name, gs in configs.items():
    ps = [A.fit_predict(X, W, y, train, gs, cfg, s)[0] for s in cfg["seeds"]]
    preds[name] = pd.concat(ps, axis=1).mean(axis=1)      # seed-averaged forecast
    print(name, "done", flush=True)

day = pd.Series((df.index + pd.Timedelta(hours=cfg["horizon_h"])).normalize(), index=df.index)
names = list(preds)
rows = []
for label, m in sets.items():
    ok = m & y.notna()
    for n in names:
        ok &= preds[n].notna()
    err = pd.DataFrame({n: (y[ok] - preds[n][ok]).abs() for n in names})
    err["day"] = day[ok].values
    S = err.groupby("day")[names].sum().values            # days x models
    cnt = err.groupby("day").size().values
    D = len(cnt)
    idx = rng.integers(0, D, size=(B, D))
    mae_b = S[idx].sum(axis=1) / cnt[idx].sum(axis=1)[:, None]
    mae_0 = S.sum(axis=0) / cnt.sum()
    col = {n: i for i, n in enumerate(names)}

    def add(group, kind, d0, db):
        lo, hi = np.percentile(db, [2.5, 97.5])
        rows.append(dict(set=label, days=D, group=group, kind=kind, delta=round(d0, 2),
                         ci_low=round(lo, 2), ci_high=round(hi, 2),
                         reliable="yes" if (lo > 0 or hi < 0) else "no"))

    add("ALL weather", "full vs base (MAE down)", mae_0[col["base"]] - mae_0[col["full"]],
        mae_b[:, col["base"]] - mae_b[:, col["full"]])
    for g in groups:
        add(g, "leave_out (MAE up)", mae_0[col[f"minus_{g}"]] - mae_0[col["full"]],
            mae_b[:, col[f"minus_{g}"]] - mae_b[:, col["full"]])
        add(g, "add_in (MAE down)", mae_0[col["base"]] - mae_0[col[f"plus_{g}"]],
            mae_b[:, col["base"]] - mae_b[:, col[f"plus_{g}"]])

out = pd.DataFrame(rows)
out.to_csv(f"results/delta_mae_ci_{mode}.csv", index=False)
for label in sets:
    print(f"\n=== {mode} | {label} | days: {int(out[out['set'] == label]['days'].iloc[0])} ===")
    print(out[out["set"] == label].drop(columns=["set", "days"]).to_string(index=False))
print(f"\nSaved results/delta_mae_ci_{mode}.csv")