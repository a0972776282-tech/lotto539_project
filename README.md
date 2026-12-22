# 539 參考簿

正式網站：https://a0972776282-tech.github.io/lotto539_project/

## 網站與每日更新

手機優先的 HTML/CSS/JavaScript 靜態網站，由 GitHub Pages 提供，不需要等待 Streamlit 主機喚醒。舊 Streamlit 部署已於 2026-12-22 刪除，舊網址不再提供服務，請使用 GitHub Pages 正式網址。

GitHub Actions 每天台北時間 **08:00、22:00** 執行資料擷取、測試、評估、靜態資料輸出與部署；排程可能延遲。使用官方 Daily539Result API，僅在 HTTP 403 時改讀 https://github.com/oomao/Lottery_Taiwan 的 public/data/539/raw.json 公開鏡像。備援可能延遲至翌日，超過兩天未更新會失敗；既有資料衝突或號碼不合法也會停止，不發布錯誤資料。

資料更新與 Pages 部署在同一個 workflow，避免 bot 提交不觸發下一個 workflow 的問題。`data.csv`、`evaluation.json`、`forecast_log.json` 提交保存；`public/data.json` 與 `version.json` 在建置時生成並上傳 Pages artifact。

## 網頁自動更新

沒有 service worker 或離線快取。資料與版本請求設定 cache: no-store，並加時間參數。連線中每分鐘、返回前景、恢復網路及 pageshow 時檢查；資料版本改變就重畫內容，網頁資源版本改變則重新載入頁面。CSS/JS 每次載入使用時間參數，避免沿用舊程式。斷線時保留舊內容並清楚標示更新失敗，顯示資料日期及頁面檢查時間；手機背景暫停仍受作業系統限制。

## 模型與最近 20 期逐期結果

使用 10、20、30、60、90 期頻率視窗，在相同日期逐期回測。前段驗證選窗，最後 40 期測試，指標為每期五號平均對中幾顆，隨機五號理論平均是 25/39。尚無證據顯示能提高未來中獎率，也未證明優於原隨機森林。

`build_site.py` 對最近 20 個已開獎期別，只拿該期以前的資料選窗與選號；每列展示日期、期別、視窗、參考號碼、實際號碼、命中球與命中顆數。「歷史重建」不是當時真實發出的預測，不可當成事前成績。

從靜態站上線起，`forecast_log.json` 以預計目標日期保存第一次產生的五號、選窗、產生時間及依據期別；後來有對應開獎，且依據期別符合該期前一期，才標示「事前記錄」，不覆寫原選號。日期按一般週一至週六推算，特殊加開／停開以官方公告為準。對比不受月份限制，保留最近 20 期，不含尚未開獎日；不再重複顯示最近 10 期紀錄。

## 本機

```powershell
python -m pip install -r requirements.txt
python update_data.py
python build_site.py
python -m http.server 8000 --directory public
```

開啟 http://localhost:8000 。測試：`python -m unittest discover -s tests -v`。

`app.py` 僅保留舊版搬遷頁原始碼，沒有執行中的 Streamlit 部署；舊 processed_data.csv 與 lotto_model.pkl 不再使用。現有歷史資料沒有全部重新向官方稽核。持續檢視與調參會污染測試區間，應固定策略累積新的事前紀錄驗證。
