"""Regression tests for the data traps caught in the first pulls.

Run from the repo root:
    python -m unittest discover -s tests -v

Each test locks in a real bug found on 20-22 Dec 2026 so it cannot
silently return: APMC Nasik not mapped to Nashik, the feed spelling
soybean "Soyabean", Onion Green entering hero onion, and per-kg/bunch
unit prices passing as per-quintal.
"""

import importlib.util
import unittest
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "clean_agmarknet", REPO_ROOT / "etl" / "clean_agmarknet.py"
)
cleaner = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cleaner)


def row(**overrides):
    base = {
        "State": "Maharashtra",
        "District": "Nashik",
        "Market": "APMC Nasik",
        "Commodity": "Onion",
        "Variety": "Red",
        "Grade": "Local",
        "Arrival_Date": "22/12/2026",
        "Min_Price": 1000,
        "Max_Price": 2200,
        "Modal_Price": 1800,
        "source_file": "test.json",
    }
    base.update(overrides)
    return base


def clean_one(**overrides):
    return cleaner.clean(pd.DataFrame([row(**overrides)])).iloc[0]


class TestFocusMandiMapping(unittest.TestCase):
    def test_apmc_nasik_maps_to_nashik(self):
        r = clean_one(Market="APMC Nasik")
        self.assertEqual(r["focus_mandi"], "Nashik")
        self.assertTrue(r["is_focus_mandi"])

    def test_ahmednagar_maps_to_ahilyanagar(self):
        self.assertEqual(cleaner.focus_mandi("Ahmednagar"), "Ahilyanagar")

    def test_pimpalgaon_baswant_maps_to_pimpalgaon(self):
        self.assertEqual(
            cleaner.focus_mandi("APMC Pimpalgaon Baswant"), "Pimpalgaon"
        )

    def test_yard_variant_keeps_name_but_tags_focus(self):
        r = clean_one(Market="Lasalgaon(Vinchur)")
        self.assertEqual(r["Market"], "Lasalgaon(Vinchur)")
        self.assertEqual(r["focus_mandi"], "Lasalgaon")

    def test_non_focus_market_untagged(self):
        self.assertIsNone(cleaner.focus_mandi("APMC Akola"))


class TestCommodityAliases(unittest.TestCase):
    def test_soyabean_normalised_to_soybean(self):
        r = clean_one(Commodity="Soyabean", Variety="Yellow",
                      Min_Price=7000, Max_Price=7600, Modal_Price=7250)
        self.assertEqual(r["Commodity"], "Soybean")
        self.assertTrue(r["is_hero_clean"])


class TestHeroCleanFlags(unittest.TestCase):
    def test_onion_green_excluded_from_hero(self):
        r = clean_one(Variety="Onion Green",
                      Min_Price=500, Max_Price=900, Modal_Price=700)
        self.assertTrue(r["flag_non_hero_variety"])
        self.assertFalse(r["is_hero_clean"])

    def test_unit_suspect_modal_flagged(self):
        # Onion Green at Rs 10 is per-kg/bunch pricing, not per-quintal.
        r = clean_one(Variety="Onion Green",
                      Min_Price=5, Max_Price=15, Modal_Price=10)
        self.assertTrue(r["flag_unit_suspect"])
        self.assertFalse(r["is_hero_clean"])

    def test_wide_range_flagged(self):
        r = clean_one(Min_Price=300, Max_Price=2500, Modal_Price=1800)
        self.assertTrue(r["flag_wide_range"])
        self.assertFalse(r["is_hero_clean"])

    def test_clean_bulb_onion_is_hero_clean(self):
        r = clean_one()
        self.assertTrue(r["is_hero_clean"])
        self.assertTrue(r["is_clean"])


if __name__ == "__main__":
    unittest.main()
