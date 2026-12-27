import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'etl'))
from momentum import momentum, sell_hold_move, MIN_PULL_DAYS

def rows(price, market='A'):
    return [{'market_name': market, 'variety': 'Red', 'modal_price': price}]

def series(prices):
    return {f'2026-12-{20+2*i:02d}': {'Onion': rows(p)}
            for i, p in enumerate(prices)}

class TestMomentum(unittest.TestCase):
    def test_guard_below_five_pull_days(self):
        out = momentum(series([2000, 1900, 1800, 1750]), 'Onion')
        self.assertEqual(out['status'], 'insufficient_history')
        self.assertEqual(out['needed'], MIN_PULL_DAYS)
        sig = sell_hold_move(15, out)
        self.assertEqual(sig['signal'], 'INSUFFICIENT_HISTORY')

    def test_rising_momentum_at_five_days(self):
        out = momentum(series([1500, 1600, 1650, 1750, 1900]), 'Onion')
        self.assertEqual(out['status'], 'ok')
        self.assertEqual(out['direction'], 'rising')
        self.assertEqual(out['latest_matched_change_rs'], 150)
        self.assertEqual(out['two_pull_momentum_rs'], 250)
        self.assertIsNotNone(out['volatility_rs'])

    def test_falling_momentum_sell(self):
        out = momentum(series([2200, 2000, 1900, 1800, 1650]), 'Onion')
        self.assertEqual(out['direction'], 'falling')
        self.assertEqual(sell_hold_move(0, out)['signal'], 'SELL')

    def test_move_beats_hold_when_net_wins(self):
        out = momentum(series([1500, 1600, 1650, 1750, 1900]), 'Onion')
        sig = sell_hold_move(0, out, net_gain_rs_per_quintal=120)
        self.assertEqual(sig['signal'], 'MOVE')

    def test_strong_price_flat_momentum_sell(self):
        out = momentum(series([1800, 1800, 1800, 1800, 1800]), 'Onion')
        self.assertEqual(out['direction'], 'flat')
        self.assertEqual(sell_hold_move(12, out)['signal'], 'SELL')
        self.assertEqual(sell_hold_move(0, out)['signal'], 'HOLD_OR_SELL')

if __name__ == '__main__':
    unittest.main()
