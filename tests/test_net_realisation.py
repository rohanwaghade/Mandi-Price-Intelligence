import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'etl'))
from net_realisation import net_price, compare_markets, break_even_modal

class TestNetRealisation(unittest.TestCase):
    def test_no_costs_net_equals_modal(self):
        self.assertEqual(net_price(2000)['net_rs_per_quintal'], 2000)

    def test_costs_breakdown(self):
        out = net_price(2000, transport_rs_per_quintal=150,
                        commission_pct=2, deduction_pct=3)
        self.assertEqual(out['commission_rs'], 40)
        self.assertEqual(out['deduction_rs'], 60)
        self.assertEqual(out['net_rs_per_quintal'], 1750)

    def test_higher_modal_erased_by_costs_is_stay(self):
        local = net_price(1800, commission_pct=2)
        other = net_price(2000, transport_rs_per_quintal=250, commission_pct=2)
        out = compare_markets(local, other, quantity_quintals=10)
        self.assertEqual(out['verdict'], 'STAY')
        self.assertLess(out['gain_total_rs'], 0)

    def test_move_when_net_wins(self):
        local = net_price(1650, commission_pct=2)
        other = net_price(2200, transport_rs_per_quintal=200, commission_pct=2)
        out = compare_markets(local, other, quantity_quintals=10)
        self.assertEqual(out['verdict'], 'MOVE')
        self.assertEqual(out['gain_rs_per_quintal'], 339.0)
        self.assertEqual(out['gain_total_rs'], 3390.0)

    def test_break_even_round_trip(self):
        local_net = net_price(1800, commission_pct=2)['net_rs_per_quintal']
        needed = break_even_modal(local_net, transport_rs_per_quintal=200,
                                  commission_pct=2, deduction_pct=3)
        got = net_price(needed, transport_rs_per_quintal=200,
                        commission_pct=2, deduction_pct=3)['net_rs_per_quintal']
        self.assertAlmostEqual(got, local_net, places=1)
        self.assertGreater(needed, 1800)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):
            net_price(2000, commission_pct=60, deduction_pct=40)
        with self.assertRaises(ValueError):
            net_price(-1)
        with self.assertRaises(ValueError):
            compare_markets(net_price(1), net_price(2), quantity_quintals=0)

if __name__ == '__main__':
    unittest.main()
