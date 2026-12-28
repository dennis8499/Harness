# Harness 真實專案驗收紀錄

**工作 receipt-skips　｜　2026-12-28T21:35:10+08:00　｜　COMPLETE　｜　PASS　｜　11／11　｜　排除 0 項**

本次使用 Harness 工作樹中的驗收程式與實際收據。使用者要求依現況產生工單供測試。我將工單開工指令限定在隔離副本，保存了[對話原文與來源指紋](source.json)及[測試工單](run/.harness/specs/receipt-skips/request.json)。原專案的驗收程式及舊收據均保持原樣。CI 依指示略過，未推送、未發布。本次判定只適用這份本機工單。

## 最先看這四項

1. [修改前輸出](before.json)和[修改後輸出](after.json)保留十次 CLI 執行各自的退出碼、標準輸出及錯誤。原始 Windows 收據來自既有的測試執行。五批 98、56、49、71、93 項，第二和第三批各跳過一項，[逐批重算](original-run.json)為 365 通過、2 跳過。這 367 項是本次查驗的資料，沒有把它們算成本次新跑的回歸測試。
2. [第一次計畫被擋下](run/receipts/rejected-plan.json)。兩個批次的跳過數 1、1 改成 0、2 仍有相同總數。原模型會放行。補上逐批不符數後，CASE-07 擋下只看合計的 MUT-7 與 FAULT-4。可下載[被否決的原計畫及宿主聲明](first-plan.zip)。
3. [紅燈](run/.harness/specs/receipt-skips/evidence/91a8c3a5ef8a2755eb5a34dad6b2a41cbfcd730c36499a1e6e7380f05a969566.json)確認 CASE-01～04、07～09 確實失敗。修正後的[綠燈](run/.harness/specs/receipt-skips/evidence/b4a39d81e2f3f6eb441fdb7230da8b36a09a12c177e02d3756db405f150c40f3.json)和[最終實測](run/.harness/specs/receipt-skips/evidence/a236f22c4eb9bc959acb447f2f94ab6d64dced5686d11c195a87819faa39aa4f.json)均為 10／10，逐一保存 50 筆讀值。六種產品錯誤均使指定斷言失敗，檢查工具對這些反例記錄 PASS，代表測試抓到錯誤。
4. 四個關卡 [計畫](run/receipts/gate-target-plan.json)、[驗證](run/receipts/gate-target-verify.json)、[驗收](run/receipts/gate-target-accept.json)、[結案](run/receipts/gate-target-complete.json) 均成功。[獨立交付查驗](run/receipts/release-check.json)重新核對關卡、事件鏈、版本、收據與重跑。[離線複驗](independent-check.json)另以每階段收據缺失、檔案改動及讀值矛盾做反證，還原後逐一重驗。

## 十個命令列情境

| 案例 | 對原始收據所做的控制 | 舊版退出碼與結果 | 修正副本退出碼與結果 |
|---|---|---|---|
| 01 | 清空兩批跳過清單 | 0，367 通過、0 跳過 | 2，拒絕 |
| 02 | 同數量互換清單 | 0，365 通過、2 跳過 | 2，拒絕 |
| 03 | 結尾漏報 | 0，365 通過、2 跳過 | 2，拒絕 |
| 04 | 原始明細漏列 | 0，365 通過、2 跳過 | 2，拒絕 |
| 05 | 原始收據 | 0，365 通過、2 跳過 | 0，365 通過、2 跳過 |
| 06 | 零跳過控制組 | 0，367 通過、0 跳過 | 0，367 通過、0 跳過 |
| 07 | 兩批結尾數字互相抵銷 | 0，365 通過、2 跳過 | 2，拒絕 |
| 08 | 只改理由 | 0，365 通過、2 跳過 | 2，拒絕 |
| 09 | 同批清單順序反轉 | 0，364 通過、3 跳過 | 2，拒絕 |
| 10 | 同批兩筆跳過的對照組 | 0，364 通過、3 跳過 | 0，364 通過、3 跳過 |

只有 CASE-05 直接使用原始資料。其餘是明列的人為控制。另在第五批試驗[最後一批漏報及 93、94 項的邊界](extra-boundaries.json)，三項均符合預期，不併入十個案例。

## 十一階段

每列的 PASS 連至該階段原始收據。可比對 expected、observed 和指定反例 counterexample，並沿 previous_phase 追到上一階段。缺檔、內容改動及矛盾觀測的額外測試使用獨立交付查驗器，在暫存副本執行。

