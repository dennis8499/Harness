# Verify Code Logic 2.0.0 驗證紀錄

2026-12-24 在 Windows 上驗收[獨立安裝包](../dist/verify-code-logic-2.0.0.zip)及[技能原始碼](../skills/verify-code-logic/SKILL.md)。以下結果取自合成案例，不能推算其他專案的覆蓋率。

- 39 項程式測試通過，涵蓋 21 項全案測試及原有 18 項回歸測試。另有 13 項技能對話檢查通過。
- ZIP 在儲存庫外解壓至暫存位置，安裝後逐檔比對。1.0 的 scan、run、status、replay 和 2.0 的 full、coverage、replay --full 都通過。另以 Docker 重放折扣函式的 22 筆輸入，結果及路徑一致。
- [安裝包 SHA-256](../dist/verify-code-logic-2.0.0.sha256) 為 `11460dcf3568d4d4bf1d12927fd1cb915cee56b32a6d2151d6b30990ed507c74`。

## 四組語言的驗收專案

[範例](../skills/verify-code-logic/assets/full)包含 C#、Java、Python、TypeScript 和 JavaScript。只提供七條[核定商業規則](../skills/verify-code-logic/assets/full/verify-logic.json)與一項 Python 測試。沒有提供要查哪些函式的清單、路徑、驗證帳或手寫模型。

會員消費 **100 元** 時，核定規則要求 **90 元**，折扣函式和結帳入口都回傳 **91 元**。在兩份未插入追蹤碼的乾淨副本重跑後，兩個入口仍回傳 91 元。這是同一個錯誤在兩處的觀測。完整驗證預期回傳結束碼 1。

| 項目 | 實測 | 如何判讀 |
|---|---:|---|
| 函式 | 7 / 7 | 實際進入函式 |
| 分支 | 16 / 16 | 觀測到條件的各個結果 |
| 函式路徑 | 16 / 16 | 逐條比對分支順序 |
| 跨函式流程 | 5 / 5 | 同一次執行中的巢狀呼叫與返回順序一致 |
| 核定規則 | 7 / 7 | 每條至少比對過一次 |
| 有商業預期可核對的路徑 | 16 / 16 | 每條至少有一筆實測可核對，包含有反例的路徑 |
| 指定測試辨識變異 | 0 / 1 | 將門檻由大於 99 改成大於等於 99，原測試未發現會員 99 元的行為變化 |

Z3 在限定型別及模型範圍內取得 4 筆路徑與規則的證明，分別來自 Rate 和 discount。Charge 的規則只涵蓋 100,000 件以下，超過時仍有未驗證的輸入。六個函式沒有可用的對應測試，另一個測試未辨識變異。報告同時保留已確認錯誤、未驗證及測試缺口。

另用獨立案例測試三種邊界。

- 若兩條路徑都執行過，核定預期只適用其中一條，結構路徑為 2 / 2，商業預期為 1 / 2。
- 缺少規格時，文件線索可提出重送假設。初始 5 件，同編號兩次收貨各 3 件，實測 11 件、寫入兩次。只有核定同編號只計一次後，才按 8 件、一次寫入確認差異。
- 在兩個禁止外網的容器間，TypeScript 的 fetch 透過回環介面呼叫 Python 的 /price。輸入 1、0 分別回傳 5、0，呼叫序列包含後端處理函式。

## Agent 設定與直接執行的比較

[比較腳本](../tests/verify_code_logic/benchmark_full.py)對每個模型各問一次啟用技能及未啟用的合成問題。核對五項設定，包含命令、實測環境、迴圈界限、遞迴界限與缺少規則時的分類。初版入口未明列兩個界限，補上後重測。

| 模型 | 未啟用技能 | 調整前 | 調整後 |
|---|---:|---:|---:|
| gpt-6.3-astra | 1 / 5 | 3 / 5 | 5 / 5 |
| gpt-6.2-sol | 1 / 5 | 3 / 5 | 5 / 5 |
| gpt-6.1-terra | 0 / 5 | 3 / 5 | 5 / 5 |

腳本只接受預設設定，禁止直接執行模型文字。先由 CLI 獨立執行，再依三個模型通過檢查的設定各執行一次。輸入相同時，比較完整的函式識別碼與分支、排序後的路徑及其狀態、七項覆蓋計數。分析範圍由解析器和命令決定。這項試驗只測一個工作區和一種提問，沒有評量模型能否自行推斷正確的商業需求。

[四次執行的比對結果](verify-code-logic-v2-comparison.json)一致。合成專案版本為 `1c7e4f9745f93769538494042a1a2e5d90d432d3b2af78ec232b07923e4218a4`，用於比較的資料摘要為 `27e062a610bb978800a11c95fbc37742db45a90940cd5adbca26bfa1d5df4fc0`。未啟用技能的對照只計算設定分數。

## 重跑方法

從儲存庫根目錄執行。主機使用 Python 3.14.7、.NET SDK 11.0.101（含 .NET 10 目標套件）、JDK 21.0.13.1、Node.js 24.21.0、Docker 29.10.2。請先依[環境及映像清單](../skills/verify-code-logic/references/full.md)準備執行環境。單元測試為受控的合成資料，部分轉接程式在本機暫存副本測試。套件驗收的全案模式和模型比較使用 Docker。

~~~powershell
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -v
python -I -B -X utf8 tests/test_skill_dialogue.py -q
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check --smoke
~~~

跨容器驗收可獨立執行。模型比較是選用測試，首次執行需要已登入的 CLI 及模型配額，再跑相同版本與題目會沿用模型回覆並重新執行驗證。

~~~powershell
$env:VLC_TEST_EXECUTOR = 'docker'
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -p test_full.py -k test_js_to_python_loopback -v
python -I -B -X utf8 tests/verify_code_logic/benchmark_full.py --live --out "$HOME/.verify-code-logic/benchmark-2.0.0"
~~~

## 適用界限

- 全案從支援的產品原始檔開始，略過測試、建置產物、相依套件、常見機敏檔名與 Git 忽略檔。檢查 inventory.json、coverage.json 中的略過和未解析項目。分母無法包含解析失敗檔案中的未知函式。
- 預設一般迴圈 3 次，遞迴展開 3 層。逾界、逾時、未知或無法還原的執行條件會限制結論。路徑組合仍可能隨分支數快速增長。暫停時的分母不能拿來宣稱全案完成。
- 跨函式以名稱、參數數量與可辨識的路由或事件建立候選連結。動態派送、依賴注入、複雜框架、正式外部服務和並行時序可能需要專用入口。跨語言 HTTP 實測目前驗收的是 JavaScript／TypeScript 到 Python 的明確路由。
- 工具可自動尋找漏驗路徑、產生輸入與提出候選規則。規格缺漏、互相矛盾或無法獨立觀測的副作用，仍需業務決議或額外證據。
