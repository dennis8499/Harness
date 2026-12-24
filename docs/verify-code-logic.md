# Verify Code Logic 2.0.0

用現行程式碼、測試斷言和已生效的規則做雙向對帳。適合剛接手缺少規格的專案，也能檢查既有測試遺漏的行為。可獨立使用，無須安裝 Harness、VS Code 擴充功能或建立開發計畫。

[2.0 獨立安裝包](../dist/verify-code-logic-2.0.0.zip) · [SHA-256](../dist/verify-code-logic-2.0.0.sha256) · [全案驗證指南](../skills/verify-code-logic/references/full.md) · [Skill 原始碼](../skills/verify-code-logic/SKILL.md) · [指定流程的檢查格式](../skills/verify-code-logic/references/execution.md)

## 2.0 全案驗證

[2.0 驗證紀錄](verify-code-logic-v2-verification.md)整理四組語言的實測、三個模型與 CLI 的比較，以及可重跑的驗收命令。

輸入 `$verify-code-logic 請完整驗證目前工作區的商業邏輯`。整個工作區會先產生函式與分支清單，再批次列舉有界路徑，核對跨函式呼叫順序與實際輸入輸出。未提供規格時，工具會整理假設、已觀測行為和待確認清單。

從技能根目錄重跑四組語言的範例。請先按[環境準備](../skills/verify-code-logic/references/full.md)安裝對應 SDK、Docker 和已鎖定的映像。

~~~powershell
python -I -B -X utf8 scripts/logic.py full --root assets/full
python -I -B -X utf8 scripts/logic.py coverage --root assets/full
python -I -B -X utf8 scripts/logic.py replay --full --root assets/full --check discount
~~~

查看 REPORT.md 與 COVERAGE.md。範例在滿百折十的門檻故意少折 1 元，應分別從折扣函式及結帳入口重現。任一項變異、模型或結構覆蓋都無法單獨證明整個專案正確。各項覆蓋率、未解析檔案、缺少的商業依據和執行界限需合併判讀。

初次診斷使用 `full`，中途中止使用 `full --resume`，變更後使用 `full --incremental`。依使用者的實際決策執行 `resolve --file answers.json`。各命令共用相同的專案與工作目錄。只有明確選擇 `--executor local` 才將全案實跑移到本機副本。

[逐階段實測](dialogue-eval-20261222/index.html#V01/flow/roles)可以比較三個模型的開場交付物、轉場措辭、各階段分工及診斷結果。當規則尚未決定時，[待確認案例](dialogue-eval-20261222/index.html#V-ask/solo/roles)展示如何分開說明已觀測的事實與各選項的預期影響。[轉交重跑](dialogue-eval-20261222/index.html#V-transfer/solo/roles)則展示如何區分先前由誰操作、目前由誰重跑，以及誰判讀結果。

## 指定流程與 1.0 相容模式

開啟目標專案，在已載入技能的新對話輸入以下提示。

> $verify-code-logic 請盤點這個專案的產品程式與測試，優先檢查交易重送、數量異動、失敗回滾及跨層欄位限制。請重現差異，分開列出已確認問題、待確認規則、測試缺口和未測範圍。

若指定單一流程，Agent 會閱讀實作及測試、建立獨立預期、選擇安全的本機測試入口。命令列的 scan 本身只產生盤點與空白輸入。沒有明文規格時，仍可試驗假設。已確認問題需有適用於當前版本的獨立規則，以及兩份暫存副本上的實際觀測。可另下載 [1.0 安裝包](../dist/verify-code-logic-1.0.0.zip) 與[原版校驗碼](../dist/verify-code-logic-1.0.0.sha256)查驗歷史結果。

## 安裝

使用 Python 3.11 至 3.14。下載 ZIP 並解壓，在解壓位置執行以下命令。

~~~powershell
python -I -B -X utf8 verify-code-logic/scripts/install.py --check
python -I -B -X utf8 verify-code-logic/scripts/install.py
~~~

直接從本儲存庫安裝時，在上述腳本路徑前加 `skills/`。預設安裝至個人 Codex 技能庫。若只需要單一專案，兩個命令都加 `--target "<專案根目錄>"`。使用 --check 只預覽安裝位置。安裝器會保留手動修改過的版本。首次執行 run 會準備個人專用 Python 環境，可能需要下載鎖定套件。

## 重跑 1.0 合成範例

在解壓後的 verify-code-logic 目錄執行。完整演練需要 Node.js 24 與能建置 net10.0 的 .NET SDK。

~~~powershell
$demo = @('--root', 'assets/demo/project', '--checks', 'assets/demo/checks')
python -I -B -X utf8 scripts/logic.py scan @demo
python -I -B -X utf8 scripts/logic.py run @demo
python -I -B -X utf8 scripts/logic.py status @demo
python -I -B -X utf8 scripts/logic.py replay @demo
~~~

| 合成案例 | 預期診斷 |
|---|---|
| Python 收貨 | 同編號重送使 5 件加 3 件變成 11 件。既有測試只核對次數，數量算錯仍通過。 |
| Python 更新 | 拒絕零寫入、失敗回滾、合法寫入均符合。移除回滾後，指定測試因正確的斷言失敗。 |
| TypeScript 與 SQLite | 表單和服務接受 100 字，資料庫上限 50 字。51 字實測失敗，缺少獨立決議，列待確認。 |
| C# 調撥 | 借貸加總為零，實際轉入 c，核定對象是 b。缺少原生測試。 |

run 與 status 預期退出 1，表示確認合成案例中的錯誤。replay 預期退出 0，表示重放與前次一致。工作位於個人目錄下的 `.verify-code-logic/projects/`，每次 run 分開保存 REPORT.md、逐筆結果、反例與盤點。變更程式、測試、驗證輸入或引擎腳本後需重新 run。

## 指定流程的使用限制

- 模型可以檢查被表達的性質。盤點線索及測試名稱仍須查證，完整性取決於獨立規則、選定輸入與實際觀測。
- 掃描與查詢不啟動受測程式。執行與重放會呼叫檢閱過的本機程式，暫存副本無法隔離網路或作業系統。請使用合成資料與可重置的測試環境。
- 支援無副作用的單檔 Python 實作直接驗證。其他語言由 Python 模型配合原生程式實測，依專案準備 JSON 轉接介面。

## 維護與封裝

在本儲存庫根目錄執行。所有建置、驗證和發行檔都與 Harness 分開。

~~~powershell
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -v
python -I -B -X utf8 tests/test_skill_dialogue.py -v
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --smoke
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check
~~~