| 階段 | 實際結果 | 反例挑戰的條件 | 收據 |
|---|---|---|---|
| 01 需求探索 | 保留兩段對話與產生的測試工單。工單三段來源能逐字還原。 | 原始需求 | [PASS](run/.harness/specs/receipt-skips/evidence/4ec32b731ef404dcb515eabf0c9a473a43b4e52b31ff5a9cf78ce854d5e1752f.json) |
| 02 上下文工程 | 逐批查原始輸出。舊版誤收七個矛盾輸入，三組對照結果正確。 | 上下文 | [PASS](run/.harness/specs/receipt-skips/evidence/558bbb5eb06415a587163a876e70db7ccd26862a36bed13296b501adee1bfb22.json) |
| 03 規格定義 | 十個固定案例。Z3 六項性質，Hypothesis 共 200 次，CrossHair 兩組契約，七個模型錯誤均被辨認。 | 案例預期 | [PASS](run/.harness/specs/receipt-skips/evidence/c549d016d17b60404cad4683eeb3f14e391e701e6b9f4c2aeced5e277cf86d90.json) |
| 04 架構設計 | 查對維護者、Python 命令列及 verify 元件。沒有畫面與資料表變更。 | 元件設計 | [PASS](run/.harness/specs/receipt-skips/evidence/816562f837eec0c0ba035e851c641bf67a419943d2b96a20cbb40cfc41fccf19.json) |
| 05 執行規劃 | 將兩項承諾連到十個具名測試、50 筆讀值及六種產品錯誤。 | 任務 | [PASS](run/.harness/specs/receipt-skips/evidence/8c0c0e10733a97b0191cc45c7544319642eecdbbe51ed5f4d1e3a3633af40e8f.json) |
| 06 計畫審查 | 首次否決，修訂後獨立覆核通過。重跑 01 至 06，計畫關卡通過。 | 審查版本 | [PASS](run/.harness/specs/receipt-skips/evidence/8ca10e76d9641cacfff841f49d8ca0a65fc2c00f599fcd31083e0a69bb79277a.json) |
| 07 程式實作 | 在隔離副本演練開工。先記錄七項失敗，修改查驗器後同一份測試全部通過。 | TEST-1 | [PASS](run/.harness/specs/receipt-skips/evidence/a64a70becc9f0a54eb9bd9bee6094e595a03fa156b6ea743f2032c3040c202ce.json) |
| 08 自動化驗證 | 最終十項全過。六種錯誤分別觸發指定斷言，驗證關卡通過。 | TEST-1/test_receipts.Receipt.test_CASE_01/退出碼 | [PASS](run/.harness/specs/receipt-skips/evidence/f6cb88595fe684cef100cfdbcce384342079f74623a7ed76e870230c92eaa78a.json) |
| 09 實作審查 | 第二位審查者核對 C4、十個情境、四段變更與實測讀值。 | 逐段變更 | [PASS](run/.harness/specs/receipt-skips/evidence/5b41e4b3f1a6e8b0cfce9b371d2fb1a12a000c14ccba05d6851586df638e6fd5.json) |
| 10 驗收 | 驗收關卡核對產品版本及審查。沒有排除項。 | 驗收版本 | [PASS](run/.harness/specs/receipt-skips/evidence/29ccd4d7477c57e4917205531696792d10d5a1da5d9633830d40afa1373ccdf4.json) |
| 11 回顧改善 | 為兩項審查發現保存回歸測試。重跑全部十一階段，結案關卡與獨立查驗通過。 | 回顧 | [PASS](run/.harness/specs/receipt-skips/evidence/6441291180f67bde36d13aa7314b80c713ddf3f2226480bd3c3eb7d04cfd168f.json) |

- [第 06 階段完整重跑](run/.harness/specs/receipt-skips/evidence/6df1921806e9cee63b27359502490146c471bfa1f950bbe987492c62cd170043.json) 耗時 7.475 秒，核對 6 份階段收據，差異 0。
- [第 11 階段完整重跑](run/.harness/specs/receipt-skips/evidence/22efcb861414d426879057e2b774315a04bbe982d9adcfa48460da1946e50930.json) 耗時 46.574 秒，核對 11 份階段收據，差異 0。

兩次使用同一台 Windows 主機上的全新暫存目錄與鎖定相依。重跑可執行檢查，重新驗證同版審查及身份，不會重新生成主觀意見。沒有跨機或雲端 CI 證據。

## 兩次獨立審查如何查證

