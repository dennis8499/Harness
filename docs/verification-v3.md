# Harness 3.0.0 驗證紀錄

2026-12-16 · Windows x64 · Python 3.14.7 · Node.js 24.21.0 · VS Code 1.151.0

[VSIX](../dist/harness-workflow-3.0.0.vsix) · [獨立 Skill](../dist/harness-skill-3.0.0.zip) · [會員練習工作區](../dist/harness-example-3.0.0.zip) · [檔案雜湊](../dist/SHA256SUMS.txt)

## 開發前交付

本次用[會員資料維護](example-v3/PLAN.md)查驗需求、既有證據及三層設計。原本的表單、處理器與 SQLite 欄位均限制 50 字。新需求要求名稱必填、最多 100 字，拒絕時資料保持原狀。

[前端](example-v3/FRONTEND.md)、[後端](example-v3/BACKEND.md)、[資料表](example-v3/DB-TABLES.md)、[情境 JSON](example-v3/scenarios.json)、[Gherkin](example-v3/scenarios.feature) 與計畫共用版本 `08f0d77f44cdce0fd0b42336c1858022db74ab7384e30a8f0b20cabdc3469ab8`。[獨立審查](example-v3/plan-review.json)涵蓋全部 33 個必要編號，最終狀態為 READY。下載版保留現況程式及審查過的開發計畫，供開工前練習。

| 項目 | 實測結果 |
|---|---|
| 基準 | 現有表單、處理器與直接 SQLite 約束共 3 項通過 |
| 契約 | FE-1、BE-1、DB-1 均通過，核對欄位對照、邏輯限制、實體欄寬、現況檔案及符號 |
| 規格模型 | [驗證結果](example-v3/verification/results.json)為 VERIFIED。Z3 與 CrossHair 通過，Hypothesis 比對 12 組固定情境及 100 組生成輸入 |
| 變異測試 | 9 個錯誤版本均被固定情境辨認，包含合法名稱截斷、未授權仍寫入、錯改其他會員及驗證順序顛倒 |
| 反例 | 單獨將資料表實體型別改為 NVARCHAR(50) 得到 51 字反例。三層共同縮為 50 字時，獨立契約核對與三引擎也都判定失敗 |
| 獨立複查 | 比對 3 種身分與長度代碼 -3 至 300 共 912 組結果，複查各項錯誤版本及交接案例 |

## 審查後補強

初版七例能通過部分錯誤修改。補上缺鍵、null、錯誤型別、未授權且輸入無效等情境，加入第二位會員並核對完整回應、兩筆資料及交易結束。另以混合中英數確認同長度改寫能被發現。靜態表單檢查涵蓋送出位置、按鈕及輸入框可用性。資料庫另直接寫入，避免處理器提前拒絕而漏掉資料表約束失效。

在一次性目錄執行[產品檢查](example-v3/sample/accept_profile.py)與現況測試。舊程式的 23 項檢查中有 10 項如預期失敗。依計畫放寬三處限制並更新舊邊界測試後，12 項處理器、7 項直接 SQL、1 項表單及 3 項現況回歸共 23 項全過。另透過 workflow 的 test 指令重播並進入實作審查。自動測試中的模擬審查僅用來測試流程。

## 工具及封裝

| 檢查 | 結果 |
|---|---|
| Harness Python | 108 項通過，含 17 項 v3 測試。範例最後補強後亦重跑 17 項通過 |
| 舊版 verify-requirements | 獨立回歸套件 51 項通過 |
| VS Code 指令 | Node.js 原始碼 5 項通過，對實際安裝的 VSIX 再跑 5 項通過，含模擬側欄多檔預覽與來源過期 |
| VS Code Extension Host | 使用隔離設定檔安裝 3.0.0，16 個命令皆已註冊，兩倉 5 例及會員 12 例皆可產生文件並停在待審 |
| 匯入整合 | 使用解壓後的 Skill 合併文字、TXT、Markdown、DOCX、文字型 PDF 和靜態 HTML，套用範例的已知驗收與模型，產生六份文件。修改 PDF 後偵測到來源變動 |
| 自然語言觸發 | Codex CLI 共 8 次合成提示。新功能、Bug、重構及規格文件觸發 Harness，純解說與一般 PR 審查未觸發。另保留無技能與舊技能對照 |
| 發行檔 | VSIX 共 72 項，其中 64 個 Skill 檔案逐一與獨立 ZIP 及工作區相符。範例 ZIP 共 28 項。所有發行檔雜湊吻合 |
| 可攜性 | 將範例和獨立 Skill 解壓至新的中文路徑，安裝後 status 回報 READY，bootstrap --status 回報 VERIFIED，兩次查驗均未建立驗證環境 |

## 重跑與限制

[根目錄說明](../README.md)列出開發環境、測試及封裝指令。`docs/example-v3` 是供閱讀的工作快照。重現本版審查時，請在空白目錄解壓會員範例，保留 `docs/specs/member-demo` 結構，在相同根目錄安裝本版 Skill，再執行下列唯讀查驗。

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py status member-demo
python -I -B -X utf8 .agents/skills/harness/scripts/bootstrap.py --status docs/specs/member-demo
~~~

重新驗證會產生新版本，須重新審查。輸入與程式證據採逐位元組比對，若從 Git 取檔時轉換換行符號，建議以 ZIP 重現既有版本。

本次未在其他作業系統、Python 3.11～3.13、動態網頁、實體資料庫或生產環境驗證。靜態 HTML 解析不執行網頁程式，PDF 沒有 OCR。自然語言觸發測試只查載入及交付意圖。實際工作仍由 Agent 核對原始需求與程式語意，為該專案建立模型與產品檢查。
