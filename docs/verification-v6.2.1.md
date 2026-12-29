# Harness 6.2.1 發行驗收紀錄

2026-12-24（Asia/Taipei） · [功能地圖與配對評估](p2/README.md) · [6.2.0 驗收紀錄](verification-v6.2.md) · [GitHub Actions 八組矩陣](https://github.com/dennis8499/Harness/actions/runs/51474507036) · [SHA-256 清單](../dist/SHA256SUMS.txt)

**本機與遠端驗收通過。** 6.2.1 套件封裝、歷史相容性、工作流程範例、VSIX 主機和發行內容核對均通過。GitHub Actions 的八組平台與 Python 版本矩陣全數成功，執行於提交 `64ea278f418762a714de69277b32d28bc8d48a9c`。

**驗收重點**　開工指示辨識接受 `@skills/harness/` 技能路徑，並保留完整指示文字。16 個回歸案例涵蓋直接實作請求、提問與延後用語、僅規劃內容、引號中的描述，以及相似技能路徑。計畫文字、附件內文字及無關技能路徑不會觸發實作流程。

**執行結果**

| 項目 | 結果 |
|---|---|
| Harness Skill 套件 | 17 個測試模組，233 項測試中 231 項通過，2 項因 Windows 不支援 POSIX 權限與本機符號連結而略過 |
| 開工指示回歸案例 | 16/16 通過 |
| 對話測試 | 13/13 通過 |
| VS Code 命令與執行器 | Node 9/9 通過 |
| 範例關卡與發布範例 | `tests/check_gate_example.py` 及 `tests/release_examples.py` 通過 |
| VSIX 實機主機 | VS Code 1.151.1 載入成功，34 個命令，結果 `ok: true` |
| 發行核對 | 31 個封裝與摘要、116 個 Skill 檔案核對；舊版範例使用配對的 6.2.0 工具重新驗證 |

完整測試入口見[發行核對程式](../tests/verify_release.py)、[CI 工作流程](https://github.com/dennis8499/Harness/blob/22fbcf15ba846ccf36e79a0e13227822c19b9589/.github/workflows/harness-62.yml)與[開工指示測試](../skills/harness/tests/test_start_instruction.py)。P2 功能地圖和配對實測資料見[評估文件](p2/README.md)。

## 發行檔案

| 檔案 | SHA-256 |
|---|---|
| `harness-workflow-6.2.1.vsix` | `0423ce1c161d50c1a55ca0823343063c7e7b01cd71072fc83ba9d7b3ffd71f68` |
| `harness-skill-6.2.1.zip` | `df3c3d0c4458858c753332f787e1f2eb88a4830f9024f985faf232f909271c5c` |
| `harness-example-6.2.1.zip` | `bf4d17521c787858010187c5150276e784678d037be116f82edf6a59a46871c1` |

八組 CI 涵蓋 Windows 與 Ubuntu 的 Python 3.11、3.12、3.13、3.14；每組均由發行 ZIP 重建環境並執行完整關卡。
