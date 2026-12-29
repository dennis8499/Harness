# Harness 7.0.2 與 Verify Code Logic 2.3.1 驗證紀錄

本版涵蓋初次審查的 23 項問題與後續兩輪複查各 12 項問題。舊版 ZIP、VSIX 和原始盲測回答均保留。新版安裝包在本機建置，尚未對外發布。

## 第二次複查的 12 項修正

本輪在 [Harness](../skills/harness/tests/test_v7.py) 加入 3 項測試，在 [Verify Code Logic](../tests/verify_code_logic/test_review.py) 加入 10 項。第 7 項含兩個方向的測試，分別檢查實際回傳與丟棄的結果。

| 編號 | 優先度 | 回歸情境與判定 |
| --- | --- | --- |
| 1 | P1 | 討論實作方式、估算修復工時、詢問建議及分析修正前後的差異均不取得開工授權。 |
| 2 | P1 | 同一行的條件為假、布林運算短路時，略過的變數讀取無法取得斷言證據。 |
| 3 | P1 | 標準斷言的位置參數訊息、`msg=` 與 Python `assert` 的錯誤訊息不計為測試判定。涵蓋先存入變數及直接在訊息中呼叫函式兩種寫法。 |
| 4 | P2 | 從歷史報告找回同名多載與各自的檢查對應。保留兩個多載可以完成，刪除一個會要求恢復範圍。 |
| 5 | P2 | 同批舊核准反例只有一筆缺少證據，另一筆仍能重驗。補回證據後可再次移轉。 |
| 6 | P2 | 只增加輸入、空白建構參數或關鍵字參數不會阻斷重播。更改實際傳入值仍會阻斷。 |
| 7 | P2 | 輔助函式把產品結果存入區域變數後直接回傳給外層斷言，可以抓到變異。未回傳的結果無法取得證據。 |
| 8 | P2 | 變長參數中的替身可單獨比對呼叫次數，錯誤次數不能通過。需比對容器內容時仍檢查前後值。 |
| 9 | P2 | 經套件 `__init__.py` 及別名重新匯出的抽象類別可找到具體實作。無關的同名類別不算。 |
| 10 | P2 | CommonJS 測試可載入測試目錄內的 `.mjs` 輔助檔，原版通過，變異版失敗。 |
| 11 | P2 | 可引用附件、行內檔名和完整技能路徑。只出現在行內程式碼的動詞不能授權。 |
| 12 | P3 | 指定 C# 運算式方法時，含分號和省略分號的斷言均能定位，仍排除相鄰方法。 |

### 第二次複查後的實測結果

2026-12-27 執行本機測試。各環境會重複執行部分案例，以下分開列出。

