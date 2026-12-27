# 安全審查後續建議

本次審查發現驗證環境的信任邊界、需求文字遮罩效能，以及參考專案的暫存目錄處理需要改善。Harness 的修正與回歸測試由本專案維護。

## 分享 Reference 前的路徑處理

以 `40730d9` 為基準，將 29 份參考資料中的 90 處個人路徑換成專案相對位置或 `%TEMP%`。庫內檔案使用相對連結。未收錄的 `Test`、`Test2` 和暫存資料只保留定位文字。歷史行號沿用當時的紀錄。提交前可依 [README 的核對步驟](../README.md#重跑測試及打包) 檢查暫存區。

這些資料是去識別化的歷史副本。[Megin 品質紀錄](../Reference/Megin/docs/work/work-20260922-quality-gates/evidence/quality.json) 中有 11 個來源檔的原始摘要與修改前內容吻合，已同步更新其 SHA-256。保留原有快照、測試判定與審查紀錄，未重跑上游測試。

另一份 [工作區驗證紀錄](../Reference/Megin/docs/work/work-20261002-group-workspace-hardening/evidence/quality.json) 中的 `workspace-hardening.log`、`whitespace.log` 在遮蔽前就與所列摘要不符。僅前者含個人路徑，已遮蔽。兩個歷史摘要均保留原值，這兩份日誌不可當成已核實的原始輸出。

## P2 維護與更新

每月及準備發行時查閱上游發行紀錄。發現安全更新時提早複核。用同一份變更更新正式流程與範本，審閱差異後重跑測試。

| GitHub Action | 對照版本 | 已核對的提交 |
| --- | --- | --- |
| actions/checkout | [v4.4.0](https://github.com/actions/checkout/releases/tag/v4.4.0) | `11d5960a326750d5838078e36cf38b85af677262` |
| actions/setup-python | [v5.6.0](https://github.com/actions/setup-python/releases/tag/v5.6.0) | `a26af69be951a213d495a4c3e4e4022e16d87065` |
| actions/setup-node | [v4.4.0](https://github.com/actions/setup-node/releases/tag/v4.4.0) | `49933ea5288caeca8642d1e84afbd3f7d6820020` |

1. 用 `git ls-remote --tags` 比對官方倉庫的完整版本標籤與發行頁。若標籤含註解，使用解除標籤後的提交。檢查上游差異、執行環境和權限後，同步更新 `.github/workflows/`、`docs/ci-gate-v*.yml` 的完整 SHA、版本註解及上表。執行 `python -I -B -X utf8 tests/test_release_integrity.py -v`。
2. 升級 uv 前先查核 [PyPI 版本清單](https://pypi.org/pypi/uv/0.13.1/json) 的檔名、SHA-256 與支援平台，排除撤回檔及原始碼包。同步更新 Harness 和 Verify Requirements 的 `uv-bootstrap.lock`、`UV_VERSION`、`UV_LOCK_SHA256` 和安裝說明。核准清單不在使用者安裝時從網路產生。依 [pip 的雜湊檢查方式](https://pip.pypa.io/en/stable/topics/secure-installs/) 在空白環境驗證安裝及拒收內容不符的副本，重跑兩套 `test_bootstrap.py`。
3. 編輯器回歸測試涵蓋未信任工作區及預覽後失去信任。用 `python -I -B -X utf8 vscode-extension/test/smoke.py --restricted` 在啟用[工作區信任](https://code.visualstudio.com/api/extension-guides/workspace-trust)的獨立設定檔核對實際 VSIX。信任狀態必須為假，Harness 命令數必須是零。
4. 按[儲存與保留規則](../skills/harness/references/maintenance.md)檢視容量，只有明確核准的過期項目才能移除。測試只用拋棄式專案和快取。

## WorkflowKit 上游建議

審查範圍包含 `Reference/WorkflowKit/brainstorming/scripts/start-server.sh`。該腳本保留原狀，建議由上游維護者處理暫存目錄的安全建立。

- 使用系統提供的安全暫存目錄建立方式，讓每次啟動取得獨立且僅目前使用者可存取的目錄。
- 建立失敗時停止啟動並提供清楚的錯誤訊息。清理時僅處理由本次程序建立的目錄。
- 加入並行啟動、目錄已存在、權限不足及正常清理的回歸測試，並確認支援平台的行為。

上游修正發布後，再評估是否更新參考版本。此建議尚未由上游驗證。
