import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from lottery import *
from update_data import fetch_month, fetch_mirror
import datetime as dt
import io
import json

class LotteryTests(unittest.TestCase):
    def test_reference_date_regular_schedule(self):
        self.assertEqual(reference_date('2026-12-22'), dt.date(2026,12,23))
        self.assertEqual(reference_date('2026-12-26'), dt.date(2026,12,28))
        self.assertEqual(reference_date('2026-12-31'), dt.date(2027,1,1))
    def setUp(self):
        self.df = load_data()
    def test_invalid_balls_and_conflicts(self):
        for value in [0,40,1.5]:
            bad=self.df.head(1).copy().astype({BALLS[0]: float}); bad.loc[0,BALLS[0]]=value
            with self.assertRaises(ValueError): validate(bad)
        bad=self.df.head(1).copy(); bad.loc[0,BALLS[0]]=bad.loc[0,BALLS[1]]
        with self.assertRaises(ValueError): validate(bad)
        bad=self.df.head(1).copy(); bad.loc[0,BALLS]=[1,2,3,4,5]
        with self.assertRaises(ValueError): validate(pd.concat([self.df,bad]))
    def test_normalization_idempotent(self):
        pd.testing.assert_frame_equal(validate(self.df),self.df)
        self.assertEqual(len(validate(pd.concat([self.df,self.df]))),len(self.df))
    def test_holdout_cannot_change_selected_window(self):
        original=evaluate(self.df)
        modified=self.df.copy(); modified.loc[modified.index[-40:],BALLS]=[1,2,3,4,5]
        self.assertEqual(evaluate(modified)['selected_window'],original['selected_window'])
    def test_prediction_has_five_unique_numbers(self):
        for w in [10,20,30,60,90]:
            nums=pick(indicator(self.df),w)
            self.assertEqual(len(set(nums)),5)
            self.assertTrue(all(1<=n<=39 for n in nums))
    def test_api_schema_failure_does_not_succeed(self):
        with patch('update_data.urlopen',side_effect=ValueError('bad payload')), patch('update_data.time.sleep'):
            with self.assertRaises(ValueError): fetch_month('2026-10')
    def test_mirror_rejects_stale_data(self):
        payload = [{'drawTerm': '115000001', 'drawDate': '2026-01-01', 'numbers': [1,2,3,4,5]}]
        with patch('update_data.urlopen', return_value=io.BytesIO(json.dumps(payload).encode())):
            with self.assertRaises(ValueError):
                fetch_mirror(self.df, dt.date(2026, 1, 5))
    def test_mirror_validates_numbers(self):
        payload = [{'drawTerm': '115000001', 'drawDate': '2026-01-01', 'numbers': [1,1,3,4,5]}]
        with patch('update_data.urlopen', return_value=io.BytesIO(json.dumps(payload).encode())):
            with self.assertRaises(ValueError):
                fetch_mirror(self.df, dt.date(2026, 1, 1))

if __name__=='__main__': unittest.main()

