"""Build a static snapshot; historical rows never use the target draw."""
import hashlib
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from lottery import ROOT, BALLS, load_data, evaluate, indicator, pick, reference_date

OUT = ROOT / 'public'

def monthly_results(df, month, ledger):
    rows = []
    for t in range(160, len(df)):
        draw = df.iloc[t]
        if not draw['開獎日期'].startswith(month):
            continue
        past = df.iloc[:t]
        saved = ledger.get(draw['開獎日期'])
        if saved and saved['based_on_issue'] == int(past.iloc[-1]['期別']):
            nums, window, kind = saved['numbers'], saved['window'], '事前記錄'
        else:
            window = evaluate(past)['selected_window']
            nums, kind = pick(indicator(past), window), '歷史重建'
        actual = [int(draw[c]) for c in BALLS]
        matched = sorted(set(nums) & set(actual))
        rows.append({'date': str(draw['開獎日期']), 'issue': int(draw['期別']), 'numbers': nums,
                     'actual': actual, 'matched': matched, 'hits': len(matched), 'window': window, 'kind': kind})
    return rows

def build():
    df = load_data()
    report = json.loads((ROOT / 'evaluation.json').read_text(encoding='utf-8-sig'))
    if report['latest_issue'] != int(df.iloc[-1]['期別']):
        raise ValueError('Data/report versions do not match')
    logpath = ROOT / 'forecast_log.json'
    ledger = json.loads(logpath.read_text(encoding='utf-8')) if logpath.exists() else {}
    now = datetime.now(ZoneInfo('Asia/Taipei'))
    expected = reference_date(df.iloc[-1]['開獎日期']).isoformat()
    if expected >= now.date().isoformat():
        ledger.setdefault(expected, {'based_on_issue': report['latest_issue'], 'numbers': report['reference_numbers'],
                                    'window': report['selected_window'], 'recorded_at': now.isoformat()})
    logpath.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8')
    snapshot = {'report': report, 'reference_date': expected, 'month': now.strftime('%Y-%m'),
                'monthly': monthly_results(df, now.strftime('%Y-%m'), ledger),
                'recent': [{'date': str(r['開獎日期']), 'issue': int(r['期別']), 'numbers': [int(r[c]) for c in BALLS]} for _,r in df.tail(10).iloc[::-1].iterrows()]}
    OUT.mkdir(exist_ok=True)
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(',', ':'))
    version = hashlib.sha256(payload.encode()).hexdigest()[:16]
    asset_version = hashlib.sha256(b''.join((OUT / name).read_bytes() for name in ['index.html','app.js','style.css'])).hexdigest()[:16]
    (OUT / 'data.json').write_text(payload, encoding='utf-8')
    (OUT / 'version.json').write_text(json.dumps({'version': version, 'app_version': asset_version}), encoding='utf-8')
    print(f'Static snapshot {version}: {len(snapshot["monthly"])} monthly draws')

if __name__ == '__main__':
    build()
