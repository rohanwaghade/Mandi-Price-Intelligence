"""Day 8: momentum, volatility and Sell/Hold/Move signal (guarded).

Built ahead of pull #5 so it activates automatically once 5 pull days
exist. Below MIN_PULL_DAYS every function returns an explicit
insufficient-history result — no trend is claimed from 4 points.
Momentum uses matched-market median changes between consecutive pulls
(like-for-like), not headline medians, so coverage mix cannot fake a
trend. Signals are indicative decision support, not advice.
"""
import statistics

MIN_PULL_DAYS = 5


def _matched_changes(rows_by_date, commodity):
    """Median like-for-like change for each consecutive pull pair."""
    dates = sorted(rows_by_date)
    changes = []
    for prev_date, date in zip(dates, dates[1:]):
        prev = {(r['market_name'], r['variety']): r['modal_price']
                for r in rows_by_date[prev_date].get(commodity, [])}
        diffs = [r['modal_price'] - prev[(r['market_name'], r['variety'])]
                 for r in rows_by_date[date].get(commodity, [])
                 if (r['market_name'], r['variety']) in prev]
        if diffs:
            changes.append({
                'from': prev_date, 'to': date,
                'matched_markets': len(diffs),
                'median_change_rs': statistics.median(diffs),
            })
    return changes


def momentum(rows_by_date, commodity):
    pull_days = len(rows_by_date)
    if pull_days < MIN_PULL_DAYS:
        return {
            'status': 'insufficient_history',
            'pull_days': pull_days,
            'needed': MIN_PULL_DAYS,
            'note': (f'No momentum claimed from {pull_days} pull day(s); '
                     f'needs {MIN_PULL_DAYS}+.'),
        }
    changes = _matched_changes(rows_by_date, commodity)
    if len(changes) < 2:
        return {'status': 'insufficient_matched_markets',
                'pull_days': pull_days, 'changes': changes,
                'note': 'Too few matched markets between pulls.'}
    recent = changes[-1]['median_change_rs']
    window = [c['median_change_rs'] for c in changes[-2:]]
    volatility = (round(statistics.pstdev(
        [c['median_change_rs'] for c in changes]), 2)
        if len(changes) > 1 else None)
    direction = ('rising' if recent > 0 else
                 'falling' if recent < 0 else 'flat')
    return {
        'status': 'ok',
        'pull_days': pull_days,
        'changes': changes,
        'latest_matched_change_rs': recent,
        'two_pull_momentum_rs': round(sum(window), 2),
        'volatility_rs': volatility,
        'direction': direction,
        'note': ('Matched-market median changes between consecutive '
                 'pulls; indicative only.'),
    }


def sell_hold_move(gap_pct, momentum_result, net_gain_rs_per_quintal=None):
    """Indicative signal combining price level, momentum and net gain.

    MOVE only when another mandi wins net of costs; SELL when the local
    price is strong and momentum is not rising; HOLD when momentum is
    rising and local price is not already strong.
    """
    if momentum_result.get('status') != 'ok':
        return {'signal': 'INSUFFICIENT_HISTORY',
                'reason': momentum_result.get('note', 'Not enough history.')}
    if net_gain_rs_per_quintal is not None and net_gain_rs_per_quintal > 0:
        return {'signal': 'MOVE',
                'reason': (f'Other mandi nets '
                           f'Rs {net_gain_rs_per_quintal:,.0f}/quintal more '
                           f'after costs.')}
    direction = momentum_result['direction']
    if gap_pct >= 10 and direction != 'rising':
        return {'signal': 'SELL',
                'reason': (f'Local price {gap_pct:+.1f}% vs state median '
                           f'and momentum {direction}.')}
    if direction == 'rising' and gap_pct < 10:
        return {'signal': 'HOLD',
                'reason': ('Matched-market momentum rising '
                           f"({momentum_result['latest_matched_change_rs']:+,.0f} "
                           'Rs/quintal latest pull); local price not yet strong.')}
    if direction == 'falling':
        return {'signal': 'SELL',
                'reason': ('Matched-market momentum falling '
                           f"({momentum_result['latest_matched_change_rs']:+,.0f} "
                           'Rs/quintal latest pull).')}
    return {'signal': 'HOLD_OR_SELL',
            'reason': 'Price near median and momentum flat; costs decide.'}
