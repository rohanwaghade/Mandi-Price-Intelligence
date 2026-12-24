"""External price benchmarks, with source and season recorded.

Benchmarks are reference lines only: a mandi modal price is the most
common traded price that day, not a farmer's net rate after moisture,
transport and commission.
"""
import statistics

SOYBEAN_MSP = {
    'commodity': 'Soybean',
    'variety': 'Soybean (Yellow)',
    'msp_rs_per_quintal': 5708,
    'season': 'Kharif Marketing Season 2026-27',
    'source': 'CCEA/PIB release, 13 May 2026',
    'unit': 'Rs/quintal',
}


def premium_over_msp(rows, benchmark=SOYBEAN_MSP):
    """Premium of hero-clean modal prices over MSP for one pull date."""
    msp = benchmark['msp_rs_per_quintal']
    if not rows:
        return {**benchmark, 'rows': 0, 'markets': 0, 'median_modal': None,
                'premium_rs': None, 'premium_pct': None,
                'rows_above_msp': 0, 'markets_above_msp': 0,
                'share_rows_above_msp_pct': None, 'focus_mandis': []}
    median_modal = statistics.median([r['modal_price'] for r in rows])
    above = [r for r in rows if r['modal_price'] > msp]
    focus = []
    for name in sorted({r['focus_mandi'] for r in rows if r.get('focus_mandi')}):
        frows = [r for r in rows if r.get('focus_mandi') == name]
        fmed = statistics.median([r['modal_price'] for r in frows])
        focus.append({
            'focus_mandi': name,
            'markets': len({r['market_name'] for r in frows}),
            'rows': len(frows),
            'median_modal': fmed,
            'premium_rs': fmed - msp,
            'premium_pct': round(100.0 * (fmed - msp) / msp, 1),
        })
    return {
        **benchmark,
        'rows': len(rows),
        'markets': len({r['market_name'] for r in rows}),
        'median_modal': median_modal,
        'premium_rs': median_modal - msp,
        'premium_pct': round(100.0 * (median_modal - msp) / msp, 1),
        'rows_above_msp': len(above),
        'markets_above_msp': len({r['market_name'] for r in above}),
        'share_rows_above_msp_pct': round(100.0 * len(above) / len(rows), 1),
        'focus_mandis': focus,
        'caveat': 'Modal price is not net realisation after moisture, transport and commission.',
    }
