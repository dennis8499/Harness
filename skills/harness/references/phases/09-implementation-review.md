# 09 實作審查

[統一領域語言](../ubiquitous-language.md)　逐一檢查 TERM、ALIAS、TECH 的審查項。沿差異追查未列入設計的契約、動態生成的路由、DTO 和業務符號。未核定的新名稱列為阻擋缺陷。

依[逐項承諾與實測](../consistency.md)核對本階段的必備資料。

使用 status.review_subject，將固定計畫、原始決策、開工基準、實際差異、產品檢查及證據交給[獨立審查](../workflow.md)。按 coverage 所有必要編號核對實際產品結果。v6 逐項核對 FE、BE、DB 編號與程式差異及實測結果。逐一比對 CASE 和紅綠燈斷言、錯誤版本與產品測試的辨錯能力。另沿差異追查可觸發的正確性、效能、相容性及回歸問題。

執行 `workflow.py review-template <id>`。每個 TEST 的 `evidence.file` 須使用清單所列本版 `receipt`。核對逐例結果與產品斷言，填寫獨立判斷、引文、反例、限制和既有缺陷處置。以 `workflow.py review-implementation <id> --file implementation-review.json` 保存審查。發現缺陷回到實作，完成修正後重驗新快照，原審查不能移用。缺件時回報缺口與已確認的發現。
