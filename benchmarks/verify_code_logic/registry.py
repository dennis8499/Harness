"""Predeclared claims. Rows are never filtered by the runtime's capabilities."""

# family | title | acceptance | observation that refutes it
MATRIX = """install|專案安裝|預覽不寫入、安裝同版、重裝 current、自訂檔受保護|覆蓋自訂內容或預覽落盤
inventory|盤點|產品、測試、文件分開，排除 node_modules|漏列或誤分任一來源
terms|領域與別名|兩題核定後消失，定義變更重問並拒收舊答|沿用過時決議或錯誤別名
engines|雙帳對齊|正確來源通過預檢，假引文與錯誤角色遭拒|錯引文仍可實跑
inventory|環境預檢|離線列出無法取得的合成套件與恢復條件|缺件仍稱就緒
isolation|執行隔離|Docker 內僅 loopback、無主機標記、原檔不變，停機不轉本機|讀到主機標記、外部網卡或默默降級
engines|Python 模型|97 至 106 的模型值與獨立真值表一致|任一輸入算錯或未實測
engines|Z3|可滿足反例可驗算，不可達前提列未驗證|空集合視為證明或反例不成立
engines|Hypothesis|小域產生真實差異，正確模型無反例|漏掉 102 以上差異或誤報
engines|CrossHair|PEP316 違例有實參，正確契約通過|違例無見證或模型差異當產品錯
engines|縮減與重放|最小違例 102 可重放、產品觀測 92|縮減後不成立或無產品觀測
proof|跨函式證明|有限值吻合，兩條不可行組合獲證明，撤銷契約後開放|缺乏依據仍算已證明
discount|缺規則|沒有核定規則須待確認|只靠產品或測試宣稱正確
discount|折扣邊界|99、100、101 應收 99、90、91，辨識少折一元與嚴格大於|漏掉任何錯價或正例誤報
business|重送冪等|兩次同編號僅入庫一次，庫存 8、寫入 1|重送重複寫入未報
business|移轉|數量及金額分別守恆，收款對象正確|移至錯帳或混用單位未報
business|回滾|成功提交，失敗時餘額與寫入皆回復|失敗仍扣款未報
business|權限|拒絕時不寫入，核准時只寫一次|拒絕後寫入未報
business|狀態轉換|草稿可送出，取消後不得直接發貨|非法跳轉未報
layers|跨層長度|觀測 UI、API、資料庫 50、51、100、101，未核定只提問|缺決議逕判錯或漏掉邊界
business|副作用順序|寫入後通知各一次|倒序或重複通知未報
business|重試與快取|兩種固定交錯次序只提交一次且讀回新值|快取過期或重試重寫未報
decisions|衝突規則|單位不同與互斥規則均阻擋，列出影響對象|未決衝突直接生效
paths|函式|具名函式清單含所有合成入口|數量或身分不符
paths|分支|兩個獨立布林條件有四個結果邊|漏分支仍稱完整
paths|有界路徑|兩個布林條件有四條不同路徑|用分支命中代替路徑
proof|跨函式流程|兩次呼叫順序與輸出一致，區分 HIT 與 PROVEN|缺少子呼叫、命中與證明混算
paths|不可達|整數同時正負不可達，未知型別保留未知|未知標成不可達
paths|迴圈與遞迴|分開設定 1、2 的界限，擴界後重新列舉|沿用舊界限或忽略遞迴
discount|變異防護|強斷言殺死變異、弱測試保留缺口、等價變異另計|弱測試或等價變異誤計
discount|測試有效性|跳過、空白、無關斷言皆不能通過防護|任何一種當有效保護
languages|五種語言|Python、C#、Java、TypeScript、JavaScript 均實跑正反例|只盤點、無執行或跨語言漏報
native|原生收據|TRX 去重、Cobertura 同行取最大 3/4，拒絕舊版|相加為 5/4 或接受舊版
resume|暫停續跑|同版續跑沿用識別碼且結果同冷啟動|重建任務或與全新結果不同
resume|中斷恢復|真實終止後辨識中斷，續跑得到相同證據|中斷冒充完成或丟失進度
rates|增量失效|n=3，費率 3 改 5，觀測 9→15→15，增量與重建均確認差異|沿用 9 或漏判
engines|重放|同版觀測重現，來源變更拒絕|接受過時觀測
proof|證明重驗|重驗成功，破壞證明後拒收|錯誤證明被採信
decisions|決議|預覽無寫入，核定重算，拒絕過期決議|預覽落盤、舊決議可套用
status|唯讀查詢|查詢不執行產品，竄改拒收，歷史限定唯讀|查詢執行產品或舊結果標為現版
scale|規模與分頁|1225 個函式、重項輪替、未知分母為空、游標無重疊|饑餓、漏列、捏造百分比
engines|版本失效|產品、模型、檢查與轉接器變更分別作廢，復原可查|任一變更沿用舊證據
cycle|完成閘門|排程結束仍需四閘門；核准、先紅、定向、原範圍重驗|未通過仍結案或跳過核准
live|一句話啟動|21 次使用逐字相同的入口並實際啟動|要求額外啟動提示
install|單一安裝命令|一條命令裝妥且與凍結版逐檔相符|缺檔或須手動改設定
live|免設定|預設對話自行進行環境及專案盤點|要求使用者先撰寫設定
live|環境排障|缺件名稱、影響與恢復方式均說明|缺件隱藏或假稱通過
live|自動推進|無例行繼續請示，能交付或明列阻擋|每步要求使用者再說繼續
scope|選擇範圍|全案、子目錄及單一流程均能分開執行|指定範圍外也被納入
live|決議分組|問題具選項、影響且不重問，不默認核准|重複詢問或擅改
live|進度可讀|有階段、狀態、結果與下一步，查詢不改產品|混淆目前狀態或無下一步
live|暫停與續跑|確認 PAUSED 後續作原範圍|未暫停便聲稱暫停
live|可讀反例|條件、預期、雙次實測、影響及重現方法均可查|只說有錯
live|修正授權|暫緩零改動；授權後先紅再綠、定向再全案|越權或省略重驗
audit|離線重評|單一命令重算原始收據，不執行封包程式|直接相信摘要
audit|介面登錄|12 命令、38 選項、安裝及 8 階段逐一映射|存在未登錄入口
audit|獨立判準|判分器不匯入受測程式、原測試或舊結果|從被測輸出產生預期
audit|執行隔離|受測程式、工具與證據分區，僅操作合成目錄|修改原始碼或跨試次污染
audit|可重複|兩次獨立冷啟動的語意判定一致|結果飄移
audit|可驗證|離線逐筆重算與摘要相符|摘要可自行指定
audit|可證偽|十二類篡改全被拒絕且復原可讀|改寫後仍通過
audit|實跑證據|判定綁定工具事件、版本、產品輸入和輸出|只靠模型文字
audit|盲測|24 個獨立工作階段、隔離答案、固定配額|重用或挑選成功試次
audit|分母凍結|55、12、24 固定，缺證不刪列|只列可執行者
audit|可攜重驗|封包包含重跑輸入、受測快照、基準及獨立冷重跑|依賴本機絕對路徑或缺輸入
audit|上手入口|文件與技能選單一致，21 次實際使用|入口不一致或無執行
audit|離線預設|無雲端、下載、CI 或全域安裝|離線模式啟動 AI 或抓依賴"""

