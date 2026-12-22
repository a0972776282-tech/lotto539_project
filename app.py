import datetime as dt
import json
from zoneinfo import ZoneInfo
import streamlit as st
from lottery import ROOT, load_data, indicator, pick, BALLS, reference_date

st.set_page_config(page_title='539 參考簿', page_icon='🎱', layout='centered')
st.markdown('''<style>.block-container{max-width:720px;padding-top:1.5rem} .balls{display:flex;gap:8px;justify-content:center;margin:22px 0}.ball{background:#174c43;color:white;border-radius:50%;width:52px;height:52px;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:700} </style>''', unsafe_allow_html=True)
st.title('🎱 539 參考簿')
st.button('重新整理資料', use_container_width=True)


@st.fragment(run_every='60s')
def render_data():
    try:
        df = load_data()
        report = json.loads((ROOT / 'evaluation.json').read_text(encoding='utf-8'))
        if report['latest_issue'] != int(df.iloc[-1]['期別']):
            st.error('資料與評估版本不同，請管理者重新執行 train_model.py。')
            st.stop()
    except (OSError, ValueError, KeyError) as exc:
        st.error(f'資料尚未準備完成：{exc}')
        st.stop()
    latest = df.iloc[-1]
    st.caption(f"資料截至 {latest['開獎日期']} · 第 {latest['期別']} 期")
    st.caption('最近同步來源：' + report.get('update_source', '既有資料 / 台灣彩券'))
    if (dt.datetime.now(ZoneInfo('Asia/Taipei')).date() - dt.date.fromisoformat(latest['開獎日期'])).days > 2:
        st.warning('資料已超過兩天未更新，本頁參考號碼可能尚未反映最近開獎。')
    expected_date = reference_date(latest['開獎日期'])
    st.subheader(f'下一期參考號碼 · {expected_date:%Y/%m/%d}')
    st.caption('預計開獎日期依一般週一至週六推算，特殊加開或異動以台彩公告為準。')
    if expected_date < dt.datetime.now(ZoneInfo('Asia/Taipei')).date():
        st.warning('參考日期已過，請等候資料同步後再查看新一期號碼。')
    nums = pick(indicator(df), report['selected_window'])
    st.markdown('<div class="balls">' + ''.join(f'<span class="ball">{n:02d}</span>' for n in nums) + '</div>', unsafe_allow_html=True)
    st.write(f"依最近 {report['selected_window']} 期出現次數選出五個號碼；相同次數按號碼排序。")
    st.info('開獎屬隨機事件，歷史熱門號碼不代表下一期更容易開出；此工具尚未證明能提高中獎率。')
    st.subheader('最近一期開獎')
    st.write('　'.join(f'{int(latest[c]):02d}' for c in BALLS))
    st.link_button('到台灣彩券核對開獎', 'https://www.taiwanlottery.com/lotto/result/daily_cash/', use_container_width=True)
    with st.expander('模型表現與視窗比較'):
        st.write(f"最後 {report['test_periods']} 期測試：{report['test_start']} 至 {report['test_end']}")
        st.metric('每期平均對中個數（滿分 5）', f"{report['selected_test_mean_hits']:.3f}")
        st.write(f"隨機任選五號的理論平均：{25/39:.3f} 個。差異可能只是抽樣波動。")
        import pandas as pd
        table = pd.DataFrame(report['windows']).rename(columns={'window':'視窗期數','validation_mean_hits':'驗證平均命中','test_mean_hits':'測試平均命中','test_two_plus_rate':'測試中2號以上比例'})
        st.dataframe(table, hide_index=True, use_container_width=True)
        st.caption(f"用前段 {report['validation_periods']} 期驗證挑視窗，最後 40 期獨立測試；每次只看該期以前的資料。" )
        st.caption(report['note'])
    with st.expander('最近 10 期紀錄'):
        st.dataframe(df.tail(10).iloc[::-1], hide_index=True, use_container_width=True)
    st.caption('資料由雲端排程同步；兌獎與開獎結果以台灣彩券公告為準。')
    st.caption('頁面檢查時間：' + dt.datetime.now(ZoneInfo('Asia/Taipei')).strftime('%m/%d %H:%M:%S') + ' · 連線中每分鐘自動更新')


render_data()
