"""SQL analytics v3 (Day 6: price history + reporting reliability; Day 5: MSP benchmark, focus table, varieties) against local star schema (SQLite mirror of PostgreSQL).

Outputs dashboard/dashboard_data.json + docs/day3_analytics.md.
Headline figures use the LATEST pull date only; the previous pull date is
reported separately as a comparison. Mixing dates would double-count
markets and blur price movement, so every query below is date-scoped.
Every figure carries reporting-market coverage. Momentum/volatility stay
labelled needs-more-pulls until enough pull days accumulate.
"""
import sqlite3, json, statistics, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from benchmarks import premium_over_msp
from history import price_history, reporting_reliability
from momentum import momentum as momentum_for
from forecast import forecast_baselines

root = pathlib.Path(__file__).resolve().parent.parent
con = sqlite3.connect(root / 'data/mandi.db')
con.row_factory = sqlite3.Row


def q(sql, params=()):
    return [dict(r) for r in con.execute(sql, params)]


def rows_for(commodity, date_key):
    if date_key is None:
        return []
    return q(
        "SELECT market_name,focus_mandi,variety,modal_price,min_price,max_price,date_key "
        "FROM vw_clean_prices WHERE commodity=? AND date_key=? ORDER BY modal_price DESC",
        (commodity, date_key),
    )


def med(rows):
    return statistics.median([r['modal_price'] for r in rows]) if rows else None


def summarise(rows):
    return {
        # Distinct markets, not rows: a market can report several varieties.
        'markets_reporting': len({r['market_name'] for r in rows}),
        'rows_reporting': len(rows),
        'median_modal': med(rows),
        'best': rows[0] if rows else None,
        'worst': rows[-1] if rows else None,
        'spread_best_worst': (rows[0]['modal_price'] - rows[-1]['modal_price']) if rows else None,
        'rows': rows,
    }


def compare(latest_rows, previous_rows):
    """Median move plus like-for-like move on markets present on both dates.

    The matched-market figure matters because coverage changes between
    pulls: a median can move purely because different mandis reported.
    Markets are matched on market_name + variety.
    """
    if not latest_rows or not previous_rows:
        return None
    prev = {(r['market_name'], r['variety']): r['modal_price'] for r in previous_rows}
    matched = [
        {'market_name': r['market_name'], 'variety': r['variety'],
         'previous_modal': prev[(r['market_name'], r['variety'])],
         'latest_modal': r['modal_price'],
         'change': r['modal_price'] - prev[(r['market_name'], r['variety'])]}
        for r in latest_rows if (r['market_name'], r['variety']) in prev
    ]
    latest_median, previous_median = med(latest_rows), med(previous_rows)
    return {
        'latest_markets_reporting': len({r['market_name'] for r in latest_rows}),
        'previous_markets_reporting': len({r['market_name'] for r in previous_rows}),
        'latest_median_modal': latest_median,
        'previous_median_modal': previous_median,
        'median_change': latest_median - previous_median,
        'median_change_pct': round(100.0 * (latest_median - previous_median) / previous_median, 1)
        if previous_median else None,
        'matched_markets': len(matched),
        'matched_median_change': statistics.median([m['change'] for m in matched]) if matched else None,
        'matched_rows': sorted(matched, key=lambda m: m['change'], reverse=True),
    }


def focus_table(all_rows, focus_all):
    """Latest-pull price per focus mandi x commodity (median of its rows)."""
    table = []
    for focus in focus_all:
        entry = {'focus_mandi': focus}
        for commodity in ('Onion', 'Tomato', 'Soybean'):
            rows = [r for r in all_rows[commodity] if r['focus_mandi'] == focus]
            entry[commodity.lower()] = {
                'markets': len({r['market_name'] for r in rows}),
                'rows': len(rows),
                'median_modal': med(rows),
                'market_names': sorted({r['market_name'] for r in rows}),
            } if rows else None
        table.append(entry)
    return table


def variety_comparison(rows):
    """Median modal by variety; varieties are never merged."""
    out = []
    for variety in sorted({r['variety'] for r in rows}):
        vrows = [r for r in rows if r['variety'] == variety]
        out.append({
            'variety': variety,
            'markets': len({r['market_name'] for r in vrows}),
            'rows': len(vrows),
            'median_modal': med(vrows),
            'min_modal': min(r['modal_price'] for r in vrows),
            'max_modal': max(r['modal_price'] for r in vrows),
        })
    return sorted(out, key=lambda v: v['median_modal'], reverse=True)



dates = [r['date_key'] for r in q(
    "SELECT DISTINCT date_key FROM vw_clean_prices ORDER BY date_key")]
# Guard against thin/partial pulls (e.g. a morning test run before mandis
# report: 31 Dec 2026 had 1 tomato row, 0 onion/soybean, which blanked the
# dashboard). Headline as_of is the latest date with real onion coverage.
usable_dates = [d for d in dates
                if len({r['market_name'] for r in rows_for('Onion', d)}) >= 10]
