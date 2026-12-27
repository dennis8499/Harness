# 修正 Harness 複合指令判定與追溯輸出｜資料表開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `4200101ff59c187006e3f0b6c4a61c7faab1d61dd38583c868eb48a1c3b76dfa`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/7e6b6cb5ba7b91bbf97cfa21119236488328db7a30b6f678664def0742d94d94.json)

## DB-1　無儲存結構異動（不適用）

沿用現有格式，不修訂表結構或新增 Migration。

契約核對 **PASS**　沿用現有格式，不修訂表結構或新增 Migration。

## 驗證範圍

布林模型分開驗證條件優先序與輸出選擇。語句辨識及命令列輸出以產品測試核對，未窮舉自然語言。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
