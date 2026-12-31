# 2.3 全案驗證指南

從目標工作區根目錄載入技能。預設使用[迭代驗證](cycle.md)，由 cycle 呼叫 full。單獨 full 可盤點自動證據，業務流程仍須核對詞彙並建立獨立雙帳與模型。使用者只想查看結果時，不啟動受測程式。

## 先準備環境

由 Python 3.11～3.14 啟動。本機靜態分析按專案語言需要 .NET 10 SDK 與目標套件、JDK 21、Node.js 24。首次執行會在個人目錄準備固定雜湊的 Python 套件、編譯器助手與 TypeScript 5.9.3。預先備妥後可設定 UV_OFFLINE=1。解析器僅讀受測文字，不載入專案建置外掛。

預設使用 Docker Linux 容器實測。依語言預先下載需要的映像。以下為 x64 驗收版本，執行時使用摘要，禁止執行期間自動下載映像。

~~~sh
docker pull python@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76
docker pull mcr.microsoft.com/dotnet/sdk@sha256:cf3f65c82e25016f002204a1940137934f5a368b4fa7084b6b744b08a4832eff
docker pull eclipse-temurin@sha256:a23dfdaf46f0fed2a5332565fe504fc02cfe0149ca68f6a58722ab96020cf68d
docker pull node@sha256:d6aa754f16b3197301076f047b5def2f02ea1dbbc2ca920407d46d7ec7f87b20
~~~

容器只讀掛載專案外的合成副本，受測程式沒有對外網路。JS 呼叫可辨識的 Python 路由時，兩個容器共用只有回環介面的網路空間。映像、依賴或建置不可用時保留缺口。明確選用 `--executor local` 才改用本機暫存副本。此模式能存取檔案系統與網路，限已檢閱的可信專案。執行前排除個資、真實憑證、正式服務及不可重置的資料。

### Python 隔離準備

先執行 `prepare --root 專案`。此命令檢查現有離線映像、套件清單、專案支援檔與 Tk。明確允許下載後才執行 `prepare --root 專案 --fetch`。若需 Tk，另加 `--with-tk`。只在獨立容器下載，沒有掛載產品目錄。不執行專案的安裝腳本。只接受靜態套件規格及相容的 wheel，拒絕來源網址、命令選項、私有憑證和無法辨識的條件。主機必須已具備上表的固定基底映像。

優先讀 `requirements.lock`、`requirements.txt`，其後為 `pyproject.toml` 的 project.dependencies。另辨識 pylock.toml、uv.lock、poetry.lock 中可靜態讀出的名稱和版本。複雜平台選擇、動態依賴、可選群組與第三方鎖檔的所有雜湊語意需另行核對。準備結果在個人目錄 `~/.verify-code-logic/prepared`，包含下載的版本、雜湊及固定映像識別碼。變更清單後重新準備。快取失效時使用原始固定容器執行仍可啟動的入口，缺件保留未驗證。產品參照的 tests 支援檔可作為依賴，保留測試檔分類。使用替身或缺少圖形桌面時不可宣告真實服務或 GUI 已驗證。

## 操作

在本技能目錄可直接驗證[四組語言的合成範例](../assets/full/verify-logic.json)。在其他專案使用腳本絕對路徑，省略範例的 --root。

~~~sh
python -I -B -X utf8 scripts/logic.py full --root assets/full
python -I -B -X utf8 scripts/logic.py coverage --root assets/full
python -I -B -X utf8 scripts/logic.py replay --full --root assets/full --check discount
~~~

範例故意讓會員消費 100 元時只折 9 元。規則預期 90 元，應在折扣函式和結帳入口重現 91 元，兩者各有獨立的重跑結果。原生測試只檢查非會員，無法發現會員門檻變異。完整驗證和查詢結束碼應為 1，成功重現為 0。