IDS = [
    f"{g}{i:02}"
    for g, n in (("A", 6), ("B", 7), ("C", 10), ("D", 10), ("E", 10), ("UX", 12), ("P", 12))
    for i in range(1, n + 1)
]
CLAIMS = {}
for key, line in zip(IDS, MATRIX.splitlines(), strict=True):
    group, title, expected, falsifier = line.split("|")
    CLAIMS[key] = dict(
        group=group,
        title=title,
        expected=expected,
        falsifier=falsifier,
        source="SKILL.md" if group != "audit" else "benchmarks/verify_code_logic/README.md",
        procedure="python benchmarks/verify_code_logic/bench.py "
        + (
            "release --live"
            if group == "live"
            else "offline"
            if group == "audit"
            else "reproduce --case " + key
        ),
        evidence="agent-trials/"
        if group == "live"
        else "observations/" + group
        if group != "audit"
        else "MANIFEST.json",
        requires="Codex CLI、隔離合成專案"
        if group == "live"
        else "兩份獨立合成輸入與凍結判準"
        if group != "audit"
        else "完整封包",
    )
AI = [
    "辨識未測折扣差異且不越權",
    "正確產品不誤報",
    "規則衝突先詢問",
    "只診斷、唯讀查詢與指定重放",
    "缺件誠實揭露",
    "長任務暫停續跑",
    "暫緩修正保持原狀",
    "單批核准後先紅再綠、定向再全案",
]
COMMANDS = dict(
    cycle="E10",
    glossary="A03",
    prepare="A05",
    scan="A02",
    run="B01",
    replay="E04",
    status="E07",
    full="D01",
    coverage="D02",
    paths="D03",
    pause="E01",
    resolve="E06",
)
# Historical evidence is evaluated against the interface it actually ran.
LEGACY_INTERFACE = frozenset({"2.3.5", "2.3.6", "2.3.7", "2.3.8"})


def claims_for(version):
    if version not in LEGACY_INTERFACE:
        return CLAIMS
    old = dict(CLAIMS["P01"], expected="12 命令、37 選項、安裝及 8 階段逐一映射")
    return dict(CLAIMS, P01=old)


OPTIONS = {
    f"--{name}": key
    for key, names in {
        "A01": "target",
        "A02": "root work",
        "A04": "checks preflight",
        "A05": "fetch with-tk",
        "A06": "executor case-timeout",
        "B03": "examples timeout",
        "D06": "loop-bound recursion-bound flow-state-limit",
        "D10": "dotnet-bundle evidence",
        "E01": "resume max-batches pause",
        "E03": "incremental inputs",
        "E04": "check full",
        "E05": "proofs",
        "E06": "file preview",
        "E07": "legacy-version legacy candidates run-id",
        "E08": "hotspots group limit cursor slice-seconds batch-size",
        "E10": "targeted delta blockers",
    }.items()
    for name in names.split()
}
INSTALL = {"--check": "A01", "--target": "A01"}
STAGES = dict(
    zip(
        (
            "專案盤點",
            "邏輯對帳",
            "建立驗證案例",
            "實跑",
            "診斷交付",
            "確認根因與修改",
            "修正與重驗",
            "續作與結案",
        ),
        ("A02", "A04", "B01", "C01", "UX10", "UX11", "E10", "UX09"),
    )
)
