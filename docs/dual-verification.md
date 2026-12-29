# Harness 與 Verify Code Logic 四階段離線驗證報告

> [後續 AI 補驗結果](dual-verification-ai.md)已納入 24 場盲測與 Harness 同版實機證據。[2.3.11 修正與重驗](verify-code-logic-2.3.11.md)另行列出新版結果。下文保留原離線批次的判定。

2026-12-29 · Harness 8.0.1 候選版 · verify-code-logic 2.3.10 · 第 2 版評分規則

**四階段自動化檢查 24/24 通過，整體驗收仍為 `UNVERIFIED`。** 九項門檻中八項達標。G09 仍缺 Verify Code Logic 的 35 項對話相關證據，以及 Harness 的 3 項獨立審查和介面操作證據。

本次沿用原始收據，依自動化與 AI 驗證範圍重新計分。原本的上手觀察項目已移出分母。R02 通過的依據是第 06、11 階段的隔離重跑，兩次執行代號不同。R07 依測試確認系統會拒絕空泛審查及過期紀錄。舊版報告保存在原離線包中，重新計分未新增產品或模型觀測。

[逐項判定與推翻條件](dual-verification/stages.csv) · [九項門檻](dual-verification/thresholds.csv) · [每筆輸入及兩輪輸出](dual-verification/pairs.csv) · [機器可讀摘要](dual-verification/metrics.json) · [查驗和重跑方法](../benchmarks/dual_verification/README.md)

## 四階段結果

| 階段 | 結果 | 這次核對了什麼 |
|---|---:|---|
| A　固定基準 | 4/4 | 發行包對原始碼、兩套參考算法、反例集合、需求分母和否證條件 |
| V　驗證 verify-code-logic | 8/8 | 正例、已知錯誤、無核定規則、缺介面、重放、來源變更、中斷續作、修改授權 |
| H　驗證 Harness | 8/8 | 需求追溯、階段關卡、錯誤檢出、證據、撤銷、復原、安裝與命令列 |
| X　交叉驗證及反向測試 | 4/4 | 同一輸入對照外部預期、直接執行與 VCL 實測，逐筆核對反例及復原，再破壞評分資料 |

[基準規格](../benchmarks/dual_verification/contract.json) 及 [輸入指紋](../benchmarks/dual_verification/baseline.json) 固定四個有限輸入域。兩個發行包分別與 156 個 Harness 檔案、74 個 VCL 檔案逐一相符。固定基準的正規化 SHA-256 為 `4535c373b3627d93a43fc799a6ff33c484a46b5e9ae50a23e37edd187be3ec5b`。這是同一團隊設計的獨立計算及執行路徑，沒有第三方簽章。姓名實測、調撥補測和讀者防護是額外檢查，未加入原來的 1,376 筆分母。

## 兩輪發生了什麼

每輪基準有裝箱 128 筆、收貨 192 筆、調撥 72 筆及驗收狀態 36 筆，共 428 筆。加入八個只改一處的故障版本後，每輪有 1,376 個「版本、輸入」配對。兩輪分開啟動，逐筆結果一致。92 個保留裝箱輸入已包含在 128 筆內。兩輪使用同一組固定案例，重跑不增加獨立樣本數。

| 注錯類型 | 各版本應出錯的筆數 | 每輪檢出 | 可推翻結果的情形 |
|---|---:|---:|---|
| 裝箱無條件捨去、整除多一箱、僅 97 件時少一箱 | 109、19、1 | 129/129 | 漏掉 97 件或誤報其他輸入 |
| 同編號重複入庫、不同編號被合併 | 48、144 | 192/192 | 同編號和不同編號的差異集合被對調 |
| 等額調撥被拒、調出後漏入帳 | 9、27 | 36/36 | 任一餘額或預定反例不符 |
| 必要觀測缺失仍放行 | 3 | 3/3 | 缺證且其他條件成功時錯判為通過 |

兩輪各有 **360 筆真陽性、1,016 筆真陰性、0 筆漏報、0 筆誤報**。無差異輸入包括原始版本和故障版本中不受影響的輸入。每個差異都要有相同的第二次實測與對應反例，並核對實際輸入集合。下表的實測欄顯示兩條路徑都得到的值。

| 觸發條件 | 預期 | 第一輪 | 第二輪 |
|---|---|---|---|
| 期初 5 件、兩次各 3 件、同編號 | 8 件，入庫 1 次 | 8 件，1 次 | 8 件，1 次 |
| 同條件、不同編號 | 11 件，入庫 2 次 | 11 件，2 次 | 11 件，2 次 |
| 注錯版 `spike_box`，97 件，每箱 7 件 | 14 箱 | 13 箱，重測 13 箱 | 13 箱，重測 13 箱 |
| 原調撥範本，甲 5 件、乙 2 件，轉 5 件 | 甲 0 件、乙 7 件 | 0、7 件 | 0、7 件 |

第三列是故意製造的錯誤。這些反例不能當作兩個發行包的實際缺陷。另把相同的 97 件差異移除規則依據，VCL 兩輪皆保留 `QUESTION`。另行移除產品介面後，兩輪各 128 筆無實測值，預檢和重放皆為 `UNVERIFIED`。這兩個負對照未計入分類分母。