| 驗證項目 | 本輪結果 |
| --- | --- |
| Harness 7.0.2 封裝 | Linux Python 3.11.18、3.14.11 各通過 297/297 項。Windows Python 3.11.9、3.14.7 各通過 295 項，略過的 POSIX 權限與符號連結兩項均在 Linux 通過。上述四個環境各核對 52 組關卡。 |
| Harness 相容性 | Windows Python 3.12.15、3.13.16 和 Linux Python 3.12.16、3.13.18 各通過 9 項。 |
| Verify Code Logic 2.3.1 | 最終版在 Windows Python 3.14.7 通過 134/134 項，涵蓋 Docker 三引擎、1,225 個函式的規模測試、斷點復原與變異檢查。另通過 18 個 C# 案例，竄改 DLL 的反向檢查也成功攔截。 |
| Python 斷言追蹤 | 3.11.9、3.12.15、3.13.16、3.14.7 各通過 9 個獨立探測案例。直接呼叫、區域變數、輔助函式、同一行的條件、短路與錯誤訊息均符合預期。 |
| 跨版重播 | 先用 2.3.0 ZIP 建立合成專案並核准修正，再用 2.3.1 ZIP 在同一工作目錄重播。7 個反例與 2 個對照的整組結果為 `MATCH`，續跑達 `COMPLETED`。 |
| Verify Requirements | Windows 56 項通過，略過 1 項 POSIX 權限測試。Linux 3.12 與 3.13 的安裝測試各 18 項全過，含該權限測試。 |
| 整合與歷史回放 | 頂層 46 項、離線模型評測 15 項、Node 指令與執行器 10 項全數通過。規劃復原及兩批審查編號核對均通過，分別涵蓋 126/126 與 958/958 筆。 |
| 交付範例 | 會員 36 項、轉帳 5 項、重送 2 項、通知 37 項的範例各達 `COMPLETE`。略過回滾斷言及未經審查的通知變更均遭阻擋。 |
| 實際編輯器 | 以獨立設定檔安裝 VSIX，VS Code 1.151.1 的受限工作區註冊 0 個指令。信任工作區有 38 個指令，前端、後端、資料庫三層契約均通過，並確認產生 19 個會員情境。 |
| 瀏覽器 | Chrome 159 與 Edge 159 在本機測試站送出相同會員表單。100 字名稱回傳 HTTP 200，寫入 1 次。無效名稱回傳 HTTP 422，寫入 0 次。兩例都核對 SQLite 回讀結果。 |
| 七層驗證試點 | 會員與重送各 8 筆讀值，共 160 筆離線紀錄，計分的 60 筆全部判定正確。破壞後的 CASE-02、08、15 副本依序在靜態、證據與配對檢查停止。 |
| 發行檔 | 49 個 Harness 發行檔通過校驗，ZIP 和 VSIX 內 142 個技能檔案與工作樹一致。獨立技能 5 個歷史 ZIP 校驗通過，新 ZIP 的 74 個檔案與工作樹一致。全新安裝、2.2 升級備份、重複安裝、自訂檔案保護、暫停續跑與重播均通過。 |

Linux 第一次建立測試副本時，範例 ZIP 尚未更新，導致最後的交付範例檢查失敗。核對摘要後，以本輪技能和範例 ZIP 重建副本。Linux 3.11、3.14 重新執行完整封裝流程，與 Windows 3.11、3.14 均通過歷史工作回放及交付範例檢查。共核對 561 個文件連結。

升級請保留 `iteration.sqlite3` 與 `full/`。缺少原始證據的個別反例維持 `UNVERIFIED`，同批有證據的案例仍會重驗。補回資料後可以再試。

本輪變更的 Python 檔案經 Ruff 的 F、E9 規則檢查，唯一提示是 `skills/harness/scripts/intake.py` 第 9 行未使用的 `sys` 匯入。與 Git 基準版本比較後確認為既有提示。

## 第一次複查的 12 項修正

| 編號 | 優先度 | 回歸情境與判定 |
| --- | --- | --- |
| 1 | P1 | 即使有執行模式前綴，估算實作工時、評估成本、分析風險或討論方式仍保留在規劃階段。 |
| 2 | P1 | 只修改 Python 常數模組會重驗直接匯入、相對匯入及間接相依的函式。獨立函式仍沿用原結果。 |
| 3 | P1 | 在鎖檔的 wheels 或 sdist 指定私人主機、相似網域或本機路徑時，停止以預設索引安裝同名套件。 |
| 4 | P2 | 重播的執行器與原版不同時，在呼叫產品前停止。有無補驗清單均檢查。 |
| 5 | P2 | 2.3.0 舊核准資料從當時全案報告補回呼叫設定與控制組，原始證據缺失時保留未驗證狀態。 |
| 6 | P2 | 暫停時更新工具版本會另開執行目錄。準備環境變動時，定向觀測也會重跑。 |
| 7 | P2 | 同批的控制組失去適用的替身時，仍能重現另一筆有效反例。 |
| 8 | P2 | 核對類別繼承及方法簽章，涵蓋間接繼承與相對匯入別名。無關類別的同名方法無法補足缺少的實作。 |
| 9 | P2 | 先把函式結果存入區域變數，再執行斷言，可偵測運算子變異。未用的結果、被覆寫的變數與未執行的斷言不計入。 |
| 10 | P2 | 驗證過程中輸入變更，撤回本次情境，避免將舊輸出標記為已驗證。 |
| 11 | P2 | 發布中斷後可在有無情境輸出的結果間重試。連續中斷仍保留來源指紋，有人工修改時停止覆寫。 |
| 12 | P3 | 暫停報告中的證據索引可從報告位置找到同一輪的資料庫及環境檔。 |

