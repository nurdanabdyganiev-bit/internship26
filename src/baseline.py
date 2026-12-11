from pathlib import Path
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error, mean_squared_error

H = 24            # forecast horizon, hours (assumption, confirm with mentor)
SEED = 42
Path("results").mkdir(exist_ok=True)

df = pd.read_csv("data/processed/merged_hourly.csv", parse_dates=["time_local"], index_col="time_local")
df = df.asfreq("h")

# Target: PM2.5 H hours ahead
y = df["pm25"].shift(-H)

# Features known at time t
X = pd.DataFrame(index=df.index)
for k in [0, 1, 2, 3, 6, 12, 24, 48, 168]:
    X[f"pm25_lag{k}"] = df["pm25"].shift(k)
X["pm25_mean24"] = df["pm25"].rolling(24, min_periods=12).mean()
tgt_time = df.index + pd.Timedelta(hours=H)
X["hour"] = tgt_time.hour
X["dow"] = tgt_time.dayofweek
X["month"] = tgt_time.month
X["heating"] = tgt_time.month.isin([10, 11, 12, 1, 2, 3]).astype(int)

weather = ["blh", "ws", "t2m_c", "rh", "sp_hpa", "ventilation", "u10", "v10"]
W = df[weather]

mask = y.notna() & X["pm25_lag0"].notna()
train = mask & (df.index <= "2022-12-31 23:00")
test = mask & (df.index >= "2023-01-01") & (df.index <= "2024-06-30 23:00")
print("Train rows:", int(train.sum()), "| test rows:", int(test.sum()))

# Episode days in the test period (threshold: P90 of winter daily PM2.5 up to 2022)
daily = df["pm25"].resample("D").mean()
wd = daily[daily.index.month.isin([12, 1, 2]) & (daily.index.year <= 2022)]
thr = wd.quantile(0.90)
print(f"Episode threshold: {thr:.1f} ug/m3")
target_day = pd.Series((df.index + pd.Timedelta(hours=H)).normalize(), index=df.index)
is_episode = target_day.map(daily) > thr
is_winter = pd.Series(tgt_time.month.isin([12, 1, 2]), index=df.index)

def scores(name, pred, seed):
    rows = []
    sets = {"all": test, "winter": test & is_winter, "episode": test & is_episode}
    for label, m in sets.items():
        yt, yp = y[m], pred[m]
        ok = yt.notna() & yp.notna()
        mae = mean_absolute_error(yt[ok], yp[ok])
        rmse = mean_squared_error(yt[ok], yp[ok]) ** 0.5
        print(f"{name:28s} {label:8s} n={int(ok.sum()):5d} MAE={mae:6.1f} RMSE={rmse:6.1f}")
        rows += [("A3", name, f"MAE_{label}", mae, seed), ("A3", name, f"RMSE_{label}", rmse, seed)]
    return rows

results = []
# 1. Persistence: tomorrow = same hour today
pers = df["pm25"].shift(H - H).copy()          # value at t used as forecast for t+H
results += scores("persistence", pers, SEED)

def fit(cols, data, name):
    params = dict(n_estimators=600, learning_rate=0.03, num_leaves=31, min_child_samples=40,
                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                  random_state=SEED, verbose=-1)
    model = lgb.LGBMRegressor(**params)
    model.fit(data.loc[train, cols], y[train])
    pred = pd.Series(model.predict(data[cols]), index=data.index)
    return scores(name, pred, SEED)

cal_lag = list(X.columns)
results += fit(cal_lag, X, "lgbm_lags_calendar")
XW = pd.concat([X, W], axis=1)
results += fit(cal_lag + weather, XW, "lgbm_lags_calendar_weather")

out = pd.DataFrame(results, columns=["task", "model", "metric", "value", "seed"])
out.to_csv("results/results_v0.csv", index=False)
print("\nSaved results/results_v0.csv")