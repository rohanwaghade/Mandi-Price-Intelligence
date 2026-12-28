import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'etl'))
from forecast import naive, moving_average, linear_trend, backtest_mae, forecast_baselines

class TestForecast(unittest.TestCase):
    def test_naive_last_value_skips_gap(self):
        self.assertEqual(naive([None, 7250, 7200]), 7200)

    def test_moving_average_window(self):
        self.assertEqual(moving_average([100, 200, 300, 400]), 300)

    def test_linear_trend_extrapolates(self):
        self.assertEqual(linear_trend([100, 200, 300]), 400)

    def test_backtest_mae_naive(self):
        # errors: |100-200|, |200-300| -> 100
        self.assertEqual(backtest_mae([100, 200, 300], 'naive'), 100)

    def test_baselines_shape_and_caveat(self):
        out = forecast_baselines([2200, 1800, 1650, 1675])
        self.assertEqual(out['status'], 'ok')
        self.assertEqual(out['methods']['naive']['next_pull_baseline_rs'], 1675)
        self.assertIn('not a price prediction', out['note'])
        self.assertIn(out['best_backtest_method'], out['methods'])

    def test_insufficient_history(self):
        self.assertEqual(forecast_baselines([None, 7200])['status'],
                         'insufficient_history')

if __name__ == '__main__':
    unittest.main()