| 操作 | 行為 |
|---|---|
| full | 建立新紀錄。逐函式列舉、產生輸入、實測、根據未覆蓋路徑補測、比對規則及抽查變異 |
| full --max-batches 20 | 限本次調度批次，包含列舉、實測、輸入傳遞、補測與變異。預設跑到沒有可推進的項目 |
| full --resume | 使用相同版本、決議、環境及界限接續最近一次暫停或中斷的工作 |
| full --incremental | 重建清單，沿用未受影響且有同版證據的函式，重算跨函式觀測。Python 會追蹤直接與間接匯入、套件初始化與常數來源 |
| coverage 或 status --full | 唯讀核對來源、證據指紋與上次全案報告 |
| coverage --blockers | 已發布的報告依四項條件列出缺口、目標、樣本索引及補驗方式，可並用 --hotspots |
| coverage --hotspots | 顯示耗時最高的 15 個列舉任務及最近提交，另列當前執行位置與長時間計數時的呼叫鏈 |
| pause | 向同一工作目錄的執行器送出暫停要求。當批安全提交後用 coverage 核對 |
| paths --check 識別碼 --group flow --limit 20 | 分頁查看有序流程，接續使用 --cursor 與回傳的 next_cursor。函式內路徑改用 --group path |
| coverage --legacy | 唯讀查看 2.0 工作。加 --legacy-version 2.2 查看 2.2，亦支援 2.1。可加 --run-id 指定歷史資料庫，HISTORICAL 不表示通過現行版本核對 |
| resolve --file answers.json --preview | 唯讀列出明列的目標、映射後規則、被替換決議與衝突 |
| resolve --file answers.json | 按問題編號登錄已核定的決議並重驗，可分批答覆 |
| replay --full --check 名稱或識別碼 | 對同版本直接觀測比對回傳、例外、效果、子呼叫與追蹤。加 --proofs 重新求解適用的證明，沒有證明會回報未驗證。省略 --check 時重放各可執行函式 |

預設 --loop-bound 3、--recursion-bound 3、--batch-size 128、--examples 100、--timeout 90。逾時為單一執行命令的秒數。--examples 控制一般抽樣和每輪補測，固定算例與路徑求解的輸入另計。一般迴圈保留界限外缺口。可靜態辨認的 Python 固定序列與常數 range 另展開到長度，最多 256。不要將截斷當成不可達。

## 長時間工作

全案預設保存在 `~/.verify-code-logic/projects/<代號>/v2.3/`。指定 `--work` 時直接使用該獨立目錄。自訂工作目錄須放在專案外，分開保留 2.0、2.1 和 2.2 的原目錄。續跑沿用同一個資料庫和 run 識別碼，暫停報告按次存放在 pauses 下。封存後的資料庫與報告均核對雜湊。

收到 `PAUSED` 時先回報哪個命令與 `run` 已暫停、保存幾批與幾筆觀測。即使使用者同時要求續跑，也要在兩次操作之間送出這則訊息。收到續跑要求且原命令、版本、範圍及界限都吻合，才用原命令加 `--resume`。回報續跑結果時列同一代號、觀測前後差額與當前判定。若代號不同，分開列出兩次作業，不能算成同一次續跑。