實際跨版測試使用 2.3.0 ZIP 執行合成專案並核准修正，接著在同一工作目錄使用 2.3.1 ZIP。三筆原反例與一筆控制組均重播為 `MATCH`，`cycle --resume` 回報 `COMPLETED`。

### 第一次複查後的實測結果

2026-12-27 新增 13 項回歸測試，Harness 3 項，Verify Code Logic 10 項。各環境有重複案例，數量分列。

| 項目 | 本輪結果 |
| --- | --- |
| Harness 7.0.2 | Windows Python 3.14.7 執行 294 項，通過 292 項，略過 2 項。52 組關卡、歷史工作與交付範例均符合預期。 |
| 跨平台 | Windows Python 3.12.15、3.13.16 相容性測試各 9 項通過。Linux Python 3.11、3.14 使用非特權帳號離線執行，各通過 22 項，包含 Windows 略過的兩項。 |
| Verify Code Logic 2.3.1 | 完整測試 124 項全數通過，包含工具版本、套件映像變更與中斷復原。另通過 18 個 C# 案例。 |
| Verify Requirements | Windows 56 項通過，略過的 1 項權限測試已在 Linux 通過。 |
| 整合與範例 | 頂層 46 項、模型離線重播 15 項、VS Code 擴充套件的 Node 測試 10 項全數通過。會員、轉帳、重送及通知範例均達 `COMPLETE`。 |
| 封裝 | 49 個 Harness 發行檔校驗通過，ZIP 與 VSIX 中 142 個技能檔案與原始碼一致。獨立技能的 5 個歷史封裝校驗通過，最新 ZIP 的 74 個檔案與工作樹一致。空目錄安裝、升級備份、修改保護與重播均通過。 |

Windows 3.14.7 首輪在巢狀環境執行 `ensurepip` 時失敗。縮短該程序的暫存路徑後，使用相同 ZIP 重跑完整流程通過，未變更系統設定。本輪 Linux 執行指定回歸案例，實際 VS Code 視窗、瀏覽器與七層驗證試點的結果見下方初次修補紀錄。

升級時請保留工作目錄的 `iteration.sqlite3` 與 `full/`。舊核准資料缺少可核對的原始報告時，該筆結果維持 `UNVERIFIED`。

## 初次審查的 23 項修正

