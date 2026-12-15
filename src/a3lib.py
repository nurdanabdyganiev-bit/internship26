import numpy as np
import pandas as pd
import yaml
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error, mean_squared_error


def load_config(path="config.yaml"):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_data(cfg, cell=None):
    cell = cell or cfg.get("cell", "43.00_74.50")
    df = pd.read_csv(f"data/processed/merged_hourly_c{cell}.csv", parse_dates=["time_local", "time_utc"])
    inv = pd.read_csv("data/processed/inversion_hourly.csv", parse_dates=["time_utc"], index_col="time_utc")
    cols = cfg["inversion_columns"]
    inv_diag = inv[cols]                                                                # interpolated (diagnostic mode)
    inv_strict = inv[cols].where(inv["observed"] == 1).ffill(limit=5).add_suffix("_s")  # last known value (strict mode)
    df = df.merge(inv_diag, left_on="time_utc", right_index=True, how="left")
    df = df.merge(inv_strict, left_on="time_utc", right_index=True, how="left")
    return df.set_index("time_local").asfreq("h")


def build_xy(df, cfg, mode=None, shift=0):
    """shift: weather is taken at target time + shift hours (diagnostic mode only)."""
    H = cfg["horizon_h"]
    mode = mode or cfg["weather_mode"]
    y = df["pm25"].shift(-H)
    X = pd.DataFrame(index=df.index)
    for k in cfg["pm25_lags"]:
        X[f"pm25_lag{k}"] = df["pm25"].shift(k)
    X["pm25_mean24"] = df["pm25"].rolling(24, min_periods=12).mean()
    tt = df.index + pd.Timedelta(hours=H)
    X["hour"] = tt.hour
    X["dow"] = tt.dayofweek
    X["month"] = tt.month
    X["heating"] = tt.month.isin([10, 11, 12, 1, 2, 3]).astype(int)
    all_cols = list(dict.fromkeys(c for g in cfg["groups"].values() for c in g))
    W = pd.DataFrame(index=df.index)
    for c in all_cols:
        src = c + "_s" if (mode == "strict" and c in cfg["inversion_columns"]) else c
        W[c] = df[src].shift(-(H + shift)) if mode == "diagnostic" else df[src]
    return X, W, y


def make_masks(df, X, y, cfg):
    H = pd.Timedelta(hours=cfg["horizon_h"])
    tt = df.index + H
    s = cfg["split"]
    train_end, t0, t1 = (pd.Timestamp(s["train_end"]), pd.Timestamp(s["test_start"]), pd.Timestamp(s["test_end"]))
    ok = y.notna() & X["pm25_lag0"].notna()
    train = ok & (tt <= train_end)
    test = ok & (tt >= t0) & (tt <= t1)
    g = df["pm25"].resample("D")
    daily = g.mean().where(g.count() >= cfg["episode"]["min_hours"])
    wd = daily[daily.index.month.isin([12, 1, 2]) & (daily.index <= train_end)]
    thr = wd.quantile(cfg["episode"]["quantile"])
    target_day = pd.Series(tt.normalize(), index=df.index)
    is_ep = target_day.map(daily) > thr
    is_win = pd.Series(tt.month.isin([12, 1, 2]), index=df.index)
    sets = {"all": test, "winter": test & is_win, "episode": test & is_ep}
    return train, sets, thr


def fit_predict(X, W, y, train, groups, cfg, seed):
    wcols = list(dict.fromkeys(c for g in groups for c in cfg["groups"][g]))
    data = pd.concat([X, W[wcols]], axis=1)
    params = dict(cfg["lightgbm"])
    params.update(random_state=seed, verbose=-1)
    model = lgb.LGBMRegressor(**params).fit(data.loc[train], y[train])
    return pd.Series(model.predict(data), index=X.index), model, data


def evaluate(name, y, pred, sets, seed, rows=None, verbose=True):
    rows = [] if rows is None else rows
    for label, m in sets.items():
        ok = m & y.notna() & pred.notna()
        mae = mean_absolute_error(y[ok], pred[ok])
        rmse = mean_squared_error(y[ok], pred[ok]) ** 0.5
        if verbose:
            print(f"{name:34s} {label:8s} n={int(ok.sum()):5d} MAE={mae:6.1f} RMSE={rmse:6.1f}")
        rows += [("A3", name, f"MAE_{label}", mae, seed), ("A3", name, f"RMSE_{label}", rmse, seed)]
    return rows