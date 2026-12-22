"""Fetch every missing month from the official site's API; fail closed."""
import datetime as dt
import json
import time
import ssl
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
import pandas as pd
from lottery import ROOT, COLUMNS, validate, load_data, atomic_csv, save_report

API = 'https://api.taiwanlottery.com/TLCAPIWeB/Lottery/Daily539Result'
MIRROR = 'https://raw.githubusercontent.com/oomao/Lottery_Taiwan/HEAD/public/data/539/raw.json'

def fetch_mirror(old, today):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    with urlopen(Request(MIRROR, headers={'User-Agent': 'lotto539-reference/1.0'}), timeout=30, context=context) as response:
        items = json.load(response)
    rows = [[item['drawTerm'], item['drawDate'], *item['numbers']] for item in items]
    batch = validate(pd.DataFrame(rows, columns=COLUMNS))
    if batch.empty or (today - dt.date.fromisoformat(batch.iloc[-1]['開獎日期'])).days > 2:
        raise ValueError('備援資料超過兩天未更新，拒絕宣告同步成功')
    return batch[batch['開獎日期'] >= old.iloc[0]['開獎日期']]

def fetch_month(month):
    url = API + '?' + urlencode({'period':'', 'month':month, 'pageNum':1, 'pageSize':50})
    for attempt in range(3):
        try:
            request = Request(url, headers={'User-Agent':'Mozilla/5.0 (compatible; Lotto539Reference/1.0)', 'Accept':'application/json', 'Origin':'https://www.taiwanlottery.com', 'Referer':'https://www.taiwanlottery.com/'})
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_default_certs()
            with urlopen(request, timeout=30, context=context) as response:
                payload = json.load(response)
            items = payload['content']['daily539Res']
            if not isinstance(items, list):
                raise ValueError('Unexpected official API schema')
            rows = []
            for item in items:
                numbers = item['drawNumberSize']
                if len(numbers) != 5:
                    raise ValueError('Expected exactly five numbers')
                rows.append([item['period'], item['lotteryDate'][:10], *numbers])
            return validate(pd.DataFrame(rows, columns=COLUMNS))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)

def update():
    old = load_data()
    today = dt.datetime.now(ZoneInfo('Asia/Taipei')).date()
    last = dt.date.fromisoformat(old.iloc[-1]['開獎日期'])
    month = last.replace(day=1)
    batches = [old]
    source = '台灣彩券官方 API'
    try:
        while month <= today.replace(day=1):
            batch = fetch_month(month.strftime('%Y-%m'))
            if month < today.replace(day=1) and batch.empty:
                raise ValueError(f'Past month {month} returned no draws')
            batches.append(batch)
            month = (month.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    except HTTPError as exc:
        if exc.code != 403:
            raise
        print('Official API rejected cloud request; checking public data mirror.')
        batches = [old, fetch_mirror(old, today)]
        source = '公開備援鏡像 oomao/Lottery_Taiwan（可能延遲至翌日）'
    merged = validate(pd.concat(batches, ignore_index=True))
    if (merged['開獎日期'] > today.isoformat()).any():
        raise ValueError('Source contains future draws')
    atomic_csv(merged, ROOT / 'data.csv')
    save_report(source=source)
    print(f'Validated {len(merged)} draws; latest {merged.iloc[-1]["開獎日期"]}')

if __name__ == '__main__':
    update()

