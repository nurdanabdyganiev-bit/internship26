from pathlib import Path
import pandas as pd
import a3lib as A

cfg = A.load_config()
df = A.load_data(cfg)
Path("results").mkdir(exist_ok=True)
seed = cfg["seeds"][0]
rows = []

for mode in ["diagnostic", "strict"]:
    print(f"\n===== weather mode: {mode} =====")
    X, W, y = A.build_xy(df, cfg, mode)
    train, sets, thr = A.make_masks(df, X, y, cfg)
    print(f"train rows: {int(train.sum())} | episode threshold: {thr:.1f} ug/m3")
    A.evaluate(f"persistence", y, df["pm25"], sets, seed, rows if mode == "diagnostic" else None)
    p0, _, _ = A.fit_predict(X, W, y, train, [], cfg, seed)
    A.evaluate(f"lgbm_lags_calendar", y, p0, sets, seed, rows if mode == "diagnostic" else None)
    p1, _, _ = A.fit_predict(X, W, y, train, list(cfg["groups"]), cfg, seed)
    A.evaluate(f"lgbm_all_weather_{mode}", y, p1, sets, seed, rows)
    print("episode days in test (hours):", int(sets["episode"].sum()))

pd.DataFrame(rows, columns=["task", "model", "metric", "value", "seed"]).to_csv("results/results_v1_base.csv", index=False)
print("\nSaved results/results_v1_base.csv")