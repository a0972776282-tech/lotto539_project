import unittest
from unittest.mock import patch
from lottery import load_data, MODEL_ID, backtest_rows
from build_site import recent_results

class StaticResultsTests(unittest.TestCase):
    def test_backtest_only_passes_past_draws_to_model(self):
        df=load_data()
        prediction={'numbers':[1,2,3,4,5], 'model_version':MODEL_ID, 'model_label':'test', 'window_months':6}
        with patch('lottery.forecast',return_value=prediction) as model:
            rows=backtest_rows(df,20)
        self.assertEqual([r['issue'] for r in rows],df.tail(20)['期別'].tolist())
        for row,call in zip(rows,model.call_args_list):
            self.assertLess(int(call.args[0].iloc[-1]['期別']),row['issue'])
            self.assertEqual(row['hits'],len(set(row['numbers']) & set(row['actual'])))
    def test_legacy_model_record_is_not_used_for_restored_model(self):
        df=load_data(); draw=df.iloc[-1]; previous=int(df.iloc[-2]['期別'])
        ledger={draw['開獎日期']:{'based_on_issue':previous,'numbers':[1,2,3,4,5],'window':20}}
        row={'date':str(draw['開獎日期']),'numbers':[6,7,8,9,10], 'actual':[1,2,3,4,5], 'kind':'歷史重建'}
        self.assertEqual(recent_results(df,ledger,precomputed=[row])[0]['numbers'],[6,7,8,9,10])
        ledger[draw['開獎日期']+':'+MODEL_ID]={'based_on_issue':previous,'numbers':[1,2,3,4,5],'model_version':MODEL_ID}
        result=recent_results(df,ledger,precomputed=[row])[0]
        self.assertEqual(result['kind'],'事前記錄')
        self.assertEqual(result['hits'],5)

if __name__=='__main__': unittest.main()
