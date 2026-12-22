from pathlib import Path
import json
from datetime import date, datetime, timedelta, timezone
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
BALLS = [f'獎號{i}' for i in range(1, 6)]
COLUMNS = ['期別', '開獎日期'] + BALLS

def reference_date(latest_draw_date):
    """Expected next draw under the regular Monday–Saturday schedule."""
    day = date.fromisoformat(str(latest_draw_date)) + timedelta(days=1)
    if day.weekday() == 6:
        day += timedelta(days=1)
    return day

def validate(df):
    df = df[COLUMNS].copy()
    issue = pd.to_numeric(df['期別'], errors='raise')
    if (issue % 1 != 0).any():
        raise ValueError('期別必須為整數')
    # Normalize legacy six-digit ROC issues to official nine-digit issues.
    df['期別'] = issue.astype(int).map(lambda x: (x // 1000) * 1000000 + x % 1000 if 100000 <= x <= 999999 else x)
    df['開獎日期'] = pd.to_datetime(df['開獎日期'], errors='raise', format='mixed').dt.strftime('%Y-%m-%d')
    values = df[BALLS].apply(pd.to_numeric, errors='raise').to_numpy(dtype=float)
    if not np.isfinite(values).all() or ((values % 1) != 0).any() or (values < 1).any() or (values > 39).any():
        raise ValueError('號碼必須為 1–39 的整數')
    values = np.sort(values.astype(int), axis=1)
    if (np.diff(values, axis=1) == 0).any():
        raise ValueError('同一期不能有重複號碼')
    df[BALLS] = values
    df = df.drop_duplicates()
    if df['期別'].duplicated().any() or df['開獎日期'].duplicated().any():
        raise ValueError('同一期或日期有衝突資料，請核對來源')
    df = df.sort_values('期別').reset_index(drop=True)
    if not df['開獎日期'].is_monotonic_increasing:
        raise ValueError('期別與日期順序不一致')
    return df

def load_data():
    return validate(pd.read_csv(ROOT / 'data.csv'))

def atomic_csv(df, path):
    path = Path(path)
    temp = path.with_suffix('.tmp')
    df.to_csv(temp, index=False)
    temp.replace(path)

def indicator(df):
    result = np.zeros((len(df), 39))
    for i, row in enumerate(df[BALLS].to_numpy(dtype=int)):
        result[i, row - 1] = 1
    return result

def pick(history, window):
    counts = history[-window:].sum(axis=0)
    # Stable tie break by number, identical in backtest and production.
    return np.sort(np.argsort(-counts, kind='stable')[:5] + 1).tolist()

def evaluate(df, windows=(10, 20, 30, 60, 90), holdout=40):
    y = indicator(df)
    start = max(windows)
    split = len(df) - holdout
    if split - start < 30:
        raise ValueError('至少需要 160 期，以保留選窗驗證與最後 40 期測試')
    rows = []
    for w in windows:
        hits = [len(set(pick(y[:t], w)) & set(df.iloc[t][BALLS])) for t in range(start, len(df))]
        v = np.array(hits[:split-start])
        test = np.array(hits[split-start:])
        rows.append({'window': w, 'validation_mean_hits': float(v.mean()), 'test_mean_hits': float(test.mean()), 'test_two_plus_rate': float((test >= 2).mean())})
    chosen = max(rows, key=lambda r: r['validation_mean_hits'])['window']
    chosen_row = next(r for r in rows if r['window'] == chosen)
    return {'strategy': 'rolling_frequency', 'windows': rows, 'selected_window': chosen,
            'validation_periods': split-start, 'test_periods': holdout,
            'test_start': str(df.iloc[split]['開獎日期']), 'test_end': str(df.iloc[-1]['開獎日期']),
            'random_expected_hits': 25/39,
            'selected_test_mean_hits': chosen_row['test_mean_hits'],
            'latest_issue': int(df.iloc[-1]['期別']), 'latest_date': str(df.iloc[-1]['開獎日期']),
            'reference_numbers': pick(y, chosen),
            'note': '最後測試區間不可用於選窗；反覆檢視後調整設計會污染測試，需累積新資料再驗證。'}

def save_report(source=None):
    report = evaluate(load_data())
    if source:
        report['update_source'] = source
        report['source_checked_at'] = datetime.now(timezone.utc).isoformat()
    path = ROOT / 'evaluation.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)
    return report
