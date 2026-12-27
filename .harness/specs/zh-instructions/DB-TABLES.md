# 辨識透過 @harness 將問題放在修正動詞之前的中文開工指令｜資料表開發文件

**正式版**　計畫審查 PASS　規格驗證 VERIFIED

內容版本 `4f408593c298d7398262e79662c0f02ea36d9c5ba1c6feed79fc8104b791a496`

[統一領域語言](GLOSSARY.md) · [開發計畫](PLAN.md) · [需求快照](request.json) · [情境](scenarios.json) · [驗證結果](verification/results.json) · [反例](verification/counterexamples.json)

[本版審查紀錄](reviews/0ba5720481e1e580ac169229b8172cc805d0beac4c848b1a6c3b7ac32fcfac4e.json)

## DB-1　無資料表異動（不適用）

沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

契約核對 **PASS**　沿用工作歷史及樣本結構，沒有新增或變更資料表、索引及欄位。

## 驗證範圍

布林模型核對來源與判斷組合。字串、空白、路徑、附件和重播另用產品實測。CLI 無法驗證發言人身分。

本版以需求與固定的現況證據為依據。產品行為仍須在實作後依 CASE 實測。
