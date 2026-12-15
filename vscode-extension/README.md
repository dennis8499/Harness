# Harness｜需求驗證與開發計畫

從一項需求開始，獨立列出預期結果，檢查可建模的規則，再把架構決策、執行順序與產品驗收整理為繁體中文 PLAN.md。支援本機單一專案及位於共同根目錄下的多個 Repo。

## 快速開始

1. 從 VS Code 擴充功能面板的「從 VSIX 安裝」選擇安裝檔，開啟信任的專案根目錄。
2. 在左側 Harness 點「安裝或更新專案 Skill」。它會在目前專案建立 `.agents/skills/harness`，保留其他 Skill。需要 Python 3.11 至 3.14。可在設定中指定 `harness.pythonPath`。
3. 在此專案開啟新的 Codex 對話，輸入 `$harness 重送訂單會建立兩筆資料，請先交付修正計畫`。若已有工作，可選「複製 Codex 接續指令」並貼到對話。
4. 在側欄展開工作，查詢階段、驗證規格或開啟計畫書。要修改產品時，明確告訴 Codex「請依這版計畫實作」。

自然語言探索、決策訪談和獨立審查由支援 Skills 的 Agent 執行。擴充套件提供本機檔案及驗證工具，不內建模型服務。若同時安裝舊版 verify-requirements，請使用 `$harness` 指定入口。

## 不使用 Agent 體驗驗證

在空白練習專案選「建立兩倉調撥範例」，展開 `transfer-demo`，檢閱 verification 下的 Python 檔案，再選「執行規格驗證並產生計畫」。首次驗證會在 `.verify-requirements/.venv` 安裝鎖定的 uv、Z3、Hypothesis 及 CrossHair，需要可用套件來源。結果見 Harness 輸出頻道和 `docs/specs/transfer-demo/PLAN.md`。三引擎通過後，草稿仍待審查。

## 工作與驗證

單純建立工作會產生空白帳本及計畫輸入，先由 Agent 依實際需求補齊。計畫審查完成後進入 READY。產品測試只在實作已開工後可用，會執行計畫內的程式，請先檢閱。編輯器未儲存內容不會進入快照。若來源或規格變更，先查狀態並重審受影響的部分。

查看已安裝的 `.agents/skills/harness/references/workflow.md` 可取得命令、審查與交接格式。預設不提交、推送或部署。
