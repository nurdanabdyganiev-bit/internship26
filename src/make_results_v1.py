import pandas as pd

frames = []
for mode in ["diagnostic", "strict"]:
    d = pd.read_csv(f"results/ablation_{mode}.csv")
    d["model"] = d["model"] + "_" + mode
    frames.append(d[["task", "model", "metric", "value", "seed"]])
out = pd.concat(frames, ignore_index=True)
out.to_csv("results/results_v1.csv", index=False)
print("rows:", len(out), "| seeds:", sorted(out["seed"].unique()), "| models:", out["model"].nunique())
print(out.head())