- 預設每函式一輪 128 筆或 5 秒，達到其中一項便讓出排程。跨函式計數若未完成，會保存已算好的子圖並輪替。已開始的單筆求解或執行命令可跨越時間片。`--batch-size`、`--slice-seconds`、`--max-batches` 可在續跑時調整。來源、工具、決議、實測環境、抽樣數及分析界限均須一致。
- `full` 和 `cycle` 的 `--flow-state-limit` 預設為 4096。它限制每個互相遞迴的函式群組為計數而保存的遞迴狀態數。這和呼叫深度、路徑數、測試數是不同的量。超出時保留完整呼叫圖、單一函式路徑和實際軌跡，跨函式總數顯示 `null`，報告列出未驗證原因。不得推算通過率或將其列為不可達。
- 需要精確總數時，先檢查是否有同名呼叫連到無關模組。可另開工作目錄，沿用相同來源、補驗輸入與環境，指定較大的 `--flow-state-limit`。設為 `0` 可移除計數狀態限制，可能耗用大量時間、記憶體及磁碟。續跑同一批請維持原值，變更後要重建計數。可用 `paths --check 函式識別碼 --group path` 檢查個別函式。
- 在 Linux 等 POSIX 主機，Docker 使用者 65534 讀不到主機的私有暫存檔。每次在另一個私有目錄中建立可讀副本，僅將內層目錄唯讀掛載給容器。遇到連結或特殊檔案就停止，原檔與權限保持不變。
- 在 Windows 上，Python 的 Docker 副本有 128 個以上的檔案或目錄時，先在主機暫存目錄封裝，唯讀掛載到容器，在容器自己的暫存空間解開。這條路徑需要映像提供 tar 與 gzip。每次使用新副本，依然檢查輸入內容與逾時。指定大批次時，最多彙集 128 個小函式便讓出執行機會。
- 先讓可執行輸入進入產品實測。小函式可合併成批，重函式按序輪替。`processed` 含失敗與例外，`observed` 只計取得 actual 回傳的輸入，`pending` 是待列舉函式，`waiting` 是待直接處理的輸入。候選數及求解探測數都不能當成產品實測。
- Docker Python 可選 `--case-timeout 0.5` 設定單筆 0.5 秒，從模組載入後開始計時，包含建構與呼叫。啟用後依命令時限的七成自動縮小批次，至少一筆。預設 0 僅限制整批命令。逾時列未驗證。阻塞載入或無法被計時器中斷的操作仍可能導致整批逾時。重放相同限制時再帶入此參數。同一批次內遇到模組載入時的 ImportError，保留每筆缺件診斷，下一批再試。呼叫途中才載入的套件按個案處理。自動支援常見 src 配置，缺少模組、需要建構參數及動態注入的情形由診斷指出。
- `coverage --hotspots` 的 execution 是當下階段與函式或產品批次，last_function 只代表最後提交。若只見歷史資料，不能宣稱找到卡點。`PAUSE_REQUESTED` 只表示已送出要求，等待 `PAUSED`。若為 `INTERRUPTED`，核對版本並執行 `full --resume`。暫停或中斷均以退出碼 2 回報。
- 例如全案尚有 30 個函式待列舉、已取得 60 筆回傳值，指定 PDF 檢查符合。回報「全案已取得 60 筆產品回傳，仍有 30 個函式待列舉。PDF 定向檢查符合，整體路徑分母尚未確定。」另列完整缺口與同版證據連結。

### 固定比較輸入

`full --inputs baseline.json` 可帶入同版來源的舊輸入，檔案須含 revision 和 cases。每筆依序放原樣本鍵、函式識別碼、相對檔名、位置參數陣列及舊分類。由原 sample 表匯出鍵值和參數，依 task 的 doc.path 補上檔名。驗證版本、參數個數、來源、樣本鍵後加入執行佇列，仍保留本版新產生的輸入。檔案隨本輪保存，續跑會核對其指紋。不要將舊輸出當作規則。

## 核定商業規則

自動尋找文件、測試、條件、欄位限制和副作用。候選規則只能產生假設。依據不足時先實測並彙整 QUESTIONS.md。question-groups.json 依影響、行為與參考來源分組，先核對差異及矛盾。每筆決議仍需對應個別問題編號。使用者核定後，在專案外建立如下的決議檔，Q 編號來自 questions.json，每題可核定多條規則。

~~~json
{
  "Q-請替換為實際編號": [
    {"text":"同一編號只入庫一次","template":"idempotent"}
  ]
}
~~~

也可使用專案原有的 verify-logic.json，或文件單獨一行 `@verify {"target":"order.py::discount","text":"會員滿百折十","expect":"amount - 10 if member and amount >= 100 else amount"}`。這兩種標記專供已核定的獨立規則，須先核對來源確實有權定義本版業務行為。一般註解、既有測試及推導結果不會自行升格。目標可用「相對檔名::函式名」、「相對檔名::類別.函式名」或唯一識別碼。無法唯一定位時會列缺口。

