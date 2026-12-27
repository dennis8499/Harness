# 修正開工授權、改前基準和驗證證據的十四項誤判｜資料表開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `83cf2cd73a83bf0041f85034843a3e04c5c63613994220942e4e9f277f27017d`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/17b153dd7a7686be8edcee61e43840ef86bdf8b564cb0058ab1425b025cec6e8.json)

## DB-1　無資料表異動（不適用）

沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

契約核對 **PASS**　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

## 驗證範圍

布林模型只驗證資格規則。自然語言、AST、檔案、SQLite 及實際呼叫須以具名產品測試覆核。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
