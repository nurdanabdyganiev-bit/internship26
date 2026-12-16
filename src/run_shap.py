import sys
from itertools import combinations
from pathlib import Path
import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
import a3lib as A

cfg = A.load_config()
mode = sys.argv[1] if len(sys.argv) > 1 else cfg["weather_mode"]
n_seeds = int(sys.argv[2]) if len(sys.argv) > 2 else len(cfg["seeds"])
seeds = cfg["seeds"][:n_seeds]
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


def group_of(col):
    if col.startswith("pm25_"):
        return "pm25_history"
    if col in ("hour", "dow", "month", "heating"):
        return "calendar"
    for name, cols in cfg["groups"].items():
        if col in cols:
            return name
    return "other"


rows = []
for seed in seeds:
    parts = []
    for Y in [2020, 2021, 2022, 2023]:
        t0 = pd.Timestamp(f"{Y}-12-01")
        t1 = pd.Timestamp(f"{Y + 1}-03-01") - pd.Timedelta(hours=1)
        train = ok0 & (tt < t0)
        test = ok0 & (tt >= t0) & (tt <= t1)
        wd = daily[daily.index.month.isin([12, 1, 2]) & (daily.index < t0)]
        thr = wd.quantile(cfg["episode"]["quantile"])
        _, model, data = A.fit_predict(X, W, y, train, groups, cfg, seed)
        sv = shap.TreeExplainer(model).shap_values(data.loc[test])
        s = pd.DataFrame(sv, index=data.index[test.values], columns=data.columns)
        s["_ep"] = (dmean[test] > thr).values
        parts.append(s)
    S = pd.concat(parts)
    ep = S.pop("_ep").astype(bool)
    feat = list(S.columns)
    G = S.T.groupby({c: group_of(c) for c in feat}).sum().T      # group contribution = sum of feature SHAP
    for label, mask in [("episode", ep), ("normal_winter", ~ep)]:
        n = int(mask.sum())
        for c in feat:
            rows.append((seed, label, "feature", c, S.loc[mask, c].abs().mean(), n))
        for c in G.columns:
            rows.append((seed, label, "group", c, G.loc[mask, c].abs().mean(), n))
    print(f"seed {seed} done | episode hours={int(ep.sum())} | normal winter hours={int((~ep).sum())}", flush=True)

R = pd.DataFrame(rows, columns=["seed", "set", "kind", "name", "mean_abs_shap", "n_rows"])
R.to_csv(f"results/shap_{mode}.csv", index=False)


def stability(t, k):
    rs, ov = [], []
    for a, b in combinations(t.columns, 2):
        rs.append(spearmanr(t[a], t[b])[0])
        ov.append(len(set(t[a].nlargest(k).index) & set(t[b].nlargest(k).index)) / k)
    return np.mean(rs), np.min(rs), np.mean(ov), np.min(ov)


for kind, k in [("group", 3), ("feature", 5)]:
    print(f"\n===== {kind} level, mode={mode}, {len(seeds)} seeds =====")
    tabs = {}
    for label in ["episode", "normal_winter"]:
        t = R[(R["kind"] == kind) & (R["set"] == label)].pivot(index="name", columns="seed", values="mean_abs_shap")
        tabs[label] = t
        m = t.mean(axis=1).sort_values(ascending=False)
        top = m.head(12 if kind == "feature" else len(m))
        print(f"\n{label}: mean |SHAP| (ug/m3), std over seeds, share of total")
        out = pd.DataFrame({"mean": top.round(2), "std": t.loc[top.index].std(axis=1).round(2),
                            "share_%": (100 * top / m.sum()).round(1)})
        print(out.to_string())
        if len(seeds) > 1:
            rs, rmin, ov, omin = stability(t, k)
            print(f"rank stability across seeds: Spearman mean={rs:.2f} min={rmin:.2f} | top-{k} overlap mean={ov:.2f} min={omin:.2f}")
    if kind == "group":
        ratio = (tabs["episode"].mean(axis=1) / tabs["normal_winter"].mean(axis=1)).sort_values(ascending=False)
        print("\nRatio of mean |SHAP|, episode / normal winter days:")
        print(ratio.round(2).to_string())
print(f"\nSaved results/shap_{mode}.csv")