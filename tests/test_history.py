import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'etl'))
from history import price_history, reporting_reliability

def row(market, price, focus=None):
    return {'market_name': market, 'modal_price': price, 'focus_mandi': focus}

DATA = {
    '2026-12-20': {'Onion': [row('A', 2000, 'Pune'), row('B', 2400, 'Pune')],
                   'Tomato': [row('A', 1200, 'Pune')], 'Soybean': []},
    '2026-12-22': {'Onion': [row('A', 1800, 'Pune')],
                   'Tomato': [], 'Soybean': [row('C', 7250, 'Kopargaon')]},
}

class TestHistory(unittest.TestCase):
    def test_history_median_and_coverage(self):
        h = price_history(DATA)
        self.assertEqual(h['onion'][0], {'date': '2026-12-20', 'median_modal': 2200,
                                         'markets': 2, 'rows': 2})
        self.assertEqual(h['soybean'][1]['median_modal'], 7250)

    def test_history_gap_is_none_not_interpolated(self):
        h = price_history(DATA)
        self.assertIsNone(h['soybean'][0]['median_modal'])
        self.assertEqual(h['tomato'][1]['markets'], 0)

    def test_reliability_counts_days(self):
        rel = {r['focus_mandi']: r for r in reporting_reliability(DATA)}
        self.assertEqual(rel['Pune']['days_reported'], 2)
        self.assertEqual(rel['Pune']['reliability_pct'], 100.0)
        self.assertEqual(rel['Kopargaon']['soybean_days'], 1)
        self.assertEqual(rel['Ahilyanagar']['days_reported'], 0)

    def test_reliability_sorted_best_first(self):
        self.assertEqual(reporting_reliability(DATA)[0]['focus_mandi'], 'Pune')

if __name__ == '__main__':
    unittest.main()