latest_date = usable_dates[-1] if usable_dates else (dates[-1] if dates else None)
previous_date = usable_dates[-2] if len(usable_dates) > 1 else None

onion = rows_for('Onion', latest_date)
tomato = rows_for('Tomato', latest_date)
soy = rows_for('Soybean', latest_date)
prev_onion = rows_for('Onion', previous_date)
prev_tomato = rows_for('Tomato', previous_date)

# Canonical focus names as written by clean_agmarknet.py (Pimpalgaon
# Baswant -> Pimpalgaon, APMC Nasik -> Nashik).
focus_all = ['Lasalgaon', 'Pimpalgaon', 'Nashik', 'Ahilyanagar',
             'Kopargaon', 'Pune', 'Mumbai', 'Solapur']
reported = sorted({r['focus_mandi'] for r in onion + tomato + soy if r['focus_mandi']})
pune = [r for r in onion if r['focus_mandi'] == 'Pune']

rows_by_date = {
    d: {c: rows_for(c, d) for c in ('Onion', 'Tomato', 'Soybean')}
    for d in dates
}

data = {
    'as_of': latest_date,
    'previous_pull_date': previous_date,
    'pull_days': len(usable_dates),
    'onion': summarise(onion),
    'tomato': summarise(tomato),
    'soybean': {
        **summarise(soy),
        'note': (f"{len(soy)} hero-clean row(s) across "
                 f"{len({r['market_name'] for r in soy})} markets on {latest_date}, "
                 f"median modal Rs {med(soy):,.0f}/quintal" if soy
                 else f"0 hero-clean rows on {latest_date}; recheck next pull"),
    },
    'pune_onion_spread': {
        'markets': pune,
        'spread': (max(r['modal_price'] for r in pune)
                   - min(r['modal_price'] for r in pune)) if pune else None,
    },
    'focus_coverage': {
        'reported': reported,
        'missing': [f for f in focus_all if f not in reported],
        'of': len(focus_all),
    },
    'soybean_msp_benchmark': premium_over_msp(soy),
    'focus_mandi_table': focus_table(
        {'Onion': onion, 'Tomato': tomato, 'Soybean': soy}, focus_all),
    'variety_comparison': {
        'onion': variety_comparison(onion),
        'soybean': variety_comparison(soy),
    },
    'previous_comparison': {
        'previous_date': previous_date,
        'latest_date': latest_date,
        'onion': compare(onion, prev_onion),
        'tomato': compare(tomato, prev_tomato),
        'soybean': compare(soy, rows_for('Soybean', previous_date)),
    } if previous_date else None,
    'price_history': price_history(rows_by_date),
    'reporting_reliability': reporting_reliability(rows_by_date),
    'momentum': {c.lower(): momentum_for(rows_by_date, c)
                 for c in ('Onion', 'Tomato', 'Soybean')},
    'forecast_baselines': {
        c: forecast_baselines(
            [pt['median_modal'] for pt in price_history(rows_by_date)[c]])
        for c in ('onion', 'tomato', 'soybean')},
    'momentum_volatility': (
        'needs more pulls — only %d pull day(s) so far; no trend claimed' % len(dates)
        if len(dates) < 5 else
        '%d pull days accumulated; momentum/volatility can now be assessed' % len(dates)),
}

(root / 'dashboard').mkdir(exist_ok=True)
(root / 'dashboard/dashboard_data.json').write_text(json.dumps(data, indent=2))


def money(value):
    return 'n/a' if value is None else f"Rs {value:,.0f}"


def commodity_line(name, summary):
    if not summary['rows']:
        return f"- {name}: 0 hero-clean markets on {latest_date}."
    best, worst = summary['best'], summary['worst']
    return (f"- {name} median modal: {money(summary['median_modal'])}/quintal across "
            f"{summary['markets_reporting']} markets. Best {best['market_name']} "
            f"{money(best['modal_price'])}; worst {worst['market_name']} "
            f"{money(worst['modal_price'])}; spread {money(summary['spread_best_worst'])}.")


lines = [
    f"# Analytics v3 — {latest_date}",
    "",
    "Hero-clean only (Onion Green / unit-suspect excluded). Headline figures are "
    "latest pull date only; coverage stated beside every figure.",
    "",
    commodity_line('Onion', data['onion']),
    (f"- Pune internal onion spread: {money(data['pune_onion_spread']['spread'])} "
     f"({', '.join(r['market_name'] + ' ' + money(r['modal_price']) for r in pune)})."
     if pune else "- Pune internal onion spread: no Pune onion markets reported."),
    commodity_line('Tomato', data['tomato']),
    f"- Soybean: {data['soybean']['note']}.",
    (f"- Focus mandi coverage: {len(reported)}/{len(focus_all)} reported "
     f"({', '.join(reported) or 'none'}); missing "
     f"{', '.join(data['focus_coverage']['missing']) or 'none'}."),
]

