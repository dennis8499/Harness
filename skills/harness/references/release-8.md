# Harness 8.0 工作手冊

在目標專案根目錄使用已安裝的 `.agents/skills/harness/scripts/workflow.py`。以下命令簡寫為 workflow.py。Python 使用 3.11～3.14，啟動時加 `-I -B -X utf8`。以可信來源安裝，外部專案命令須限測試資料及隔離服務。暫存副本不隔離網路與作業系統權限。

## 用一句話開始

| Codex 輸入 | 動作 |
|---|---|
| `$harness` | 讀 guide 列出待作工作。無工作時請使用者說明需求。 |
| `$harness explore` | 追原話、現況及缺口，停在探索。 |
| `$harness plan` | 取得同版 06 審查與第一份乾淨重跑後交付。 |
| `$harness apply order` | 已交付工作 order 的本版計畫後，才可用這次新回覆授權開工。提前收到時只做到 06。 |
| `$harness continue` | 依現有授權與第一個缺件繼續。計畫已交付且尚未授權時，停在 06。 |
| `$harness status` | 唯讀查 guide、status 與 audit。 |
| `$harness verify` | 依最高已具備的階段執行 replay，再查 gate。 |

先用 `workflow.py guide [id] --message "<原話>"`。新需求由 Codex 自行命名及執行 `init <id> --request-stdin`，保留使用者原始訊息。即使首句是「請修正登入問題」，`intent=apply` 也只描述語意，本輪終點仍為 `target=plan`。核對是否為同一工作與範圍，避免把新需求當成對既有計畫的開工回覆。

首次開工與範圍變更都須先交付本版計畫並結束本輪。收到後續明確指示，才依[開工規則](phases/07-implementation.md)登錄新回覆。收到撤銷即 `revoke <id> --quote "<原話>"`，重新取得明確回覆後再登錄。已開工且範圍不變的技術修訂依[重新規劃](workflow.md)核對授權。

初始化後先讀 `status <id> --compact`，有缺漏用 doctor。小型修錯顯示結果與下一步。標準工作顯示當前活動的需求、設計或測試。跨庫、金流、權限及不可逆工作展開全部風險。可用 `guide <id> --view 精簡`、`標準` 或 `詳細`，只影響閱讀。規模不改變任何查驗條件。

同類業務問題合併為一次 follow-up。逐題保留原話，白話行為決策用 custom 回填，明確對應原選項時依原文填入。對本版已展示的詞彙可整批回覆「以上詞彙全部同意」。依[確認單](questioning.md)綁定清單版本，未答只追問剩餘項。不得把未回答當成同意。

## 逐階段查驗

1. 完成原話對照後 `checkpoint <id> --phase 01`。補上下文、詞彙與現況基準後查 02。
2. 用 bootstrap.py 產生模型及 Gherkin，查 03。補齊架構後查 04。完成任務、測試、風險反例與觀測後重新驗證，補查受影響的前置項，執行 plan。plan 自動逐一查驗 01～05。
3. 依下節建立可信審查後 review-plan，自動查 06。執行 `replay <id> --through 06`、`trace <id> --write`、`audit <id> --write`。首次交付時，完整 audit 等待開工指示，顯示 `WAITING_DECISION` 並退出 3。仍須單獨執行 `gate <id> --target plan`，確認放行後交付計畫及報告並停止。
4. 通過授權及開工後，執行[測試先行與驗收](release-7.md)的 red、baseline、green、final。修改前的測試與產品輸入要能從 Git 或 evidence 的原始檔重建。初始斷言及失敗原因要可定位。每個自動案例至少一個具名測試保存 runtime。保存、權限、交易等行為逐項列出必要讀值與禁止副作用，敏感資料以已核准的判斷值表示。觀測須源自實際回傳與獨立回讀。所有高風險承諾逐一列 faults。
5. final 前後查 07、08，`gate <id> --target verify`。獨立審查者核對 C4、每段變更與反例。review-implementation 查 09，accept 查 10，`gate <id> --target accept`。
6. 撰寫 retrospective.md，依缺陷保存回歸防護。retro 查 11，接著執行 `replay <id> --through 11`，`trace <id> --write`，`audit <id> --write`，`gate <id> --target complete`。最後由可信安裝的 `release_check.py <id>` 獨立核對交付。只有完整 PASS 才可宣告全部完成。

拒絕、逾時、舊版或缺證時，依最早缺口修正，無法自行補件時只能交付草稿。重跑不重新產生 AI 或真人判斷。對照原始輸入、判斷、身分與反例。若有矛盾，重新審查並處置。正式審查後輸入變更需取得新證據。

## 06 與 09 審查的可信來源

先由獨立審查者自行推導預期與反例，再用 review-template 逐項比對。審查者與作者須採相同的可信帳號命名。工作外的信任配置由管理者或 CI 控制，不能從受審工作、PR 或作者提交的檔案取得。

- 宿主整合者從已完成的獨立事件核對審查者、輸入、輸出及派工編號，將對應 statement 每筆一行寫入專案外的受保護 UTF-8 JSONL。由受信任的執行者指定 `HARNESS_HOST_EVENTS` 絕對路徑。事件必須唯一。僅有本機對話文字、截圖或手填事件不能證明來源。
- 若宿主無此能力，獨立真人在 delegation 指定 `selection=human`、agent_id、dispatch_id、stage、subject、rationale。由真人在已檢查的版本執行 `workflow.py review-statement <id> --file review.json --stage plan-review` 取得待簽內容。實作審查改用 implementation-review。用原始 stdout 位元組保存 statement，不可加入 BOM 或轉換換行。可用 Python 的 subprocess.check_output 保存。
- 真人執行 `ssh-keygen -Y sign -f <自己的金鑰路徑> -n harness-review-v8 statement`，將 statement.sig 全文置入審查 JSON 的 signature 欄位。私鑰不得置於工作或交給 Harness。由可信管理者指定外部 `HARNESS_ALLOWED_SIGNERS` 檔案，principal 使用審查者 by，須與 agent_id 一致。CLI 透過 OpenSSH 核對。分組審查各批次也需對應證明。
- 本機無法證明誰控制外部檔案。正式查驗請在保護設定的獨立環境重做。禁止將測試替身、測試用金鑰或練習 Gate 當成真實核准。

## 查證與重跑

- `audit <id> [--phase NN] [--explain]` 不執行產品或模型。`--write` 更新 OVERVIEW.md、PHASE-EVIDENCE.md、ACCEPTANCE.md 與 acceptance.json。
- `challenge <id> --phase NN` 針對現有觀測挑戰一個指定條件，保留正確控制與錯誤輸入。產品層反例由 final 及完整重跑實際注入隔離副本。
- `replay <id> --phase NN` 重驗指定階段及必要前置項，局部收據不能替代兩次完整重跑。依確認過的專案指令與相依執行，環境缺件應報未驗證。
- 舊工作沿用 v7 內層資料格式但不具 8.0 的證據版本及工作識別。舊版只讀，練習任務僅供測試。保留舊原件，升級另建工作。
- 例外僅限事前列入計畫且審查同意的真人、實機與外部服務觀測。失敗不得排除。退出碼 0 可能為 PASS_WITH_EXCLUSIONS，必須顯示未驗證數及原因。
