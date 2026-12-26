# 539 參考簿

正式網站：https://a0972776282-tech.github.io/lotto539_project/

## 網站與每日更新

手機優先的 HTML/CSS/JavaScript 靜態網站，由 GitHub Pages 提供，不需要等待 Streamlit 主機喚醒。舊 Streamlit 部署已於 2026-12-22 刪除，舊網址不再提供服務，請使用 GitHub Pages 正式網址。

GitHub Actions 每天台北時間 **08:00、22:00** 執行資料擷取、測試、評估、靜態資料輸出與部署；排程可能延遲。使用官方 Daily539Result API，僅在 HTTP 403 時改讀 https://github.com/oomao/Lottery_Taiwan 的 public/data/539/raw.json 公開鏡像。備援可能延遲至翌日，超過兩天未更新會失敗；既有資料衝突或號碼不合法也會停止，不發布錯誤資料。

資料更新與 Pages 部署在同一個 workflow，避免 bot 提交不觸發下一個 workflow 的問題。`data.csv`、`evaluation.json`、`forecast_log.json` 提交保存；`public/data.json` 與 `version.json` 在建置時生成並上傳 Pages artifact。

## 網頁自動更新

沒有 service worker 或離線快取。資料與版本請求設定 cache: no-store，並加時間參數。連線中每分鐘、返回前景、恢復網路及 pageshow 時檢查；資料版本改變就重畫內容，網頁資源版本改變則重新載入頁面。CSS/JS 每次載入使用時間參數，避免沿用舊程式。斷線時保留舊內容並清楚標示更新失敗，顯示資料日期及頁面檢查時間；手機背景暫停仍受作業系統限制。

## 模型與最近 20 期逐期結果

依使用者要求恢復原始 RandomForestRegressor(n_estimators=100, random_state=42)。用上一期五個排序球號、和值、四捨五入均值與首尾差，預測下一期五個排序位置，輸出沿用原版四捨五入。每次固定使用截至最後已知開獎日往前六個日曆月（含邊界）內的資料；例如最後資料是 12/22，就使用 6/22 至 12/22，不以固定期數代替六個月。訓練樣本為視窗內相鄰兩期，最後已知一期輸入模型以預測下一期。不再依熱號頻率選號或依回測挑選視窗。

最後 40 期逐期重訓，僅使用各目標期以前的資料；回測命中數只作歷史觀察，不能保證未來表現。恢復原模型不代表已證實成效更好。原始迴歸四捨五入有可能輸出重複號碼，網站會提示，不會擅自以熱號補足。

`build_site.py` 對最近 20 個已開獎期別，只拿該期以前的六個月資料重新訓練隨機森林及預測；每列展示日期、期別、模型版本、預測號碼、實際號碼、命中球與命中顆數。「歷史重建」不是當時真實發出的預測，不可當成事前成績。

從靜態站上線起，`forecast_log.json` 以預計目標日期與模型版本保存第一次產生的五號、產生時間及依據期別；後來有對應開獎，且模型版本相同、依據期別符合該期前一期，才標示「事前記錄」，不覆寫原選號。原熱門號碼法的事前紀錄保留原始資料，但不混入隨機森林的成績。日期按一般週一至週六推算，特殊加開／停開以官方公告為準。對比不受月份限制，保留最近 20 期，不含尚未開獎日；不再重複顯示最近 10 期紀錄。

## 本機

```powershell
python -m pip install -r requirements.txt
python update_data.py
python build_site.py
python -m http.server 8000 --directory public
```

開啟 http://localhost:8000 。測試：`python -m unittest discover -s tests -v`。

`app.py` 僅保留舊版搬遷頁原始碼，沒有執行中的 Streamlit 部署；舊 processed_data.csv 與 lotto_model.pkl 不再使用。現有歷史資料沒有全部重新向官方稽核。持續檢視與調參會污染測試區間，應固定策略累積新的事前紀錄驗證。
