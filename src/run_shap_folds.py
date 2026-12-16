import sys
from itertools import combinations
import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
import a3lib as A

cfg = A.load_config()
mode = sys.argv[1] if len(sys.argv) > 1 else cfg["weather_mode"]
n_seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 1
seeds = cfg["seeds"][:n_seeds]
H = pd.Timedelta(hours=cfg["horizon_h"])
df = A.load_data(cfg)
X, W, y = A.build_xy(df, cfg, mode)
tt = df.index + H
ok0 = y.notna() & X["pm25_lag0"].notna()
g = df["pm25"].resample("D")
daily = g.mean().where(g.count() >= cfg["episode"]["min_hours"])
dmean = pd.Series(tt.normalize(), index=df.index).map(daily)
groups = list(cfg["groups"])


def group_of(col):
    if col.startswith("pm25_"):
        return "pm25_history"
    if col in ("hour", "dow", "month", "heating"):
        return "calendar"
    for name, cols in cfg["groups"].items():
        if col in cols:
            return name
    return "other"


res = {}
for Y in [2020, 2021, 2022, 2023]:
    t0 = pd.Timestamp(f"{Y}-12-01")
    t1 = pd.Timestamp(f"{Y + 1}-03-01") - pd.Timedelta(hours=1)
    train = ok0 & (tt < t0)
    test = ok0 & (tt >= t0) & (tt <= t1)
    thr = daily[daily.index.month.isin([12, 1, 2]) & (daily.index < t0)].quantile(cfg["episode"]["quantile"])
    ep = (dmean[test] > thr).values
    acc = {"episode": [], "normal": []}
    for seed in seeds:
        _, model, data = A.fit_predict(X, W, y, train, groups, cfg, seed)
        sv = shap.TreeExplainer(model).shap_values(data.loc[test])
        S = pd.DataFrame(sv, columns=data.columns)
        G = S.T.groupby({c: group_of(c) for c in S.columns}).sum().T
        for label, m in [("episode", ep), ("normal", ~ep)]:
            if m.sum() >= 48:
                acc[label].append(G[m].abs().mean())
    for label in acc:
        if acc[label]:
            v = pd.concat(acc[label], axis=1).mean(axis=1)
            res[(f"{Y}/{Y + 1}", label)] = 100 * v / v.sum()
    print(f"winter {Y}/{Y + 1}: episode hours={int(ep.sum())}, normal hours={int((~ep).sum())}", flush=True)

for label in ["episode", "normal"]:
    T = pd.DataFrame({k[0]: v for k, v in res.items() if k[1] == label})
    print(f"\n=== share of mean |SHAP| by group, % ({label} days, mode={mode}, {len(seeds)} seed(s)) ===")
    print(T.round(1).to_string())
    folds = list(T.columns)
    if len(folds) > 1:
        r = [spearmanr(T[a], T[b])[0] for a, b in combinations(folds, 2)]
        o = [len(set(T[a].nlargest(3).index) & set(T[b].nlargest(3).index)) / 3 for a, b in combinations(folds, 2)]
        print(f"rank stability across winters ({len(folds)} winters): Spearman mean={np.mean(r):.2f} min={np.min(r):.2f} | top-3 overlap mean={np.mean(o):.2f}")
    wcols = [c for c in T.index if c not in ("pm25_history", "calendar")]
    print("weather groups only, rank order per winter:")
    for c in folds:
        print("  ", c, " > ".join(T.loc[wcols, c].sort_values(ascending=False).index))