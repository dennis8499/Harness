# Harness 6.3.0 發行驗證

2026-12-24 在 Windows 本機建置。版本沿用 v6 工作格式。6.2 及更早的工作請保留原工具、審查紀錄和本機基準。使用 6.3 時，另建工作補齊代表情境與架構後重新驗證。

## 本版變更

- [PLAN.md](example-v6.3/PLAN.md) 先列代表情境與預期結果，再展開 C1 系統情境、C2 容器與 C3 元件。四項檢查及審查依據都要齊全，才能進入 READY。
- [TRACEABILITY.md](example-v6.3/TRACEABILITY.md) 依 C3 展開 C4 程式符號、行號、變更、直接相依及測試收據。產品版本變更後須重新驗證與審查。
- VS Code 在預檢失敗時優先顯示阻擋原因。完整欄位和審查要求見[情境與架構規格](../skills/harness/references/architecture.md)。

## 發行檔

| 下載 | 位元組 | SHA-256 |
| --- | ---: | --- |
| [VS Code 擴充套件](../dist/harness-workflow-6.3.0.vsix) | 401,589 | `2cfbdf5c63a71a3b1fc365d07bbb8673d1ff2b93d66c4f6db03557877a0a263f` |
| [獨立 Skill](../dist/harness-skill-6.3.0.zip) | 376,963 | `5c5f2d2533cae88397128659b696f402171a9f1ac7e0e08946c50f09d1bf8335` |
| [五組練習與參考實作](../dist/harness-example-6.3.0.zip) | 255,860 | `1c79c02d5c0807d06a0f4490205cf7a2ed8ec13fe7d008c848db1ff5f0012073` |

[完整校驗清單](../dist/SHA256SUMS.txt) 保留前 31 份封裝的摘要。獨立 Skill ZIP 和 VSIX 中的 120 個 Skill 檔案與本版原始碼逐檔相同。

## 本機驗證結果

| 檢查 | 結果 |
| --- | --- |
| [封裝與升級](../tests/verify_release.py) | 34 份封裝的摘要與 ZIP 完整性通過，舊版保護、備份、還原、回放與文件連結檢查通過 |
| [交付關卡](../tests/check_gate_example.py) | 52 格關卡矩陣及 CI 範例通過。核對結束碼 0、1、2、3，拒絕過期輸入、無效 JSON、錯誤身分及不一致的判定 |
| VS Code 擴充套件 | VS Code 1.151.1 安裝 6.3.0 成功，確認 34 個命令已註冊。命令與執行器測試 9 項通過 |
| 架構與開工指示 | 24 項測試通過，另有 13 項階段對話與交接測試通過 |
| [練習包](../tests/release_examples.py) | 會員、調撥、重送、通知分別通過 36、5、2、37 項產品測試，另核對[六個詞彙待決事項](language-demo-v6.3.md) |
| 完成範例 | 使用 6.2.0 與 6.3.0 各自的工具、樣本和基準重驗。缺少基準時阻擋，還原後四道關卡都通過 |

會員範例的代表情境與 C1～C3 為 4/4，C4 元件與直接相依為 6/6，承諾實證及產品反例各為 8/8。使回滾斷言失效或加上未審查的通知後，即使一般測試仍然通過，交付也會被阻擋。練習中的授權與審查為合成資料，下載的四個實作練習都停在計畫待審。

命令測試第一次在較深的 Windows 暫存路徑建立 Python 環境失敗，改在較短路徑直接測試解壓後的 VSIX。上述結果來自本機。測試[CI 範例](ci-gate-v6.3.yml)時使用本機發行檔，公開網址需等同版 GitHub Release 上線後才可下載。[跨平台工作流程](https://github.com/dennis8499/Harness/blob/22fbcf15ba846ccf36e79a0e13227822c19b9589/.github/workflows/harness-63.yml)當時可在發行分支或手動觸發。