- 每條規則提供 text。用 when 限定條件，用 expect 寫獨立預期，或用 assert 描述對 actual 的斷言。支援名稱、常數、加減乘、比較、布林、條件式、len。具體算例可讀取清單與字典欄位及使用 decimal。禁止載入模組與任意執行程式。
- 可提供 cases，例如 `[{"args":[100,true],"expect":90}]`。額外探測輸入使用 probes，例如 `[[99,true],[100,true],[101,true]]`。條件互斥、規則衝突及無法觀測的欄位須分開說明。
- 使用 template 時選一個經核定的模板。可參考 [模板實作](../scripts/invariants.py) 的參數與觀測格式。

| 模板 | 輸入與結果 |
|---|---|
| transfer | 期初餘額及異動量，指定 unit、from、to，核對 balances 和 entries |
| idempotent | 期初值、異動量、兩個交易編號，核對期末值與寫入次數 |
| transition | 狀態、事件，依 transitions 與 otherwise 核對結果 |
| rollback | 原值、新值、允許、失敗，核對回傳值及寫入次數 |
| permission | arg 指定授權旗標，核對 allow 或 deny |
| amount | arg 指定數值，factor、step、rounding 指定倍率、小數位與 half_up 或 half_even |
| length | arg 指定字串，依 min、max、unit 和 allow、deny 驗證，unit 可填 utf16 |
| unique | 驗證回傳清單或 field 指定清單的唯一性 |
| before | 兩個可比較時間，inclusive 指定是否包含到期時刻 |
| effects | 以 field 取得實際觀測的次數，逐項核對 counts |

### 一次核定多個目標

從 questions.json 取每筆實際的 id 及 inputs。優先處理衝突及有副作用的分組。可一次詢問「這兩個計價入口都以新臺幣整數計算，滿 100 減 10，適用於列出的兩個入口嗎？」一併提供規則來源、兩側的獨立算例與不同意時可分開核定的選項。下例的編號只供示意。

~~~json
{
  "groups": [{
    "source": "驗收單第 5 項，使用者核定",
    "unit": "TWD",
    "rules": [{"text":"滿百折十","when":"True","expect":"x-10 if x>=100 else x"}],
    "targets": [
      {"id":"Q-範例甲","unit":"TWD","map":{"x":"amount"}},
      {"id":"Q-範例乙","unit":"TWD","map":{"x":"total"}}
    ]
  }]
}
~~~

先 `resolve --file answers.json --preview`，核對 targets、replaces 與 conflicts。相同條件的不同預期、既有樣本上的衝突、單位不符、重複目標或缺少映射均須釐清。預覽不保證已找出所有條件的交集。核定後移除 --preview 再執行。決議依目標展開，保留來源和映射，新增目標須另行核定。未證明涵蓋前，內部函式不繼承上層規則。

### 例外、寫入及合成依賴

以下 verify-logic.json 示意注入合成儲存服務。constructor 是建構子位置參數，kwargs 提供方法的關鍵字參數，inputs 是額外案例。`{"file":"範例"}` 表示內含指定文字的暫存檔，`{"stub":{"now":123}}` 代表固定時鐘。替身方法回傳指定值並記錄呼叫次數。observe.before 與 observe.after 比對可編碼的位置參數完整陣列，能檢查失敗後的資料回滾。外部資料庫、檔案內容或真實服務結果需另以定向介面觀測。

~~~json
{
  "fixtures":[{"target":"app.py::Store.put","constructor":[{"stub":{"write":null}}],"inputs":[[0],[1]]}],
  "rules":[
    {"target":"app.py::Store.put","text":"合法才寫一次","when":"n>0","expect":"n","observe":{"calls":{"write":1}}},
    {"target":"app.py::Store.put","text":"拒絕無效數量","when":"n<=0","raises":"InvalidCount","code":"COUNT","observe":{"calls":{}}}
  ]
}
~~~

raises 比對例外類型名稱，可選 code 比對例外的穩定屬性。未指定預期的例外、載入失敗、建構失敗、逾時及回傳編碼失敗會分開記錄。只有兩份未插入追蹤的副本都重現差異才列 CONFIRMED。巢狀呼叫同時有可歸屬的輸入、結果與完整框架才列入對照，僅入口命中無法替代結果。需要獨立入口才能確認間接差異。

