# 按使用情境覆核

適用於第 06 階段和第 09 階段。先從原話、現況與實測獨立推導行為，再看清單。工具保存來源和進度，具體判斷由審查者完成。原有逐 ID 的 `coverage` 格式也可使用，兩種格式不能混送。

## 先讀範圍，再保存本批

~~~text
workflow.py status demo --compact
workflow.py review-template demo --groups
workflow.py review-template demo --group CASE-01
workflow.py review-check demo --file batch.json
workflow.py review-save demo --file batch.json
workflow.py review-check demo
~~~

命令中的 `demo` 換成工作代號，所有 JSON 檔放在該工作目錄。只有 `review-save` 會保存這批判斷。先預覽現有進度與 `open_findings`。同一批可合併數個情境，每組要完整。跨多個情境的共用資料會列在 `SHARED-` 組。每個 ID 歸屬一組，依 `links` 追查其他組的資料。

1. `--group` 回傳 `group.items` 的來源位置、原值、關聯、摘要值和適用的實測收據。逐 ID 核對具體內容。若屬實作，打開 TEST 或 FAULT 的 receipt 核對具名實測與故障原因。確認後才採用 `template` 內預填的 `evidence`。摘要值用來辨識內容，不能代替判斷。
2. 依 `template` 填寫 batch.json。保留完整 `subject`，計畫用 revision，實作用 review_subject。填寫實際審查者 `by` 與 `mode`。獨立審查為 `independent`。每批都須填入與本版相符的 `delegation`。含作者或自審的批次不可通過。
3. 每組 `judgment` 說明條件、預期、比對依據和最可能的錯誤。例如「庫存剛好等於申請量時應清空來源倉並增加目的倉。只檢查合計會漏掉整筆未轉的錯誤。」`independent` 中每個非 standard 的 CLAIM 和對應 FAULT 都要獨立寫明判斷。避免把同一句話換編號重複貼上。
4. 實作審查另填每個 `claims[CLAIM-ID]` 的 `assertions` 和 `implementation`，對照具體斷言、程式位置和受影響行為。正式送審仍須核對 C4、逐段變更、靜態檢查與[既有測試保護](guards.md)。
5. `review-check --file` 預覽整體缺件。其他組未完成時可以保存本批完整的組。`review-save` 回傳 `SAVED` 才算保存成功。補正同版已存的組時以完整新組再次保存，歷程保留。壓縮或中斷後，先查 `review_progress.next_batch`。`missing`、`errors` 和 `blocking` 分別列出未審組、無效判斷及仍需處理的缺陷。

## 正式送審與修訂

`CHECKED` 僅表示當前清單已備妥。按[工作與交接](workflow.md)建立正式審查 JSON，加入 `"grouped":true`，省略 `coverage` 和 `group_reviews`，保留 `by`、`mode`、`subject`、`verdict`、`summary`、`derivation`、`challenges`、`limits`、`findings` 、`delegation` 及適用的結案證據。實作審查另從未分組的 `review-template` 取得 `case_review`，逐例填寫判斷。已有阻擋缺陷時，正式審查需在 `resolutions` 逐項舉證，未結案不可 PASS。執行 `review-plan demo --file review.json` 或 `review-implementation demo --file review.json`。用 `trace demo --write` 查閱每組的批次、編號和依據。計畫 READY、開工、產品驗收及回顧各自判斷。

修訂後只沿用前一版已保存、證據和關聯一致、未受影響的普通計畫組。高風險、受影響或無法確認的組重新審查。來源、工具、模型、基準或全域限制改變時保守重查。查 `reused` 與 `reused_from` 核對沿用來源。跨版實作審查和產品收據不沿用，必須在目前產品版本實測。
