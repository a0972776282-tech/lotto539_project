import unittest
from unittest.mock import patch
import pandas as pd
from lottery import load_data, BALLS
from build_site import recent_results

class StaticResultsTests(unittest.TestCase):
    def test_recent_predictions_only_use_earlier_draws(self):
        df=load_data().head(290)
        with patch('build_site.evaluate',return_value={'selected_window':20}) as choose:
            rows=recent_results(df,{})
        self.assertEqual(len(rows),20)
        self.assertEqual([row['issue'] for row in rows],df.tail(20)['期別'].tolist())
        self.assertGreater(len({row['date'][:7] for row in rows}),1)
        for row, call in zip(rows,choose.call_args_list):
            self.assertLess(int(call.args[0].iloc[-1]['期別']),row['issue'])
            self.assertEqual(row['hits'],len(set(row['numbers']) & set(row['actual'])))
            self.assertEqual(row['kind'],'歷史重建')
    def test_saved_prediction_used_without_retuning(self):
        df=load_data(); draw=df.iloc[-1]; past=df.iloc[-2]
        ledger={draw['開獎日期']:{'based_on_issue':int(past['期別']),'numbers':[1,2,3,4,5],'window':10}}
        with patch('build_site.evaluate',return_value={'selected_window':20}):
            row=recent_results(df,ledger)[-1]
        self.assertEqual(row['numbers'],[1,2,3,4,5])
        self.assertEqual(row['kind'],'事前記錄')
    def test_target_result_does_not_change_prediction(self):
        df=load_data(); changed=df.copy()
        changed.loc[changed.index[-1],BALLS]=[1,2,3,4,5]
        month=df.iloc[-1]['開獎日期'][:7]
        with patch('build_site.evaluate',return_value={'selected_window':20}):
            a=recent_results(df,{})[-1]
            b=recent_results(changed,{})[-1]
        self.assertEqual(a['numbers'],b['numbers'])

if __name__=='__main__': unittest.main()