| 編號 | 驗證情境 | 修正後的行為 |
| --- | --- | --- |
| 1 | 行內程式碼中的指令與正文中的討論同時出現 | 僅正文的明確實作指令可授權，仍會辨認暫緩和草稿要求。 |
| 2 | 僅改變測試讀取的資料檔 | 重新執行測試及變異檢查，保留仍適用的程式路徑。 |
| 3 | 兩個同名多載只有一個有獨立模型 | 分別計算涵蓋情形，移除另一個實作時要求恢復範圍。 |
| 4 | 反例繼承的建構子或關鍵字參數改變 | 核對原始呼叫設定，條件不同時標記未驗證。 |
| 5 | 參數對應或具體預期改變 | 逐項核對原核准的反例與控制組，避免改寫判定標準。 |
| 6 | 固定參數與可變參數內的容器都被修改 | 保留原來的分組，觀測呼叫後兩處的變化。 |
| 7 | 鎖檔指定 Git、私有索引或本機來源 | 標記無法重現，避免從預設索引安裝同名套件。 |
| 8 | 同一路徑的外部輸入清單有新案例 | 把清單內容摘要納入版本，執行新一輪。 |
| 9 | 另一輪全案驗證使用不同界限 | 核對執行編號及分析設定，避免誤用最新報告。 |
| 10 | 合併安裝衝突，逐一安裝都成功 | 保留合併失敗紀錄，環境仍須處理。 |
| 11 | 專案僅含 JavaScript、Java、C# | 逐一檢查所需的離線映像。 |
| 12 | 生成的測試在綁定參數時得到預期的例外類型 | 僅產品呼叫階段的例外可滿足規則。 |
| 13 | 目前規則沒有核准時的副作用觀測 | 依核准的規則重播並檢查實際副作用。 |
| 14 | 兩次定向驗證都逾時 | 標記未驗證，避免誤報產品錯誤。 |
| 15 | 兩個替身的同名方法各有多筆回應 | 分開推進回應順序，合計方法呼叫次數。 |
| 16 | Python 測試檔使用 `*_test.py` 或位於 `tests/` | 依清冊執行測試，包含變異檢查。 |
| 17 | CommonJS 測試載入原生 `.mjs` | 保留副檔名，確認基準通過且能偵測變異。 |
| 18 | 暫緩的修正批次重新取得核准 | 核對當輪版本、批次及範圍，保留歷史決議並拒絕重複核准。 |
| 19 | 設計和開發資料尚未建立 | 仍能呈現待驗證狀態和 Gherkin 情境。 |
| 20 | C# 測試方法與輔助方法在同一行 | 依語法樹定位方法本文，避免把相鄰方法的斷言算入。 |
| 21 | VS Code 工作含多個自動檢查 | 紅燈與綠燈可指定單項，取消時不執行，最終驗證跑全部。 |
| 22 | 封存題目所用的技能版本與現版不同 | 核對原版摘要後從歷史封裝讀取題目所需文字，重播封存回答。 |
| 23 | 執行中斷後輸入或決議已變 | 持續驗證會保留先前資料夾，在新目錄重新執行。 |

回歸測試分布在 [Harness](../skills/harness/tests/test_v7.py)、[Verify Code Logic](../tests/verify_code_logic/test_review.py)、[持續驗證](../tests/verify_code_logic/test_cycle.py)、[編輯器](../vscode-extension/test/commands.test.js)和[模型重播](../tests/model_quality/test_quality.py)。

## 初次修補的測試範圍

