from pathlib import Path
import json
from datetime import date, datetime, timedelta, timezone
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

MODEL_ID = "random_forest_6_calendar_months_v1"
MODEL_LABEL = "隨機森林 · 最近 6 個月"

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

def training_window(df):
    if len(df) < 2:
        raise ValueError('至少需要兩期資料')
    end = pd.Timestamp(df.iloc[-1]['開獎日期'])
    cutoff = end - pd.DateOffset(months=6)
    dates = pd.to_datetime(df['開獎日期'])
    result = df.loc[(dates >= cutoff) & (dates <= end)].reset_index(drop=True)
    if len(result) < 2:
        raise ValueError('六個月內至少需要兩期資料')
    return result


def features(df):
    balls = df[BALLS].to_numpy(dtype=float)
    total = balls.sum(axis=1)
    return np.column_stack([balls, total, np.round(total / 5), balls[:, -1] - balls[:, 0]])


def forecast(df):
    history = training_window(df)
    x = features(history)
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(x[:-1], history[BALLS].to_numpy(dtype=float)[1:])
    raw = model.predict(x[-1:])[0]
    # Preserve the original regressor and rounding, including any duplicate outputs.
    numbers = np.clip(np.round(raw).astype(int), 1, 39).tolist()
    return {'numbers': numbers, 'model_version': MODEL_ID, 'model_label': MODEL_LABEL,
            'window_months': 6, 'training_start': str(history.iloc[0]['開獎日期']),
            'training_end': str(history.iloc[-1]['開獎日期']), 'training_draws': len(history),
            'training_pairs': len(history) - 1}


def backtest_rows(df, limit=40):
    rows = []
    for t in range(max(2, len(df) - limit), len(df)):
        draw = df.iloc[t]
        prediction = forecast(df.iloc[:t])
        actual = [int(draw[c]) for c in BALLS]
        matched = sorted(set(prediction['numbers']) & set(actual))
        rows.append({'date': str(draw['開獎日期']), 'issue': int(draw['期別']),
                     **prediction, 'actual': actual, 'matched': matched, 'hits': len(matched),
                     'kind': '歷史重建'})
    return rows


def evaluate(df, holdout=40):
    if len(df) < holdout + 2:
        raise ValueError('資料不足以進行逐期回測')
    rows = backtest_rows(df, holdout)
    latest = forecast(df)
    return {'strategy': MODEL_ID, 'model_label': MODEL_LABEL, 'window_months': 6,
            'test_periods': len(rows), 'test_start': rows[0]['date'], 'test_end': rows[-1]['date'],
            'selected_test_mean_hits': float(np.mean([r['hits'] for r in rows])),
            'latest_issue': int(df.iloc[-1]['期別']), 'latest_date': str(df.iloc[-1]['開獎日期']),
            'reference_numbers': latest['numbers'], 'training_start': latest['training_start'],
            'training_end': latest['training_end'], 'training_draws': latest['training_draws'],
            'training_pairs': latest['training_pairs'], 'backtest': rows,
            'note': '使用上一期五個球號、和值、均值、首尾差預測下一期；100 棵樹，random_state=42。固定最近六個日曆月訓練，每期只使用開獎前的資料。回測不代表未來表現。'}


def save_report(source=None):
    report = evaluate(load_data())
    if source is None and (ROOT / 'evaluation.json').exists():
        previous = json.loads((ROOT / 'evaluation.json').read_text(encoding='utf-8-sig'))
        for key in ['update_source', 'source_checked_at']:
            if key in previous:
                report[key] = previous[key]
    if source:
        report['update_source'] = source
        report['source_checked_at'] = datetime.now(timezone.utc).isoformat()
    path = ROOT / 'evaluation.json'
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)
    return report
