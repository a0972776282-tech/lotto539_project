# 爸爸的 539 參考簿

手機優先的 Streamlit 選號參考網站。歷史統計不保證未來中獎。

## 設計與評估

原程式對五個排序位置做隨機森林迴歸，只用最後 60 期、沒有留出測試。迴歸後四捨五入可能產生重複號碼，也容易偏向各位置的平均值。因此改用可解釋的滾動頻率基準，輸出五個不重複號碼；這是基準重建，沒有證據顯示比原隨機森林更準，尚未完成兩者同條件比較。

比較 10、20、30、60、90 期。所有視窗從第 91 期開始，在相同日期逐期預測，僅使用當期以前的歷史。最後 40 期只作測試，前段用來挑視窗。指標為每期五號平均對中幾號、對中至少兩號比例，而不是容易誤解的「準確率」。隨機任選五號的理論平均為 25/39 = 0.641。

截至 2026-12-22 共 308 期，驗證選出 20 期，最後 40 期平均對中 0.725 個。樣本小，不能據此宣稱有預測力。即使 60 期在這段測試更高，也不能用測試成績重新挑視窗。每日重跑會移動測試區間，這只是滾動診斷，不是長期獨立測試；要驗證策略，應固定設計並累積未來預測紀錄。

## 資料與更新

`data.csv` 是唯一使用中的資料來源；已合併原 processed_data.csv 中較新的手動紀錄，六碼舊期別轉成官方九碼。既有歷史資料沒有全部重新向官方稽核。舊 processed_data.csv 與 lotto_model.pkl 僅保留作舊版檔案，程式不再讀取。

`update_data.py` 從最後資料所在月份開始補抓到台北今天，使用台彩網站公開端點 Daily539Result。依期別與日期去重，若同一期號碼衝突、重複球號、越界、小數或日期逆序，立即失敗，保留原資料。請求有逾時與三次重試，保留 TLS 憑證驗證。台彩網站端點不是保證相容的正式服務契約，格式改變需維護；執行失敗可到 GitHub Actions 查看紀錄。

資料和報告各自以暫存檔替換；兩者不構成跨檔交易，中途失敗時網站會檢查期別版本，雲端工作只有全部成功才提交。網站不提供公開寫入或手動更新，以免匿名使用者改動資料，也不依賴雲端暫存磁碟保存資料。

## 本機使用

Python 3.11 或以上：

```powershell
python -m pip install -r requirements.txt
python update_data.py
python -m streamlit run app.py
python -m unittest discover -s tests -v
```

離線時可直接使用現有 data.csv 與 evaluation.json；只重算回測可執行 `python train_model.py`。update.bat 只更新本機，不再自動提交整個目錄。

## 雲端部署

將修改推到既有 GitHub 儲存庫的預設分支，再於 Actions 啟用 Update lottery data，可先 Run workflow 手動驗證。Workflow 需要儲存庫允許 Actions 寫入 contents；若預設分支保護禁止 bot 推送，需依儲存庫政策調整流程。Streamlit Community Cloud 指定同儲存庫、分支與 app.py。修改推送至 main 後，程式變更也會觸發一次更新驗證；排程會持續在預設分支執行。

排程每天台北 22:00、08:00 執行，早上補抓延遲公布資料；GitHub 排程可能延遲，長期無活動的公開儲存庫也可能停用排程。資料超過兩天時網站會提醒。每日資料量很小，版本化 CSV 足夠；多人寫入或需要永久預測紀錄時，再遷移到託管 PostgreSQL。

## 官方參考

- https://www.taiwanlottery.com/lotto/history/history_result/
- https://www.nta.gov.tw/singlehtml/296?cntId=nta_49_296

國庫署說明台彩於晚間 21:30 公告獎號、22:00 公告開獎結果，排程依使用者需求安排於 22:00 與 08:00，22:00 若尚未公布完整結果則由早上補抓。開獎與兌獎一律以官方為準。
## 雲端資料來源備援

實際部署確認：台彩官方 API 對 GitHub Actions 主機回 HTTP 403。因此保留官方優先，僅在 403 時改讀公開開獎資料鏡像 https://github.com/oomao/Lottery_Taiwan 的 public/data/539/raw.json。這是第三方整理資料，不是官方服務，可能延遲至翌日；網站標示最近同步來源。鏡像若超過兩天未更新會使工作失敗，不會把過期資料當作成功更新。合併時檢查既有期別與球號是否一致，衝突即停止。備援來源不保證長期可用，維護時仍應查看 Actions 失敗通知。
## 已開啟頁面的更新與休眠

網站資料區使用 Streamlit fragment，每 60 秒重新讀取 data.csv 與 evaluation.json，沒有 Python 資料快取，另提供「重新整理資料」按鈕及台北時間的頁面檢查時間。這是活動連線中的資料更新，不是向所有裝置推送強制瀏覽器重載；手機背景暫停、離線或斷線時不保證計時執行，回到頁面可按重新整理。部署同步仍需要 Streamlit 拉取 GitHub 的時間。

Community Cloud 無流量約 12 小時會休眠，不能在 app.py 關閉。自動更新 GitHub 不等同使用者流量，也不保證防止休眠。若需要免等待喚醒，建議將 Actions 的 evaluation.json 與歷史資料輸出成靜態網頁，部署 GitHub Pages；屆時以資料版本檢查、返回前景重查及明確的快取策略處理更新。

參考：https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app 、https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment

下一期參考號碼標示預計開獎日期：依最後一期日期向後推算週一至週六；特殊加開或停開以官方公告為準。若資料延遲，保留原參考日期並提示，避免把舊號碼誤標為新的日期。
