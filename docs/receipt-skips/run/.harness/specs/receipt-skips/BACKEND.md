# 逐批核對 Harness 收據裡的跳過測試｜後端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `895236529b0624f20fdaffe2fa79b4918e57e61d3acad314438abcdb77d82964`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/7dfd7b8f3470e5f09a58cf7aa571dd15f6e2b4e1131e041b3cfc104d0244a7a4.json)

## BE-1　逐批檢查跳過明細（修改）

舊版累加未經核對的清單。

契約核對 **PASS**　修改，核對 0 個欄位，tests/v8/check_receipts.py · verify

技術名稱　TECH-001

- 位置　app / tests/v8/check_receipts.py · verify
- 現況 SHA-256　3049ddd308e0a28f5234e1b6d65af08a13418b5a6af4ec24eae73fe9f50a661e

| 項目 | 設計與操作 | 依據 |
|---|---|---|
| 公開介面與方法 | verify(folder) 經既有 --automated 呼叫 | CLAIM-1, CLAIM-2 |
| 請求與 DTO | 沿用 run.json 與各批 unittest 的 verbose log。 | CLAIM-1, CLAIM-2 |
| 回應與 DTO | 一致才列印通過和跳過總數並退出 0。 | CLAIM-2 |
| 業務規則 | 按 run.py 相同規則擷取每批完整跳過行，核對原清單順序、結尾 OK 的跳過數及總量上限，累加確認過的數目。 | CLAIM-1, CLAIM-2 |
| 權限 | 由本機擁有讀取權的維護者呼叫。 | 背景 · 沿用本機讀取檔案權限。 |
| 錯誤碼 | 清單、明細或結尾不合，訊息含 skipped，退出 2，不印成功合計。 | CLAIM-1 |
| 交易範圍 | 單次唯讀程序，不需要交易。 | 背景 · 不涉及交易或提交。 |
| 資料存取 | 所有輸入均為唯讀。 | 背景 · 無持久化資料層。 |


### 逐項承諾

| 承諾及來源 | 條件 → 預期 | 禁止的副作用 | 風險與驗法 | 案例 | 設計與任務 | 檢查 |
|---|---|---|---|---|---|---|
| CLAIM-1, REQ-1, AC-1 | 三種跳過資訊有矛盾 → 回傳 2，標示跳過差異且沒有成功輸出。 | 將不符的批次認為通過或印出成功合計 | critical · 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。 | CASE-01, CASE-02, CASE-03, CASE-04, CASE-07, CASE-08, CASE-09 | BE-1, TASK-1 | TEST-1 |
| CLAIM-2, REQ-2, AC-2 | 五批清單、跳過明細、結尾及其他查驗全數相符 → 回傳 0，通過數為總數扣掉跳過，另列跳過數。 | 誤拒合規資料或誤算跳過 | critical · 以原 CLI 子程序讀退出碼、標準輸出與錯誤，逐例斷言。 | CASE-05, CASE-06, CASE-10 | BE-1, TASK-1 | TEST-1 |

### 驗收與回歸

| 需求與案例 | 前提及操作 | 預期結果 | 任務 | 檢查 | 辨認偏差 |
|---|---|---|---|---|---|
| REQ-1, AC-1, CASE-01, CLAIM-1 | 兩筆真實跳過仍在紀錄中，將各批 skipped 設為空陣列後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[0,2,2,2,0] → 2 | TASK-1 | TEST-1 | MUT-2 |
| REQ-1, AC-1, CASE-02, CLAIM-1 | 兩批各跳過不同測試，交換第二與第三批的清單後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[2,2,2,2,0] → 2 | TASK-1 | TEST-1 | MUT-1, MUT-2, MUT-4 |
| REQ-1, AC-1, CASE-03, CLAIM-1 | 第二批明細和清單各有一筆，只把該批結尾改為 OK後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[2,2,1,0,1] → 2 | TASK-1 | TEST-1 | MUT-2, MUT-3 |
| REQ-1, AC-1, CASE-04, CLAIM-1 | 第二批保留跳過統計與清單，只將該批跳過明細改成 ok後執行 --automated 查驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[2,1,2,1,1] → 2 | TASK-1 | TEST-1 | MUT-2, MUT-4 |
| REQ-1, AC-1, CASE-07, CLAIM-1 | 第二與第三批各有一筆跳過，清單和原始明細都保留，將兩批結尾由 1、1 改成 0、2，再用 --automated 送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[2,2,2,0,2] → 2 | TASK-1 | TEST-1 | MUT-1, MUT-2, MUT-3, MUT-4, MUT-7 |
| REQ-1, AC-1, CASE-08, CLAIM-1 | 第二批原始行仍標示 POSIX permissions，只把清單的理由改為 changed reason再送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[2,2,2,1,0] → 2 | TASK-1 | TEST-1 | MUT-1, MUT-2, MUT-4 |
| REQ-1, AC-1, CASE-09, CLAIM-1 | 同批兩筆的原始行和結尾正確，只反轉 CASE-10 中的兩筆清單再送驗 | 退出 2，顯示 UNVERIFIED 與跳過差異，不輸出 PASS　[3,3,3,1,0] → 2 | TASK-1 | TEST-1 | MUT-1, MUT-2, MUT-4 |
| REQ-2, AC-2, CASE-05, CLAIM-2 | 五批原始收據完全一致，不做改動後執行 --automated 查驗 | 退出 0，顯示 365 通過及 2 跳過　[367,2] → [365,2] | TASK-1 | TEST-1 | MUT-5 |
| REQ-2, AC-2, CASE-06, CLAIM-2 | 從原始資料複製五批，在副本把兩筆跳過一起改成 ok 並同步清單及結尾後執行 --automated 查驗 | 退出 0，顯示 367 通過及 0 跳過　[367,0] → [367,0] | TASK-1 | TEST-1 | MUT-6 |
| REQ-2, AC-2, CASE-10, CLAIM-2 | 第二批原本有一筆跳過，在副本把同批首筆成功改為跳過並依序更新清單與結尾後送驗 | 退出 0，顯示 364 通過及 3 跳過　[367,3] → [364,3] | TASK-1 | TEST-1 | MUT-5 |

- TEST-1　對隔離副本逐例執行原始 CLI，核對退出碼、訊息與計數。零跳過為明列人工對照，沒有將它當作原始結果。。十個具名測試通過，六個指定錯誤版本均命中，無跳過。

## 驗證範圍

限 run.py 的 verbose unittest 格式。這是內部一致性檢查，所有輸入遭同步等價改寫時無法證明來源真實性。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