2026-12-27 在 Windows 主機和 Linux 容器執行 [CI 流程](https://github.com/dennis8499/Harness/blob/22fbcf15ba846ccf36e79a0e13227822c19b9589/.github/workflows/harness-70.yml) 所列的封裝入口。各版本會重複執行相同案例，以下數量依執行環境分列。

| 驗證項目 | 結果 |
| --- | --- |
| Harness 封裝 | Linux Python 3.11.18、3.14.11 各 291 項全數通過。Windows Python 3.11.9、3.14.7 各通過 289 項，略過 2 項 POSIX 測試。52 組關卡、歷史工作與交付範例的結束碼均符合預期。 |
| 語法與跨版一致性 | Windows Python 3.12.15、3.13.16 和 Linux Python 3.12.16、3.13.18 各通過 9 項。 |
| 安裝與清理 | Verify Requirements 在 Windows 通過 56 項，略過 1 項 POSIX 測試。另以 Linux 非特權帳號離線執行 Python 3.11 至 3.14 四版，各 43 項通過，含 Windows 略過的權限與符號連結案例。 |
| 整合測試 | Windows 與 Linux 各通過頂層 46 項、模型評測 15 項和 Node 10 項。實際 VS Code 受限工作區註冊 0 個指令，信任工作區通過三層契約與會員範例。 |
| 瀏覽器 | Chrome 159 與 Edge 159 在本機測試站送出會員表單。合法的 100 字名稱回傳 HTTP 200、寫入 1 次，無效名稱回傳 HTTP 422、寫入 0 次，並核對 SQLite 回讀值。 |
| 獨立技能 | Verify Code Logic 共 114 項測試全數通過，包含 Docker 三引擎、1,225 個函式的規模測試及中斷復原。另通過 18 個 C# 插樁案例、5 份歷史封裝檢查、空目錄安裝、2.2 升級與備份及全案重播。竄改 DLL 遭拒。 |
| 七層驗證試點 | 會員與重送範例各有 8 筆讀值。40 個樣本、兩組、兩輪共 160 筆離線紀錄。納入判斷的 60 筆均正確。三個故意破壞的副本分別停在靜態、證據及配對檢查。 |
| 發行紀錄 | 49 個 Harness 封裝校驗通過，ZIP 與 VSIX 中 142 個技能檔案和原始碼一致。獨立技能 ZIP 的 73 個檔案也與工作樹一致。舊版升級、備份與復原、Reference 路徑、文件連結均通過。 |

Windows Python 3.11.17 的首次整套測試在建立巢狀虛擬環境時超過系統路徑長度限制。將同一封裝解壓至較短的暫存路徑後，安裝測試 17 項通過，1 項 POSIX 測試在 Linux 補跑。Windows 3.11 的整套封裝流程使用 3.11.9 重跑，未變更系統設定。

另用 Ruff 的 F 與 E9 規則比較變更前後的 Python 檔案，沒有新增診斷。既有 3 則提示為 intake.py 未使用的 sys 匯入，以及 test_verification_policy.py 兩處迴圈變數遮蔽 patch 匯入。

試點的 16 個測試案例採用原始案例的編號、驗收條件及參數。乾淨簽出使用[僅含輸入的副本](../tests/fixtures/verification-policy.json)，正式產生執行紀錄仍需使用該工作的情境檔。試點在加入發行反向檢查前匯出已驗收的範例，另行核對略過回滾斷言與未審查通知皆會被擋下。

模型評測重播了 12 道封存題目，並核對歷史評分。沒有建立新的付費模型工作階段，也未使用外部專案的私人驗收資料。

## 重跑入口

在專案根目錄執行下列指令。封裝矩陣以每個指定的 Python 版本各執行一次。其餘 Python 測試使用已備妥相依套件的環境。獨立技能的整合案例需要 Docker 與對應語言的離線映像。VSIX 測試需要本機的 `code` 指令。瀏覽器測試需要 Node 能載入 `playwright-core`，並安裝 Chrome 與 Edge。

~~~powershell
python -I -B -X utf8 tests/ci_62.py
python -I -B -X utf8 tests/check_reference_paths.py
python -I -B -X utf8 tests/replay_planning_recovery.py
python -I -B -X utf8 tests/replay_review65.py
python -I -B -X utf8 -m unittest discover -s tests -v
python -I -B -X utf8 -m unittest discover -s legacy/verify-requirements/tests -v
python -I -B -X utf8 -m unittest discover -s tests/verify_code_logic -v
python -I -B -X utf8 tests/verify_code_logic/csharp_regression.py
python -I -B -X utf8 tests/verify_code_logic/package_skill.py --check --smoke
python -I -B -X utf8 tests/model_quality/test_quality.py -v
python -I -B -X utf8 tests/verify_release.py
node --test vscode-extension/test/commands.test.js vscode-extension/test/runner.test.js
python -I -B -X utf8 vscode-extension/test/smoke.py --restricted
python -I -B -X utf8 vscode-extension/test/smoke.py
$run = Join-Path $env:TEMP ("harness-check-" + [guid]::NewGuid().ToString("N"))
python -I -B -X utf8 tests/feature_walkthrough.py --browser chrome --out "$run-chrome"
python -I -B -X utf8 tests/feature_walkthrough.py --browser msedge --out "$run-msedge"
python -I -B -X utf8 tests/pilot_verification.py --out "$run-pilot" --exercise
~~~

另見[七層驗證試點](../tests/verification-pilot.md)、[Harness 封裝校驗碼](../dist/SHA256SUMS.txt)及[獨立技能校驗碼](../dist/verify-code-logic-2.3.1.sha256)。