## 如何解讀證據

先看 coverage.json 的 assessments。execution、structure、business、tests 分別記錄執行完整性、結構完整性、商業邏輯、測試防護的適用數、已滿足數與阻擋數。只有排程結束、適用範圍非空、四項都通過時才能給 MATCH。blockers.json 以已確認差異為先，再按影響數量排序。由 targets 裡的 id 對到 results.json 的函式，再按 samples 的零起算索引核對原始證據。缺口可重疊，請勿直接相加。

- HIT 是實測，UNREACHABLE 是不可達，PROVEN 是實測外由完整契約證明涵蓋的候選，OPEN 仍待查。未知分母保留 null。大型集合的逐項狀態透過 paths 查回。proofs.json 記錄純函式集合證明，局部約束在 SQLite 的 path.detail。兩者分開計算。
- 集合證明限於封閉 Python 模組、明確 int 或 bool 的純函式、整數算術、布林條件、回傳與可解析的同檔呼叫。先展開子函式本體，逐項證明契約覆蓋與回傳相等。遞迴受剩餘深度限制，遇到可達的未證明層、動態派送、狀態相依、實測矛盾或求解未知，保留未解範圍。
- generated.json 及 generated_tests.py 保存核定規則對應的直接案例，包含邊界、例外與反例。執行 `python -I -B -X utf8 工作目錄/full/識別碼/generated_tests.py --scripts 技能目錄/scripts --root 專案`。測試讀取同目錄的函式與案例，在暫存副本上重新比較。只有整合至專案、重跑原生測試後才能補上測試缺口。Python unittest 額外記錄斷言所在行的實際呼叫。無運算子仍需相關斷言。只有原版與變異都證明符合相同完整契約，才標示 EQUIVALENT。
- Python 測試將呼叫結果存入區域變數時，追蹤該變數在斷言中的實際讀取，也追蹤輔助函式直接回傳給外層斷言的變數。未執行的分支、短路略過的運算元及標準斷言的訊息參數不計入。只觀測替身呼叫次數時，不要求替身物件本身能轉成 JSON。


記錄在 ~/.verify-code-logic/projects/ 下。每次驗證獨立保存 REPORT.md、COVERAGE.md、coverage.json、functions.json、contracts.json、環境版本、問題、反例、逐筆結果及 paths.sqlite3。SQLite 的 language 表保存共享分支、順序、呼叫與出口。跨函式計數按遞迴剩餘深度區分狀態。每個函式各組最多 256 條時保留逐筆 SQL 列，超過時以圖為準，path 表僅保存求解探測及命中等實體列。應使用 paths 按序號查驗，直接計算 SQL 列數會低估分母。執行中的實測先提交到 sample，路徑狀態在補測前及暫停時核對。大型函式內路徑依 --examples 選擇分散的求解位置，未求解的候選保持 OPEN。計數達 10 的 600 次方時，摘要標記分母未知，仍保留圖供查詢。不可達項目保留求解約束。函式下的 steps、targets、remote、assignments、effects 分別記錄程式區段、候選呼叫、遠端關聯、資料異動與副作用線索。

- 退出碼 1 代表有已確認錯誤，2 代表未驗證或暫停，3 代表規則待定或測試缺口，0 代表所列範圍符合。多狀態並列，優先順序為暫停、已確認、未驗證、待確認、測試缺口、符合。complete 僅表示本輪調度結束。
- 路徑依有序分支記錄，跨函式要求同次執行內有完整進出順序。分支全到達仍可能遺漏組合。可判定不可達的路徑從可達分母扣除，求解未知保留。解析失敗的檔案無法得知真實分母，必須同時閱讀 unresolved。
- 規則覆蓋率按至少核對一次的規則計數。商業預期覆蓋率按路徑計數，每條至少有一筆核定預期與實測結果可比對。已確認反例也計入覆蓋，規則有衝突的函式不計入分子。請另外核對同一路徑內的未驗證輸入與副作用。
- 僅對精確支援的純量型別、無狀態條件與回傳式報告 Z3 模型證明。其餘使用具體輸入和反例。跨語言映射、框架、DI、型別轉換與缺少的外部服務可能無法重現。只有測得的值可以當作產品證據。
- 自動入口支援可建置的獨立來源、純量參數、無參數建構、部分 JSON 物件、可辨認的函式和被呼叫的內部方法。JS fetch 到 Python 的字面路由使用合成 HTTP 轉接程式。無法自動還原的專案相依、資料庫、消息系統及動態派送須補原生入口。以[指定流程驗證](execution.md)補證，分開保留範圍。
- 變異使用受測決策或計算上的單一運算子，要求基準測試通過且至少一個受核定規則支持的正確觀測被改壞。支援 Python unittest、Node test、無外部相依的 Java 和 C# Test 開頭零參數方法。建置失敗與未知原因不可當成成功偵測。

