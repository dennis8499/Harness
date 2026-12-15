# 10 驗收

僅在主觀結果或使用者指定人工驗收時等待真人。事先列出操作、預期結果和目前的 status.subject。依真實觀測建立檔案，來源與指紋均須可核對。以 `workflow.py observe <id> --file observation.json` 登錄，資料格式如下。

~~~json
{"id":"TEST-2","subject":"產品版本","by":"觀測人與日期","observed":"實際結果","file":"evidence/screen.md","sha256":"證據檔的 SHA-256","result":"PASS"}
~~~

失敗用 FAILED。自動項目以同版實際結果判斷，不額外要求人工核准。確認實作審查、全部檢查及必要人工證據仍有效後，執行 `workflow.py accept <id>`，列出逐項結果、未涵蓋風險及驗收版本。
