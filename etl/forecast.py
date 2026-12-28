"""Day 9: forecasting baselines with honest backtest.

Three deliberately simple baselines on the hero-clean median series:
naive (last value), 3-pull moving average, linear trend. With a
handful of pull days these are reference baselines, not predictions;
every output carries its backtest MAE on the pulls available and a
caveat. Gaps (None) are skipped, never interpolated.
"""
import statistics


def _clean(series):
    return [v for v in series if v is not None]


def naive(series):
    vals = _clean(series)
    return vals[-1] if vals else None


def moving_average(series, window=3):
    vals = _clean(series)[-window:]
    return round(statistics.mean(vals), 2) if vals else None


def linear_trend(series):
    vals = _clean(series)
    if len(vals) < 2:
        return vals[-1] if vals else None
    n = len(vals)
    xs = list(range(n))
    mx, my = statistics.mean(xs), statistics.mean(vals)
    denom = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, vals)) / denom if denom else 0
    intercept = my - slope * mx
    return round(intercept + slope * n, 2)


METHODS = {'naive': naive, 'moving_average_3': moving_average,
           'linear_trend': linear_trend}


def backtest_mae(series, method):
    """One-step-ahead MAE: predict each point from the ones before it."""
    vals = _clean(series)
    errors = []
    for i in range(1, len(vals)):
        pred = METHODS[method](vals[:i])
        if pred is not None:
            errors.append(abs(pred - vals[i]))
    return round(statistics.mean(errors), 2) if errors else None


def forecast_baselines(series):
    vals = _clean(series)
    if len(vals) < 2:
        return {'status': 'insufficient_history', 'points': len(vals),
                'note': 'Need at least 2 pull points for a baseline.'}
    out = {'status': 'ok', 'points': len(vals), 'methods': {}}
    for name in METHODS:
        out['methods'][name] = {
            'next_pull_baseline_rs': METHODS[name](vals),
            'backtest_mae_rs': backtest_mae(vals, name),
        }
    best = min(out['methods'],
               key=lambda m: (out['methods'][m]['backtest_mae_rs']
                              if out['methods'][m]['backtest_mae_rs'] is not None
                              else float('inf')))
    out['best_backtest_method'] = best
    out['note'] = ('Baselines on hero-clean medians across pull days; '
                   'few points, coverage varies — reference only, '
                   'not a price prediction.')
    return out
