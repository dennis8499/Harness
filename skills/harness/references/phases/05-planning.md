# 05 執行規劃

按[執行契約](../workflow.md)完成 plan.json。每項任務交付一段可展示或可測試的行為，指定 Repo、修改檔、前置任務、AC 與可觀察產物。跨庫破壞性重構先擴充相容介面，再分批遷移，最後移除舊契約。

逐項模擬前置任務的交付物能否滿足下一項任務的輸入。檢查命令以專案已有工具為準，確認工作目錄、成功訊號、必要案例數及證據位置。每個 TEST 列出實際涵蓋的 CASE，逐一反查 AC、TASK、REQ 與必要消費端。每個產品驗收寫明操作、客觀門檻和保存方式。v3 計畫也是驗證輸入，完成後重跑 bootstrap，核對 contract、三引擎、變異測試與實證。執行 workflow.py plan，逐例核對 PLAN.md、scenarios.json 和 scenarios.feature 的前提、輸入與結果及版本。v3 同時檢查 FRONTEND.md、BACKEND.md、DB-TABLES.md。
