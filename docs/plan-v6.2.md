# Harness 6.2 實作計畫

**規劃基準**　Harness 6.1.0，Git `f3e5c5a`。目標為 6.2.0。下列設計已實作，測試結果及限制見[發行驗證紀錄](verification-v6.2.md)。

[驗收案例與發行條件](acceptance-v6.2.md) · [決策模型與驗證結果](specs/harness-62-policy/development-spec.md) · [6.1 實測基準](verification-v6.1.md)

> 使用者原話　「請將 P0 和 P1 納入 Harness 6.2，規劃完整的實作與驗收方案。」

## 1. 版本目標

會員更新成功後多送了一次通知。第一次發現時，團隊把「本操作不可送通知」寫成可以失敗的測試，證明測試能抓到多送，也能接受正確版本。取得共用同意後，下次有人改到同一個處理器，Harness 就要求這次工作重新證明該行為。即使沿用舊測試名稱，舊結果也無法滿足驗收。

| 優先度 | 使用者需要的結果 | 6.2 交付 | 驗收入口 |
|---|---|---|---|
| P0 | 已修正的缺陷有機會在下一次修改時自動被發現 | 回顧逐項處置、共用規則、工作快照、具名測試或靜態限制 | [R 組](acceptance-v6.2.md#regression) |
| P1 | 修改後即可定位錯誤，節省無效的產品測試 | `lint`、測試前自動檢查、未決項目的審查證據 | [S 組](acceptance-v6.2.md#static) |
| P1 | CI 能辨別目前是否達成指定交付階段 | 唯讀 `gate`、四個里程碑、JSON、固定結束碼 | [G 組](acceptance-v6.2.md#gate) |

**保留的邊界**　延續 `.harness/specs/<id>/`、v6 需求帳、計畫審查、逐次實作授權、開工基準、逐段 CHANGE 審查和人工驗收。維持 11 階段。功能地圖、通用 UI 驅動、大規模模型成效評估、自動合併及正式環境操作留待後續。無需資料庫或常駐服務。

### 目前能證明什麼

- [會員負向對照](../tests/release_examples.py#L168)的回滾斷言失效時，36 項一般測試全過，`FAULT-6` 仍能阻擋。另加一段模擬通知時，36 項和 8 個反例仍全過，只有漏審該段 CHANGE 才觸發阻擋。6.2 需在審查之前由通知測試自行失敗。
- [既有宣告辨認](../skills/harness/scripts/glossary.py#L396)使用部分文字模式，實測將 Python 註解當成路由，未辨認 `app.MapPost`。[流程](../skills/harness/scripts/workflow.py#L475)收到全部必要產品收據後才核對實作名稱。
- [狀態摘要](../skills/harness/scripts/insights.py#L68)的 `IMPLEMENTED` 同時涵蓋待測及部分已測狀態。[追溯](../skills/harness/scripts/tracing.py#L64)會列出尚未到期的實作審查。6.1 待詞彙核定與計畫待審範例執行 `summary` 都得到 `DRAFT` 和結束碼 0。

## 2. 共用規則如何從工作 A 進入工作 B

### 2.1 工作 A 先證明缺陷已可重現

1. 審查者沿用既有 `findings`、`resolutions` 與缺陷編號。新增可選的 `recurring: true` 標記重複問題。缺陷鍵由審查階段、首次提出的審查事件摘要和缺陷編號組成。從歷程還原提出、延續與結案，跨計畫修訂仍能追蹤。沒有自動文字相似度判斷。
2. 在規格或計畫中補上本次承諾、可區分的 CASE、具名斷言及產品 FAULT，或加入本次適用的直接匯入限制。變更計畫輸入時走既有重驗、重審、授權與 `replan`。尚未決定的業務行為回到 Q 與 DEC，保留阻擋。
3. `guard <id>` 唯讀列出來源、已結案缺陷、缺少的處置、可沿用證據及本次命中規則。每項已結案的 P0、P1、標記 blocking 或 recurring 的缺陷都要有一筆處置。其他缺陷及已核定的行為 DEC 也可主動登錄。未結案的阻擋缺陷仍依原審查規則處理。
4. 在工作目錄準備 `prevention.json`。`retro` 繼續核對 `retrospective.md`，另核對處置範圍、來源和同版證據。沒有應處置項目時可省略 JSON。缺件時維持 `ACCEPTED` 並列出原因。成功則將處置與證據索引封存，於原回顧事件一併記錄檔案摘要及驗收事件。變動後須重做回顧。
5. `COMPLETE` 不要求同意發布共用規則。未共用、拒絕共用及人工追蹤各自顯示，避免把回顧建議當作已啟用的自動檢查。

| 處置類型 | 本次工作需提出的證據 | 能共用的內容 |
|---|---|---|
| `test` | 同庫 CLAIM、CASE、TEST、具名方法、唯一斷言與 FAULT 互相符合。正確副本通過，注入錯誤的副本由該具名測試因指定斷言失敗。核對最新 final 收據及其對應審查 | 適用路徑、測試檔、具名方法與失敗訊息識別值 |
| `forbid_import` | 計畫已列入限制。保存同一路徑的最小違規與合法片段，用同版掃描器驗證前者精確命中指定規則，後者不命中且無待查。產品實際變更亦須通過 | 語言、來源路徑與禁止匯入的命名空間前綴 |
| `manual` | 具體說明無法自動化的理由、原始證據、追蹤人和重查時機。已具備自動檢查證據的項目不可藉此略過。人工處置不能解除既有阻擋或免除關鍵承諾反例 | 僅留在本次回顧 |

`prevention.json` 的 `schema` 為 1，下例中的編號均為示意。`source` 使用 `guard` 回傳的唯一鍵。實際證據摘要、測試路徑和失敗訊息由工具從本版計畫及收據取得。

~~~json
{
  "schema": 1,
  "items": [
    {
      "source": "implementation-review/<event-digest>/F-07",
      "id": "G-PROFILE-NOTIFY",
      "kind": "test",
      "repo": "member",
      "paths": ["src/member.py"],
      "claim": "CLAIM-9",
      "case": "CASE-20",
      "check": "TEST-1",
      "test": "accept_profile.Product.test_no_notification",
      "fault": "FAULT-9"
    }
  ]
}
~~~

一筆處置只對應一個來源。行為決議的來源鍵為 `decision/<revision>/<DEC-id>`。`forbid_import` 的 `id` 必須對應 `plan.import_rules[]`，另外以 `bad`、`good` 引用工作目錄下已審查的純文字片段。`manual` 使用 `source`、`kind`、`reason`、`evidence`、`owner`、`recheck`。禁止空白值、重複來源和指向工作區外的路徑。

### 2.2 發布需要獨立同意

以下省略直譯器及已安裝的 `.agents/skills/harness/scripts/workflow.py` 路徑。

~~~sh
workflow.py guard work-a
workflow.py guard work-a --publish G-PROFILE-NOTIFY
workflow.py guard work-a --publish G-PROFILE-NOTIFY --apply <proposal> --quote "同意更新專案回歸規則"
workflow.py guard work-b --retire G-PROFILE-NOTIFY --reason "舊入口已移除"
~~~

- `--publish` 與 `--retire` 互斥。未帶 `--apply` 時只回傳異動前後內容、影響範圍、阻擋原因和 `proposal`。發布限目前仍為 `COMPLETE` 的有效自動處置，禁止發布練習工作。退役須指定現行規則、原因與非練習工作，沿用相同預覽、`--apply` 和同意原話。退役不依賴舊工作仍能在最新產品上重現。
- 共用資料放在 `.harness/guards.json`，`schema=1`，保存 `entries` 和歷次 `publications`。每筆有穩定 ID、遞增版本、啟用狀態、工作區相對的 Repo 根目錄、適用路徑、類型、上表允許的參數、來源工作與回顧證據摘要。首次為 1。更新同 ID 需在處置列出 `replaces` 舊版本及摘要，退役追加停用版本，保留歷史。禁止載入任意指令、程式碼、替換片段及絕對路徑。
- 比照[詞彙共用](../skills/harness/scripts/glossary.py#L345)，提案綁定目錄原內容、操作、工作、來源證據與完整異動。取得 `.harness/guards.lock` 後重讀來源與目錄，版本相同才以同目錄暫存檔原子替換。將提案、同意原話、時間與異動記錄在同一檔案。重送已完成的提案回報原結果，禁止重複新增或復活舊規則。鎖衝突、來源變更或寫入失敗保留原件。鎖檔沿用 `.harness/.gitignore`，不修改根目錄的 Git 設定。
- 使用者同意只針對該次異動。實作授權、詞彙共用同意和一般「同意」都不代用。CLI 記錄原話，無法驗證說話者身分。
- `guard` 回傳 `work`、`state`、`matches`、`gaps`、`changes`、`proposal` 與 `catalog_changed`。查詢、可送出的預覽、已套用及相同提案重送分別回 `READY`、`PREVIEW`、`UPDATED`、`UNCHANGED` 與 0。資格不足、無效輸入及鎖衝突回 `BLOCKED` 與 2，附具體缺口。查詢成功只表示取得清單。

### 2.3 工作 B 自動載入並重新取得證據

| 時機 | 執行規則 |
|---|---|
| `init` | 在 6.2 新工作建立 `verification/guards-base.json`，保存當時啟用項與目錄摘要。目錄首次不存在時用明示空快照，損毀或版本無法辨認時停止。`plan.guard_version=1`。將工作快照納入規格指紋、計畫封存、修訂比較及驗收查驗。 |
| `preflight`、`plan` 和 `replan` | 以工作區相對位置比對任務路徑與規則範圍，同一檔案或任一方為另一方的上層目錄即命中，採路徑區段邊界。含移除和改名兩端。Repo 代號不同仍要比對實際根目錄。相交但無法唯一定位擁有者時列缺口。只驗證庫依該庫已列的驗證範圍核對，不能擴大修改授權。 |
| 綁定 `test` | 在本次 `checks` 找同庫、同測試檔與完整方法名、同失敗訊息的唯一自動檢查，沿 `case_tests`、`assertions`、`faults` 反查本次 CLAIM 與 CASE。只有舊 CASE 編號、命中零筆或多筆都擋下計畫發布並列出補件。既有行為可補列保留承諾。不得從歷史工作複製執行命令或採信舊收據。 |
| `test` 與審查 | 命中的匯入限制與本地限制一起檢查。一般 `test` 自動執行已綁定的測試和反例。`--only` 仍可局部執行，其他命中項保留缺件，無法通過整體驗收。`review-template`、`trace`、`summary` 分開列出本次命中、綁定、觀測與缺口。 |
| 目錄後續異動 | 已建立的工作沿用原快照，包括重新規劃。另列 `catalog_changed` 提醒，新工作才採用新版本。不能在原工作換掉或刪除快照以略過規則。需改用新版規則時另建代號，保留舊工作。 |

規則範圍沿用 `workspace.child`、`matches` 與保留路徑檢查。只允許明確檔案或以 `/` 結尾的目錄，禁止連結、越界、空範圍及衝突定義。測試型規則的適用範圍至少包含引入反例的產品檔及相應測試檔，工具自動併入後在預覽顯示。共用目錄及工作檔位於產品快照排除區，須各自核對完整性。

## 3. 在產品測試前找出可確定的錯誤

### 3.1 同一套掃描器服務 CLI、測試及審查

- `workflow.py lint <id> [--task TASK-1]` 在本版已開工後唯讀執行。預設檢查自首次開工以來的全部產品差異。指定任務只縮小顯示範圍，不能作為全案證據。開工前仍以 `preflight --task ... --path ...` 核對路徑。`preflight --environment` 另列解析器是否就緒。
- 使用 `snapshot → delta → changes.inventory` 的同一組版本。先排除越界、來源失效及遺失基準，再對前後完整檔案解析，依 Repo、路徑、種類、名稱及出現次數計算增量。單純換行或移動行號不新增宣告。同檔重複宣告不可因集合去重而消失。新增檔案的舊集合為空，刪除、改名兩側照常納入差異審查。
- 檢查範圍涵蓋任務內新增的產品檔，包括尚無設計對照的檔案。依同庫同路徑核對 `technical` 與核定詞彙。新增未核定 API、DTO 或受管資料表，明確移除設計必要的符號，或新增被禁止的直接匯入，都要列明原因。只有已登錄的純測試檔免做產品 API、DTO 核對。禁止匯入仍依明列的路徑執行。
- 每筆診斷包含穩定 `id`、`rule`、`level`、`repo`、`path`、從 1 起算的行列、相關 TASK／TECH、原因與修正步驟。識別值綁定版本、檔案、位置與規則。輸出依庫、路徑、行列和規則排序，避免列出整段原始碼。例「`src/Profile.cs:17` 新增 `POST /stock`，此檔未核定該 API。移除宣告或補登詞彙、更新設計並重新送審。」
- `test` 與 `observe` 產生正式掃描收據。完整掃描一次後才執行該次命令選中的測試，`--only` 也適用。收據包含規則快照、解析器及工具版本、`revision`、`subject`、完整診斷摘要和範圍。將掃描摘要納入 `review_subject`。測試前後比對輸入，變動時作廢本次結果。若在啟動產品命令前停止，只封存 `static-check` 事件，不產生產品測試結果。先前成功不能掩蓋同版最新的失敗。單獨 `lint` 沒有寫入效果。
- `status`、`summary`、`trace`、`gate` 從同一組已核對輸入與收據還原狀態，不重新安裝或執行掃描器。移除測試後重複執行舊名稱辨認的分支，保留等價的收據核對，避免新舊規則給出相反結論。

### 3.2 辨認範圍與限制

| 類別 | 可確定的宣告 | 待人工核對 |
|---|---|---|
| Python | 用 `ast.parse` 讀取函式、類別、結尾為 `Dto`／`DTO` 的類別、`import`、`from … import`、`@app`／`@router` 的 GET、POST、PUT、PATCH、DELETE 字面路由 | 變數、插值、動態匯入、無法確定的路由前綴、別名或工廠 |
| C# | 以 Tree-sitter 讀取型別與 DTO、`using`、`global using`、`app.MapGet/MapPost/MapPut/MapPatch/MapDelete`、單一字面 `[Route]` 結合單一 `[Http…]` 方法屬性 | `MapGroup`、變數、插值、條件編譯、複數路由組合、無法靜態辨明的接收者 |
| 6.1 其他格式 | 保留靜態 HTML 表單、SQL 建表、既有 JS／TS 明確宣告的能力，限制在相符檔案類型。掃描前略過該語法的註解，直接字串參數保留 | 可辨認為動態的宣告列待查。未支援語言明列覆蓋限制，不能宣稱已完成該語言的語意分析 |

路由方法大寫，保留路徑大小寫及尾斜線。組合 C# 屬性時只在接合處補一個 `/`，以 `/` 開頭的方法樣板覆蓋類別前綴。無法確定的組合列待查。使用語法節點辨認宣告，註解、文件字串和一般字串內的示例不算。兩個版本都要可解析，避免把讀取失敗視為空檔。

架構限制首版只支援直接匯入。`plan.import_rules` 可省略。以下示例禁止 UI 直接匯入 `Product.Storage` 或下層命名空間，`Product.StorageTools` 仍合法。採名稱區段比對，檢查別名指向的原始名稱。繼承規則不能由同名本地規則覆蓋。舊違規列為既有問題，新增及移入禁止範圍的匯入才阻擋。間接相依與完整型別解析未納入本版。

~~~json
{
  "import_rules": [
    {"id":"G-UI-DB","repo":"app","paths":["src/UI/"],"language":"csharp","forbid":"Product.Storage"}
  ]
}
~~~

**解析器部署**　Python 使用標準函式庫。C# 首選經 Windows CPython 3.14 暫存環境試讀的 [tree-sitter 0.27.0](https://pypi.org/project/tree-sitter/0.27.0/) 與 [tree-sitter-c-sharp 0.25.0](https://pypi.org/project/tree-sitter-c-sharp/0.25.0/)。以獨立的鎖定相依和使用者環境部署，`bootstrap.py --setup-csharp` 明確準備，`lint` 只呼叫已備妥的固定解析程式，傳入原始碼資料，不載入專案、還原套件或建置。只在本次需要分析 C# 時要求該環境。處理器與鎖檔都納入工具指紋。CI 查驗已封存證據不要求解析器環境。

### 3.3 何時要停，何時可以繼續

| 掃描結果 | `lint` 結束碼 | `test --stage green`、`final` 及 `observe` | 後續處理 |
|---|---:|---|---|
| `PASS` | 0 | 繼續 | 保留完整範圍證據 |
| `FAIL` | 1 | 暫停，產品命令執行零次 | 修正違規或重訂核准契約 |
| `UNVERIFIED` | 2 | 暫停，產品命令執行零次 | 補回基準、解析器或有效語法，重跑 |
| `NEEDS_REVIEW` | 2 | 可收集產品證據，保留待查清單 | 逐項審查前不得通過驗證關卡或驗收 |

先核對輸入、基準與解析完整性，再依明確違規、待查、通過排序，回報全部已知問題。`red` 可在明確違規時建立失敗對照，授權缺失或檢查不完整時仍停止。靜態問題不得算成產品測試的預期失敗。既有 `test` 保留狀態與結束碼契約，新增 `lint` 明細，前置檢查中止時不得新增成功收據。

`review-template` 列出動態宣告 ID。`review-implementation` 的 `static_review` 對每一 ID 記錄判斷、解析後的值、同版 TEST／CASE 實證引文與相符 TECH 或限制依據。若實值未核定或違反限制，必須修正，人工不得覆蓋確定的違規。缺項、引文錯版或資料不足不接受 PASS。機器觀測仍顯示 `NEEDS_REVIEW`，另列 `reviewed`。允許在產品收據齊全後進入實作審查，`gate verify` 不作為發起審查的前提，避免相互等待。

## 4. 讓 CI 明確選擇放行條件

~~~sh
python -I -B -X utf8 .agents/skills/harness/scripts/workflow.py gate member-edit --target verify
~~~

`gate <id> --target plan|verify|accept|complete` 必須指定目標。四個里程碑逐層累積，只核對該層及之前的必要條件。後續階段的待辦不使已成立的較早里程碑失效。同一輸入版本若有新測試或新審查，以本版最新有效事件為準。下文的 `gate verify` 等簡寫均指帶工作代號與 `--target` 的完整呼叫。

| 目標 | 本層放行條件 | 容易誤判的情境 |
|---|---|---|
| `plan` | 詞彙 READY、規格與必要基準有效、交接文件吻合、本版計畫審查 PASS、所有適用規則已綁定 | `can_begin=false` 可以通過計畫關卡。此關卡不產生實作授權。明訂延至實作後的實證不提前要求。 |
| `verify` | 有效授權與開工、任務有實質變更、無越界、當前產品的必要 final 與人工收據齊全。指定 CASE、斷言、反例和共用檢查均通過。靜態待查已有本版逐項證據 | 單看 `IMPLEMENTED`、red／green、測試總數或一份 `--only` 結果不足。無待查時，可在實作審查前通過。 |
| `accept` | 同版實作審查 PASS，逐段 CHANGE 與必要追溯項完整，且有綁定這次審查的 `accept` 事件 | `phase=acceptance, state=READY` 只表示可以執行驗收。`ACCEPTED` 和 `COMPLETE` 才有驗收事實。 |
| `complete` | 同版回顧事件、回顧檔與必要處置均有效 | 未同意共用不影響結案。回顧失效仍可保留有效的產品驗收。 |

**判斷來源**　抽出共同的唯讀狀態計算函式，重用 `workflow`、`delivery.receipts`、`insights.describe` 和 `tracing.matrix`。依結構化事件、證據與各階段必要 ID 判斷。`verify` 的實測缺口與 `accept` 的待審差異分開計算，避免用整份 `trace.gaps` 的長度決定能否放行。開工前核對現有規格，開工後沿用封存的規格與首次開工內容，避免把合規產品修改判成規格過期。

**一致性**　開始與結束都核對本版計畫、必要輸入、歷程末筆、產品快照與引用的證據摘要。讀取中異動、基準不可重建、來源不一致或無法可靠判斷時停止放行。只讀取本地檔案及必要 Git 物件，不呼叫專案測試、模型、安裝、套件還原或網路，不更新歷程、快取、文件或授權。收到部分複製或尚未完成發布的證據時保留原檔，回報缺件。由原供應工具完成恢復後重查。

| 優先序 | 結束碼 | `verdict` | 例 |
|---:|---:|---|---|
| 1 | 2 | `UNVERIFIED` | 必要輸入損毀、查驗時內容改動、無法取得基準或版本不支援 |
| 2 | 1 | `FAIL` | 已觀測到目標範圍的規格、靜態、測試、反例或審查失敗 |
| 3 | 3 | `WAITING_DECISION` | 詞彙、業務行為或必要實作指示正等待使用者決定 |
| 4 | 2 | `UNVERIFIED` | 尚未到達、缺收據、待審查、只有舊版資料、待人工證實或命令用法錯誤 |
| 5 | 0 | `PASS` | 指定里程碑全部成立 |

僅在本命令套用此結束碼表。區分明確待答與尚未執行操作。例如計畫已核准但尚未指示實作時，`verify` 回 3。已有授權、仍未 `begin` 回 2。審查標記 `BLOCKED` 時按實際原因分類。讀不到可靠來源的錯誤優先於證據內容的成敗。

標準輸出固定為單筆 UTF-8 JSON。CLI 辨識出 `gate` 後，參數錯誤也要輸出 JSON，再以 2 結束。未建立的欄位用 `null`，`reasons` 以穩定代號及相關編號定位。只顯示修復所需資訊，省略原始碼、授權原話與完整測試輸出。以下為計畫已通過、產品證據尚缺時的示例，摘要已縮寫。

~~~json
{
  "schema": 1,
  "work": "member-edit",
  "target": "verify",
  "verdict": "UNVERIFIED",
  "exit_code": 2,
  "phase": "verification",
  "state": "UNVERIFIED",
  "revision": "a1…",
  "subject": "34…",
  "reasons": [{"code":"FINAL_MISSING","ids":["TEST-1","CASE-20"]}],
  "next": "workflow.py test member-edit --only TEST-1"
}
~~~

**CI 使用方式**　交付一份 GitHub Actions 範例，使用明確工作代號與目標，從已核對的 6.2 發行包執行。檢出與驗收相同的位元組、必要 Git 歷史、工作資料與證據。Git 子目錄及多庫保留相同相對位置。查驗輸出放在產品目錄之外，保留原程序結束碼。執行器只有在結束碼、JSON 版本、工作、目標與 `PASS` 一致時才放行。不得用查詢成功、舊摘要或管線中最後一個格式化命令的成功代替。

若原工作只存有與本機路徑綁定的非 Git 開工快取，乾淨執行器回 `BASELINE_MISSING`。需回到持有原始基準的執行器查驗，或從一開始採用可重建的 Git 基準。禁止用目前產品補原始基準或自動上傳本機快取。範例由使用專案自行接入，不變更其分支保護、權限或合併設定。

## 5. 實作拆分與交付

按 T1 到 T5 依序整合。跨步驟案例先完成當前模組能驗證的斷言，T4 補跑全部關卡結果，T5 以封裝後版本重跑整份案例，不得因早期局部通過省略後續驗證。

| 順序 | 工作與主要修改點 | 前置 | 可合併條件 |
|---|---|---|---|
| T1 | 在 `workflow.py` 抽出一次讀取的狀態與證據資料。保留 `summary`、`trace` 與結束碼，補齊 6.1 基準測試。定義 6.2 能力識別與舊工作保護 | 無 | B01–B03 的 6.1 對照、X01 |
| T2 | 新增 `guards.py` 管理工作快照、適用範圍、唯一測試綁定、回顧處置及共用提案。整合初始化、驗證指紋、審查與追溯。完成通知範例 A → B | T1 | R01–R08、R10–R12。靜態處置隨 T3 一起啟用 |
| T3 | 新增 `static_checks.py` 與 C# 語法處理器。整合 `glossary`、測試前置檢查、人工觀測、規則正反例和動態項目審查 | T1、T2 的規則契約 | R09、S01–S12 |
| T4 | 新增 `gate.py`，以同一次查驗的結構化資訊計算四個里程碑。接入 `workflow.py` 及 CI 範例 | T1–T3 | G01–G13 |
| T5 | 同步 Skill、VS Code、命令說明、範例與升級指引。擴充發行檢查及 CI 自測 | T2–T4 | X02–X06 及全量回歸 |

**使用者介面**　VS Code 命令面板與工作側欄增加 `harness.guards`、`harness.publishGuard`、`harness.lint`、`harness.gate`。規則清單提供發布或退役預覽，確認視窗列出版本、適用目錄與異動，取消不寫入。關卡需選目標，顯示原因與下一步。`runner.js` 核對命令、工作、目標、JSON 和結束碼，非零診斷顯示為未通過。保留 CLI 與擴充套件共用 Python 判斷。階段 02、05、06 提醒命中規則，07、08 指向靜態診斷及實證，09 核對未決項，10、11 分開呈現驗收、回顧與共用。

**相容性與復原**　保持 `ledger.version=plan.version=6`。6.2 建立時寫 `guard_version` 和快照，工具指紋涵蓋新程式和鎖檔。6.1 已發布工作保留原件，用原工具續作。缺少新能力識別的舊工作在 6.2 只提供相容性診斷，禁止直接補空快照、覆寫或升格舊收據。需採用 6.2 時另建代號，沿用可查證來源並重驗、重審、重新授權。6.0 以前的工作位置與保護沿用現況。安裝器保留備份，回復時在分開工作區使用 6.1 安裝包及其原工作，不將 6.2 的工作或規則目錄交給舊工具繼續寫入。

**發行**　所有案例與實際發行檢查完成後才發布 6.2.0。更新 VSIX、獨立 Skill ZIP、四個既有練習及新增的通知練習、SHA-256 清單與 `docs/verification-v6.2.md`。先在乾淨專案試裝，再做 6.1 升級及復原演練。以驗收文件中的證據清單決定能否發行。現有 6.1 發行包、範例與紀錄保持原樣。

**規劃驗證範圍**　[決策模型](specs/harness-62-policy/development-spec.md)只檢查共用、綁定、掃描及放行條件。它由獨立的 `verify-requirements` 產生，位於 `docs/specs/harness-62-policy`，與產品的 `.harness/specs` 工作分開。各項實際 CLI、產品、檔案、安裝及 CI 測試須在實作後另行執行。
