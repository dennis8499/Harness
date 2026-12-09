# Skills 開發迴圈

在單一 Repo 或一組會共同上版的本機 Repo 中，以五個 Skills 串起需求、架構、實作、驗證與回顧。每次交接都可以換人或換 AI。使用者核准計畫，另行決定是否採用共用 Skill 的變更。日常流程和 POC 共用同一個 `workflow.py`。

## 先看一次真的跑過的流程

在專案根目錄使用 Python 3.10 以上及本機 Git 執行下列命令。POC 會在新的暫存目錄重建獨立 Git 庫、套用實際交付差異、核對原始憑據並重新測試。

```sh
python poc/run.py
python -m unittest discover -s tests -v
```

要保留重建的工作區，可指定新的輸出目錄，例如 `python poc/run.py --output replay-stock`。執行報告分別呈現產品驗收、流程行為及候選 Skill 成效。真人決定和實際 AI 審查的原文隨採證紀錄保存。[POC 結果](poc/evidence/results.md) · [參考來源取捨](docs/reference-decisions.md)

重建後，執行 `python workflow.py status replay-stock/round-2/work/round-2` 即可查看第二輪目前的版本、各項測試與回顧結論。

## 在自己的專案使用

把 `skills/`、`workflow.py` 與 `worktree.py` 放在可讀的工作區。一般 AI 或同儕可直接按路徑閱讀 Skill。支援自動探索的宿主可把相同 Skill 放入其專案技能目錄。執行時使用本機檔案與 Git，不需要登入模型 API 或代管服務。

| 當前工作 | 入口 | 可交接的結果 |
| --- | --- | --- |
| 需求仍有歧義，或開始下一輪 | [discover-requirements](skills/discover-requirements/SKILL.md) | 來源、業務決定、正常與反例 |
| 需求已清楚，準備送人核准 | [plan-architecture](skills/plan-architecture/SKILL.md) | 可追溯的計畫、各庫範圍、實際驗收方法 |
| 已取得計畫核准 | [implement-slice](skills/implement-slice/SKILL.md) | 最小差異、可觀察的紅燈及綠燈、實作者交接 |
| 變更已可測試 | [verify-and-review](skills/verify-and-review/SKILL.md) | 同一組產品版本的實測與獨立審查 |
| 已通過交付，準備回顧 | [improve-workflow](skills/improve-workflow/SKILL.md) | 採用、保留或拒絕建議的原因，以及下一輪要驗的事 |

### 1. 找出受影響的庫

```sh
python workflow.py inventory path/to/repo-or-group
python workflow.py inventory path/to/team.code-workspace
python workflow.py status work/stock-01
```

單庫從 Git 根開始。Group 目錄盤點直屬 Git 庫，VS Code 多根工作區採用其 folders 清單。也可直接在計畫明列成員。以本機 remote 主機和完整 namespace 判斷群組；明確成員對照可在每庫填 `member_group`。只有已證實依賴的庫需參與該次驗收。以 `allow: []` 表示僅驗證的庫。Group 支援同批上版，出現實際的混版期間時，在計畫列出相應版本組合及檢查。

### 2. 固定計畫與真人核准

每個工作編號代表一個能獨立驗收的垂直切片，使用獨立目錄。以下假設工作目錄為 `work/stock-01`，兩個庫和 `work` 同層。所有 Repo 路徑相對於該工作目錄。單庫用 `mode: repo` 和一筆 Repo。以下是縮小的 Group 計畫輸入。

```json
{
  "id": "stock-01", "mode": "group", "group": "git.example.invalid/warehouse",
  "goal": "報表正確加總重送的異動",
  "requirements": [{"id": "R1", "text": "同一筆異動只計一次", "acs": ["A1"]}],
  "decisions": ["在每份報表內依來源編號去重"],
  "acs": {"A1": "同一筆 +3 重送仍是 +3"},
  "repos": [
    {"id": "events", "path": "../../stock-events", "allow": ["events.py"]},
    {"id": "report", "path": "../../stock-report", "allow": ["report.py"]}
  ],
  "checks": [{"id": "wire", "repo": "report", "uses": ["events", "report"],
              "acs": ["A1"], "argv": ["{python}", "-B", "acceptance.py", "single"],
              "expect": "ACCEPTED single"}]
}
```

```sh
python workflow.py plan work/stock-01 draft.json
python workflow.py record work/stock-01 approval.json
```