計畫審查者和實作審查者為不同的 Codex 子代理。可看[第一次退回](run/.harness/specs/receipt-skips/review06-first.json)、[修訂後複審](run/.harness/specs/receipt-skips/review06.json)、[實作審查](run/.harness/specs/receipt-skips/review09.json)與[宿主事件匯出](run/receipts/host-09.json)。每個完成事件的公開回覆含工作、版本、審查者、派工編號與審查內容雜湊。由 [host_live.py](host_live.py) 讀取原 Codex 宿主，核對父子工作、時序、身分及內容後，將宿主回覆的原聲明暫存到專案外的唯讀檔供 Harness 查閱。

沒有宿主紀錄時[狀態明確阻擋](run/receipts/no-host-status-complete.json)。只提供計畫紀錄而缺少實作紀錄時也[無法通過](run/receipts/no-impl-host-status.json)。本機匯出沒有外部管理者簽章。離線可核對內容一致性，重新驗證身份仍需原宿主存取權。驗收輸入裡先前演練的身分與本次新審查無關。

## 如何在另一份乾淨目錄重現

已把本版查驗程式、輸入與命令收據封裝成一份可攜套件。將 Harness-receipt-skips.zip 解壓後，可以從含有 docs 和 skills 的根目錄執行下列離線指令。[還原後再向原宿主查驗](restored-host-check.json)的版本與結案結論一致。

從本專案根目錄執行下列命令。標準函式庫查驗使用本版 skills/harness/scripts 和[完整封裝](case.zip)。先核對 [SHA-256](case.sha256)，再解開至全新暫存目錄。第二行另跑修正前後的測試及六種錯誤注入，預期舊版失敗七項、修正版全過、六種錯誤全被偵測。整個重現命令符合這些條件才會正常結束。

~~~powershell
python -I -B -X utf8 docs/receipt-skips/reproduce.py
python -I -B -X utf8 docs/receipt-skips/reproduce.py --run-tests
~~~

需要重新向宿主驗證時，請在原始 Codex 工作階段與原始儲存庫執行，使用 Harness 鎖定的 Python 環境，將 case.zip 解至原儲存庫以外的全新目錄。下例中的 $dir 為該目錄。沒有原始宿主權限時，請只使用前述離線方式，勿自行製作身分聲明。

~~~powershell
python -I -B -X utf8 docs/receipt-skips/host_live.py $dir 09 --run release_check receipt-skips
~~~

## 交付索引

- [正式驗收報告](run/.harness/specs/receipt-skips/ACCEPTANCE.md)、[逐階段證據](run/.harness/specs/receipt-skips/PHASE-EVIDENCE.md)、[驗收 JSON](run/.harness/specs/receipt-skips/acceptance.json)、[完整事件鏈](run/.harness/specs/receipt-skips/progress.jsonl)
- [計畫](run/.harness/specs/receipt-skips/PLAN.md)、[詞彙](run/.harness/specs/receipt-skips/GLOSSARY.md)、[後端](run/.harness/specs/receipt-skips/BACKEND.md)、[前端](run/.harness/specs/receipt-skips/FRONTEND.md)、[資料表](run/.harness/specs/receipt-skips/DB-TABLES.md)
- [模型檢查](run/.harness/specs/receipt-skips/verification/results.json)、[案例 JSON](run/.harness/specs/receipt-skips/scenarios.json)、[Gherkin](run/.harness/specs/receipt-skips/scenarios.feature)、[C4 與追溯](run/.harness/specs/receipt-skips/TRACEABILITY.md)
- [程式差異](check_receipts.patch)、[回顧](run/.harness/specs/receipt-skips/retrospective.md)、[回歸防護](run/.harness/specs/receipt-skips/prevention.json)

run 子目錄供閱讀。完整可重跑的檔案、初始版本、產品及實際測試收據都在 case.zip。修補檔只包含查驗器的變更，沒有改動專案中鎖定既有驗證工具指紋的歷史資料。這項修正可偵測輸入間的矛盾，無法僅靠三份同步改寫且相互吻合的資料判斷執行歷史真偽。

- 計畫版本 `895236529b0624f20fdaffe2fa79b4918e57e61d3acad314438abcdb77d82964`
- 產品版本 `f385ba6199236ffa3c35c0da3a4677adda481974a456a4fbd620d79367d7d3bf`
- 完整封裝 SHA-256 `87598647f17f2c5514d3e5136c25db2b083e157f319d4e5f933843d61d6d6f1a`
