# 逐批核對 Harness 收據裡的跳過測試｜前端開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `895236529b0624f20fdaffe2fa79b4918e57e61d3acad314438abcdb77d82964`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/7dfd7b8f3470e5f09a58cf7aa571dd15f6e2b4e1131e041b3cfc104d0244a7a4.json)

## FE-1　命令列工具（不適用）

沒有畫面，所有使用者輸出由 CLI 回傳。

契約核對 **PASS**　沒有畫面，所有使用者輸出由 CLI 回傳。

## 驗證範圍

限 run.py 的 verbose unittest 格式。這是內部一致性檢查，所有輸入遭同步等價改寫時無法證明來源真實性。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
