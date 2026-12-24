# 功能地圖與執行期證據

兩組隔離練習使用合成授權與審查。產品、反例及庫存測試均在本機執行。交易重送範例只驗證單次呼叫內的兩筆交易。

在[逐例 JSON](map.json) 可依工作與 CASE 查到需求、承諾、具名測試和讀值。

## member-demo

產品版本 `06714d9f54f0c90a3d67cb16de516eefd321869c9394775d3afae025a1f8f4fa`

## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 修改會員名稱 · CASE-01 | 會員 1 為小明，會員 2 為小美 → 小明送出 1 字 | 成功，寫入一次 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-02 | 會員 1 為小明，會員 2 為小美 → 小明送出 50 字 | 成功，寫入一次 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-03 | 會員 1 為小明，會員 2 為小美 → 小明送出 51 字 | 成功，完整保留 51 字 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-04 | 會員 1 為小明，會員 2 為小美 → 小美開啟會員資料 → 輸入 100 字 → 按下儲存 | 成功，只有小美變為完整的 100 字名稱 | 具名測試通過 5/5、TEST-1 API 狀態 200 PASS、TEST-1 API 回傳字數 100 PASS、TEST-1 SQLite 回讀與輸入完全相同 True PASS、TEST-1 表單 HTML 字數上限 100 PASS | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-7、CLAIM-8 |
| 修改會員名稱 · CASE-05 | 會員 1 為小明，會員 2 為小美 → 小明送出 101 字 | 回傳 422，兩人名稱不變 | 具名測試通過 3/3，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-06 | 會員 1 為小明，會員 2 為小美 → 小明送出空字串 | 回傳 422，兩人名稱不變 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-07 | 會員 1 為小明，會員 2 為小美 → 未授權者送出 51 字 | 回傳 403，兩人名稱不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-2、AC-1、CLAIM-3 |
| 修改會員名稱 · CASE-08 | 會員 1 為小明，會員 2 為小美 → 小明送出空表單 | 回傳 422，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-2、AC-1、CLAIM-2 |
| 修改會員名稱 · CASE-09 | 會員 1 為小明，會員 2 為小美 → 小明送出 null | 回傳 422，兩人名稱均不變 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-10 | 會員 1 為小明，會員 2 為小美 → 小明送出整數 42 | 回傳 422，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-2、AC-1、CLAIM-2 |
| 修改會員名稱 · CASE-11 | 會員 1 為小明，會員 2 為小美 → 無權限且送出空字串 | 回傳 403，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-2、AC-1、CLAIM-3 |
| 修改會員名稱 · CASE-12 | 會員 1 為小明，會員 2 為小美 → 無權限且送出 101 字 | 回傳 403，兩人名稱均不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-2、AC-1、CLAIM-3 |
| 修改會員名稱 · CASE-14 | 會員 1 為小明，會員 2 為小美 → 小明送出 ' ' | 拒絕，零寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 拒絕空白名稱 · CASE-15 | 會員 1 為小明，會員 2 為小美 → 小明開啟會員資料 → 輸入全形空格 → 按下儲存 | 顯示 INVALID_NAME，零寫入且原值不變 | 具名測試通過 2/2、TEST-1 API 狀態 422 PASS、TEST-1 錯誤訊息 INVALID_NAME PASS、TEST-1 SQLite 寫入次數 0 PASS、TEST-1 兩筆原值均未變更 True PASS | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 修改會員名稱 · CASE-16 | 會員 1 為小明，會員 2 為小美 → 小明送出 ' 林 ' | 原文完整寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-17 | 會員 1 為小明，會員 2 為小美 → 小明送出 '李林' | 原文完整寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-18 | 會員 1 為小明，會員 2 為小美 → 小明送出 '李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李李' | 原文完整寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-1、CLAIM-4、CLAIM-5、CLAIM-8 |
| 修改會員名稱 · CASE-19 | 會員 1 為小明，會員 2 為小美 → 小明送出 ' \\u3000' | 拒絕，零寫入 | 具名測試通過 2/2，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-1、REQ-2、AC-1、CLAIM-2、CLAIM-8 |
| 會員資料維護 · CASE-13 | 會員 1 原名小明，已授權 → 寫入小林後 SQLite 觸發例外 | 交易結束且兩人原名不變 | 具名測試通過 1/1，未指定讀值 | [TEST-1 PASS](evidence/b44abc6a1193922ef428e0d4683a03f9c9a05a2dad2df5404f99b91b445867d1.json) | REQ-3、AC-2、CLAIM-6 |

### 瀏覽器補測

本機測試站將原表單送到原處理器。回應頁直接顯示回傳本文，資料庫為每例獨立的 SQLite。下列畫面另存於此報告，未計入一般產品測試收據。

- CASE-04　[輸入畫面](CASE-04-form.png) · [回應畫面](CASE-04-response.png)　HTTP 200，寫入 1 次。
- CASE-15　[輸入畫面](CASE-15-form.png) · [回應畫面](CASE-15-response.png)　HTTP 422，寫入 0 次。

## retry-demo

產品版本 `7084ef928c6fd0865e8a77217b70bba336bf3cdf885312cbea19eae58ea6af52`

## 使用者功能地圖

| 功能與 CASE | 前提與使用者操作 | 預期結果 | 本版觀測 | 檢查收據 | 需求與承諾 |
|---|---|---|---|---|---|
| 交易重送 · CASE-01 | 同品項期初 5 件 → 提交交易 1 入庫 3 件 → 重送交易 1 入庫 3 件 | 結餘八件，寫入一次 | 具名測試通過 1/1、TEST-1 首次交易編號 1 PASS、TEST-1 第二次交易編號 1 PASS、TEST-1 入庫次數 1 PASS、TEST-1 庫存結餘 8 PASS | [TEST-1 PASS](evidence/db922d139d78b33f5ad6431db83ca52e16039463f957b482a1f140ea0be8f7c6.json) | REQ-1、AC-1、CLAIM-1 |
| 不同交易分別入庫 · CASE-02 | 同品項期初 5 件 → 提交交易 1 入庫 3 件 → 提交交易 2 入庫 3 件 | 結餘十一件，寫入兩次 | 具名測試通過 1/1、TEST-1 首次交易編號 1 PASS、TEST-1 第二次交易編號 2 PASS、TEST-1 入庫次數 2 PASS、TEST-1 庫存結餘 11 PASS | [TEST-1 PASS](evidence/db922d139d78b33f5ad6431db83ca52e16039463f957b482a1f140ea0be8f7c6.json) | REQ-1、AC-1、CLAIM-2 |