## 2.3 補驗與重放

- 使用 `--evidence evidence.json` 接入[流程證據](cycle.md)。每項都核對專案版本、聲明範圍、引文所在函式、多個引擎的狀態與產品觀測。`supplements.json` 的 linkage 欄記錄規則、詞彙、目標、測試及觀測的對應。全案覆蓋僅採計能歸屬到同一個實作與輸入的紀錄。
- `coverage --delta --blockers` 顯示前一輪的比較。查詢和重放需要同一份補驗清單及組件清單。測試異動會重判測試防護，不能繼續採用舊變異分數。依賴或產品異動時，受影響的實作和補驗分別重算。無法判定依賴時擴大失效範圍。
- `coverage --legacy --legacy-version 2.2 --candidates` 只讀歷史樣本。檢閱輸出的 inputs 後可另存到任務目錄，適用版本完全相同時以 `full --inputs 檔案` 重驗。decisions 僅協助比對適用規則，逐項核對題號、目標、引文、單位和先前核定範圍。不同版本移植具體案例時，重新核對現版規則與觀測。
- 同一組 Python 參數可以搭配不同替身。fixtures 的 inputs 項可填 `{"args":[1],"constructor":[2],"constructor_kwargs":{},"kwargs":{}}`。完整替身資料一同組成識別碼，重放、生成測試均保留。日期、列舉、資料類別、檔案樹及函式回覆的格式見 scripts/native/driver.py 中的 fixture。批次逾時自動對半拆分，最多三層。仍逾時保留待補項，單筆上限仍可另行指定。

## .NET 組件與原生執行

`prepare` 顯示目標框架、NuGet 參考、Windows Desktop、Node 和 Git 需求。偵測到套件參考時，先核對來源和已審閱的建置方法。在專案外建立 assemblies 目錄，放入同版建置產物及執行相依，不使用正式服務或私密設定。在旁邊建立 manifest.json，revision 取自 scan，projects 的鍵為相對專案目錄。Windows 桌面專案標為 windows-desktop。

```json
{"revision":"受測來源指紋","projects":{"src/Core":"Core.dll","src/App":"windows-desktop"},"files":{"Core.dll":"檔案 SHA-256"}}
```

1. 以 `prepare --dotnet-bundle manifest.json` 核對來源與檔案雜湊。可直接使用組件取得原生回傳值。缺少有效探針的路徑維持未驗證。
2. 要驗證分支，執行 `python -I -B -X utf8 scripts/csharp_trace.py --root 專案 --dotnet-bundle manifest.json --output overlay`。在隔離建置樹套用匯出的來源，另建 VerifyCodeLogic.CSharpTrace.dll 並參考它，維持原本的組件名稱與框架。用相同命令加上 `--plan overlay/trace-plan.json --built-assemblies 建置輸出`，改用新的 `--output bundle`。
3. 在 `cycle`、`full`、`replay --full` 及查詢命令帶入 `--dotnet-bundle bundle/manifest.json`。原版和插樁版分開執行，逐筆核對回傳或例外。任一輸出不同就撤回當筆追蹤。CancellationToken 可用布林輸入表示是否已取消。需要真正桌面、外部服務或未解析依賴的入口保留缺口。TRX 與 Cobertura 只呈現其自身的測試與分支下界。
