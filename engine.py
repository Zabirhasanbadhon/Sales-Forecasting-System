"""Data cleaning, time-series forecasting and SQLite history."""
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from statsmodels.tsa.arima.model import ARIMA
from xgboost import XGBRegressor

FREQ = {"Daily": ("D", 7, 1), "Weekly": ("W-SUN", 4, 7), "Monthly": ("MS", 12, 30.44)}
HORIZON = {"7 days": 7, "30 days": 30, "90 days": 90, "6 months": 182, "12 months": 365}
MODELS = {
    "Linear Regression": lambda: LinearRegression(),
    "Random Forest": lambda: RandomForestRegressor(n_estimators=150, random_state=42),
    "Decision Tree": lambda: DecisionTreeRegressor(max_depth=5, random_state=42),
    "Gradient Boosting": lambda: GradientBoostingRegressor(random_state=42),
    "XGBoost": lambda: XGBRegressor(n_estimators=150, max_depth=3, learning_rate=0.05),
}
DB = Path(__file__).with_name("sales_history.db")


def load(path):
    if Path(path).suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path)
    try:
        return pd.read_csv(path)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="latin-1")


def clean(raw, mapping, dayfirst=False, dedupe=False):
    if not mapping.get("date") or not mapping.get("revenue"):
        raise ValueError("Choose both a date column and a revenue column.")
    duplicates = int(raw.duplicated().sum())
    if dedupe:
        raw = raw.drop_duplicates()
    df = pd.DataFrame(index=raw.index)
    date = raw[mapping["date"]]
    if not pd.api.types.is_datetime64_any_dtype(date):
        date = pd.to_datetime(date, errors="coerce", format="mixed", dayfirst=dayfirst)
    df["date"] = date.dt.normalize()
    for key in ("revenue", "quantity"):
        col = mapping.get(key)
        text = raw[col].astype(str).str.replace(r"[,$৳€£\s]", "", regex=True) if col else np.nan
        df[key] = pd.to_numeric(text, errors="coerce")
    for key in ("product", "category", "region", "order"):
        col = mapping.get(key)
        df[key] = raw[col].fillna("Unknown").astype(str) if col else None
    bad = df["date"].isna() | df["revenue"].isna()
    df = df[~bad].sort_values("date")
    if df.empty:
        raise ValueError("No valid rows. Check the mapped columns and date format.")
    note = (f"{len(df):,} rows loaded. {int(bad.sum()):,} invalid rows skipped. "
            f"{duplicates:,} duplicates {'removed' if dedupe else 'found and kept'}.")
    return df, note


def series(df, target, freq, product=None):
    """Totals per period over the full dataset range; empty periods count as zero."""
    values = df[target]
    if product:
        values = values.where(df["product"] == product, 0)
    code = FREQ[freq][0]
    s = pd.Series(values.values, index=df["date"]).resample(code).sum()
    gaps = pd.Series(df["date"].unique()).sort_values().diff().dt.days
    if freq != "Daily" and gaps.median() <= 1.5:  # trim partial edge periods
        first, last = df["date"].min(), df["date"].max()
        if freq == "Monthly":
            starts, ends = s.index, s.index + pd.offsets.MonthEnd(0)
        else:
            starts, ends = s.index - pd.Timedelta(days=6), s.index
        s = s[(starts >= first) & (ends <= last)]
    return s


def _row(values, date, season):
    return [values[-1], values[-2], values[-3], values[-season],
            np.mean(values[-3:]), np.mean(values[-season:]),
            len(values), date.month, date.dayofweek]


def predict(name, history, steps, freq):
    """Return (forecast, low, high). Only past values are ever used."""
    index = pd.date_range(history.index[-1], periods=steps + 1, freq=FREQ[freq][0])[1:]
    values = list(history.values.astype(float))
    season = min(FREQ[freq][1], max(3, len(values) // 3))
    low = high = None
    if name == "Seasonal Naive":
        out = [values[-season + i % season] for i in range(steps)]
    elif name == "ARIMA":
        result = ARIMA(values, order=(1, 1, 1)).fit().get_forecast(steps)
        out = result.predicted_mean
        low, high = np.clip(np.asarray(result.conf_int()), 0, None).T
    else:
        X = [_row(values[:i], history.index[i], season) for i in range(season, len(values))]
        model = MODELS[name]().fit(np.array(X), np.array(values[season:]))
        out = []
        for date in index:  # recursive multi-step forecast
            y = float(model.predict(np.array([_row(values, date, season)]))[0])
            out.append(max(y, 0))
            values.append(max(y, 0))
    return pd.Series(np.clip(out, 0, None), index=index), low, high


def evaluate(s, freq, names):
    """Chronological holdout: train on the past, forecast the final block."""
    if len(s) < 20 or (s != 0).sum() < 10:
        raise ValueError("Not enough history: need 20+ periods and 10+ with sales.")
    test_size = max(4, len(s) // 5)
    train, test = s[:-test_size], s[-test_size:]
    rows, predictions, errors = [], {}, []
    for name in names:
        try:
            p = predict(name, train, test_size, freq)[0].values
        except Exception as exc:
            errors.append(f"{name}: {exc}")
            continue
        e = test.values - p
        denom = np.abs(test.values) + np.abs(p)
        smape = 200 * np.mean(np.divide(np.abs(e), denom, out=np.zeros_like(p), where=denom != 0))
        total = np.sum((test.values - test.values.mean()) ** 2)
        r2 = 1 - np.sum(e ** 2) / total if total else np.nan
        rows.append((name, np.mean(np.abs(e)), np.sqrt(np.mean(e ** 2)), smape, r2))
        predictions[name] = pd.Series(p, index=test.index)
    if not rows:
        raise ValueError("All models failed. " + "; ".join(errors))
    return sorted(rows, key=lambda r: r[1]), predictions, errors


def _query(sql, rows=None):
    with closing(sqlite3.connect(DB)) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS forecasts(created TEXT, target TEXT, "
                    "product TEXT, model TEXT, mae REAL, period TEXT, value REAL)")
        if rows is not None:
            con.executemany(sql, rows)
            return []
        return con.execute(sql).fetchall()


def save_forecast(target, product, model, mae, forecast):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _query("INSERT INTO forecasts VALUES(?,?,?,?,?,?,?)",
           [(now, target, product or "All", model, float(mae), str(d.date()), float(v))
            for d, v in forecast.items()])


def history():
    return _query("SELECT * FROM forecasts ORDER BY created DESC, period")


def clear_history():
    _query("DELETE FROM forecasts", [()])
