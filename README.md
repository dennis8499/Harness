# Harness

| 想做的事 | 在 Codex 輸入 | 使用指南 |
|---|---|---|
| 規劃需求、修正錯誤或重構 | `$harness 請規劃訂單取消功能` | [Harness 8.0.2](skills/harness/references/release-8.md) |
| 檢查既有程式的商業邏輯 | `$verify-code-logic 驗證這個專案，只診斷` | [Verify Code Logic 2.3.12](skills/verify-code-logic/SKILL.md) |
| 製作離線 HTML 簡報 | `$html-presentation-design 把交接筆記做成簡報` | [簡報技能與範本](skills/html-presentation-design/SKILL.md) |

## 安裝到專案

使用 Python 3.11 至 3.14。在本庫根目錄將 `$target` 換成現有專案路徑，執行需要的安裝指令。前兩個安裝器可加 `--check` 預覽。

```powershell
$target = 'C:\Projects\MyApp'
python -I -B -X utf8 skills/harness/scripts/install.py --target $target
python -I -B -X utf8 skills/verify-code-logic/scripts/install.py --target $target
```

簡報技能請將整個 `skills/html-presentation-design` 複製到目標專案的 `.agents/skills/`。安裝後，在目標專案開啟新的 Codex 對話。

- Harness 新工作會先在第 06 階段交付計畫。確認該版計畫後，用 `$harness apply` 開始實作，用 `$harness status` 查進度。工作記錄在目標專案的 `.harness/specs/`。
- 邏輯驗證預設分批詢問修正決定。只想看報告可加「只診斷」。[執行環境與內建範例](skills/verify-code-logic/references/execution.md)說明 Docker 和重播方式。
- 只在可信任的專案執行已檢閱的測試。初次驗證會依鎖定檔準備環境，詳見 [Python 安裝指南](skills/harness/references/installation.md)。

## 本機開發

本庫的 [writing-for-agents](.agents/skills/writing-for-agents/SKILL.md) 與 [skill-optimizer](.agents/skills/skill-optimizer/SKILL.md) 供維護指引使用。產品技能位於 `skills/`。

### 測試

建議使用 Python 3.14。完整跨語言測試需要 Node.js 24、JDK 21、.NET 10 SDK 與 Docker。以下指令在本庫根目錄執行。

```powershell
$ready = python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-only
if ($LASTEXITCODE -ne 0 -or $ready -notmatch '^READY (.+)$') { throw '驗證環境未就緒' }
$python = $Matches[1]
python -I -B -X utf8 skills/harness/scripts/bootstrap.py --setup-csharp
if ($LASTEXITCODE -ne 0) { throw 'C# 解析器未就緒' }

& $python -I -B -X utf8 -m unittest discover -s skills/harness/tests
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic
& $python -I -B -X utf8 -m unittest discover -s tests
node --test vscode-extension/test/runner.test.js vscode-extension/test/commands.test.js
```

### 建置與驗證

打包 VSIX 需要 npm，建置程式會使用 `@vscode/vsce@3.6.2`。可用 `VSCE_JS` 指定已安裝的 vsce 入口。

```powershell
python -I -B -X utf8 vscode-extension/build.py
python -I -B -X utf8 tests/verify_code_logic/package_skill.py
python -I -B -X utf8 tests/verify_release.py
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check --smoke
```

`dist/` 會產生兩個技能 ZIP、[VS Code 擴充套件](vscode-extension/README.md)的 VSIX 和 SHA-256 校驗檔。建置產物不納入 Git。
