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
    def test_six_month_boundary_and_feature_values(self):
        history = training_window(self.df)
        cutoff = pd.Timestamp(self.df.iloc[-1]['開獎日期']) - pd.DateOffset(months=6)
        expected = self.df[pd.to_datetime(self.df['開獎日期']) >= cutoff].reset_index(drop=True)
        pd.testing.assert_frame_equal(history, expected)
        x = features(pd.DataFrame([[1,2,3,4,5]],columns=BALLS))
        np.testing.assert_array_equal(x, [[1,2,3,4,5,15,3,4]])
    def test_forecast_uses_original_random_forest_and_shifted_targets(self):
        with patch('lottery.RandomForestRegressor') as forest:
            forest.return_value.predict.return_value = np.array([[4.6,12.4,18.6,25.4,34.6]])
            prediction = forecast(self.df)
            forest.assert_called_once_with(n_estimators=100,random_state=42)
            history = training_window(self.df)
            x,y = forest.return_value.fit.call_args.args
            np.testing.assert_array_equal(y, history[BALLS].to_numpy()[1:])
            self.assertEqual(len(x), len(history)-1)
            self.assertEqual(prediction['numbers'],[5,12,19,25,35])
    def test_forecast_is_reproducible(self):
        self.assertEqual(forecast(self.df),forecast(self.df))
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