msp = data['soybean_msp_benchmark']
if msp['rows']:
    lines.append(
        f"- Soybean vs MSP: median {money(msp['median_modal'])}/quintal is "
        f"{money(msp['premium_rs'])} ({msp['premium_pct']:+.1f}%) vs MSP "
        f"{money(msp['msp_rs_per_quintal'])}/quintal ({msp['variety']}, "
        f"{msp['season']}, {msp['source']}); {msp['rows_above_msp']}/{msp['rows']} rows "
        f"({msp['share_rows_above_msp_pct']:.1f}%) above MSP. {msp['caveat']}")
    for f in msp['focus_mandis']:
        lines.append(
            f"  - {f['focus_mandi']} soybean median {money(f['median_modal'])}/quintal "
            f"({f['markets']} market(s)), {f['premium_pct']:+.1f}% vs MSP.")
lines += ["", "## Focus mandi table (latest pull, hero-clean median modal Rs/quintal)", "",
          "| Focus mandi | Onion | Tomato | Soybean |", "|---|---:|---:|---:|"]
for entry in data['focus_mandi_table']:
    cells = []
    for commodity in ('onion', 'tomato', 'soybean'):
        cell = entry[commodity]
        cells.append(f"{cell['median_modal']:,.0f} ({cell['markets']} mkt)" if cell else "—")
    lines.append(f"| {entry['focus_mandi']} | {' | '.join(cells)} |")
lines += ["", "## Variety comparison (latest pull, hero-clean; varieties never merged)"]
for commodity in ('onion', 'soybean'):
    for v in data['variety_comparison'][commodity]:
        lines.append(
            f"- {commodity.capitalize()} / {v['variety']}: median "
            f"{money(v['median_modal'])}/quintal across {v['markets']} markets "
            f"({v['rows']} rows), range {money(v['min_modal'])}-{money(v['max_modal'])}.")

if data['previous_comparison']:
    lines += ["", f"## Vs previous pull ({previous_date})"]
    for name in ('onion', 'tomato', 'soybean'):
        c = data['previous_comparison'][name]
        if c:
            lines.append(
                f"- {name.capitalize()} median {money(c['previous_median_modal'])} "
                f"({c['previous_markets_reporting']} markets) -> "
                f"{money(c['latest_median_modal'])} ({c['latest_markets_reporting']} markets), "
                f"change {money(c['median_change'])} ({c['median_change_pct']:+.1f}%). "
                f"Like-for-like on {c['matched_markets']} matched market(s): "
                f"median change {money(c['matched_median_change'])}.")
        else:
            lines.append(f"- {name.capitalize()}: no comparison — missing on one of the two dates.")

lines += ["", "## Price history (hero-clean median modal Rs/quintal; descriptive only, no trend claimed)", "",
          "| Pull date | Onion | Tomato | Soybean |", "|---|---:|---:|---:|"]
for i, d in enumerate(dates):
    cells = []
    for c in ('onion', 'tomato', 'soybean'):
        pt = data['price_history'][c][i]
        cells.append(f"{pt['median_modal']:,.0f} ({pt['markets']} mkt)"
                     if pt['median_modal'] is not None else "— (no data)")
    lines.append(f"| {d} | {' | '.join(cells)} |")
lines += ["", "## Focus-mandi reporting reliability", "",
          "| Focus mandi | Days reported | Onion | Tomato | Soybean |",
          "|---|---:|---:|---:|---:|"]
for r in data['reporting_reliability']:
    lines.append(f"| {r['focus_mandi']} | {r['days_reported']}/{r['pull_days']} "
                 f"({r['reliability_pct']:.0f}%) | {r['onion_days']} | "
                 f"{r['tomato_days']} | {r['soybean_days']} |")
lines += ["", "## Momentum (matched-market, guarded at 5+ pull days)"]
for c in ('onion', 'tomato', 'soybean'):
    m = data['momentum'][c]
    if m['status'] == 'ok':
        lines.append(
            f"- {c.capitalize()}: {m['direction']}, latest matched change "
            f"{money(m['latest_matched_change_rs'])}/quintal, two-pull "
            f"momentum {money(m['two_pull_momentum_rs'])}, volatility "
            f"{money(m['volatility_rs'])}. {m['note']}")
    else:
        lines.append(f"- {c.capitalize()}: {m['note']}")
lines += ["", "## Forecast baselines (next pull, reference only)"]
for c in ('onion', 'tomato', 'soybean'):
    f = data['forecast_baselines'][c]
    if f['status'] == 'ok':
        parts = ', '.join(
            f"{name} {money(m['next_pull_baseline_rs'])} "
            f"(backtest MAE {money(m['backtest_mae_rs'])})"
            for name, m in f['methods'].items())
        lines.append(f"- {c.capitalize()} ({f['points']} points): {parts}. "
                     f"Best backtest: {f['best_backtest_method']}. {f['note']}")
    else:
        lines.append(f"- {c.capitalize()}: {f['note']}")
lines.append(f"- Momentum/volatility: {data['momentum_volatility']}.")
md = "\n".join(lines) + "\n"
(root / 'docs/day3_analytics.md').write_text(md)
print(md)
