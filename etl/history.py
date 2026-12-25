"""Day 6: descriptive price history + reporting reliability.

With only a few pull days this is a record, not a trend: history points
carry coverage, and reliability counts how often each focus mandi
reported. No momentum/volatility/forecast claim is made here.
"""
import statistics

FOCUS = ['Lasalgaon', 'Pimpalgaon', 'Nashik', 'Ahilyanagar',
         'Kopargaon', 'Pune', 'Mumbai', 'Solapur']
COMMODITIES = ('Onion', 'Tomato', 'Soybean')


def _med(rows):
    return statistics.median([r['modal_price'] for r in rows]) if rows else None


def price_history(rows_by_date):
    """{commodity: [{date, median_modal, markets, rows}]} sorted by date.

    rows_by_date: {date_key: {commodity: [row, ...]}} hero-clean rows.
    A date with no rows for a commodity yields median None (a gap,
    never interpolated).
    """
    out = {}
    for commodity in COMMODITIES:
        points = []
        for date_key in sorted(rows_by_date):
            rows = rows_by_date[date_key].get(commodity, [])
            points.append({
                'date': date_key,
                'median_modal': _med(rows),
                'markets': len({r['market_name'] for r in rows}),
                'rows': len(rows),
            })
        out[commodity.lower()] = points
    return out


def reporting_reliability(rows_by_date, focus=FOCUS):
    """Per focus mandi: pull days reported (any commodity + per commodity)."""
    dates = sorted(rows_by_date)
    table = []
    for mandi in focus:
        entry = {'focus_mandi': mandi, 'pull_days': len(dates)}
        days_any = 0
        for commodity in COMMODITIES:
            days = sum(
                1 for d in dates
                if any(r.get('focus_mandi') == mandi
                       for r in rows_by_date[d].get(commodity, [])))
            entry[commodity.lower() + '_days'] = days
        for d in dates:
            if any(r.get('focus_mandi') == mandi
                   for c in COMMODITIES for r in rows_by_date[d].get(c, [])):
                days_any += 1
        entry['days_reported'] = days_any
        entry['reliability_pct'] = round(100.0 * days_any / len(dates), 1) if dates else None
        table.append(entry)
    return sorted(table, key=lambda e: (-e['days_reported'], e['focus_mandi']))
