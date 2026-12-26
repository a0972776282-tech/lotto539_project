"""Build a static snapshot; historical rows never use the target draw."""
import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from lottery import ROOT, BALLS, load_data, backtest_rows, reference_date, MODEL_ID

OUT = ROOT / 'public'

def recent_results(df, ledger, limit=20, precomputed=None):
    rows = [dict(row) for row in (precomputed[-limit:] if precomputed is not None else backtest_rows(df, limit))]
    previous = {str(df.iloc[t]['開獎日期']): int(df.iloc[t-1]['期別']) for t in range(1, len(df))}
    for row in rows:
        saved = ledger.get(row['date'] + ':' + MODEL_ID)
        if saved and saved.get('model_version') == MODEL_ID and saved['based_on_issue'] == previous[row['date']]:
            row['numbers'] = saved['numbers']
            row['kind'] = '事前記錄'
            row['matched'] = sorted(set(row['numbers']) & set(row['actual']))
            row['hits'] = len(row['matched'])
    return rows


def build():
    df = load_data()
    report = json.loads((ROOT / 'evaluation.json').read_text(encoding='utf-8-sig'))
    if report['latest_issue'] != int(df.iloc[-1]['期別']) or report['strategy'] != MODEL_ID:
        raise ValueError('Data/report versions do not match')
    logpath = ROOT / 'forecast_log.json'
    ledger = json.loads(logpath.read_text(encoding='utf-8')) if logpath.exists() else {}
    now = datetime.now(ZoneInfo('Asia/Taipei'))
    expected = reference_date(df.iloc[-1]['開獎日期']).isoformat()
    if expected >= now.date().isoformat():
        ledger.setdefault(expected + ':' + MODEL_ID, {'based_on_issue': report['latest_issue'], 'numbers': report['reference_numbers'],
                                    'window_months': 6, 'model_version': MODEL_ID, 'recorded_at': now.isoformat()})
    logpath.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8')
    snapshot = {'report': report, 'reference_date': expected, 'comparisons': recent_results(df, ledger, precomputed=report['backtest']),
                'latest_numbers': [int(df.iloc[-1][c]) for c in BALLS]}
    OUT.mkdir(exist_ok=True)
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(',', ':'))
    version = hashlib.sha256(payload.encode()).hexdigest()[:16]
    asset_version = hashlib.sha256(b''.join((OUT / name).read_bytes() for name in ['index.html','app.js','style.css'])).hexdigest()[:16]
    (OUT / 'data.json').write_text(payload, encoding='utf-8')
    (OUT / 'version.json').write_text(json.dumps({'version': version, 'app_version': asset_version}), encoding='utf-8')
    print(f'Static snapshot {version}: {len(snapshot["comparisons"])} recent comparisons')

if __name__ == '__main__':
    build()
