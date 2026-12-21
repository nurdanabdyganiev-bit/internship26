import sys
import numpy as np
import pandas as pd
from scipy import stats

mode = sys.argv[1] if len(sys.argv) > 1 else "diagnostic"
LAG = 7                                   # Newey-West lag, days
P = pd.read_csv(f"results/walkforward_predictions_{mode}.csv", index_col=0, parse_dates=["day"])
groups = ["blh", "wind", "temp_humidity", "pressure", "inversion"]
pairs = [("full vs base (weather helps)", "base", "full")]
for g in groups:
    pairs.append((f"leave_out {g}", f"minus_{g}", "full"))
    pairs.append((f"add_in {g}", "base", f"plus_{g}"))


def dm_test(d):
    n = len(d)
    d = d - 0.0
    mean = d.mean()
    x = d - mean
    g0 = (x * x).mean()
    s = g0
    for k in range(1, LAG + 1):
        s += 2 * (1 - k / (LAG + 1)) * (x[k:] * x[:-k]).mean()
    stat = mean / np.sqrt(max(s, 1e-12) / n)
    p = 2 * (1 - stats.t.cdf(abs(stat), df=n - 1))
    return mean, stat, p, n


rows = []
for label, sub in {"winter": P, "episode_p90": P[P["ep_p90"]], "high100": P[P["high100"]]}.items():
    res = []
    for name, worse, better in pairs:
        err = pd.DataFrame({"day": sub["day"],
                            "a": (sub["y"] - sub[worse]).abs(),
                            "b": (sub["y"] - sub[better]).abs()})
        daily = err.groupby("day").mean().sort_index()
        d = (daily["a"] - daily["b"]).values        # >0: the second model is better
        mean, stat, p, n = dm_test(d)
        res.append([label, name, n, mean, stat, p])
    df = pd.DataFrame(res, columns=["set", "comparison", "days", "mean_gain", "DM", "p"])
    order = df["p"].sort_values().index
    m = len(df)
    adj = {}
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, df.loc[i, "p"] * (m - rank)))
        adj[i] = run
    df["p_holm"] = pd.Series(adj)
    rows.append(df)

out = pd.concat(rows, ignore_index=True)
out["significant_holm_5%"] = np.where(out["p_holm"] < 0.05, "yes", "no")
out.round(4).to_csv(f"results/dm_{mode}.csv", index=False)
for label in ["winter", "episode_p90", "high100"]:
    t = out[out["set"] == label].drop(columns="set")
    print(f"\n=== Diebold-Mariano, {mode}, {label} (gain in ug/m3, >0 means the better model has lower MAE) ===")
    print(t.round(3).to_string(index=False))
print(f"\nSaved results/dm_{mode}.csv")