`plan` 寫入專屬的 `plans/vN.json`，保留當時基準、原有工作樹修改與原文，回傳該版 `plan` 指紋。給人看這一版及可讀摘要。將真人對該版的決定保存到工作目錄的 `receipts/`，再製作事件輸入。下例中的指紋與檔案須替換為實際值。

```json
{"kind":"approval","actor":"業務負責人","plan":"實際計畫指紋","decision":"approved","source":"receipts/業主回覆.md"}
```

來源檔和雜湊用於查證內容與版本。真人身分和真實同意需由對話或團隊既有核准管道佐證。修訂計畫會產生新版，必須取得適用於該版的核准。事件輸入及大型輸出可放在產品庫以外的工作目錄，或放在該工作的 `receipts/`。

### 3. 實作、驗證與審查

```sh
python workflow.py check work/stock-01 wire --phase red --actor implementer
python workflow.py snapshot work/stock-01
python workflow.py record work/stock-01 implementation.json
python workflow.py check work/stock-01 wire --actor verifier
python workflow.py record work/stock-01 review.json
python workflow.py status work/stock-01
```

實作者保留失敗斷言、修改及交接。檢查指令是經核准的 argv，以宣告的 Repo 為工作目錄直接執行。`{python}` 代表正在執行工具的 Python。每個檢查須有退出碼和代表成功的短輸出。Python unittest 可指定 `"type":"unittest"`，零測項或略過必要案例會顯示缺證。對群組檢查，`uses` 列出影響該結果的所有 Repo。未指定時採整組。

實作者與 Reviewer 分別提交 `implementation` 與 `review`。兩者均須附 `actor`、`plan`、交接時取得的 `snapshot` 及原始 `source`。Review 再附 `verdict` 與 `findings`，例如 `"verdict":"PASS","findings":[]`。失敗時將觸發情境、位置、預期與實際結果列入 findings。Reviewer 由另一位同儕或乾淨 AI 會話擔任，實際獨立性以參與者和原始紀錄查證。

快照包含各庫 HEAD、產品檔案內容、未提交變更及未忽略的新增檔。會影響行為的 Git 忽略檔須在 Repo 的 `inputs` 明列檔名。必要的生成輸出可在 `outputs` 明列檔名或以斜線結尾的目錄，產品輸入仍須完整納入。`allow` 使用同一種路徑形式。工具只排除本工作自己管理的計畫、證據清單、鎖及 receipts。產品變動後應重新核對受影響項目，追加合法流程紀錄可沿用原驗收。

### 4. 回顧與續作

以 `status` 顯示的指紋記錄 Retro。每個 `record` 事件均附原始來源。在尚無計畫時可記 `discovery` 並使用 `"plan":null`。未決業務問題放在 `open_questions`，解決後以新事件保存答覆。Retro 使用 `decision` 記錄 `keep`、`declined`、`project` 或 `candidate`。後兩種須有 `next_work` 與具體 `change`。共用候選還須提供候選檔案的 `candidate_source`，其位元組會固定到該次 Retro。經隔離評測後，由真人透過 `adoption` 提交 `decision: adopt|decline`、候選 SHA-256 及決定來源。

核准後若出現會改變驗收的重大問題，對目前計畫記錄新的 discovery 與 open_questions。狀態會回到 WAITING_DECISION 並暫停交接。回答後以空的 open_questions 及 `impact: unchanged` 或 `impact: replan` 明示影響。前者可沿用相同版本的證據，後者須建立新版計畫重新取得核准。

每份工作一次由一位寫入者追加紀錄。中斷後先執行 `status`。若發現殘留鎖，核對其中的 PID 與進行中的工作後再移除那一個鎖檔。尾行不完整時保留原檔並依最後一筆完整憑據恢復。舊版計畫及歷史失敗都保留供回顧。

`PENDING` 表示仍有日常工作可進行。`WAITING_DECISION` 與 `WAITING_APPROVAL` 分別等待業務決定與真人核准。必要證據缺少時為 `BLOCKED`，報告一併列出已確認的失敗。`FAIL` 代表仍有已驗出的阻擋缺陷。`PASS` 代表當前組合的必要條件已通過。Retro 的採用狀態獨立保存。CLI 的退出碼 0 表示成功查詢或操作，1 表示待決、待核准、阻擋或檢查失敗，2 表示輸入或工作紀錄錯誤。
