import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'etl'))
from benchmarks import SOYBEAN_MSP, premium_over_msp

def row(market, price, focus=None):
    return {'market_name': market, 'modal_price': price, 'focus_mandi': focus}

class TestMspBenchmark(unittest.TestCase):
    def test_msp_value_and_source_recorded(self):
        self.assertEqual(SOYBEAN_MSP['msp_rs_per_quintal'], 5708)
        self.assertIn('2026-27', SOYBEAN_MSP['season'])
        self.assertIn('PIB', SOYBEAN_MSP['source'])

    def test_premium_and_share_above(self):
        rows = [row('A', 7250, 'Kopargaon'), row('B', 5701), row('C', 7500)]
        out = premium_over_msp(rows)
        self.assertEqual(out['median_modal'], 7250)
        self.assertEqual(out['premium_rs'], 1542)
        self.assertEqual(out['premium_pct'], 27.0)
        self.assertEqual(out['rows_above_msp'], 2)
        self.assertEqual(out['share_rows_above_msp_pct'], 66.7)

    def test_distinct_markets_not_rows(self):
        rows = [row('A', 7200), row('A', 7300), row('B', 5600)]
        out = premium_over_msp(rows)
        self.assertEqual((out['rows'], out['markets']), (3, 2))
        self.assertEqual(out['markets_above_msp'], 1)

    def test_empty_rows(self):
        out = premium_over_msp([])
        self.assertIsNone(out['median_modal'])
        self.assertEqual(out['rows_above_msp'], 0)

if __name__ == '__main__':
    unittest.main()