[診斷與重放明細](dual-verification/diagnostics.csv) 記錄了刻意的非零退出。每輪 14 個檢查，其中 8 個注錯版本被 `CONFIRMED`，3 個基準檢查 `MATCH`，1 個調撥範本只標 `GAP`，另有規則缺失及產品缺失兩個對照。`GAP` 可與其他狀態同時出現，狀態數不能相加當作案例數。暫存來源變動時狀態查詢拒收，復原後恢復原判定。兩輪最初的術語表均為草稿，另核對 12 個技術名稱後才記為就緒，未核准業務規則。

### 兩個需保留的差異

* **調撥測試防護**。原始抽出範本沒有在測試帳本連結可執行斷言，72 筆行為一致仍留下 `GAP`。在另一份副本增加[三個實際測試](../benchmarks/dual_verification/adapters/test_transfer.py.txt)，原始與復原各通過 3 項。等額拒絕使 1 項失敗，漏入帳使 2 項失敗。兩輪補測皆取得 `MATCH` 及 `REPRODUCED`，各 72 筆。兩種紀錄分開保存，沒有修改發行包。
* **會員姓名**。VCL 的 TypeScript 練習以 0 至 101 個英文字母各測兩次。長度 50 時兩輪皆回傳 `200`、各寫入 1 筆。長度 51 至 100 時前端上限允許，SQLite 拒絕，兩輪皆回傳 `409`、寫入 0 筆。101 字時兩輪皆回傳 `422`、寫入 0 筆。依既有決定保留 `QUESTION`。這與 Harness 的 20 筆會員練習是不同專案。

## 仍缺哪些自動化與 AI 證據

| 清單 | 這次通過 | 缺證及限制 |
|---|---:|---|
| [VCL 的 91 項判準](dual-verification/verifier.csv) | 56/91 | 功能 43/43，上手 3/12，計畫 10/12，本版對話 0/24。缺 UX01、03、04、05、07 至 11，P08、P11 及 24 場對話收據 |
| [Harness 的 12 項要求](dual-verification/harness.csv) | 9/12 | R03 缺同版獨立 AI 審查的宿主紀錄，R05 缺同一工作在 CLI、繁中報告和 VS Code 的逐欄比對，R10 缺同版 VS Code 與 Codex 操作紀錄 |
| [Harness 命令列上手](dual-verification/ux.csv) | 12/12 路徑 | 每輪 32 次呼叫，兩輪的判定與操作順序一致 |

這些清單用不同角度檢查部分相同的行為，請勿相加。本輪未開新付費對話，2.3.7 盲測成績只留在該版。模擬審查僅能驗證流程，無法證明已由獨立 AI 完成審查。本次沒有更動先前全案 3,569 個目標的判定。

[Harness 原生清單](dual-verification/native.csv) 共 371 項。Windows 通過 369 項、略過 2 項，相同 ZIP 在 Linux 補驗 2 項都通過。另有 11 階段 × 6 組對照、13 情境 × 4 個關卡、11 個來源變異、14 個驗證器故障及第 06、11 階段完整重放。每輪各核對 46 個入口案例，8.0.0 的 20 處差異在 8.0.1 都未再出現。這些證據僅適用於封包中的執行紀錄。

評分程式從[原始實驗規格](../benchmarks/dual_verification/contract.json)讀取固定輸入，按[現行階段清單](../benchmarks/dual_verification/assess.py)與[驗收判準](../benchmarks/dual_verification/reporting.py)重算。只有對應的同版紀錄可計分，其他版本或其他批次的結果分開保存。

## 如何重算或推翻

[乾淨副本與嚴格模式的實測紀錄](dual-verification-checks.json) · [離線包產生程式](../tests/dual_verification/package.py)

目前 2.3.11 的工作區請執行 `python -I -B -X utf8 tests/dual_verification/replay_2310.py offline`，以原版程式核對封存資料。

在 2.3.10 工作區或解壓後的查驗包根目錄執行以下命令。原始收據完整時應得到 `integrity=VERIFIED` 和 `integrated=UNVERIFIED`。若要求所有條件通過，附加 `--require-all`，本次應退出 `2`。

```powershell
python -I -B -X utf8 benchmarks/dual_verification/bench.py verify --anchor 59258f4de6383ade8a9bf62ddda00f6d38f3bc85a603d206e194f225794115cf
python -I -B -X utf8 tests/dual_verification/test_dual.py
```

[原始 VCL 回歸封包](dual-verification/verifier.zip) · [Harness 分組紀錄](dual-verification/harness-raw/run.json) · [兩輪可重算觀測](dual-verification/observations.json) · [20 個指定拒收條件](dual-verification/controls.json) · [檔案清單](dual-verification/manifest.json) · [16 項自測](../tests/dual_verification/test_dual.py)

查驗者可挑選 `pairs.csv` 中任一列，從 `input` 依原規則手算，再查 `direct1/2` 與 `vcl1/2`。`repeat1/2` 是反例的額外重測，無差異時為 `null`。任一筆輸入、預期、實測或反例集合不符，都能推翻相關結論。自測會在臨時副本刪檔、改表、替換清單、偽造通過，並檢查是否確實拒收。參考算法、測試資料和評分器共用部分定義，仍可能共同理解錯需求。所有結論僅適用於列出的版本、案例與觀測條件。
