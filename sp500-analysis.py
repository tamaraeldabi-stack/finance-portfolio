"""Standalone version of the group's ETF spread model. Defaults to synthetic inputs."""
import argparse
import numpy as np
import pandas as pd

FACTOR = "equal_weight_relative_20"
X = "x_" + FACTOR
READY = "available_" + FACTOR


def demo():
    """Build a repeatable toy panel. No observations describe real securities."""
    rng = np.random.default_rng(2026)
    dates = pd.date_range("2021-01-08", periods=220, freq="7D", tz="UTC")
    x = rng.normal(0, .02, len(dates))
    returns = .001 - .08 * x + rng.normal(0, .018, len(x))
    base = 100 * np.cumprod(1 + np.r_[0, returns[:-1]])
    return pd.DataFrame({"origin": dates, "baseline": base, "actual": base * (1 + returns),
                         X: x, READY: dates, "baseline_available_at": dates,
                         "target_available_at": dates + pd.Timedelta(days=8)})


def predict(panel, row):
    """Use only labels available by the forecast cutoff."""
    t = row.origin
    train = panel.loc[(panel.origin < t) & (panel.origin >= t - pd.Timedelta(weeks=156))
                      & (panel.target_available_at <= t)]
    if len(train) < 104:
        raise ValueError("Need 104 completed observations inside 156 weeks")
    x = train[X].to_numpy()
    y = (train.actual / train.baseline - 1).to_numpy()
    scale = x.std() if x.std() >= 1e-12 else 1.0
    z = (x - x.mean()) / scale
    slope = z @ (y - y.mean()) / (z @ z + 1.0)
    expected = y.mean() + slope * (row[X] - x.mean()) / scale
    return row.baseline * (1 + expected)


def evaluate(panel, count=37):
    panel = panel.copy()
    for key in ["origin", READY, "baseline_available_at", "target_available_at"]:
        panel[key] = pd.to_datetime(panel[key], utc=True)
        if panel[key].isna().any():
            raise ValueError("Missing timestamp")
    panel = panel.sort_values("origin")
    if panel.origin.duplicated().any() or not 0 < count <= len(panel):
        raise ValueError("Check origins and evaluation count")
    if (panel[READY] > panel.origin).any() or (panel.baseline_available_at > panel.origin).any():
        raise ValueError("Predictor or baseline unavailable at cutoff")
    if (panel.target_available_at <= panel.origin).any():
        raise ValueError("Target must become available after forecast origin")
    if not np.isfinite(panel[[X, "actual", "baseline"]]).all().all() or (panel[["actual","baseline"]] <= 0).any().any():
        raise ValueError("Invalid price or factor")
    out = panel.tail(count).copy()
    out["forecast"] = [predict(panel, row) for _, row in out.iterrows()]
    for name in ["forecast", "baseline"]:
        error = (out[name] / out.actual - 1).abs()
        out[name + "_score"] = (50 - 500 * error).clip(lower=0)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", help="Optional weekly CSV in the format documented in CODE.md")
    args = parser.parse_args()
    print("User-supplied panel" if args.panel else "Synthetic demonstration only")
    result = evaluate(pd.read_csv(args.panel) if args.panel else demo())
    print(result[["forecast_score", "baseline_score"]].mean())
    print("Strict wins:", (result.forecast_score > result.baseline_score).sum(), "of", len(result))
