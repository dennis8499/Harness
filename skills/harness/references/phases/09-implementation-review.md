# 09 實作審查

使用 status.review_subject，將固定計畫、原始決策、開工基準、實際差異、產品檢查及證據交給[獨立審查](../workflow.md)。逐一核對每項 REQ、TASK、AC、檢查與實際產品結果。另沿差異追查可觸發的正確性、效能、相容性及回歸問題。

以 `workflow.py review-implementation <id> --file implementation-review.json` 保存審查。發現缺陷回到實作，完成修正後重驗新快照，原審查不能移用。缺件時回報缺口與已確認的發現。
