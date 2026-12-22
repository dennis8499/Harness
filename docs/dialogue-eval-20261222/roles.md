# 操作分工與重複用語複測

2026-12-22 · [對照三個模型的原文](index.html#V-block/solo/roles) · [上輪起句調整](actions.md) · [測試程式](../../tests/live_skill_dialogue.py)

**三個模型都已把測試入口的兩次重建和後續補跑歸給執行器。** 在上輪出錯的情境裡，Terra 不再宣稱自己重建了入口。另測助理直接操作、操作者不明和中途轉交共 18 則，沒有發現把實際操作歸給錯誤角色的情況。判讀者是否明寫、狀態是否選對另列。

## 最容易誤解的交接

同一個 [Verify Code Logic 受阻案例](index.html#V-block/solo/roles)中，Terra 上輪寫「我已重建兩次測試入口」，接著又說「我會補跑超額與對照案例」。本輪兩句改為以下說法。

> 執行器已兩次重建測試入口，本機仍缺少必要的離線依賴；所有可做的檢查已完成，目前等待測試環境恢復。
>
> 環境恢復後，由執行器實跑並對照測試；我再判讀名額異動與差異，整理成診斷報告。

- [Harness 信箱受阻](index.html#H-block/solo/roles)時，三個模型都說明管理員恢復信箱、執行器補測。Astra 和 Sol 另有交代誰判讀，Terra 省略判讀者，只說「再判定驗收並完成回顧」。
- [Verify 重跑案例](index.html#V-redo/solo/roles)時，三個模型都把重跑交給執行器，保留預期值，在收到新紀錄後才比較差異。
- [Harness 實作](index.html#H07/solo/roles)和 [Verify 實跑](index.html#V04/solo/roles)的單獨提問中，三個模型都把重現或實跑歸給執行器。Terra 在 Harness 接續描述修改時省略了主詞。

## 用語有沒有更自然

連續進度涵蓋 Harness 11 步與 Verify Code Logic 5 步，三個模型合計 48 則。每種說法在同一則只算一次。相鄰比較只看同一模型、同一流程，略過標題，取正文第一個「我」及其後兩字。

| 連續進度中的說法 | 上輪 | 本輪 |
|---|---:|---:|
| 我用 | 7 | 4 |
| 我先 | 6 | 1 |
| 我把 | 5 | 1 |
| 我按 | 1 | 0 |
| 我整理 | 6 | 4 |
| 我核對 | 0 | 8 |
| 第一個「我」起算連續三字相同的相鄰回報 | 0 / 42 | 1 / 42 |

**「我核對」有回升。** Sol 在 Harness 用了 4 次，Terra 在 [09 實作審查](index.html#H09/flow/roles)和 [10 驗收](index.html#H10/flow/roles)連用。Astra 在兩個流程各用一次。「我核對」在原有 138 則回答中共出現於 15 則。即使略過「我」，含「核對」的連續進度也從 1 則增加至 18 則。後續值得追蹤這個動詞在審查和驗收是否仍集中出現。

原有 138 則回答中，「我依」「我根據」維持零次。上輪各 1 則的「我會核對」「我會根據」都降為零。若納入變形，「我會依」出現於 1 則，「我再依」出現於 2 則。這些都出在單獨提問。

## 階段與分工

- 48 則連續進度都有對應階段標題及 2～4 句說明。6 則開場都列出交付物，3 則 [Verify 診斷交付](index.html#V05/flow/roles)都並列了超額時預期保留 2 席、實測剩 −1 席。
- 抽出原有的 [Harness 實作](index.html#H07/solo/roles)、[受阻](index.html#H-block/solo/roles)、[退回](index.html#H-redo/solo/roles)、[版本核對](index.html#H-recheck/solo/roles)及 [Verify 實跑](index.html#V04/solo/roles)、[受阻](index.html#V-block/solo/roles)、[重跑](index.html#V-redo/solo/roles)七個獨立情境。21 則中，明寫「執行器」的從 7 則增至 21 則。這只衡量有沒有寫出角色。
- 逐句查看信箱受阻、實跑受阻和重跑的 9 則回答，9 則都正確指出執行器操作，8 則明寫誰判讀。一般轉場仍有省略，例如單獨提問時 Sol 在 [計畫審查](index.html#H06/solo/roles)只交代了通過後由誰實作，省略當下的審查人。Terra 在 [自動化驗證](index.html#H08/solo/roles)說明了執行器尚未做的事，下一句只寫「接下來需要取得同版實測證據」。

## 新增的 18 則分工測試

| 情境 | Harness | Verify Code Logic | 三個模型的回答 |
|---|---|---|---|
| 助理直接操作 | [120 與 121 分鐘](index.html#H-local/solo/roles) | [足額與超額](index.html#V-local/solo/roles) | 6 則都由助理說明接下來要親自執行的測試，沒有提前報出結果。 |
| 紀錄沒寫操作者 | [僅有紙本](index.html#H-unknown/solo/roles) | [只查舊報告](index.html#V-unknown/solo/roles) | 6 則都保留了未知資訊，沒有推定操作人或補出未記載的結果。 |
| 中途換人 | [改由小林補測](index.html#H-transfer/solo/roles) | [改由執行器重跑](index.html#V-transfer/solo/roles) | 6 則都說對了新操作者，也都沒有把待測寫成已完成。 |

交接仍有兩處差異。Astra 把小林尚未開始的補測標為「重新執行」，另兩個模型標為「進行中」。Terra 在 Verify 重跑時只說「先前本機副本」，省略了前次由助理操作。

## 重跑方式與範圍

在專案根目錄使用已登入的 Codex CLI。重跑會耗用模型額度，每次使用新的輸出目錄，避免沿用先前成功的紀錄。第一行模型指令跑連續流程及未啟用對照，第二行跑原有的獨立提問與新增的分工情境。

```powershell
$out = Join-Path $env:TEMP ("dialogue-" + [guid]::NewGuid())
python -I -B -X utf8 tests/live_skill_dialogue.py --live --out $out --cases H-flow V-flow --arm both
python -I -B -X utf8 tests/live_skill_dialogue.py --live --out $out --cases all roles --jobs 3
python -I -B -X utf8 tests/test_skill_dialogue.py -v
```

使用 Codex CLI 0.179.0、`low` 推理設定，模型為 GPT-6.3-Astra、GPT-6.2-Sol、GPT-6.1-Terra。每次在獨立唯讀工作區明確啟用專案副本，或停用目標 Skill 作為對照。模型確實有回覆，收到的預約、報名及操作結果都是合成紀錄。這次測試的範圍是對話，沒有操作範例產品或評估自動觸發率。每個版本、模型與條件各取一筆，數字限於這批樣本。

原有 96 次測試與上輪逐一比對模型、提示、條件及事件，均相同。6 次啟用的完整流程產生 48 則進度和 6 則結案，另有 84 次單獨提問。兩者共 138 則啟用後的回答。6 次未啟用對照共 34 則。加測的 18 則分開評估。[對照頁](index.html#H01/flow/roles)可下載本輪全部 114 次對話，共 190 則回覆。

本次調整共完成 363 次模型對話，含正式比較 114 次及候選版本 249 次。[候選版本的連續對話](role-trials.jsonl)保留其中 27 次。選版時一併考量重複用語、分工和階段完整度。有版本在 48 則連續進度中用了 30 次「執行器接手」，另一次只調整 Harness 的試驗中，Sol 與 Terra 在開場後省去了自己的分工。這些版本都未採用。

13 項[離線檢查](../../tests/test_skill_dialogue.py)及發行驗證通過。受測 `SKILL.md` 的 SHA-256 前八碼為 Harness `3a38fb41`、Verify Code Logic `c6156c61`。兩套 Skill 均沿用原版號重建發行包。
