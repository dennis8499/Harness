# 空決議清單修補回顧

工作 `empty-decisions` 延續 `review12` 的額外發現。本次修改以已包含前一輪十二項修正的 7.0.3 工作區為基準，沒有重設 Git、重寫舊版套件或更改原工作證據。

## 問題與結果

審查者提供有效的替代測試時，無須另行核准移除測試。原本 `test_protection.validate` 會先呼叫 `workspace.rows` 建立決議索引。這個共用函式要求至少一筆決議，導致空清單在查驗收據前就被拒絕，實作審查和後續驗收都無法繼續。

7.0.4 只對明確的 `decisions: []` 建立空索引。沒有對應決議時仍不能核准移除。共用函式 `rows` 的非空要求、決議的識別碼、原始回答及引文查驗都保留。審查中使用替代證據仍要比對檢查編號、實際通過的具名測試和原斷言引文。

| 依據 | 核對結果 |
|---|---|
| 既有收據 | 取前次 TEST-2 的封存收據，7.0.3 回報 decisions 不可空白，7.0.4 通過。[兩版重播紀錄](receipt-replay.json)另記錄 13 種錯誤輸入均遭拒。 |
| 四個具名案例 | 修改前只有有效替代證據失敗，三組保護對照通過。修改後同版[綠燈](evidence/7c4caf8489db07767142ed5cf4656a029b3cf4c02cda2cc00c299abdfe5535b3.json)與[最終檢查](evidence/95492639ffdcc7baadd9c69a168dff57aeb6d96a406a3dc9984e78b56fadab6c.json)皆通過。Python 3.11、3.12、3.13、3.14 分別重跑通過。 |
| 錯誤版本 | 恢復非空限制、略過收據總結果、略過核定回答比對，都會由對應測試偵測。 |
| 封裝驗證 | 解開 7.0.4 後，以專案內建的模擬庫存範例建立測試保護提示。缺少說明、錯引文和無核定的移除均遭拒。正確替代測試完成實作審查、驗收、回顧及結案檢查。 |
| 額外回歸 | Harness 共跑 305 項，303 項通過。Windows 主機跳過 POSIX 權限與符號連結兩項測試。發行完整性 10 項通過，55 個封裝、144 個 Skill 檔案及 549 個連結已核對。 |

## 工作副本與審查

[初次上下文](context.md)記錄了建立基準時的 7.0.3 隔離工具。當時正在修正的檔案 test_protection.py 本身也因名稱符合測試路徑規則而產生 unparsed 提示。獨立審查者指出舊工具在驗收自身時會重現相同缺陷。我解開新建的 [7.0.4 ZIP](../../../dist/harness-skill-7.0.4.zip)，用其中正式的 test_protection.py 重驗，保留測試保護提示。新版計畫經獨立覆核後，我重跑四個案例和三個隔離的錯誤版本。兩輪的計畫內容、決議空陣列、情境、測試檔及修改前基準均相同。

兩份工作副本各自與正式 ZIP 只差 [指令語序補丁](runner-intake.patch)。它讓工具直接登錄使用者「將…問題也一起修正」的原話，未修改發行版指令解析器。正式收據重播另從未套補丁的 ZIP 載入。計畫和實作分別由獨立審查者核對，宿主沿用預設模型及推理強度，沒有回傳具體配置。見 [計畫審查](plan-review2.json)、[實作審查](implementation-review.json) 和 [追溯報告](TRACEABILITY.md)。

從專案根目錄執行[重播程式](receipt-replay.py)，會在兩個獨立 Python 程序中核對 ZIP 雜湊，從封裝直接載入驗證器，讀取 `review12` 的原始收據與審查。第二個命令用這次的工作副本複查結案。

```powershell
python -I -B -X utf8 .harness/specs/empty-decisions/receipt-replay.py
python -I -B -X utf8 .harness/cache/empty-decisions-704/scripts/workflow.py gate empty-decisions --target complete
```

若需重建最終工作副本，先將 7.0.4 ZIP 內的 skills/harness 資料夾內容解開到新的 .harness/cache/empty-decisions-704 目錄，再於專案根目錄執行下列命令。複查仍須相同的產品檔案與本機基準。

```powershell
git -c core.autocrlf=false apply --directory=.harness/cache/empty-decisions-704 .harness/specs/empty-decisions/runner-intake.patch
```

## 後續檢查

- **測試保護維護者，優先度高**　上輪列出的空決議處理已納入正式套件。下次修改審查路徑時，重跑 test_empty_decisions.py，按三種故障逐一確認拒絕原因。
- **發行維護者，優先度中**　下次修改 Harness 自身時，先檢查測試路徑辨識是否涵蓋即將變更的工具。若命中，用新舊封裝重播相同的原始收據，保留既有審查要求。
- **指令解析維護者，優先度中**　未來擴充開工句型時，可加入本次「將…一起修正」原話，以及討論、問句、暫緩的反例。這項建議未併入正式產品。

本次沒有新增業務術語、共用規則、前端或資料表。僅在本機建立修補包，沒有發布。CI 範例中的遠端下載網址須待同版 GitHub Release 發布。
