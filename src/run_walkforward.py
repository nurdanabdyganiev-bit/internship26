import sys
from pathlib import Path
import numpy as np
import pandas as pd
import a3lib as A

cfg = A.load_config()
mode = sys.argv[1] if len(sys.argv) > 1 else cfg["weather_mode"]
n_seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 3
seeds = cfg["seeds"][:n_seeds]
B, BLOCK = 2000, 7
rng = np.random.default_rng(0)
Path("results").mkdir(exist_ok=True)

H = pd.Timedelta(hours=cfg["horizon_h"])
df = A.load_data(cfg)
X, W, y = A.build_xy(df, cfg, mode)
tt = df.index + H
ok0 = y.notna() & X["pm25_lag0"].notna()
g = df["pm25"].resample("D")
daily = g.mean().where(g.count() >= cfg["episode"]["min_hours"])
tday = pd.Series(tt.normalize(), index=df.index)
dmean = tday.map(daily)

groups = list(cfg["groups"])
configs = {"full": groups, "base": []}
for gr in groups:
    configs[f"minus_{gr}"] = [x for x in groups if x != gr]
    configs[f"plus_{gr}"] = [gr]
names = list(configs)

parts = []
for Y in [2020, 2021, 2022, 2023]:
    t0 = pd.Timestamp(f"{Y}-12-01")
    t1 = pd.Timestamp(f"{Y + 1}-03-01") - pd.Timedelta(hours=1)
    train = ok0 & (tt < t0)
    test = ok0 & (tt >= t0) & (tt <= t1)
    wd = daily[daily.index.month.isin([12, 1, 2]) & (daily.index < t0)]
    thr = wd.quantile(cfg["episode"]["quantile"])
    d = pd.DataFrame({"y": y[test], "day": tday[test], "fold": Y})
    d["ep_p90"] = (dmean[test] > thr).values
    d["high100"] = (dmean[test] > 100).values
    for n, gs in configs.items():
        ps = [A.fit_predict(X, W, y, train, gs, cfg, s)[0][test] for s in seeds]
        d[n] = pd.concat(ps, axis=1).mean(axis=1).values
    parts.append(d)
    print(f"winter {Y}/{Y + 1}: train rows={int(train.sum())} test rows={int(test.sum())} "
          f"threshold={thr:.1f} episode days={d.loc[d['ep_p90'], 'day'].nunique()} "
          f"days>100={d.loc[d['high100'], 'day'].nunique()}", flush=True)

P = pd.concat(parts)
P.to_csv(f"results/walkforward_predictions_{mode}.csv")

print("\nPer-fold MAE (ug/m3), base -> full")
for Y, d in P.groupby("fold"):
    def mae(sub, n): return (sub["y"] - sub[n]).abs().mean()
    e = d[d["ep_p90"]]
    print(f"  {Y}/{Y + 1}: winter {mae(d, 'base'):.1f} -> {mae(d, 'full'):.1f}"
          + (f" | episodes {mae(e, 'base'):.1f} -> {mae(e, 'full'):.1f}" if len(e) else " | no episodes"))


def boot(sub, label):
    err = pd.DataFrame({n: (sub["y"] - sub[n]).abs() for n in names})
    err["day"] = sub["day"].values
    S = err.groupby("day")[names].sum()
    cnt = err.groupby("day").size()
    D = len(cnt)
    blk = np.arange(D) // BLOCK
    nb = blk.max() + 1
    Sb = np.vstack([S.values[blk == b].sum(axis=0) for b in range(nb)])
    cb = np.array([cnt.values[blk == b].sum() for b in range(nb)])
    idx = rng.integers(0, nb, size=(B, nb))
    mae_b = Sb[idx].sum(axis=1) / cb[idx].sum(axis=1)[:, None]
    mae_0 = Sb.sum(axis=0) / cb.sum()
    col = {n: i for i, n in enumerate(names)}
    rows = []

    def add(group, kind, d0, db):
        lo, hi = np.percentile(db, [2.5, 97.5])
        rows.append(dict(set=label, days=D, group=group, kind=kind, delta=round(d0, 2),
                         ci_low=round(lo, 2), ci_high=round(hi, 2),
                         reliable="yes" if (lo > 0 or hi < 0) else "no"))

    add("ALL weather", "full vs base (MAE down)",
        mae_0[col["base"]] - mae_0[col["full"]], mae_b[:, col["base"]] - mae_b[:, col["full"]])
    for gr in groups:
        add(gr, "leave_out (MAE up)", mae_0[col[f"minus_{gr}"]] - mae_0[col["full"]],
            mae_b[:, col[f"minus_{gr}"]] - mae_b[:, col["full"]])
        add(gr, "add_in (MAE down)", mae_0[col["base"]] - mae_0[col[f"plus_{gr}"]],
            mae_b[:, col["base"]] - mae_b[:, col[f"plus_{gr}"]])
    return rows


out = []
for label, sub in {"winter": P, "episode_p90": P[P["ep_p90"]], "high100": P[P["high100"]]}.items():
    r = boot(sub, label)
    out += r
    print(f"\n=== {mode} | {label} | days: {r[0]['days']} (block bootstrap, {BLOCK}-day blocks) ===")
    print(pd.DataFrame(r).drop(columns=["set", "days"]).to_string(index=False))

pd.DataFrame(out).to_csv(f"results/walkforward_delta_{mode}.csv", index=False)
print(f"\nSaved results/walkforward_delta_{mode}.csv")